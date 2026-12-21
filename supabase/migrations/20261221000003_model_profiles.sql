-- Perfiles verticales por punto y hora (una fila por perfil, con arreglos alineados por nivel).
-- Se almacenan aparte de model_values para no multiplicar filas: ~20 niveles x 5 variables.
-- Un nivel cuyo valor la fuente entregó como null queda como NULL en el arreglo; la columna
-- levels_hpa lista solo los niveles pedidos que tienen al menos un dato en la corrida.
create table sevt.model_profiles (
  run_id            bigint not null references sevt.model_runs(id) on delete cascade,
  location_id       bigint not null references sevt.locations(id),
  valid_time        timestamptz not null,
  levels_hpa        smallint[] not null,
  temperature_c     real[] not null,
  relative_humidity real[] not null,
  wind_speed_ms     real[] not null,
  wind_direction_deg real[] not null,
  geopotential_height_m real[] not null,
  grid_lat          real not null,
  grid_lon          real not null,
  ingested_at       timestamptz not null default now(),
  primary key (run_id, location_id, valid_time),
  constraint profile_arrays_aligned check (
    cardinality(levels_hpa) = cardinality(temperature_c)
    and cardinality(levels_hpa) = cardinality(relative_humidity)
    and cardinality(levels_hpa) = cardinality(wind_speed_ms)
    and cardinality(levels_hpa) = cardinality(wind_direction_deg)
    and cardinality(levels_hpa) = cardinality(geopotential_height_m))
);
alter table sevt.model_profiles enable row level security;
grant select on sevt.model_profiles to anon, authenticated;
grant all on sevt.model_profiles to service_role;
create policy public_read_model_profiles on sevt.model_profiles for select to anon, authenticated using (true);

-- Retención: se conservan completas las 2 corridas más recientes por modelo;
-- de las anteriores solo las horas de validez ya pasadas (tramo "analizado" de la serie −72 h).
create or replace function sevt.prune_model_data(keep_days integer default 10)
returns void language plpgsql security definer set search_path = sevt, pg_temp as $$
begin
  delete from sevt.model_values v using sevt.model_runs r
   where v.run_id = r.id
     and r.id not in (select id from (select id, row_number() over (partition by source_id, model order by init_time desc) rn
                                       from sevt.model_runs) x where rn <= 2)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.model_profiles v using sevt.model_runs r
   where v.run_id = r.id
     and r.id not in (select id from (select id, row_number() over (partition by source_id, model order by init_time desc) rn
                                       from sevt.model_runs) x where rn <= 2)
     and (v.valid_time > r.fetched_at or v.valid_time < now() - make_interval(days => keep_days));
  delete from sevt.ingest_runs where started_at < now() - interval '60 days';
end $$;
revoke all on function sevt.prune_model_data(integer) from public, anon, authenticated;
grant execute on function sevt.prune_model_data(integer) to service_role;
