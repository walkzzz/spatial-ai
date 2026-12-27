#!/usr/bin/env bash
# S23 build matrix: zero-dependency (bench ON), PostGIS+Ceres+GTSAM+libspatialindex /WX (DSN),
# Clang 18 + PostGIS /WX, ASan/UBSan + libspatialindex (bulk path), plus S23 benchmark and S16/S22 regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s23/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s23/evidence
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
  if [ "${USE_DSN:-1}" = "1" ]; then
    "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  else
    env -u SPATIALAI_POSTGIS_DSN "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  fi
  rc=$?
  echo "${tag}_tests=$rc"
  tail -1 "$EV/$tag-tests.log"
  if [ "$rc" -ne 0 ]; then grep -E "FAIL|failure" "$EV/$tag-tests.log" | head -20; OVERALL=1; fi
  return 0
}

# 1. Zero dependency, benchmarks ON.
CC_CMD=gcc CXX_CMD=g++ run_build s23-zero-bench \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s23-zero-bench/benchmarks/bench_spatial_index_rstar_bulk ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s23-zero-bench/benchmarks/bench_spatial_index_rstar_bulk \
    benchmarks/data/cities1000.txt 100 > "$EV/zero-rstar-bulk-public.log" 2>&1
  rc=$?
  echo "zero_rstar_bulk_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'rstar_available=0' 'rstar_bulk_available=0' 'rstar_bulk_expected=0' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'; do
    grep -qx "$token" "$EV/zero-rstar-bulk-public.log" || { echo "zero_bulk_token_missing=$token"; OVERALL=1; }
  done
  ./build/s23-zero-bench/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-regression-zero.log" 2>&1
  rc=$?
  echo "rstar_regression_zero=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
fi

# 2. PostGIS + Ceres + GTSAM + libspatialindex /WX, benchmarks ON, DSN set.
CC_CMD=gcc CXX_CMD=g++ run_build s23-postgis \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk ]; then
  ./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-bulk-public.log" 2>&1
  rc=$?
  echo "rstar_bulk_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'rstar_available=1' 'rstar_bulk_available=1' 'rstar_bulk_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'; do
    grep -qx "$token" "$EV/rstar-bulk-public.log" || { echo "bulk_token_missing=$token"; OVERALL=1; }
  done
  ./build/s23-postgis/benchmarks/bench_spatial_index_dataset \
    benchmarks/data/cities1000.txt 100 > "$EV/rstar-regression-postgis.log" 2>&1
  rc=$?
  echo "rstar_regression_postgis=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  ./build/s23-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent \
    benchmarks/data/cities1000.txt 100 > "$EV/s22-geo-persist-regression.log" 2>&1
  rc=$?
  echo "s22_geo_persist_regression=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
fi

# 3. Clang 18 + PostGIS ON /WX, no libspatialindex (enum zero branch covered).
CC_CMD=clang CXX_CMD=clang++ run_build s23-clang \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON

# 4. ASan/UBSan Debug + libspatialindex ON (bulk-load memory safety), PostGIS OFF.
run_build_asan() {
  local tag=s23-asan
  local bdir="build/$tag"
  echo "=== $tag configure ==="
  cmake -S . -B "$bdir" -G Ninja -DCMAKE_BUILD_TYPE=Debug \
    -DCMAKE_C_COMPILER=gcc -DCMAKE_CXX_COMPILER=g++ \
    -DSPATIALAI_WITH_POSTGIS=OFF \
    -DSPATIALAI_WITH_SPATIALINDEX=ON \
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
  if [ "$rc" -ne 0 ]; then tail -40 "$EV/$tag-tests.log"; OVERALL=1; fi
}
run_build_asan

echo "matrix_overall=$OVERALL"
exit "$OVERALL"