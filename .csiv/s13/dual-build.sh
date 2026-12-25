#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s13/evidence
mkdir -p "$EV"
cmake -S . -B build/s13 -G Ninja \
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
cmake --build build/s13 -j > "$EV/dual-build.log" 2>&1
RC_BUILD=$?
echo "dual_build_rc=$RC_BUILD"
tail -2 "$EV/dual-build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error:|fatal error|warning:" "$EV/dual-build.log" | head -30
  exit 1
fi
./build/s13/tests/spatialai_tests > "$EV/dual-tests.log" 2>&1
RC_TESTS=$?
echo "dual_tests_rc=$RC_TESTS"
tail -2 "$EV/dual-tests.log"
grep -E "^\[FAIL\]" "$EV/dual-tests.log" | head -20 || true
if [ "$RC_TESTS" -eq 0 ] && [ -x build/s13/benchmarks/bench_pose_graph_isam2 ]; then
  ./build/s13/benchmarks/bench_pose_graph_isam2 benchmarks/data/parking-garage.g2o 25 10 > "$EV/isam2-bench.log" 2>&1
  RC_BENCH=$?
  echo "isam2_bench_rc=$RC_BENCH"
  cat "$EV/isam2-bench.log"
else
  RC_BENCH=99
fi
if [ "$RC_TESTS" -ne 0 ]; then
  exit "$RC_TESTS"
fi
exit "$RC_BENCH"