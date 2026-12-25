#!/usr/bin/env bash
# S7 GREEN + VERIFY: zero-dependency ci pipeline, asan suite, quality gates, format.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s7/evidence
mkdir -p "$EV"

echo "=== ci configure ==="
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/configure.log" 2>&1
RC_CFG=$?
grep -E "Optional deps|H3=" "$EV/configure.log" | tail -1

echo "=== ci build ==="
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
tail -3 "$EV/build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/build.log" | head -30
fi

echo "=== ctest ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml \
    > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  tail -3 "$EV/ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  tail -1 "$EV/tests.log"
  grep -E "FAIL " "$EV/tests.log" | head -20
  ./build/ci/examples/example_vln_sim > "$EV/example-run.txt" 2>&1
  RC_EXAMPLE=$?
  grep -E "value_gap" "$EV/example-run.txt"
else
  RC_CTEST=99; RC_TESTS=99; RC_EXAMPLE=99
fi

echo "=== quality gates ==="
if [ "$RC_CTEST" -eq 0 ]; then
  python3 scripts/quality_metrics.py \
    --junit "$EV/ctest-junit.xml" \
    --gates scripts/quality_gates.json \
    --output "$EV/quality-report.json" > "$EV/quality.log" 2>&1
  RC_QUALITY=$?
  python3 scripts/quality_metrics.py \
    --junit "$EV/ctest-junit.xml" \
    --gates scripts/quality_gates.json > "$EV/quality-summary.txt"
  grep -E '"verdict"|"health"|"confidence"|completeness' "$EV/quality-summary.txt" | head -5
else
  RC_QUALITY=99
fi

echo "=== clang-format (repo-wide) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
head -8 "$EV/format-check.log"
wc -l < "$EV/format-check.log"

echo "=== asan preset ==="
cmake --preset asan \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/asan-configure.log" 2>&1
RC_ASAN_CFG=$?
cmake --build --preset asan -j > "$EV/asan-build.log" 2>&1
RC_ASAN_BUILD=$?
tail -2 "$EV/asan-build.log"
if [ "$RC_ASAN_BUILD" -eq 0 ]; then
  ASAN_OPTIONS=detect_leaks=1 ./build/asan/tests/spatialai_tests > "$EV/asan-tests.log" 2>&1
  RC_ASAN=$?
  tail -1 "$EV/asan-tests.log"
  grep -E "ERROR|runtime error|SUMMARY" "$EV/asan-tests.log" | head -5
else
  RC_ASAN=99
fi

{
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "example=$RC_EXAMPLE"
  echo "quality=$RC_QUALITY"
  echo "format=$RC_FORMAT"
  echo "asan_configure=$RC_ASAN_CFG"
  echo "asan_build=$RC_ASAN_BUILD"
  echo "asan_tests=$RC_ASAN"
} | tee "$EV/verify-summary.txt"