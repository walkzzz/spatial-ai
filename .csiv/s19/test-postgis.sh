#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
pg_isready -h 127.0.0.1 -p 5432 || exit 1
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake --build build/s18-postgis -j --target spatialai_tests > .csiv/s19/evidence/green-postgis-build.log 2>&1
rc=$?
echo "postgis_build_rc=$rc"
if [ "$rc" -ne 0 ]; then grep -E 'error:' .csiv/s19/evidence/green-postgis-build.log | head -20; exit 1; fi
./build/s18-postgis/tests/spatialai_tests > .csiv/s19/evidence/green-postgis-tests.log 2>&1
rc=$?
echo "postgis_tests_rc=$rc"
tail -1 .csiv/s19/evidence/green-postgis-tests.log
grep -E '^\[FAIL\]|postgis_geography_spheroid' .csiv/s19/evidence/green-postgis-tests.log | head -30
exit 0