#!/usr/bin/env bash
# S6-VLA-NAVIGATION reproducible verification (zero-dependency default build).
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s6/evidence
mkdir -p "$EV"

echo "=== configure ==="
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF > "$EV/configure.log" 2>&1
RC_CFG=$?
tail -8 "$EV/configure.log"

echo "=== build ==="
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
tail -12 "$EV/build.log"

echo "=== ctest ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml \
    > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  tail -5 "$EV/ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  tail -3 "$EV/tests.log"
  ./build/ci/examples/example_vln_sim > "$EV/example-run.txt" 2>&1
  RC_EXAMPLE=$?
  cat "$EV/example-run.txt"
else
  RC_CTEST=99
  RC_TESTS=99
  RC_EXAMPLE=99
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
    --gates scripts/quality_gates.json | tee "$EV/quality-summary.txt"
else
  RC_QUALITY=99
fi

echo "=== clang-format (repo-wide) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?

{
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "example=$RC_EXAMPLE"
  echo "quality=$RC_QUALITY"
  echo "format=$RC_FORMAT"
} | tee "$EV/verify-summary.txt"
