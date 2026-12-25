#!/usr/bin/env bash
# S10: zero-dependency ci build + unit tests.
set -uo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s10/evidence
mkdir -p "$EV"
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/configure.log" 2>&1
echo "configure_rc=$?"
grep -E "Optional deps|H3=" "$EV/configure.log" | tail -1
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
echo "build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error:|错误" "$EV/build.log" | head -30
  exit 1
fi
./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
echo "tests_rc=$?"
grep -E '^\[FAIL\]|FAIL ' "$EV/tests.log" | head -30
tail -2 "$EV/tests.log"