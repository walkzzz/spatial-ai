#!/usr/bin/env bash
# Configure, build, test, and report the test-system health score.
#
# Usage:
#   ./scripts/check.sh              # format + build + tests + health report (warn mode)
#   ./scripts/check.sh --coverage   # additionally build with gcov and measure c_delta
#   ./scripts/check.sh --strict     # pass --enforced gates (still warn unless gates.json enforce=true)
#
# Organisation-level metrics (defects / escape rate / MTTR / feedback / flaky)
# can be injected through QUALITY_* environment variables, e.g.
#   QUALITY_ESCAPED=0.06 QUALITY_FEEDBACK_MIN=8 ./scripts/check.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PYTHON="${PYTHON:-python3}"
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python
WITH_COVERAGE=0
for arg in "$@"; do
  case "$arg" in
    --coverage) WITH_COVERAGE=1 ;;
    *) echo "unknown argument: $arg" >&2; exit 2 ;;
  esac
done

# -- clang-format check -------------------------------------------------------
if command -v clang-format >/dev/null 2>&1; then
  echo "== clang-format check =="
  files=$(find modules apps examples tests benchmarks \
    -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
  clang-format --dry-run --Werror ${files}
else
  echo "(clang-format not found, skipping format check)"
fi

JOBS="$( (command -v nproc >/dev/null 2>&1 && nproc) || echo 4 )"

# -- Single-config build + tests ---------------------------------------------
echo "== configure (build) =="
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release

echo "== build =="
cmake --build build -j"$JOBS"

# Multi-config generators (Visual Studio / Xcode) need an explicit config.
CTEST_ARGS=(--test-dir build --output-on-failure)
if grep -qE 'CMAKE_GENERATOR:INTERNAL=(Visual Studio|Xcode)' build/CMakeCache.txt 2>/dev/null; then
  CTEST_ARGS+=(-C Release)
fi

echo "== test =="
# CTest resolves --output-junit relative to the test directory, so use an
# absolute path to avoid writing build/build/ctest-junit.xml.
JUNIT="$(pwd)/build/ctest-junit.xml"
ctest "${CTEST_ARGS[@]}" --output-junit "$JUNIT"

# -- Optional coverage build -------------------------------------------------
GCOV_DIR=""
if [ "$WITH_COVERAGE" -eq 1 ]; then
  echo "== configure (build-cov, gcov instrumentation) =="
  cmake -S . -B build-cov \
    -DCMAKE_BUILD_TYPE=Debug \
    -DSPATIALAI_ENABLE_COVERAGE=ON \
    -DSPATIALAI_ENABLE_WARNINGS=OFF
  echo "== build (build-cov) =="
  cmake --build build-cov -j"$JOBS"
  COV_CTEST_ARGS=(--test-dir build-cov --output-on-failure)
  if grep -qE 'CMAKE_GENERATOR:INTERNAL=(Visual Studio|Xcode)' build-cov/CMakeCache.txt 2>/dev/null; then
    COV_CTEST_ARGS+=(-C Debug)
  fi
  echo "== test (build-cov) =="
  ctest "${COV_CTEST_ARGS[@]}" --output-junit "$(pwd)/build-cov/ctest-junit.xml"
  # gcov instrumentation is only enabled for non-MSVC toolchains (see
  # SpatialAICompilerOptions.cmake). On MSVC the build still passes but no
  # .gcda is produced; report that honestly instead of claiming a c_delta.
  if find build-cov -name '*.gcda' -print -quit 2>/dev/null | grep -q .; then
    GCOV_DIR="build-cov"
  else
    echo "(no gcov data produced on this toolchain; c_delta will be reported unavailable)"
  fi
fi

# -- Health report (theory section 11.3) -------------------------------------
echo "== test-system health report =="
METRICS_ARGS=(--junit "$JUNIT")
if [ -n "$GCOV_DIR" ]; then
  METRICS_ARGS+=(--gcov-dir "$GCOV_DIR" --source-root modules)
fi
[ -n "${QUALITY_DEFECTS:-}" ]      && METRICS_ARGS+=(--defects "$QUALITY_DEFECTS")
[ -n "${QUALITY_ESCAPED:-}" ]      && METRICS_ARGS+=(--escaped "$QUALITY_ESCAPED")
[ -n "${QUALITY_MTTR:-}" ]         && METRICS_ARGS+=(--mttr "$QUALITY_MTTR")
[ -n "${QUALITY_FEEDBACK_MIN:-}" ] && METRICS_ARGS+=(--feedback-min "$QUALITY_FEEDBACK_MIN")
[ -n "${QUALITY_FLAKY:-}" ]        && METRICS_ARGS+=(--flaky "$QUALITY_FLAKY")
METRICS_ARGS+=(--output quality-report.json)

"$PYTHON" scripts/quality_metrics.py "${METRICS_ARGS[@]}"

echo "== self-test of metric calculation =="
"$PYTHON" scripts/quality_metrics.py --self-test
echo "all checks passed (health report written to quality-report.json)."
