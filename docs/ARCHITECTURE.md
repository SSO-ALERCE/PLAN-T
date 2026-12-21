# Plan de arquitectura — Fase 0 (propuesta para aprobación)

Basado en la sección 4 del documento de requerimientos y ajustado a lo verificado en `docs/SOURCES.md` (2026-12-21).

## 1. Cambios respecto del documento original, a raíz de la verificación

| Tema | Documento original | Propuesta | Motivo (evidencia) |
|---|---|---|---|
| Retroanálisis ERA5 | Open-Meteo Historical | **ARCO-ERA5 (Zarr público en Google Cloud)** | La API ERA5 de Open-Meteo devuelve `undefined` para niveles de presión y CAPE |
| CAPE/CIN de ECMWF e ICON | Desde la API | **Calcularlos con MetPy desde el perfil** y guardar `cape` nativo solo como referencia | Open-Meteo no entrega CIN/LI para ECMWF ni ICON |
| Alertas SENAPRED | API o feed | **Solo enlace** | La única interfaz es un GraphQL interno autenticado |
| Radiosondeo | Por confirmar | **UWyo `wsgi/sounding`** (OMM 85799) | Verificado con datos reales del 25-05-2025 |
| Frecuencia de ingesta Open-Meteo | Cada corrida, 3 modelos × 17 puntos | **Lotes multi-punto** (un request con varias coordenadas) y control de cuota | HTTP 429 observado en IP compartida |
| Puntos de observación | Una estación por comuna | Estación DMC solo donde existe; en el resto, "Sin dato" o estación más cercana declarada con su distancia | Solo hay 9 EMA DMC en la región |

## 2. Flujo de datos

```
GitHub Actions (cron, Python 3.12)
  ingest/open_meteo ──► model_runs + model_values ─┐
  ingest/dmc (token) ─► observations               │
  ingest/uwyo ───────► observations (perfil)       ├─► engine (MetPy) ─► derived_parameters ─► index_results
  ingest/goes (GLM) ─► observations (flashes)      │                                           │
  ingest/era5 (manual, retroanálisis) ─────────────┘                                           ▼
                                                                    Supabase Postgres + PostGIS (RLS)
                                                                          │ PostgREST / RPC (anon, solo lectura)
                                                                          ▼
                                                                    Next.js (apps/web) en Vercel
Supabase Cron + Edge Function (TS): recalcular source_status, purgar datos crudos antiguos
```

Toda escritura en la base de datos usa `service_role` y solo desde Actions. El frontend usa la `anon` key y vistas o RPC de solo lectura.

## 3. Calendario de ingesta propuesto

| Workflow | Cron (UTC) | Contenido | Volumen estimado |
|---|---|---|---|
| `ingest-models.yml` | 4 veces al día, ≈ 4–5 h después de 00/06/12/18Z **[ajustar con la latencia real]** | GFS, ECMWF IFS 0,25° e ICON global, ±72 h, todos los puntos en **un request multi-coordenada por modelo** | ≈ 12 requests al día (pesan más por la cantidad de variables) |
| `ingest-obs.yml` | cada hora | DMC EMA (9 estaciones), sondeo UWyo una vez al día | ≈ 25 requests al día |
| `ingest-goes.yml` | cada 15 min | Listado S3 y descarga de los ≈ 45 archivos GLM del intervalo; recorte a la caja regional | ≈ 96 ejecuciones al día |
| `compute-index.yml` | `workflow_run` tras las ingestas | Motor | — |
| `ci.yml` | PR | ruff, pytest, eslint, vitest y migraciones (`supabase db lint` / `db reset` en contenedor) | — |

Nota: GitHub Actions no garantiza la puntualidad de cron con intervalos cortos (pueden atrasarse varios minutos). Para GLM es aceptable y para avisos de corto plazo no lo es. Esto se documentará en `docs/LIMITATIONS.md`.

## 4. Esquema (primera migración)

- `regions`, `locations (geom Point, kind: urbano|agua, comuna_code, is_coastal)`, `water_sectors (geom MultiPolygon)`. Todo se carga desde `supabase/seed/`, de modo que agregar una región solo requiere datos.
- `sources (id, name, org, doc_url, endpoint, license, attribution, expected_latency, verified_at)` y `source_status`.
- `model_runs (source_id, model, init_time, fetched_at, request_url)`.
- `model_values (run_id, location_id, valid_time, level_hpa NULL=superficie, variable, value, unit)`, particionada por mes.
- `observations (source_id, station_code, location_id, obs_time, variable, value, unit, source_url, ingested_at)`.
- `derived_parameters (location_id, run_id|obs, valid_time, parameter, value, unit, algorithm_version, vertical_levels_used int, uncertainty_flag)`.
- `index_results (location_id, valid_time, run_id, model_version_id, regime, icf, confidence, contributions jsonb, missing jsonb)`.
- `historical_events (geom, track, type, ef, ef_evaluated bool, time_precision, source_urls text[] CHECK (cardinality>0), reliability A|B|C, catalog_ref)`.
- `model_versions`, `alerts`, `alert_subscriptions` (Fase 3).
- `NOT NULL` en `source_url`, `valid_time` y `ingested_at`; RLS en todas las tablas; `SELECT` público solo vía vistas `published_*`.

## 5. Motor (`engine/sevt_engine`)

1. Construir el perfil por punto, hora y modelo (T, Td o q, u, v, Z por nivel), anotando cuántos niveles quedan bajo 1 km.
2. MetPy: CAPE/CIN (sb, ml, mu), LCL, LI, K, TT, cizalladura (0–1, 0–3, 0–6 km y efectiva), Bunkers **left-mover** y SRH. Se guarda el signo físico (negativo = ciclónico en el HS); el ICF usa −SRH (la anticiclónica aporta 0) y el STP conserva el signo. Ver METHODOLOGY.md §4.
3. ICF por régimen A/B/C desde `config/weights_v1.yaml`. Si falta un ingrediente con peso ≥ 0,20, el resultado es "Datos insuficientes" (sin renormalizar).
4. Confianza: completitud, edad del dato, dispersión GFS/ECMWF/ICON, plazo y resolución vertical.
5. Tests: fórmulas contra MetPy y el sondeo UWyo del 25-05-2025 como fixture con URL y fecha.

## 6. Frontend (`apps/web`)

Next.js (App Router) con TypeScript, Tailwind, Leaflet, Recharts y supabase-js; tema oscuro por defecto según 7.5. Aviso experimental y enlaces a SENAPRED y DMC en el layout raíz, para que aparezcan en todas las vistas. El pie de página reúne las atribuciones exigidas por cada fuente.
