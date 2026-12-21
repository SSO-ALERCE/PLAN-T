#!/usr/bin/env bash
# Crea una base desechable, aplica migraciones y seeds, y ejecuta las pruebas de integridad.
# Uso: PGHOST=/tmp PGPORT=54329 PGUSER=postgres scripts/db_test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
DB="${SEVT_TEST_DB:-sevt_test}"
psql -q -v ON_ERROR_STOP=1 -d postgres -c "drop database if exists $DB" -c "create database $DB"
run() { psql -q -v ON_ERROR_STOP=1 -d "$DB" -f "$1"; }
run supabase/tests/local_roles.sql
for f in supabase/migrations/*.sql; do echo "migración: $f"; run "$f"; done
for f in supabase/seed/*.sql; do echo "seed: $f"; run "$f"; done
run supabase/tests/integrity.sql
