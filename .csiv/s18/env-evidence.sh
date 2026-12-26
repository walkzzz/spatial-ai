#!/usr/bin/env bash
# S18 env evidence: ensure PostgreSQL is running, then capture real version + geospatial semantics probes.
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s18/evidence
mkdir -p "$EV"
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
pg_isready -h 127.0.0.1 -p 5432 -q
READY=$?
{
  echo "os=$(lsb_release -ds 2>/dev/null || uname -a)"
  echo "postgresql_online=$([ "$READY" -eq 0 ] && echo 1 || echo 0)"
  echo "pg_isready=$(pg_isready -h 127.0.0.1 -p 5432 2>&1)"
  apt list --installed 2>/dev/null | grep -E '^(postgresql-16|postgis|postgresql-16-postgis-3|libpq-dev)/' || true
  dpkg-query -W -f='${Package} ${Version}\n' postgresql-16 postgis postgresql-16-postgis-3 libpq-dev 2>/dev/null || true
  export PGPASSWORD=spatialai
  echo "postgis_version=$(psql -h 127.0.0.1 -U spatialai -d spatialai_test -At -c 'SELECT postgis_version();')"
  echo "postgres_version=$(psql -h 127.0.0.1 -U spatialai -d spatialai_test -At -c 'SELECT version();' | head -1)"
} > "$EV/env-versions.log" 2>&1

export PGPASSWORD=spatialai
{
  echo "probing=online"
  bash .csiv/s18/probe-sql.sh
} > "$EV/env-probe.log" 2>&1
RC=$?
cat "$EV/env-versions.log"
echo "--- env-probe ---"
cat "$EV/env-probe.log"
echo "env_evidence_rc=$RC"
exit "$RC"