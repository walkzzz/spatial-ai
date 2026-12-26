#!/usr/bin/env bash
# S16 full multi-toolchain builds: R*-tree (Ceres+GTSAM+libspatialindex+bench), GTSAM-only,
# zero+bench, clang 18 zero+bench, asan preset.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s16/evidence
mkdir -p "$EV"

COMMON="-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_BUILD_APPS=OFF -DSPATIALAI_BUILD_EXAMPLES=OFF -DSPATIALAI_WITH_EIGEN=ON -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF -DSPATIALAI_WITH_PYBIND11=OFF -DSPATIALAI_WITH_H3=OFF"

build() {
  name=$1; shift
  cmake -S . -B "build/$name" $COMMON "$@" > "$EV/$name-configure.log" 2>&1
  rc=$?; echo "${name}_configure_rc=$rc"
  if [ "$rc" -ne 0 ]; then tail -30 "$EV/$name-configure.log"; exit 1; fi
  grep -E "Optional deps" "$EV/$name-configure.log" | tail -1 || true
  cmake --build "build/$name" -j > "$EV/$name-build.log" 2>&1
  rc=$?; echo "${name}_build_rc=$rc"
  if [ "$rc" -ne 0 ]; then
    grep -E "error:|fatal error|warning:" "$EV/$name-build.log" | head -30
    tail -30 "$EV/$name-build.log"
    exit 1
  fi
  ./build/$name/tests/spatialai_tests > "$EV/$name-tests.log" 2>&1
  rc=$?; echo "${name}_tests_rc=$rc"; tail -1 "$EV/$name-tests.log"
  grep -E "^\[FAIL\]" "$EV/$name-tests.log" | head -20 || true
  if [ "$rc" -ne 0 ]; then exit "$rc"; fi
}

echo "===== rstar dual (Ceres+GTSAM+libspatialindex+bench) ====="
build s16-rstar -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON

echo "===== GTSAM-only ====="
build s16-gtsam -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=ON

echo "===== zero + bench ====="
build s16-zero-bench -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF

echo "===== clang 18 zero + bench ====="
CC=clang CXX=clang++ cmake -S . -B build/s16-clang $COMMON \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF > "$EV/s16-clang-configure.log" 2>&1
rc=$?; echo "s16_clang_configure_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s16-clang-configure.log"; exit 1; fi
grep -E "Optional deps" "$EV/s16-clang-configure.log" | tail -1 || true
cmake --build build/s16-clang -j > "$EV/s16-clang-build.log" 2>&1
rc=$?; echo "s16_clang_build_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s16-clang-build.log"; exit 1; fi
./build/s16-clang/tests/spatialai_tests > "$EV/s16-clang-tests.log" 2>&1
rc=$?; echo "s16_clang_tests_rc=$rc"; tail -1 "$EV/s16-clang-tests.log"
if [ "$rc" -ne 0 ]; then exit "$rc"; fi

echo "===== asan ====="
cmake --preset asan \
  -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_H3=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_PYBIND11=OFF > "$EV/s16-asan-configure.log" 2>&1
echo "s16_asan_configure_rc=$?"
grep -E "Optional deps" "$EV/s16-asan-configure.log" | tail -1 || true
cmake --build build/asan -j > "$EV/s16-asan-build.log" 2>&1
rc=$?; echo "s16_asan_build_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s16-asan-build.log"; exit 1; fi
./build/asan/tests/spatialai_tests > "$EV/s16-asan-tests.log" 2>&1
rc=$?; echo "s16_asan_tests_rc=$rc"; tail -1 "$EV/s16-asan-tests.log"
if [ "$rc" -ne 0 ]; then exit "$rc"; fi

echo "ALL_BUILDS_OK"