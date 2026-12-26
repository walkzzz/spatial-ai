#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s19/evidence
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
  echo "=== postgis_semantics ==="
  psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -tAc "SELECT ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, false), ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, true), ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(0,1),4326)::geography, true), ST_Distance(ST_SetSRID(ST_MakePoint(60,60),4326)::geography, ST_SetSRID(ST_MakePoint(61,60),4326)::geography, true);"
  psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -tAc "SELECT (ST_SetSRID(ST_MakePoint(60,60),4326)::geography <-> ST_SetSRID(ST_MakePoint(60.5,60),4326)::geography);"
} > "$EV/env-versions.log" 2>&1
cat "$EV/env-versions.log"