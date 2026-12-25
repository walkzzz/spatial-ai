#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s13/evidence
mkdir -p "$EV"
cmake --preset ci > "$EV/configure.log" 2>&1
echo "configure_rc=$?"
cmake --build build/ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
echo "build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then tail -30 "$EV/build.log"; exit 1; fi
ctest --test-dir build/ci --output-on-failure \
  --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml > "$EV/ctest.log" 2>&1
echo "ctest_rc=$?"
tail -3 "$EV/ctest.log"
./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
RC_TESTS=$?
echo "tests_rc=$RC_TESTS"
tail -1 "$EV/tests.log"
grep -E "^\[FAIL\]" "$EV/tests.log" | head -10 || true

cmake -S . -B build/s13-zero-bench -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/zero-bench-configure.log" 2>&1
echo "zero_bench_configure_rc=$?"
cmake --build build/s13-zero-bench -j --target bench_pose_graph_isam2 > "$EV/zero-bench-build.log" 2>&1
RC_ZBUILD=$?
echo "zero_bench_build_rc=$RC_ZBUILD"
if [ "$RC_ZBUILD" -eq 0 ] && [ -x build/s13-zero-bench/benchmarks/bench_pose_graph_isam2 ]; then
  ./build/s13-zero-bench/benchmarks/bench_pose_graph_isam2 benchmarks/data/parking-garage.g2o 25 10 > "$EV/zero-bench.log" 2>&1
  RC_ZBENCH=$?
  echo "zero_bench_rc=$RC_ZBENCH"
  cat "$EV/zero-bench.log"
else
  RC_ZBENCH=99
  echo "zero_bench_rc=$RC_ZBENCH"
  tail -20 "$EV/zero-bench-build.log"
fi
if [ "$RC_TESTS" -ne 0 ]; then exit "$RC_TESTS"; fi
exit "$RC_ZBENCH"