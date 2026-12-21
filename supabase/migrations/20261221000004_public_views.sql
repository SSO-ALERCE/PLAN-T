-- Vistas de lectura para el frontend y la ingesta (coordenadas como lat/lon numéricos).
create or replace view sevt.locations_v with (security_invoker = true) as
select l.id, l.slug, l.name, l.kind, l.region_code, l.commune_slug, c.name as commune_name,
       l.water_sector_slug, l.station_code, l.wmo_code,
       extensions.ST_Y(l.geom) as lat, extensions.ST_X(l.geom) as lon,
       l.elevation_m, l.source_id, l.source_url, l.active, l.notes
from sevt.locations l
left join sevt.communes c on c.slug = l.commune_slug;

grant select on sevt.locations_v to anon, authenticated, service_role;

-- Serie de superficie por ubicación con toda la trazabilidad (fuente, modelo, corrida, ingesta).
create or replace view sevt.model_series_v with (security_invoker = true) as
select v.location_id, v.valid_time, v.variable, v.level_hpa, v.value, v.unit, v.missing_reason,
       v.grid_lat, v.grid_lon, v.ingested_at,
       r.id as run_id, r.source_id, r.model, r.init_time, r.request_url,
       'pronostico'::sevt.data_kind as kind
from sevt.model_values v
join sevt.model_runs r on r.id = v.run_id;

grant select on sevt.model_series_v to anon, authenticated, service_role;

create or replace view sevt.source_status_v with (security_invoker = true) as
select s.id as source_id, s.name, s.organization, s.doc_url, s.license, s.attribution,
       s.registry_status, s.verified_at,
       st.status, st.last_success_at, st.last_attempt_at, st.last_error,
       st.latest_data_time, st.actual_latency, coalesce(st.expected_latency, s.expected_latency) as expected_latency,
       st.computed_at
from sevt.sources s
left join sevt.source_status st on st.source_id = s.id;

grant select on sevt.source_status_v to anon, authenticated, service_role;
