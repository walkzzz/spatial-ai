#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s15/evidence
mkdir -p "$EV"

echo "=== existing zero-spatialindex build test (build/s14) ==="
./build/s14/tests/spatialai_tests > "$EV/green-s14-tests.log" 2>&1
rc=$?
echo "s14_tests_rc=$rc"; tail -2 "$EV/green-s14-tests.log"
if [ "$rc" -ne 0 ]; then grep -E '^\[FAIL\]' "$EV/green-s14-tests.log" | head -20; exit "$rc"; fi

echo "=== configure s15-rstar (Ceres+GTSAM+libspatialindex, /WX, bench) ==="
cmake -S . -B build/s15-rstar -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_BUILD_APPS=OFF \
  -DSPATIALAI_BUILD_EXAMPLES=OFF \
  -DSPATIALAI_WITH_EIGEN=ON \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_PYBIND11=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=ON > "$EV/s15-rstar-configure.log" 2>&1
rc=$?
echo "s15_rstar_configure_rc=$rc"
grep -E "Optional deps" "$EV/s15-rstar-configure.log" | tail -1
if [ "$rc" -ne 0 ]; then tail -40 "$EV/s15-rstar-configure.log"; exit "$rc"; fi

echo "=== build s15-rstar ==="
cmake --build build/s15-rstar -j > "$EV/s15-rstar-build.log" 2>&1
rc=$?
echo "s15_rstar_build_rc=$rc"
if [ "$rc" -ne 0 ]; then
  grep -E "error:|fatal error|warning:" "$EV/s15-rstar-build.log" | head -40
  tail -40 "$EV/s15-rstar-build.log"
  exit "$rc"
fi

echo "=== tests s15-rstar ==="
./build/s15-rstar/tests/spatialai_tests > "$EV/s15-rstar-tests.log" 2>&1
rc=$?
echo "s15_rstar_tests_rc=$rc"; tail -2 "$EV/s15-rstar-tests.log"
if [ "$rc" -ne 0 ]; then grep -E '^\[FAIL\]' "$EV/s15-rstar-tests.log" | head -20; exit "$rc"; fi

echo "=== rstar dataset benchmark (pre-registered criterion) ==="
./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/rstar-public.log" 2>&1
rc=$?
echo "rstar_public_rc=$rc"
cat "$EV/rstar-public.log"
exit "$rc"