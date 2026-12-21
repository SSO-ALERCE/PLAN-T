-- Serie por ubicación y modelo: para cada hora de validez se toma el valor de la corrida más
-- reciente que la contiene. Cada fila conserva su corrida (init_time) y la URL de la petición.
create or replace function sevt.location_series(
  p_location_id bigint, p_model text, p_from timestamptz, p_to timestamptz, p_variables text[] default null)
returns table (
  valid_time timestamptz, variable text, value double precision, unit text, missing_reason text,
  model text, init_time timestamptz, request_url text, grid_lat real, grid_lon real, ingested_at timestamptz)
language sql stable security invoker set search_path = sevt, pg_temp as $$
  select distinct on (v.variable, v.valid_time)
         v.valid_time, v.variable, v.value, v.unit, v.missing_reason,
         r.model, r.init_time, r.request_url, v.grid_lat, v.grid_lon, v.ingested_at
  from sevt.model_values v
  join sevt.model_runs r on r.id = v.run_id
  where v.location_id = p_location_id
    and r.source_id = 'open_meteo_forecast'
    and r.model = p_model
    and v.level_hpa = 0
    and v.valid_time between p_from and p_to
    and (p_variables is null or v.variable = any(p_variables))
  order by v.variable, v.valid_time, r.init_time desc;
$$;
grant execute on function sevt.location_series(bigint, text, timestamptz, timestamptz, text[]) to anon, authenticated, service_role;

-- Rayos GLM recientes por ubicación (suma de ventanas de 15 min); expone cuántos archivos se leyeron.
create or replace view sevt.lightning_recent_v with (security_invoker = true) as
select location_id,
       sum(flash_count) filter (where window_end > now() - interval '1 hour')  as flashes_1h,
       sum(flash_count) filter (where window_end > now() - interval '3 hours') as flashes_3h,
       sum(files_read) filter (where window_end > now() - interval '3 hours')  as files_read_3h,
       sum(files_expected) filter (where window_end > now() - interval '3 hours') as files_expected_3h,
       max(window_end) as last_window_end,
       max(radius_km) as radius_km,
       max(source_url) as source_url
from sevt.lightning_counts
where window_end > now() - interval '3 hours'
group by location_id;
grant select on sevt.lightning_recent_v to anon, authenticated, service_role;
