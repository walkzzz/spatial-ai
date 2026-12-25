#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s12/evidence
mkdir -p "$EV"
cmake --preset ci > "$EV/configure.log" 2>&1
echo "configure_rc=$?"
cmake --build build/ci -j > "$EV/build.log" 2>&1
echo "build_rc=$?"
./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
echo "tests_rc=$?"
tail -1 "$EV/tests.log"

cmake -S . -B build/s12-zero-bench -G Ninja \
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
cmake --build build/s12-zero-bench -j --target bench_spherical_index_dataset > "$EV/zero-bench-build.log" 2>&1
echo "zero_bench_build_rc=$?"
if [ -x build/s12-zero-bench/benchmarks/bench_spherical_index_dataset ]; then
  ./build/s12-zero-bench/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/global-index-bench.log" 2>&1
  echo "zero_bench_rc=$?"
  tail -4 "$EV/global-index-bench.log"
fi