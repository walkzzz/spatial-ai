#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
cmake --build build/s18-postgis -j --target bench_spatial_index_postgis_spheroid > .csiv/s19/evidence/spheroid-bench-build.log 2>&1
rc=$?
echo "bench_build_rc=$rc"
if [ "$rc" -ne 0 ]; then grep -E 'error:|FAILED:' .csiv/s19/evidence/spheroid-bench-build.log | head -20; exit 1; fi
./build/s18-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100 > .csiv/s19/evidence/spheroid-public.log 2>&1
rc=$?
echo "bench_run_rc=$rc"
cat .csiv/s19/evidence/spheroid-public.log
exit 0