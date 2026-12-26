#!/usr/bin/env bash
# S17: provision the local PostgreSQL 16 + PostGIS test database used by the
# PostGIS spatial-index backend and its integration tests.
#
# WSL has passwordless sudo disabled for the normal user, so run this script
# through the Windows root channel:
#   wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/scripts/setup_postgis_test_db.sh
# CI uses the postgis/postgis service container instead and only executes
# CREATE EXTENSION IF NOT EXISTS postgis as the superuser role.
set -euo pipefail

if ! command -v pg_ctlcluster >/dev/null 2>&1; then
  echo "PostgreSQL cluster tools not found; install postgresql, postgis, libpq-dev first." >&2
  exit 1
fi

pg_ctlcluster 16 main start || true

su postgres -c "psql -v ON_ERROR_STOP=1 -c \"DO \\\$\\\$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'spatialai') THEN CREATE ROLE spatialai LOGIN PASSWORD 'spatialai'; END IF; END \\\$\\\$;\""

if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname = 'spatialai_test'\"" | grep -q 1; then
  su postgres -c "createdb -O spatialai spatialai_test"
fi

su postgres -c "psql -d spatialai_test -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS postgis;'"

echo "PostGIS test database ready: host=127.0.0.1 port=5432 user=spatialai dbname=spatialai_test"