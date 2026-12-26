#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s20/evidence
{
  echo "=== date ==="
  date -u +%Y-%m-%dT%H:%M:%SZ
  echo "=== os ==="
  . /etc/os-release && echo "$PRETTY_NAME"
  uname -r
  echo "=== compilers ==="
  gcc --version | head -1
  clang --version | head -1
  cmake --version | head -1
  echo "=== packages ==="
  dpkg -l | grep -E 'postgresql-16|postgis|libpq-dev' | awk '{print $2" "$3}'
  echo "=== postgres ==="
  pg_isready -h 127.0.0.1 -p 5432
  echo "postgresql_online=$?"
  export PGPASSWORD=spatialai
  psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -tAc "SELECT postgis_version();"
  echo "=== s20_persistent_ddl_probe ==="
  psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -X -v ON_ERROR_STOP=1 <<'SQL'
DROP TABLE IF EXISTS s20_env_probe;
CREATE TABLE s20_env_probe (
  entry_id integer NOT NULL,
  x double precision NOT NULL,
  y double precision NOT NULL,
  geom geometry(Point, 0) NOT NULL);
CREATE INDEX s20_env_probe_gist ON s20_env_probe USING GIST (geom);
INSERT INTO s20_env_probe SELECT g, (g % 100)::double precision, ((g * 7) % 100)::double precision,
  ST_SetSRID(ST_MakePoint((g % 100)::double precision, ((g * 7) % 100)::double precision), 0)
  FROM generate_series(1, 1000) g;
BEGIN;
INSERT INTO s20_env_probe VALUES (99999, 1.0, 2.0, ST_SetSRID(ST_MakePoint(1.0, 2.0), 0));
ROLLBACK;
SELECT count(*) AS persisted_rows_after_rollback FROM s20_env_probe;
SELECT count(*) AS visible_inside_tx FROM s20_env_probe WHERE entry_id = 99999;
DROP TABLE s20_env_probe;
SQL
} > "$EV/env-versions.log" 2>&1
cat "$EV/env-versions.log"