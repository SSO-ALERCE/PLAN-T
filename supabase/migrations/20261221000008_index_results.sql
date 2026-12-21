-- Fase 2 · Resultados del ICF (categoría experimental de vigilancia, NO probabilidad) y versiones del modelo.
-- Cada resultado guarda la versión de configuración (pesos/umbrales) y el detalle por régimen para explicarlo.

create table sevt.model_versions (
  version           text primary key,              -- p. ej. 'icf-v1'
  algorithm_version text not null,                 -- versión del cálculo de parámetros (p. ej. 'params-v1')
  config            jsonb not null,                -- contenido íntegro de config/weights_*.yaml
  config_sha256     text not null,
  notes             text,
  created_at        timestamptz not null default now()
);
alter table sevt.model_versions enable row level security;
grant select on sevt.model_versions to anon, authenticated;
grant all on sevt.model_versions to service_role;
create policy public_read_model_versions on sevt.model_versions for select to anon, authenticated using (true);

create type sevt.index_status as enum ('ok', 'datos_insuficientes');
create type sevt.confidence_level as enum ('alta', 'media', 'baja');

create table sevt.index_results (
  run_id             bigint not null references sevt.model_runs(id) on delete cascade,
  location_id        bigint not null references sevt.locations(id),
  valid_time         timestamptz not null,
  model_version      text not null references sevt.model_versions(version),
  status             sevt.index_status not null,
  icf                real check (icf between 0 and 100),
  regime             text,                         -- 'A' | 'B' | 'C' (el de mayor ICF entre los válidos)
  level_label        text,
  level_color        text,
  confidence         sevt.confidence_level not null,
  confidence_reasons text[] not null default '{}',
  lead_hours         real not null,
  model_spread       real,                         -- máx − mín del ICF entre modelos en la misma hora de validez
  regimes            jsonb not null,               -- detalle por régimen: estado, compuerta, contribuciones, faltantes
  inputs             jsonb not null,               -- parámetros usados (valor o null)
  computed_at        timestamptz not null default now(),
  primary key (run_id, location_id, valid_time, model_version),
  constraint icf_or_insufficient check ((status = 'ok') = (icf is not null))
);
create index index_results_loc_time_idx on sevt.index_results (location_id, valid_time);

alter table sevt.index_results enable row level security;
grant select on sevt.index_results to anon, authenticated;
grant all on sevt.index_results to service_role;
create policy public_read_index_results on sevt.index_results for select to anon, authenticated using (true);

-- Último resultado por ubicación, modelo y hora de validez (corrida más reciente que la cubre).
create or replace view sevt.index_latest_v with (security_invoker = true) as
select distinct on (i.location_id, r.model, i.valid_time)
       i.location_id, i.valid_time, r.model, r.source_id, r.init_time, r.id as run_id,
       i.model_version, i.status, i.icf, i.regime, i.level_label, i.level_color,
       i.confidence, i.confidence_reasons, i.lead_hours, i.model_spread, i.regimes, i.inputs, i.computed_at
from sevt.index_results i
join sevt.model_runs r on r.id = i.run_id
order by i.location_id, r.model, i.valid_time, r.init_time desc;
grant select on sevt.index_latest_v to anon, authenticated, service_role;

-- Corrección: la vista latest_model_runs (0002/0005) no se había concedido a service_role, que la usa el motor.
grant select on sevt.latest_model_runs to service_role;

-- Retención: los resultados del motor siguen la misma regla que los datos de modelo de los que derivan.
create or replace function sevt.prune_model_data(keep_days integer default 10)
returns void language plpgsql security definer set search_path = sevt, pg_temp as $$
declare old_runs bigint[];
begin
  select array_agg(id) into old_runs from (
    select id, row_number() over (partition by source_id, model order by init_time desc) rn from sevt.model_runs) x
   where rn > 2;
  delete from sevt.model_values v using sevt.model_runs r where v.run_id = r.id and r.id = any(old_runs)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.model_profiles v using sevt.model_runs r where v.run_id = r.id and r.id = any(old_runs)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.derived_parameters v using sevt.model_runs r where v.run_id = r.id and r.id = any(old_runs)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.index_results v using sevt.model_runs r where v.run_id = r.id and r.id = any(old_runs)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.ingest_runs where started_at < now() - interval '60 days';
end $$;
revoke all on function sevt.prune_model_data(integer) from public, anon, authenticated;
grant execute on function sevt.prune_model_data(integer) to service_role;
