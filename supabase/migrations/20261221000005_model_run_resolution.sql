-- Resolución temporal nativa de la corrida (meta.json: temporal_resolution_seconds) y plazo máximo almacenado.
-- La ingesta guarda solo pasos nativos entre init_time e init_time + max_lead_hours: Open-Meteo interpola
-- a horario los modelos de 3 h y completa con corridas previas las horas anteriores a la inicialización.
alter table sevt.model_runs
  add column native_step_seconds integer not null default 3600 check (native_step_seconds > 0),
  add column max_lead_hours integer not null default 72 check (max_lead_hours > 0);
alter table sevt.model_runs alter column native_step_seconds drop default;

-- La vista expande `*` al crearse: se recrea para incluir las columnas nuevas.
create or replace view sevt.latest_model_runs
with (security_invoker = true) as
select distinct on (source_id, model) *
from sevt.model_runs
order by source_id, model, init_time desc;
