#!/usr/bin/env bash
# S11 VERIFY: zero-dependency ci build + 118 tests, enforced gate report, value dashboard check,
# doc audit, format, asan regression.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s11/evidence
mkdir -p "$EV"

echo "=== quality self-test ==="
python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
RC_SELF=$?
echo "self_test_rc=$RC_SELF"
tail -1 "$EV/self-test.log"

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
echo "configure_rc=$RC_CFG"
grep -E "Optional deps|H3=" "$EV/configure.log" | tail -1

echo "=== ci build ==="
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
echo "build_rc=$RC_BUILD"
tail -2 "$EV/build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/build.log" | head -20
fi

echo "=== ctest + tests ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  echo "ctest_rc=$RC_CTEST"
  tail -3 "$EV/ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  echo "tests_rc=$RC_TESTS"
  tail -1 "$EV/tests.log"
  grep -E "^\[FAIL\]" "$EV/tests.log" | head -20
  ./build/ci/examples/example_vln_sim > "$EV/example-run.txt" 2>&1
  RC_EXAMPLE=$?
  echo "example_rc=$RC_EXAMPLE"
  grep -E "value_gap|language_criterion" "$EV/example-run.txt"
else
  RC_CTEST=99; RC_TESTS=99; RC_EXAMPLE=99
fi

echo "=== enforced gate report (real junit) ==="
if [ "$RC_CTEST" -eq 0 ]; then
  python3 scripts/quality_metrics.py --junit "$EV/ctest-junit.xml" \
    --gates scripts/quality_gates.json --output "$EV/quality-report.json" > "$EV/quality-summary.txt" 2>&1
  RC_QUALITY=$?
else
  RC_QUALITY=99
fi
python3 - <<'PY' > "$EV/gate-report-summary.txt" 2>&1
import json, pathlib
r = json.loads(pathlib.Path('.csiv/s11/evidence/quality-report.json').read_text(encoding='utf-8'))
g = r['gates']
print('health=%s completeness=%s classification=%s' % (r['health'], r['completeness'], r['classification']))
print('mode=%s policy=%s verdict=%s enforce_gates=%s' % (g['mode'], g['policy'], g['verdict'], g['enforce_gates']))
print('failed=%s blocking=%s exempted=%s unknown=%s' % (g['failed'], g['blocking'], g['exempted'], g['unknown']))
for c in g['checks']:
    print('  %-22s actual=%-6s op=%s th=%-5s status=%-7s enforced=%s' % (
        c['gate'], c['actual'], c['op'], c['threshold'], c['status'], c['enforced']))
PY
RC_GSUM=$?
cat "$EV/gate-report-summary.txt"

echo "=== value dashboard ==="
python3 scripts/value_dashboard.py --check > "$EV/value-dashboard.log" 2>&1
RC_DASHCHK=$?
echo "value_dashboard_check_rc=$RC_DASHCHK"
cat "$EV/value-dashboard.log"

echo "=== doc audit ==="
{
  echo "-- stale test counts (expect 0 hits for 113 项 outside history):"
  grep -n '113 项' docs/testing-system.md docs/roadmap.md || true
  echo "-- 123 test count documented:"
  grep -c '123 项' docs/testing-system.md docs/roadmap.md
  echo "-- 118 zero-dep count documented:"
  grep -c '118' docs/testing-system.md docs/roadmap.md
  echo "-- D13 / S11 / §15 / s11 report cross-links:"
  grep -c '^## D13' docs/decisions.md
  grep -c '^### S11' docs/sprints.md
  grep -c '^## 15\. S11' docs/environment-matrix.md
  grep -c 's11-language-token-vln-report.md' README.md docs/README.zh-CN.md docs/roadmap.md docs/sprints.md docs/decisions.md docs/environment-matrix.md docs/value-ledger.json
  echo "-- language token API documented in header:"
  grep -c 'parse_navigation_instruction\|LanguageTokenVLAPolicy' modules/embodied/include/spatialai/embodied/vla.hpp
  echo "-- G3 language token half closed in roadmap:"
  grep -c 'G3 前半' docs/roadmap.md
  echo "-- value ledger L1:"
  grep -c '"level": "L1"' docs/value-ledger.json
true
} > "$EV/doc-audit.log" 2>&1
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== clang-format (repo-wide) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
echo "format_lines=$(wc -l < "$EV/format-check.log")"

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
  echo "self_test=$RC_SELF"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "example=$RC_EXAMPLE"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "asan_configure=$RC_ASAN_CFG"
  echo "asan_build=$RC_ASAN_BUILD"
  echo "asan_tests=$RC_ASAN"
} | tee "$EV/verify-summary.txt"