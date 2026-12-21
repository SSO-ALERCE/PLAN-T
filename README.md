# Sistema Experimental de Vigilancia de Tornados y Trombas Marinas · Región de Los Lagos

> Herramienta **experimental** de apoyo a la prevención. No es un sistema oficial y no reemplaza a la
> [Dirección Meteorológica de Chile](https://www.meteochile.gob.cl) ni al [SENAPRED](https://www.senapred.cl).

Estado (2026-12-21): **Fases 0 a 3 completas.** La Fase 4 (modelo probabilístico) no se activa porque no se cumple
la condición 6.7 ([`docs/PROBABILISTIC.md`](docs/PROBABILISTIC.md)). Las alertas funcionan en **modo interno**
hasta que se apruebe [`docs/VALIDATION.md`](docs/VALIDATION.md).

Para ponerlo en marcha y ver qué falta, lee primero [`docs/ENTREGA.md`](docs/ENTREGA.md).

## Documentación

| Documento | Contenido |
|---|---|
| `CLAUDE.md` | Reglas no negociables del proyecto |
| `docs/SOURCES.md` | Fuentes, licencias y estado de verificación |
| `docs/ARCHITECTURE.md` | Arquitectura y flujo de datos |
| `docs/METHODOLOGY.md` | Parámetros, convención de signos en el hemisferio sur e índice ICF |
| `docs/VALIDATION.md` | Retroanálisis con ERA5 y revisión del catálogo |
| `docs/PROBABILISTIC.md` | Evaluación de la condición 6.7 (Fase 4) |
| `docs/LIMITATIONS.md` | Limitaciones conocidas |
| `docs/ENTREGA.md` | Puesta en marcha y tareas pendientes de la persona responsable |

## Componentes

| Carpeta | Qué es |
|---|---|
| `supabase/` | Migraciones (PostGIS, RLS), seeds con su fuente y pruebas de integridad SQL |
| `ingest/` | Paquete Python `sevt_ingest`: Open-Meteo (GFS, ECMWF, ICON), GOES-19 GLM y radiosondeo UWyo |
| `engine/` | Paquete Python `sevt_engine`: parámetros (MetPy), ICF, alertas, retroanálisis ERA5 y revisión del catálogo |
| `apps/web/` | Dashboard Next.js (usa solo la `anon key`) |
| `.github/workflows/` | Ingestas programadas, motor y CI |

## Pruebas locales

```bash
PGHOST=/tmp PGPORT=54329 PGUSER=postgres scripts/db_test.sh   # Postgres 16 + PostGIS
```

```bash
cd ingest && uv venv -p 3.12 && uv pip install -e '.[dev]' && .venv/bin/pytest -q
```

```bash
cd engine && uv venv -p 3.12 && uv pip install -e ../ingest -e '.[dev]' && .venv/bin/pytest -q
```

```bash
cd apps/web && npm ci && npm run lint && npm test && npm run build
```
