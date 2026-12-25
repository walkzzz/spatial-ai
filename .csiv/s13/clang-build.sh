#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s13/evidence
mkdir -p "$EV"
CC=clang CXX=clang++ cmake -S . -B build/s13-clang -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_H3=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/clang-configure.log" 2>&1
echo "clang_configure_rc=$?"
cmake --build build/s13-clang -j > "$EV/clang-build.log" 2>&1
RC_BUILD=$?
echo "clang_build_rc=$RC_BUILD"
if [ "$RC_BUILD" -ne 0 ]; then tail -30 "$EV/clang-build.log"; exit 1; fi
if [ -x build/s13-clang/tests/spatialai_tests ]; then
  ./build/s13-clang/tests/spatialai_tests > "$EV/clang-tests.log" 2>&1
  RC_TESTS=$?
  echo "clang_tests_rc=$RC_TESTS"
  tail -1 "$EV/clang-tests.log"
  grep -E "^\[FAIL\]" "$EV/clang-tests.log" | head -10 || true
  exit "$RC_TESTS"
fi
exit 0