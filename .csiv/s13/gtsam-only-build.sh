#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s13/evidence
mkdir -p "$EV"
cmake -S . -B build/s13-gtsam -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/gtsam-only-configure.log" 2>&1
echo "gtsam_only_configure_rc=$?"
cmake --build build/s13-gtsam -j > "$EV/gtsam-only-build.log" 2>&1
RC_BUILD=$?
echo "gtsam_only_build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then tail -30 "$EV/gtsam-only-build.log"; exit 1; fi
if [ -x build/s13-gtsam/tests/spatialai_tests ]; then
  ./build/s13-gtsam/tests/spatialai_tests > "$EV/gtsam-only-tests.log" 2>&1
  RC_TESTS=$?
  echo "gtsam_only_tests_rc=$RC_TESTS"
  tail -1 "$EV/gtsam-only-tests.log"
  grep -E "^\[FAIL\]" "$EV/gtsam-only-tests.log" | head -10 || true
  exit "$RC_TESTS"
fi
exit 0