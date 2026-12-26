#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s17/evidence
{
  echo "=== OS ==="
  . /etc/os-release && echo "$PRETTY_NAME"
  echo "=== packages ==="
  dpkg-query -W -f='${Package} ${Version}\n' postgresql-16 postgresql-16-postgis-3 postgis libpq-dev libpq5 2>&1
  echo "=== cluster ==="
  pg_lsclusters 2>&1
  echo "=== postgis ==="
  PGPASSWORD=spatialai psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -v ON_ERROR_STOP=1 -tAc "SELECT postgis_version();" 2>&1
  PGPASSWORD=spatialai psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -tAc "SELECT version();" 2>&1
  echo "=== libpq pkg-config ==="
  pkg-config --modversion libpq 2>&1
} > "$EV/env-versions.log" 2>&1
cat "$EV/env-versions.log"