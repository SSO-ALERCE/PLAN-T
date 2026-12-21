-- Fase 3 · Alertas preventivas (sección 8). Modo INTERNO hasta aprobar docs/VALIDATION.md:
-- las alertas se calculan y guardan, pero solo son legibles públicamente si sevt.settings.alerts_mode = 'publica'.
-- Cambiar a 'publica' exige una migración nueva que cite el informe de validación aprobado.

create table sevt.settings (
  key        text primary key,
  value      text not null,
  reason     text not null,
  updated_at timestamptz not null default now()
);
alter table sevt.settings enable row level security;
grant select on sevt.settings to anon, authenticated;
grant all on sevt.settings to service_role;
create policy public_read_settings on sevt.settings for select to anon, authenticated using (true);
insert into sevt.settings (key, value, reason) values
  ('alerts_mode', 'interna', 'Sección 8: modo interno hasta completar la validación (sección 10) y aprobar docs/VALIDATION.md.');

create type sevt.alert_level as enum ('vigilancia_habitual', 'condiciones_favorables', 'vigilancia_reforzada');

create table sevt.alerts (
  id                bigint generated always as identity primary key,
  location_id       bigint not null references sevt.locations(id),
  level             sevt.alert_level not null,
  opened_at         timestamptz not null default now(),
  updated_at        timestamptz not null default now(),
  closed_at         timestamptz,
  low_cycles        smallint not null default 0,     -- ciclos consecutivos bajo el umbral de desactivación
  window_start      timestamptz not null,
  window_end        timestamptz not null,
  regime            text,
  max_icf           real,
  confidence        sevt.confidence_level,
  models_agreeing   text[] not null default '{}',
  factors           jsonb not null default '[]',      -- 3 factores que más suman (régimen dominante)
  basis             jsonb not null,                   -- corridas, modelos y valores que activaron/mantienen la alerta
  recommendations   text[] not null,
  links             jsonb not null,
  rules_version     text not null,
  mode              text not null check (mode in ('interna', 'publica')),
  history           jsonb not null default '[]'        -- cambios de nivel con hora y motivo
);
create unique index alerts_one_open_per_location on sevt.alerts (location_id) where closed_at is null;

alter table sevt.alerts enable row level security;
grant select on sevt.alerts to anon, authenticated;
grant all on sevt.alerts to service_role;
create policy read_alerts_when_public on sevt.alerts for select to anon, authenticated
  using (mode = 'publica' and exists (select 1 from sevt.settings s where s.key = 'alerts_mode' and s.value = 'publica'));

-- Suscripciones voluntarias (Supabase Auth). Cada usuario ve y gestiona solo las suyas.
create table sevt.alert_subscriptions (
  id               bigint generated always as identity primary key,
  user_id          uuid not null default auth.uid(),
  commune_slug     text references sevt.communes(slug),
  water_sector_slug text references sevt.water_sectors(slug),
  min_level        sevt.alert_level not null default 'condiciones_favorables',
  channel_email    boolean not null default true,
  channel_web_push boolean not null default false,
  created_at       timestamptz not null default now(),
  constraint subscription_target check ((commune_slug is null) <> (water_sector_slug is null))
);
alter table sevt.alert_subscriptions enable row level security;
grant select, insert, update, delete on sevt.alert_subscriptions to authenticated;
grant all on sevt.alert_subscriptions to service_role;
create policy own_subscriptions on sevt.alert_subscriptions for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());

insert into sevt.sources (id, name, organization, doc_url, endpoint_url, license, attribution, expected_latency,
                          registry_status, verified_at, notes)
values ('sevt_alerts', 'Alertas preventivas SEVT (modo interno)', 'Este sistema',
        'https://github.com/SSO-ALERCE/PLAN-T/blob/main/docs/VALIDATION.md', null,
        'Cálculo propio a partir del ICF', null, interval '14 hours', 'operativa', '2026-12-21',
        'Reglas en engine/config/alerts_v1.yaml. No se publican hasta aprobar docs/VALIDATION.md.')
on conflict (id) do nothing;
