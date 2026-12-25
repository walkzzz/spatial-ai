#!/usr/bin/env bash
# S13 VERIFY: zero-dependency ci build + 122 tests, enforced gate report, value dashboard check,
# doc audit, repo-wide clang-format, pinned g2o dataset verification, zero-dep ISAM2 benchmark.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s13/evidence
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
  grep -E "^\[FAIL\]" "$EV/tests.log" | head -20 || true
else
  RC_CTEST=99; RC_TESTS=99
fi

echo "=== zero-dep ISAM2 benchmark ==="
if [ -x build/s13-zero-bench/benchmarks/bench_pose_graph_isam2 ]; then
  ./build/s13-zero-bench/benchmarks/bench_pose_graph_isam2 benchmarks/data/parking-garage.g2o 25 10 > "$EV/zero-bench.log" 2>&1
  RC_ZBENCH=$?
  echo "zero_bench_rc=$RC_ZBENCH"
  cat "$EV/zero-bench.log"
else
  RC_ZBENCH=99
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
r = json.loads(pathlib.Path('.csiv/s13/evidence/quality-report.json').read_text(encoding='utf-8'))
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
  echo "-- stale test count 127 项 in testing-system/roadmap (expect 0):"
  grep -n '127 项' docs/testing-system.md docs/roadmap.md || true
  echo "-- 133 test count documented:"
  grep -c '133' docs/testing-system.md docs/roadmap.md
  echo "-- 122 zero-dep count documented:"
  grep -c '122' docs/testing-system.md docs/roadmap.md
  echo "-- D15 / S13 / §17 / s13 report cross-links:"
  grep -c '^## D15' docs/decisions.md
  grep -c '^### S13' docs/sprints.md
  grep -c '^## 17\. S13' docs/environment-matrix.md
  grep -c 's13-isam2-incremental-report.md' README.md docs/README.zh-CN.md docs/roadmap.md docs/sprints.md docs/decisions.md docs/environment-matrix.md docs/value-ledger.json docs/value-dashboard.md
  echo "-- ISAM2 API documented in header:"
  grep -c 'GtsamIsam2' modules/slam/include/spatialai/slam/slam.hpp
  echo "-- value ledger PoseGraph level L3:"
  python3 - <<'PY'
import json
led = json.load(open('docs/value-ledger.json', encoding='utf-8'))
p = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
print('level=%s criterion_met=%s evidence_has_s13=%s' % (
    p['level'], p['criterion_met'], 'docs/s13-isam2-incremental-report.md' in p['evidence']))
PY
  echo "-- benchmark evidence:"
  grep -E 'vertices=|parity=|criterion=' "$EV/isam2-bench.log"
  cat "$EV/zero-bench.log"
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

echo "=== fetch script verify-only ==="
bash scripts/fetch_g2o_datasets.sh --verify-only > "$EV/fetch-g2o.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"
cat "$EV/fetch-g2o.log"

{
  echo "self_test=$RC_SELF"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "zero_bench=$RC_ZBENCH"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "fetch_verify=$RC_FETCH"
} | tee "$EV/verify-summary.txt"