#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s12/evidence
mkdir -p "$EV"
cmake -S . -B build/s12 -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=ON \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_H3=ON \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/dual-configure.log" 2>&1
RC_CFG=$?
echo "dual_configure_rc=$RC_CFG"
grep -E "Optional deps|H3=" "$EV/dual-configure.log" | tail -2
cmake --build build/s12 -j > "$EV/dual-build.log" 2>&1
RC_BUILD=$?
echo "dual_build_rc=$RC_BUILD"
tail -2 "$EV/dual-build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error:|fatal error" "$EV/dual-build.log" | head -20
  exit 1
fi
./build/s12/tests/spatialai_tests > "$EV/dual-tests.log" 2>&1
RC_TESTS=$?
echo "dual_tests_rc=$RC_TESTS"
tail -2 "$EV/dual-tests.log"
grep -E "^\[FAIL\]" "$EV/dual-tests.log" | head -20
exit "$RC_TESTS"