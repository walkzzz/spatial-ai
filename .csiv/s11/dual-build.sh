#!/usr/bin/env bash
# S11: dual-backend (Ceres + GTSAM) configure, /WX build, unit tests.
set -uo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s11/evidence
mkdir -p "$EV"
cmake -S . -B build/s11 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  > "$EV/dual-configure.log" 2>&1
echo "dual_configure_rc=$?"
grep -E "Optional deps|Eigen=|Ceres=|GTSAM=" "$EV/dual-configure.log" | tail -2
cmake --build build/s11 -j > "$EV/dual-build.log" 2>&1
RC_BUILD=$?
echo "dual_build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error:|错误" "$EV/dual-build.log" | head -30
  exit 1
fi
if [ -f build/s11/tests/spatialai_tests ]; then
  ./build/s11/tests/spatialai_tests > "$EV/dual-tests.log" 2>&1
  echo "dual_tests_rc=$?"
  grep -E '^\[FAIL\]|FAIL ' "$EV/dual-tests.log" | head -30
  tail -2 "$EV/dual-tests.log"
  ./build/s11/examples/example_vln_sim > "$EV/vln-sim-dual.log" 2>&1
  echo "dual_vln_sim_rc=$?"
  tail -3 "$EV/vln-sim-dual.log"
fi