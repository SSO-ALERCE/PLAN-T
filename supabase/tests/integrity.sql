-- Pruebas de integridad (CLAUDE.md §1.1, §1.3). Cada bloque lanza una excepción si falla.
\set ON_ERROR_STOP on

-- 1. RLS activo en todas las tablas del esquema sevt
do $$ declare n int; begin
  select count(*) into n from pg_tables where schemaname='sevt' and not rowsecurity;
  if n > 0 then raise exception 'Hay % tablas sin RLS', n; end if;
end $$;

-- 2. anon no puede escribir
set role anon;
do $$ begin
  begin
    insert into sevt.regions(code,name,source_url) values ('XX','x','https://x');
    raise exception 'anon pudo insertar';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

-- 3. anon no ve ingest_runs
set role anon;
do $$ begin
  begin
    perform 1 from sevt.ingest_runs limit 1;
    raise exception 'anon pudo leer ingest_runs';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

-- 4. Un valor faltante sin causa es rechazado
do $$ begin
  begin
    insert into sevt.model_runs(source_id, model, init_time, meta_url, request_url, fetched_at, native_step_seconds)
      values ('open_meteo_forecast','test_model','2000-01-01Z','https://m','https://r',now(),3600);
    insert into sevt.model_values(run_id, location_id, valid_time, variable, value, unit, grid_lat, grid_lon)
      select id, (select min(id) from sevt.locations), '2000-01-01Z', 'cape', null, 'J/kg', 0, 0
      from sevt.model_runs where model='test_model';
    raise exception 'Se aceptó un valor nulo sin missing_reason';
  exception when check_violation then null; end;
  delete from sevt.model_runs where model='test_model';
end $$;

-- 5. Evento histórico sin URL es rechazado
do $$ begin
  begin
    insert into sevt.historical_events(event_type, event_date, time_precision, reliability, source_urls)
      values ('tornado','2000-01-01','dia','C','{}');
    raise exception 'Se aceptó un evento sin URL';
  exception when check_violation then null; end;
end $$;

-- 6. Todas las ubicaciones tienen fuente y URL
do $$ declare n int; begin
  select count(*) into n from sevt.locations where source_url is null or source_url !~ '^https://';
  if n > 0 then raise exception '% ubicaciones sin URL de fuente', n; end if;
end $$;

-- 7. refresh_source_status funciona y anon no puede ejecutarla
select sevt.refresh_source_status();
set role anon;
do $$ begin
  begin perform sevt.refresh_source_status(); raise exception 'anon ejecutó refresh_source_status';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

-- 8. Alertas en modo interno: anon no las ve aunque existan
insert into sevt.alerts (location_id, level, window_start, window_end, basis, recommendations, links, rules_version, mode)
select id, 'condiciones_favorables', now(), now() + interval '24 hours', '{}'::jsonb, '{x}', '[]'::jsonb, 'test', 'interna'
from sevt.locations limit 1;
set role anon;
do $$ declare n int; begin
  select count(*) into n from sevt.alerts;
  if n > 0 then raise exception 'anon leyó % alertas en modo interno', n; end if;
end $$;
reset role;
delete from sevt.alerts where rules_version = 'test';

-- 9. Suscripciones: cada usuario ve solo las suyas
insert into sevt.alert_subscriptions (user_id, commune_slug)
values ('00000000-0000-0000-0000-000000000001', (select slug from sevt.communes limit 1)),
       ('00000000-0000-0000-0000-000000000002', (select slug from sevt.communes limit 1));
set role authenticated;
set request.jwt.claim.sub = '00000000-0000-0000-0000-000000000001';
do $$ declare n int; begin
  select count(*) into n from sevt.alert_subscriptions;
  if n <> 1 then raise exception 'un usuario ve % suscripciones (esperado 1)', n; end if;
end $$;
reset role;
reset request.jwt.claim.sub;
delete from sevt.alert_subscriptions;

-- 10. RLS activo en todas las tablas del esquema
do $$ declare n int; begin
  select count(*) into n from pg_tables where schemaname = 'sevt' and not rowsecurity;
  if n > 0 then raise exception '% tablas sin RLS', n; end if;
end $$;

select 'integrity OK' as result;
