#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
cmake --build build/s17-postgis --target spatialai_tests -j > .csiv/s18/evidence/geo-build-first.log 2>&1
BRC=$?
echo "build_rc=$BRC"
if [ "$BRC" -ne 0 ]; then tail -30 .csiv/s18/evidence/geo-build-first.log; exit "$BRC"; fi
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do
    pg_isready -h 127.0.0.1 -p 5432 -q && break
    sleep 1
  done
fi
pg_isready -h 127.0.0.1 -p 5432
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s17-postgis/tests/spatialai_tests > .csiv/s18/evidence/geo-tests-first.log 2>&1
RC=$?
echo "tests_rc=$RC"
grep -E "FAIL |^\[FAIL\]|test\(s\)" .csiv/s18/evidence/geo-tests-first.log | tail -12
grep -E "^\[PASS\] postgis_geography" .csiv/s18/evidence/geo-tests-first.log
exit "$RC"