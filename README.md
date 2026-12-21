# Sistema Experimental de Vigilancia de Tornados y Trombas Marinas · Región de Los Lagos

> Herramienta **experimental** de apoyo a la prevención. No es un sistema oficial y no reemplaza a la
> [Dirección Meteorológica de Chile](https://www.meteochile.gob.cl) ni al [SENAPRED](https://www.senapred.cl).

Estado: **Fase 1 (datos y dashboard base)**. Reglas en `CLAUDE.md`; fuentes en `docs/SOURCES.md`;
arquitectura en `docs/ARCHITECTURE.md`; limitaciones en `docs/LIMITATIONS.md`.

## Componentes

| Carpeta | Qué es |
|---|---|
| `supabase/` | Migraciones (PostGIS, RLS), seeds con fuente y pruebas de integridad SQL |
| `ingest/` | Paquete Python `sevt_ingest`: Open-Meteo (GFS, ECMWF, ICON), GOES-19 GLM y radiosondeo UWyo |
| `apps/web/` | Dashboard Next.js (solo `anon key`) |
| `.github/workflows/` | Ingestas programadas y CI |

## Puesta en marcha

1. Crear un proyecto Supabase y aplicar `supabase/migrations/*` y `supabase/seed/*` (`supabase db push`, o el SQL editor en orden).
2. En Supabase: **Settings → API → Exposed schemas**: agregar `sevt`.
3. En GitHub, agregar los Secrets `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY`. Los workflows de ingesta se activan solos.
4. Frontend: copiar `apps/web/.env.example` a `.env.local` con la URL y la **anon key**, y luego `npm ci && npm run dev`.

## Pruebas locales

```bash
PGHOST=/tmp PGPORT=54329 PGUSER=postgres scripts/db_test.sh   # Postgres 16 + PostGIS
cd ingest && uv venv -p 3.12 && uv pip install -e '.[dev]' && .venv/bin/pytest -q
cd apps/web && npm ci && npm run lint && npm test && npm run build
```
