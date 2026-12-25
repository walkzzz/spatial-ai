#!/usr/bin/env bash
# S11: zero-dependency ASan preset build + unit tests.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s11/evidence
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
cmake --preset asan \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/asan-configure.log" 2>&1
echo "asan_configure_rc=$?"
cmake --build --preset asan -j > "$EV/asan-build.log" 2>&1
RC_BUILD=$?
echo "asan_build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error:|错误" "$EV/asan-build.log" | head -20
  exit 1
fi
ASAN_OPTIONS=detect_leaks=1 ./build/asan/tests/spatialai_tests > "$EV/asan-tests.log" 2>&1
echo "asan_tests_rc=$?"
grep -E "ERROR|runtime error|SUMMARY|^\[FAIL\]" "$EV/asan-tests.log" | head -5
tail -1 "$EV/asan-tests.log"