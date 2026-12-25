#!/usr/bin/env bash
# S10: local clang++ reproduction of the CI clang++ hard gate (zero-dependency ci preset).
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 90
EV=.csiv/s10/evidence
export CC=clang
export CXX=clang++
cmake --preset ci -B build/s10-clang \
  -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_C_COMPILER=clang \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF -DSPATIALAI_WITH_H3=OFF \
  > "$EV/clang-configure.log" 2>&1
echo "clang_configure_rc=$?"
grep -E "CXX compiler|C++ compiler" "$EV/clang-configure.log" | head -2
cmake --build build/s10-clang -j > "$EV/clang-build.log" 2>&1
RC=$?
echo "clang_build_rc=$RC"
if [ "$RC" -ne 0 ]; then
  grep -E "error:|warning:" "$EV/clang-build.log" | head -20
else
  ./build/s10-clang/tests/spatialai_tests > "$EV/clang-tests.log" 2>&1
  echo "clang_tests_rc=$?"
  tail -1 "$EV/clang-tests.log"
fi