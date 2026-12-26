#!/usr/bin/env bash
# S17: provision the local PostgreSQL 16 + PostGIS test database used by the
# PostGIS spatial-index backend and its integration tests.
set -euo pipefail

pg_ctlcluster 16 main start || true

su postgres -c "psql -v ON_ERROR_STOP=1 -c \"DO \\\$\\\$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'spatialai') THEN CREATE ROLE spatialai LOGIN PASSWORD 'spatialai'; END IF; END \\\$\\\$;\""

if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname = 'spatialai_test'\"" | grep -q 1; then
  su postgres -c "createdb -O spatialai spatialai_test"
fi

su postgres -c "psql -d spatialai_test -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS postgis;'"

echo "PostGIS test database ready: host=127.0.0.1 port=5432 user=spatialai dbname=spatialai_test"