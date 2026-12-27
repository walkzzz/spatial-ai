#!/usr/bin/env bash
# S24 build matrix: zero-dependency (bench ON), PostGIS+Ceres+GTSAM+libspatialindex /WX (DSN),
# Clang 18 + PostGIS /WX, ASan/UBSan + libspatialindex, plus S24 OurAirports benchmark and
# S16/S22/S23 regressions.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp" .csiv/s24/evidence
export TMPDIR="$HOME/tmp"
EV=.csiv/s24/evidence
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
  if [ "${REUSE_BUILD:-0}" != "1" ]; then
    rm -rf "$bdir"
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
  else
    echo "${tag}_configure=reused"
    echo "${tag}_build=reused"
  fi
  if [ "${USE_DSN:-1}" = "1" ]; then
    "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  else
    env -u SPATIALAI_POSTGIS_DSN "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  fi
  rc=$?
  echo "${tag}_tests=$rc"
  tail -1 "$EV/$tag-tests.log"
  grep -E "^\[PASS\] ourairports_" "$EV/$tag-tests.log" || true
  if [ "$rc" -ne 0 ]; then grep -E "FAIL|failure" "$EV/$tag-tests.log" | head -20; OVERALL=1; fi
  return 0
}

# 1. Zero dependency, benchmarks ON.
USE_DSN=0 CC_CMD=gcc CXX_CMD=g++ run_build s24-zero-bench \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s24-zero-bench/benchmarks/bench_spatial_index_airports ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s24-zero-bench/benchmarks/bench_spatial_index_airports \
    benchmarks/data/airports.csv 100 > "$EV/zero-ourairports-public.log" 2>&1
  rc=$?
  echo "zero_ourairports_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'airports=86611 accepted=86611 skipped=0' 'rstar_available=0' 'rstar_bulk_available=0' 'rstar_bulk_expected=0' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' 'postgis_available=0' 'postgis_expected=0' 'postgis_parity=ok' 'postgis_criterion=ok' 'overall_criterion=ok'; do
    grep -q "$token" "$EV/zero-ourairports-public.log" || { echo "zero_ourairports_token_missing=$token"; OVERALL=1; }
  done
  if [ -x build/s24-zero-bench/benchmarks/bench_spatial_index_rstar_bulk ]; then
    env -u SPATIALAI_POSTGIS_DSN ./build/s24-zero-bench/benchmarks/bench_spatial_index_rstar_bulk \
      benchmarks/data/cities1000.txt 100 > "$EV/rstar-bulk-regression-zero.log" 2>&1
    rc=$?
    echo "rstar_bulk_regression_zero=$rc"
    [ "$rc" -eq 0 ] || OVERALL=1
  fi
fi

# 2. PostGIS + Ceres + GTSAM + libspatialindex /WX, benchmarks ON, DSN set.
CC_CMD=gcc CXX_CMD=g++ run_build s24-postgis \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
if [ -x build/s24-postgis/benchmarks/bench_spatial_index_airports ]; then
  ./build/s24-postgis/benchmarks/bench_spatial_index_airports \
    benchmarks/data/airports.csv 100 > "$EV/ourairports-public.log" 2>&1
  rc=$?
  echo "ourairports_bench=$rc"
  [ "$rc" -eq 0 ] || OVERALL=1
  for token in 'airports=86611 accepted=86611 skipped=0' 'rstar_available=1' 'rstar_bulk_available=1' 'rstar_bulk_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok' 'postgis_dsn=configured' 'postgis_available=1' 'postgis_expected=1' 'postgis_parity=ok' 'postgis_availability_criterion=ok' 'postgis_criterion=ok' 'overall_criterion=ok'; do
    grep -q "$token" "$EV/ourairports-public.log" || { echo "ourairports_token_missing=$token"; OVERALL=1; }
  done
  if [ -x build/s24-postgis/benchmarks/bench_spatial_index_rstar_bulk ]; then
    ./build/s24-postgis/benchmarks/bench_spatial_index_rstar_bulk \
      benchmarks/data/cities1000.txt 100 > "$EV/rstar-bulk-regression-postgis.log" 2>&1
    rc=$?
    echo "rstar_bulk_regression_postgis=$rc"
    [ "$rc" -eq 0 ] || OVERALL=1
  fi
  if [ -x build/s24-postgis/benchmarks/bench_spatial_index_dataset ]; then
    ./build/s24-postgis/benchmarks/bench_spatial_index_dataset \
      benchmarks/data/cities1000.txt 100 > "$EV/rstar-regression-postgis.log" 2>&1
    rc=$?
    echo "rstar_regression_postgis=$rc"
    [ "$rc" -eq 0 ] || OVERALL=1
  fi
  if [ -x build/s24-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent ]; then
    ./build/s24-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent \
      benchmarks/data/cities1000.txt 100 > "$EV/s22-geo-persist-regression.log" 2>&1
    rc=$?
    echo "s22_geo_persist_regression=$rc"
    [ "$rc" -eq 0 ] || OVERALL=1
  fi
fi

# 3. Clang 18 + PostGIS ON /WX, no libspatialindex (enum zero branch covered).
CC_CMD=clang CXX_CMD=clang++ run_build s24-clang \
  -DSPATIALAI_WITH_POSTGIS=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON

# 4. ASan/UBSan Debug + libspatialindex ON, PostGIS OFF.
run_build_asan() {
  local tag=s24-asan
  local bdir="build/$tag"
  echo "=== $tag configure ==="
  if [ "${REUSE_BUILD:-0}" != "1" ]; then
    rm -rf "$bdir"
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
  else
    echo "${tag}_configure=reused"
    echo "${tag}_build=reused"
  fi
  ASAN_OPTIONS=detect_leaks=1 "./$bdir/tests/spatialai_tests" > "$EV/$tag-tests.log" 2>&1
  rc=$?
  echo "${tag}_tests=$rc"
  tail -1 "$EV/$tag-tests.log"
  if [ "$rc" -ne 0 ]; then tail -40 "$EV/$tag-tests.log"; OVERALL=1; fi
}
run_build_asan

echo "matrix_overall=$OVERALL"
exit "$OVERALL"