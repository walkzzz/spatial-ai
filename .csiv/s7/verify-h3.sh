#!/usr/bin/env bash
# S7 H3 real-library verification: build with libh3 extracted under $HOME/h3-local.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s7/evidence-h3
mkdir -p "$EV"
H3_PREFIX="$HOME/h3-local/usr"

cmake -S . -B build/h3 -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$H3_PREFIX" \
  -DSPATIALAI_WITH_H3=ON \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF > "$EV/configure.log" 2>&1
RC_CFG=$?
grep -E "Optional deps" "$EV/configure.log" | tail -1

cmake --build build/h3 -j > "$EV/build.log" 2>&1
RC_BUILD=$?
tail -2 "$EV/build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/build.log" | head -30
fi

RC_CTEST=99; RC_TESTS=99
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/h3 --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  tail -3 "$EV/ctest.log"
  LD_LIBRARY_PATH="$HOME/h3-local/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}" \
    ./build/h3/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  tail -1 "$EV/tests.log"
  grep -E "FAIL " "$EV/tests.log" | head -20
fi

{
  echo "h3_configure=$RC_CFG"
  echo "h3_build=$RC_BUILD"
  echo "h3_ctest=$RC_CTEST"
  echo "h3_tests=$RC_TESTS"
} | tee "$EV/verify-h3-summary.txt"