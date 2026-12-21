-- Recalcula sevt.source_status a partir de sevt.ingest_runs (CLAUDE.md §3.4 del requerimiento).
-- operativa : último intento OK y latencia real <= 2x esperada
-- degradada : último intento OK pero latencia real > 2x esperada
-- caida     : último intento con error, o sin datos
-- sin_ingesta: nunca se ha intentado ingerir
create or replace function sevt.refresh_source_status()
returns void
language plpgsql
security definer
set search_path = sevt, pg_temp
as $$
begin
  insert into sevt.source_status as s
    (source_id, status, last_success_at, last_attempt_at, last_error, latest_data_time,
     actual_latency, expected_latency, computed_at)
  select
    src.id,
    case
      when last_try.id is null then 'sin_ingesta'::sevt.live_status
      when not coalesce(last_try.ok, false) then 'caida'
      when last_ok.latest_data_time is null then 'caida'
      when now() - last_ok.latest_data_time > 2 * src.expected_latency then 'degradada'
      else 'operativa'
    end,
    last_ok.finished_at,
    last_try.started_at,
    case when coalesce(last_try.ok, true) then null else last_try.error end,
    last_ok.latest_data_time,
    now() - last_ok.latest_data_time,
    src.expected_latency,
    now()
  from sevt.sources src
  left join lateral (
    select * from sevt.ingest_runs r where r.source_id = src.id order by r.started_at desc limit 1
  ) last_try on true
  left join lateral (
    select * from sevt.ingest_runs r where r.source_id = src.id and r.ok order by r.started_at desc limit 1
  ) last_ok on true
  where src.registry_status in ('operativa', 'degradada', 'caida')
  on conflict (source_id) do update set
    status = excluded.status,
    last_success_at = excluded.last_success_at,
    last_attempt_at = excluded.last_attempt_at,
    last_error = excluded.last_error,
    latest_data_time = excluded.latest_data_time,
    actual_latency = excluded.actual_latency,
    expected_latency = excluded.expected_latency,
    computed_at = excluded.computed_at;
end;
$$;

revoke all on function sevt.refresh_source_status() from public, anon, authenticated;
grant execute on function sevt.refresh_source_status() to service_role;

-- Vista para el frontend: último valor por ubicación/variable/modelo de la corrida más reciente.
create or replace view sevt.latest_model_runs
with (security_invoker = true) as
select distinct on (source_id, model) *
from sevt.model_runs
order by source_id, model, init_time desc;

grant select on sevt.latest_model_runs to anon, authenticated;
