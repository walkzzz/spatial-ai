#!/usr/bin/env bash
# S21 build matrix: zero-dependency (PostGIS OFF), PostGIS + optional backends /WX with DSN,
# Clang 18 + PostGIS, ASan/UBSan + PostGIS; plus S21 connection-pool benchmark and S20/S19/S18/S17/S16 regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s21/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s21/evidence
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
CC_CMD=gcc CXX_CMD=g++ run_build s21-zero-bench \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_persistent ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-persistent-public.log" 2>&1
  echo "zero_persistent_bench=$?"
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_pool \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-pool-public.log" 2>&1
  echo "zero_pool_bench=$?"
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_spheroid \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-spheroid-public.log" 2>&1
  echo "zero_spheroid_bench=$?"
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis_geography \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-geography-public.log" 2>&1
  echo "zero_geography_bench=$?"
  env -u SPATIALAI_POSTGIS_DSN ./build/s21-zero-bench/benchmarks/bench_spatial_index_postgis \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-postgis-public.log" 2>&1
  echo "zero_postgis_bench=$?"
  ./build/s21-zero-bench/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-regression.log" 2>&1
  echo "rstar_regression_bench=$?"
  ./build/s21-zero-bench/benchmarks/bench_spatial_index > "$EV/legacy-zero.log" 2>&1
  echo "legacy_zero_bench=$?"
fi

# 2. PostGIS ON plus Ceres/GTSAM/libspatialindex /WX, benchmarks ON, DSN set.
CC_CMD=gcc CXX_CMD=g++ run_build s21-postgis \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s21-postgis/benchmarks/bench_spatial_index_postgis_persistent ]; then
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/persistent-public.log" 2>&1
  echo "persistent_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_pool \
    benchmarks/data/cities1000.txt 100 > "$EV/pool-public.log" 2>&1
  echo "pool_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_spheroid \
    benchmarks/data/cities1000.txt 100 > "$EV/spheroid-public.log" 2>&1
  echo "spheroid_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis_geography \
    benchmarks/data/cities1000.txt 100 > "$EV/geography-public.log" 2>&1
  echo "geography_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index_postgis \
    benchmarks/data/cities1000.txt 100 > "$EV/postgis-public.log" 2>&1
  echo "postgis_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-public-postgis.log" 2>&1
  echo "rstar_postgis_bench=$?"
  ./build/s21-postgis/benchmarks/bench_spatial_index > "$EV/legacy-bench.log" 2>&1
  echo "legacy_bench=$?"
fi

# 3. Clang 18 with PostGIS ON /WX.
CC_CMD=clang CXX_CMD=clang++ run_build s21-clang \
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
  local tag=s21-asan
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