#!/usr/bin/env bash
# S22 build matrix: zero-dependency (PostGIS OFF), PostGIS + optional backends /WX with DSN,
# Clang 18 + PostGIS, ASan/UBSan + PostGIS; plus S22 geography persistent benchmark and regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s22/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s22/evidence
OVERALL=0

if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do
    pg_isready -h 127.0.0.1 -p 5432 -q && break
    sleep 1
  done
fi
pg_isready -h 127.0.0.1 -p 5432
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"

run_build() {
  local tag="$1"
  shift
  local bdir="build/$tag"
  echo "=== $tag configure ==="
  cmake -S . -B "$bdir" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_C_COMPILER="${CC_CMD:-cc}" -DCMAKE_CXX_COMPILER="${CXX_CMD:-c++}" "$@" \
    > "$EV/$tag-configure.log" 2>&1
  local rc=$?
  echo "${tag}_configure=$rc"
  grep -E "Optional deps" "$EV/$tag-configure.log" | tail -1
  if [ "$rc" -ne 0 ]; then tail -20 "$EV/$tag-configure.log"; OVERALL=1; return 1; fi

  cmake --build "$bdir" -j > "$EV/$tag-build.log" 2>&1
  rc=$?
  echo "${tag}_build=$rc"
  if [ "$rc" -ne 0 ]; then grep -E "error:|FAILED:" "$EV/$tag-build.log" | head -25; OVERALL=1; return 1; fi

  "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  rc=$?
  echo "${tag}_tests=$rc"
  tail -1 "$EV/$tag-tests.log"
  if [ "$rc" -ne 0 ]; then grep -E "FAIL|failure" "$EV/$tag-tests.log" | head -20; OVERALL=1; fi
  return 0
}

# 1. Zero dependency, PostGIS OFF, benchmarks ON.
CC_CMD=gcc CXX_CMD=g++ run_build s22-zero-bench \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography_persistent ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-geo-persist-public.log" 2>&1
  rc=$?
  echo "zero_geo_persist_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'geography_persistent_available=0' 'geography_spheroid_persistent_available=0' 'geography_persistent_expected=0' 'geography_spheroid_persistent_expected=0' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/zero-geo-persist-public.log" || { echo "zero_geo_persist_token_missing=$token"; OVERALL=1; }
  done
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_pool \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-pool-public.log" 2>&1
  rc=$?
  echo "zero_pool_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-persistent-public.log" 2>&1
  rc=$?
  echo "zero_persistent_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_spheroid \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-spheroid-public.log" 2>&1
  rc=$?
  echo "zero_spheroid_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis_geography \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-geography-public.log" 2>&1
  rc=$?
  echo "zero_geography_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  env -u SPATIALAI_POSTGIS_DSN ./build/s22-zero-bench/benchmarks/bench_spatial_index_postgis \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-postgis-public.log" 2>&1
  rc=$?
  echo "zero_postgis_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-zero-bench/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-regression.log" 2>&1
  rc=$?
  echo "rstar_regression_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-zero-bench/benchmarks/bench_spatial_index > "$EV/legacy-zero.log" 2>&1
  rc=$?
  echo "legacy_zero_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
fi

# 2. PostGIS ON plus Ceres/GTSAM/libspatialindex /WX, benchmarks ON, DSN set.
CC_CMD=gcc CXX_CMD=g++ run_build s22-postgis \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent ]; then
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/geo-persist-public.log" 2>&1
  rc=$?
  echo "geo_persist_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'geography_persistent_available=1' 'geography_spheroid_persistent_available=1' 'geography_persistent_expected=1' 'geography_spheroid_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/geo-persist-public.log" || { echo "geo_persist_token_missing=$token"; OVERALL=1; }
  done
  grep -q 'built_rows=135233 reopened_rows=135233' "$EV/geo-persist-public.log" || { echo "geo_persist_rows_missing"; OVERALL=1; }
  [ "$(grep -c 'dropped=1' "$EV/geo-persist-public.log")" -eq 2 ] || { echo "geo_persist_dropped_missing"; OVERALL=1; }
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_pool \
    benchmarks/data/cities1000.txt 100 > "$EV/pool-public.log" 2>&1
  rc=$?
  echo "pool_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/persistent-public.log" 2>&1
  rc=$?
  echo "persistent_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_spheroid \
    benchmarks/data/cities1000.txt 100 > "$EV/spheroid-public.log" 2>&1
  rc=$?
  echo "spheroid_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography \
    benchmarks/data/cities1000.txt 100 > "$EV/geography-public.log" 2>&1
  rc=$?
  echo "geography_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index_postgis \
    benchmarks/data/cities1000.txt 100 > "$EV/postgis-public.log" 2>&1
  rc=$?
  echo "postgis_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-public-postgis.log" 2>&1
  rc=$?
  echo "rstar_postgis_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s22-postgis/benchmarks/bench_spatial_index > "$EV/legacy-bench.log" 2>&1
  rc=$?
  echo "legacy_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
fi

# 3. Clang 18 with PostGIS ON /WX.
CC_CMD=clang CXX_CMD=clang++ run_build s22-clang \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON

# 4. ASan/UBSan Debug with PostGIS ON.
run_build_asan() {
  local tag=s22-asan
  local bdir="build/$tag"
  echo "=== $tag configure ==="
  cmake -S . -B "$bdir" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
    -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ \
    -DSPATIALAI_WITH_POSTGIS=ON \
    -DSPATIALAI_WITH_SPATIALINDEX=OFF \
    -DSPATIALAI_WITH_CERES=OFF \
    -DSPATIALAI_WITH_GTSAM=OFF \
    -DSPATIALAI_WITH_H3=OFF \
    -DSPATIALAI_WITH_OPENCV=OFF \
    -DSPATIALAI_WITH_OPEN3D=OFF \
    -DSPATIALAI_BUILD_BENCHMARKS=OFF \
    -DSPATIALAI_ENABLE_SANITIZERS=ON \
    -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
    > "$EV/$tag-configure.log" 2>&1
  local rc=$?
  echo "${tag}_configure=$rc"
  grep -E "Optional deps" "$EV/$tag-configure.log" | tail -1
  if [ "$rc" -ne 0 ]; then tail -20 "$EV/$tag-configure.log"; OVERALL=1; return; fi

  cmake --build "$bdir" -j > "$EV/$tag-build.log" 2>&1
  rc=$?
  echo "${tag}_build=$rc"
  if [ "$rc" -ne 0 ]; then grep -E "error:|FAILED:" "$EV/$tag-build.log" | head -25; OVERALL=1; return; fi

  ASAN_OPTIONS=detect_leaks=1 "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  rc=$?
  echo "${tag}_tests=$rc"
  tail -1 "$EV/$tag-tests.log"
  if [ "$rc" -ne 0 ]; then tail -30 "$EV/$tag-tests.log"; OVERALL=1; fi
}
run_build_asan

echo "matrix_overall=$OVERALL"
exit "$OVERALL"