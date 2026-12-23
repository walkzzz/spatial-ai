#!/usr/bin/env bash
# S5-GENERATION reproducible verification (zero-dependency default build).
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s5/evidence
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
tail -12 "$EV/configure.log"

echo "=== build ==="
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
tail -18 "$EV/build.log"

echo "=== ctest ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml \
    > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  tail -6 "$EV/ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  tail -4 "$EV/tests.log"
  ./build/ci/examples/example_structured_latent > "$EV/example-run.txt" 2>&1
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

echo "=== clang-format ==="
if command -v clang-format >/dev/null 2>&1; then
  s5_files="modules/generation/include/spatialai/generation/generation.hpp \
modules/generation/src/generation.cpp \
modules/generation/src/structured_latent.cpp \
tests/test_generation.cpp \
examples/structured_latent.cpp"
  clang-format --dry-run --Werror $s5_files > "$EV/format-check.log" 2>&1
  RC_FORMAT=$?
  # Full-repo legacy violations are tracked separately (pre-existing, out of S5 scope).
  files=$(find modules apps examples tests benchmarks \
    -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
  clang-format --dry-run --Werror $files > "$EV/format-check-repo.log" 2>&1
  RC_REPO_FORMAT=$?
  grep -c 'clang-format-violations' "$EV/format-check-repo.log" > "$EV/format-repo-violations.txt" || true
  echo "repo_format_rc=$RC_REPO_FORMAT repo_violations=$(cat "$EV/format-repo-violations.txt")" \
    | tee "$EV/format-repo-summary.txt"
else
  echo "clang-format not installed in WSL" > "$EV/format-check.log"
  RC_FORMAT=98
fi

{
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "example=$RC_EXAMPLE"
  echo "quality=$RC_QUALITY"
  echo "format=$RC_FORMAT"
} | tee "$EV/verify-summary.txt"
