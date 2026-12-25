#!/usr/bin/env bash
# S14 fast iteration: H3-only Release + benchmarks, tests, public benchmark.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s14/evidence
mkdir -p "$EV"

cmake -S . -B build/s14-h3 -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr \
  -DSPATIALAI_WITH_H3=ON \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_BUILD_BENCHMARKS=ON \
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON > "$EV/h3-configure.log" 2>&1
rc=$?; echo "h3_configure_rc=$rc"
if [ "$rc" -ne 0 ]; then tail -20 "$EV/h3-configure.log"; exit 1; fi

cmake --build build/s14-h3 -j > "$EV/h3-build.log" 2>&1
rc=$?; echo "h3_build_rc=$rc"
if [ "$rc" -ne 0 ]; then grep -E "error:|错误" "$EV/h3-build.log" | head -20; tail -20 "$EV/h3-build.log"; exit 1; fi

./build/s14-h3/tests/spatialai_tests > "$EV/h3-tests.log" 2>&1
rc=$?; echo "h3_tests_rc=$rc"
tail -1 "$EV/h3-tests.log"
grep -E "^\[FAIL\]" "$EV/h3-tests.log" | head -20

./build/s14-h3/benchmarks/bench_spherical_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/global-index-bench-h3.log" 2>&1
rc=$?; echo "h3_bench_rc=$rc"
grep -E '^backend=|^h3_available=|^parity=|^h3_.*speedup=|^criterion=' "$EV/global-index-bench-h3.log"
exit "$rc"