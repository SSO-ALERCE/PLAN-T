-- Fase 2 · Parámetros derivados (motor sevt_engine, MetPy) con versión de algoritmo y resolución vertical.
insert into sevt.variables (name, unit, label_es, explanation_es) values
('surface_pressure', 'hPa', 'Presión en superficie', 'Presión en la superficie del modelo; define la base del perfil vertical.')
on conflict (name) do nothing;

create table sevt.derived_parameters (
  run_id            bigint not null references sevt.model_runs(id) on delete cascade,
  location_id       bigint not null references sevt.locations(id),
  valid_time        timestamptz not null,
  parameter         text not null,
  value             double precision,
  unit              text not null,
  missing_reason    text,
  algorithm_version text not null,
  profile_levels    smallint not null,
  levels_below_1km  smallint not null,
  high_uncertainty  boolean not null,          -- p. ej. < 3 niveles bajo 1 km para SRH 0–500 m / cizalladura 0–1 km
  computed_at       timestamptz not null default now(),
  primary key (run_id, location_id, valid_time, parameter),
  constraint derived_value_or_reason check (value is not null or missing_reason is not null)
);
create index derived_loc_time_idx on sevt.derived_parameters (location_id, parameter, valid_time);

alter table sevt.derived_parameters enable row level security;
grant select on sevt.derived_parameters to anon, authenticated;
grant all on sevt.derived_parameters to service_role;
create policy public_read_derived_parameters on sevt.derived_parameters for select to anon, authenticated using (true);

insert into sevt.sources (id, name, organization, doc_url, endpoint_url, license, attribution, expected_latency,
                          registry_status, verified_at, notes)
values ('sevt_engine', 'Motor SEVT (parámetros derivados e ICF)', 'Este sistema (cálculo propio con MetPy)',
        'https://unidata.github.io/MetPy/', null, 'Cálculo propio a partir de las fuentes registradas', null,
        interval '14 hours', 'operativa', '2026-12-21',
        'Deriva parámetros de los perfiles de Open-Meteo; ver docs/METHODOLOGY.md.')
on conflict (id) do nothing;
