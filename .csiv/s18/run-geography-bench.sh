#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s18/evidence
mkdir -p "$EV"
cmake -S . -B build/s17-postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/s18-postgis-configure.log" 2>&1
RC=$?
echo "configure_rc=$RC"
grep -E "Optional deps" "$EV/s18-postgis-configure.log" | tail -1
if [ "$RC" -ne 0 ]; then tail -20 "$EV/s18-postgis-configure.log"; exit "$RC"; fi
cmake --build build/s17-postgis -j --target bench_spatial_index_postgis_geography bench_spatial_index_postgis \
  > "$EV/s18-postgis-bench-build.log" 2>&1
RC=$?
echo "bench_build_rc=$RC"
if [ "$RC" -ne 0 ]; then tail -30 "$EV/s18-postgis-bench-build.log"; exit "$RC"; fi
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
pg_isready -h 127.0.0.1 -p 5432
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s17-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100 \
  > "$EV/geography-public.log" 2>&1
RC_GEO=$?
echo "geography_bench_rc=$RC_GEO"
cat "$EV/geography-public.log"
./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 \
  > "$EV/postgis-public.log" 2>&1
RC_PG=$?
echo "planar_postgis_bench_rc=$RC_PG"
grep -E '^dataset=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/postgis-public.log"
if [ "$RC_GEO" -ne 0 ] || [ "$RC_PG" -ne 0 ]; then exit 1; fi
exit 0