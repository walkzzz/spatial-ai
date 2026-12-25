#!/usr/bin/env bash
# S9: dual-backend (Ceres + GTSAM) configure, build, tests.
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s9/evidence
cmake -S . -B build/s9 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  > "$EV/dual-configure.log" 2>&1
echo "dual_configure_rc=$?"
grep -E "Eigen=|Ceres=|GTSAM=" "$EV/dual-configure.log" | tail -2
cmake --build build/s9 -j > "$EV/dual-build.log" 2>&1
echo "dual_build_rc=$?"
if [ -f build/s9/tests/spatialai_tests ]; then
  ./build/s9/tests/spatialai_tests > "$EV/dual-tests.log" 2>&1
  echo "dual_tests_rc=$?"
  tail -1 "$EV/dual-tests.log"
  grep -E '^\[FAIL\]' "$EV/dual-tests.log" | head -10
fi