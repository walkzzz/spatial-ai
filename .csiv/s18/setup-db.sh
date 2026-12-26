#!/usr/bin/env bash
# Root helper: ensure the WSL PostgreSQL 16 cluster is running and PostGIS test DB exists.
set -u
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  pg_ctlcluster 16 main start >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do
    pg_isready -h 127.0.0.1 -p 5432 -q && break
    sleep 1
  done
fi
pg_isready -h 127.0.0.1 -p 5432 -q || exit 1
su postgres -c "psql -v ON_ERROR_STOP=1 -c \"DO \\\$\\\$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'spatialai') THEN CREATE ROLE spatialai LOGIN PASSWORD 'spatialai'; END IF; END \\\$\\\$;\"" >/dev/null 2>&1 || true
if ! su postgres -c "psql -tAc \"SELECT 1 FROM pg_database WHERE datname = 'spatialai_test'\"" | grep -q 1; then
  su postgres -c "createdb -O spatialai spatialai_test" >/dev/null 2>&1 || true
fi
su postgres -c "psql -d spatialai_test -v ON_ERROR_STOP=1 -c 'CREATE EXTENSION IF NOT EXISTS postgis;'" >/dev/null 2>&1 || true
echo "PostGIS test database ready"