-- Fase 1 · Esquema base del Sistema Experimental de Vigilancia (SEVT)
-- Reglas: CLAUDE.md §1.1 (trazabilidad) y §1.3 (RLS en todas las tablas).
-- Todo valor almacenado lleva fuente, URL, tipo, hora de validez y hora de ingesta.

create extension if not exists postgis with schema extensions;

create schema if not exists sevt;
grant usage on schema sevt to anon, authenticated, service_role;

-- ---------------------------------------------------------------------------
-- Catálogos
-- ---------------------------------------------------------------------------

create type sevt.source_registry_status as enum ('operativa', 'degradada', 'caida', 'descartada', 'pendiente', 'solo_enlace');
create type sevt.live_status as enum ('operativa', 'degradada', 'caida', 'sin_ingesta');
create type sevt.data_kind as enum ('observado', 'analisis', 'pronostico');

create table sevt.sources (
  id                 text primary key,              -- p. ej. 'open_meteo_forecast'
  name               text not null,
  organization       text not null,
  doc_url            text not null check (doc_url ~ '^https://'),
  endpoint_url       text,
  license            text,                          -- null = no verificada (ver docs/SOURCES.md)
  attribution        text,                          -- texto que se muestra en el pie
  expected_latency   interval not null,
  registry_status    sevt.source_registry_status not null,
  verified_at        date not null,
  notes              text
);

create table sevt.regions (
  code        text primary key,                     -- ISO 3166-2, p. ej. 'CL-LL'
  name        text not null,
  timezone    text not null default 'America/Santiago',
  bbox        extensions.geometry(Polygon, 4326),
  source_url  text not null
);

create table sevt.communes (
  slug          text primary key,
  name          text not null,
  region_code   text not null references sevt.regions(code),
  province      text not null,
  environment   text not null,                      -- costero, lacustre, interior, insular...
  cut           text,                               -- código único territorial: se completa desde la DPA oficial
  geom          extensions.geometry(MultiPolygon, 4326),
  geom_source_url text,
  constraint communes_geom_has_source check (geom is null or geom_source_url is not null)
);

create table sevt.water_sectors (
  slug            text primary key,
  name            text not null,
  region_code     text not null references sevt.regions(code),
  geom            extensions.geometry(MultiPolygon, 4326),
  geom_source_url text,
  constraint water_geom_has_source check (geom is null or geom_source_url is not null)
);

create type sevt.location_kind as enum ('estacion', 'urbano', 'agua');

create table sevt.locations (
  id             bigint generated always as identity primary key,
  slug           text not null unique,
  name           text not null,
  kind           sevt.location_kind not null,
  region_code    text not null references sevt.regions(code),
  commune_slug   text references sevt.communes(slug),
  water_sector_slug text references sevt.water_sectors(slug),
  station_code   text,                              -- código nacional DMC si kind = 'estacion'
  wmo_code       text,
  geom           extensions.geometry(Point, 4326) not null,
  elevation_m    real,
  source_id      text not null references sevt.sources(id),
  source_url     text not null,                     -- de dónde salen las coordenadas
  active         boolean not null default true,
  notes          text
);
create index locations_geom_idx on sevt.locations using gist (geom);

create table sevt.variables (
  name          text primary key,                   -- nombre canónico (sin nivel)
  unit          text not null,
  label_es      text not null,
  explanation_es text not null
);

-- ---------------------------------------------------------------------------
-- Estado de fuentes
-- ---------------------------------------------------------------------------

create table sevt.ingest_runs (
  id             bigint generated always as identity primary key,
  source_id      text not null references sevt.sources(id),
  job            text not null,
  started_at     timestamptz not null,
  finished_at    timestamptz,
  ok             boolean,
  rows_written   integer,
  latest_data_time timestamptz,                      -- hora de validez/observación más reciente recibida
  error          text,
  github_run_url text
);
create index ingest_runs_source_idx on sevt.ingest_runs (source_id, started_at desc);

create table sevt.source_status (
  source_id          text primary key references sevt.sources(id),
  status             sevt.live_status not null,
  last_success_at    timestamptz,
  last_attempt_at    timestamptz,
  last_error         text,
  latest_data_time   timestamptz,
  actual_latency     interval,
  expected_latency   interval not null,
  computed_at        timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- Pronóstico de modelos
-- ---------------------------------------------------------------------------

create table sevt.model_runs (
  id                 bigint generated always as identity primary key,
  source_id          text not null references sevt.sources(id),
  model              text not null,                 -- valor exacto de `models=` (p. ej. 'gfs_global')
  init_time          timestamptz not null,          -- last_run_initialisation_time de meta.json
  available_time     timestamptz,                   -- last_run_availability_time
  meta_url           text not null,
  request_url        text not null,
  fetched_at         timestamptz not null,
  unique (source_id, model, init_time)
);

create table sevt.model_values (
  run_id         bigint not null references sevt.model_runs(id) on delete cascade,
  location_id    bigint not null references sevt.locations(id),
  valid_time     timestamptz not null,
  variable       text not null references sevt.variables(name),
  level_hpa      smallint not null default 0,          -- 0 = superficie / columna
  value          double precision,
  unit           text not null,
  missing_reason text,
  grid_lat       real not null,
  grid_lon       real not null,
  ingested_at    timestamptz not null default now(),
  primary key (run_id, location_id, valid_time, variable, level_hpa),
  constraint model_value_or_reason check (value is not null or missing_reason is not null)
);
create index model_values_loc_time_idx on sevt.model_values (location_id, variable, valid_time);

-- ---------------------------------------------------------------------------
-- Observaciones
-- ---------------------------------------------------------------------------

create table sevt.observations (
  id             bigint generated always as identity primary key,
  source_id      text not null references sevt.sources(id),
  location_id    bigint not null references sevt.locations(id),
  obs_time       timestamptz not null,
  variable       text not null references sevt.variables(name),
  value          double precision,
  unit           text not null,
  missing_reason text,
  kind           sevt.data_kind not null default 'observado',
  source_url     text not null,
  ingested_at    timestamptz not null default now(),
  unique (source_id, location_id, obs_time, variable),
  constraint obs_value_or_reason check (value is not null or missing_reason is not null)
);
create index observations_loc_time_idx on sevt.observations (location_id, variable, obs_time);

create table sevt.soundings (
  id            bigint generated always as identity primary key,
  source_id     text not null references sevt.sources(id),
  location_id   bigint not null references sevt.locations(id),
  wmo_code      text not null,
  obs_time      timestamptz not null,
  source_url    text not null,
  ingested_at   timestamptz not null default now(),
  unique (wmo_code, obs_time)
);

create table sevt.sounding_levels (
  sounding_id  bigint not null references sevt.soundings(id) on delete cascade,
  pressure_hpa real not null,
  height_m     real,
  temperature_c real,
  dewpoint_c   real,
  wind_dir_deg real,
  wind_speed_ms real,
  primary key (sounding_id, pressure_hpa)
);

create table sevt.lightning_counts (
  location_id    bigint not null references sevt.locations(id),
  window_start   timestamptz not null,
  window_end     timestamptz not null,
  radius_km      real not null,
  flash_count    integer not null,
  files_expected integer not null,
  files_read     integer not null,
  source_id      text not null references sevt.sources(id),
  source_url     text not null,                     -- prefijo S3 consultado
  ingested_at    timestamptz not null default now(),
  primary key (location_id, window_start, radius_km),
  constraint glm_window check (window_end > window_start)
);

-- ---------------------------------------------------------------------------
-- Catálogo histórico (se carga en una fase posterior; la restricción ya rige)
-- ---------------------------------------------------------------------------

create type sevt.event_type as enum ('tornado', 'tromba_marina', 'tromba_a_tierra', 'rafaga_descendente', 'convectivo_severo');
create type sevt.reliability as enum ('A', 'B', 'C');

create table sevt.historical_events (
  id               bigint generated always as identity primary key,
  catalog_ref      text,                              -- p. ej. UniqueID del dataset con DOI
  event_type       sevt.event_type not null,
  event_date       date not null,
  time_utc         timestamptz,
  time_precision   text not null,                     -- 'minuto', 'hora', 'dia', 'mes', 'año'
  commune_slug     text references sevt.communes(slug),
  water_sector_slug text references sevt.water_sectors(slug),
  geom             extensions.geometry(Point, 4326),
  track            extensions.geometry(LineString, 4326),
  ef_rating        text,
  ef_evaluated     boolean not null default false,
  damages          text,
  reliability      sevt.reliability not null,
  source_urls      text[] not null check (cardinality(source_urls) > 0),
  notes            text,
  constraint ef_only_if_evaluated check (ef_rating is null or ef_evaluated)
);

-- ---------------------------------------------------------------------------
-- RLS: activado en todas las tablas. Lectura pública de lo publicado.
-- La escritura queda solo para service_role (que omite RLS).
-- ---------------------------------------------------------------------------

do $$
declare t text;
begin
  for t in select tablename from pg_tables where schemaname = 'sevt' loop
    execute format('alter table sevt.%I enable row level security', t);
  end loop;
end $$;

-- Tablas de lectura pública
do $$
declare t text;
begin
  foreach t in array array['sources','regions','communes','water_sectors','locations','variables',
                           'source_status','model_runs','model_values','observations','soundings',
                           'sounding_levels','lightning_counts','historical_events'] loop
    execute format('grant select on sevt.%I to anon, authenticated', t);
    execute format('create policy %I on sevt.%I for select to anon, authenticated using (true)', 'public_read_' || t, t);
  end loop;
end $$;

-- ingest_runs: registro interno; sin acceso público.
grant all on all tables in schema sevt to service_role;
grant usage, select on all sequences in schema sevt to service_role;
