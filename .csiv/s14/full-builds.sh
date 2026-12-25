#!/usr/bin/env bash
# S14 full multi-toolchain builds: dual(Ceres+GTSAM+H3+bench), GTSAM-only, zero+bench, clang, asan.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s14/evidence
mkdir -p "$EV"

COMMON="-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WARNINGS_AS_ERRORS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WITH_EIGEN=ON -DSPATIALAI_WITH_SPATIALINDEX=OFF -DSPATIALAI_WITH_OPENCV=OFF -DSPATIALAI_WITH_OPEN3D=OFF -DSPATIALAI_WITH_PYBIND11=OFF"

build() {
  name=$1; shift
  cmake -S . -B "build/$name" $COMMON "$@" > "$EV/$name-configure.log" 2>&1
  rc=$?; echo "${name}_configure_rc=$rc"
  if [ "$rc" -ne 0 ]; then tail -30 "$EV/$name-configure.log"; exit 1; fi
  grep -E "Optional deps|H3=" "$EV/$name-configure.log" | tail -2 || true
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

echo "===== dual (Ceres+GTSAM+H3+bench) ====="
build s14 -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_WITH_H3=ON

echo "===== GTSAM-only ====="
build s14-gtsam -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=ON -DSPATIALAI_WITH_H3=OFF

echo "===== zero + bench ====="
build s14-zero-bench -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_H3=OFF

echo "===== clang 18 zero + bench ====="
CC=clang CXX=clang++ cmake -S . -B build/s14-clang $COMMON -DSPATIALAI_WITH_CERES=OFF -DSPATIALAI_WITH_GTSAM=OFF -DSPATIALAI_WITH_H3=OFF > "$EV/s14-clang-configure.log" 2>&1
rc=$?; echo "s14_clang_configure_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s14-clang-configure.log"; exit 1; fi
cmake --build build/s14-clang -j > "$EV/s14-clang-build.log" 2>&1
rc=$?; echo "s14_clang_build_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s14-clang-build.log"; exit 1; fi
./build/s14-clang/tests/spatialai_tests > "$EV/s14-clang-tests.log" 2>&1
rc=$?; echo "s14_clang_tests_rc=$rc"; tail -1 "$EV/s14-clang-tests.log"
if [ "$rc" -ne 0 ]; then exit "$rc"; fi

echo "===== asan ====="
cmake --preset asan > "$EV/s14-asan-configure.log" 2>&1
echo "s14_asan_configure_rc=$?"
cmake --build build/asan -j > "$EV/s14-asan-build.log" 2>&1
rc=$?; echo "s14_asan_build_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -30 "$EV/s14-asan-build.log"; exit 1; fi
./build/asan/tests/spatialai_tests > "$EV/s14-asan-tests.log" 2>&1
rc=$?; echo "s14_asan_tests_rc=$rc"; tail -1 "$EV/s14-asan-tests.log"
if [ "$rc" -ne 0 ]; then exit "$rc"; fi

echo "ALL_BUILDS_OK"