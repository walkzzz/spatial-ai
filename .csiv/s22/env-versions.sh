#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s22/evidence
mkdir -p "$EV"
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
  echo "=== s22_geography_persistent_probe ==="
  psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -X -v ON_ERROR_STOP=1 <<'SQL'
SELECT current_setting('server_version') AS server_version,
       postgis_full_version() AS postgis_full_version;
SELECT count(*) AS spatialai_sessions FROM pg_stat_activity WHERE usename = current_user;
SELECT pg_is_in_recovery() AS in_recovery;
SHOW max_connections;
SELECT ST_Distance(ST_SetSRID(ST_MakePoint(0.0, 0.0), 4326)::geography,
                   ST_SetSRID(ST_MakePoint(0.0, 1.0), 4326)::geography, true) AS spheroid_one_degree_m,
       ST_DWithin(ST_SetSRID(ST_MakePoint(0.0, 0.0), 4326)::geography,
                  ST_SetSRID(ST_MakePoint(0.0, 1.0), 4326)::geography, 111319.5, false) AS sphere_dwithin,
       ST_DWithin(ST_SetSRID(ST_MakePoint(0.0, 0.0), 4326)::geography,
                  ST_SetSRID(ST_MakePoint(0.0, 1.0), 4326)::geography, 111319.5, true) AS spheroid_dwithin;
SQL
} > "$EV/env-versions.log" 2>&1
cat "$EV/env-versions.log"