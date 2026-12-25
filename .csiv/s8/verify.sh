#!/usr/bin/env bash
# S8 VERIFY: zero-dependency ci build + 96 tests, enforced gate report, gate policy cases,
# value dashboard check + render, doc audit, format, asan regression. No C++ changes expected.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s8/evidence
mkdir -p "$EV"

echo "=== quality self-test ==="
python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
RC_SELF=$?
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
grep -E "Optional deps|H3=" "$EV/configure.log" | tail -1

echo "=== ci build ==="
cmake --build --preset ci -j > "$EV/build.log" 2>&1
RC_BUILD=$?
tail -2 "$EV/build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/build.log" | head -20
fi

echo "=== ctest + tests ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml > "$EV/ctest.log" 2>&1
  RC_CTEST=$?
  tail -3 "$EV/ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/tests.log" 2>&1
  RC_TESTS=$?
  tail -1 "$EV/tests.log"
  grep -E "^\[FAIL\]" "$EV/tests.log" | head -20
  ./build/ci/examples/example_vln_sim > "$EV/example-run.txt" 2>&1
  RC_EXAMPLE=$?
  grep -E "value_gap" "$EV/example-run.txt"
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
r = json.loads(pathlib.Path('.csiv/s8/evidence/quality-report.json').read_text(encoding='utf-8'))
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

echo "=== gate policy cases ==="
python3 scripts/quality_metrics.py --pass-rate 0.9 --gates scripts/quality_gates.json \
  --output "$EV/gate-negative-report.json" > "$EV/gate-negative.log" 2>&1
RC_NEG=$?
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 --gates scripts/quality_gates.json \
  --output "$EV/gate-warn-report.json" > "$EV/gate-warn.log" 2>&1
RC_WARN=$?
python3 - <<'PY'
import json, pathlib
ev = pathlib.Path('.csiv/s8/evidence')
g = json.loads(pathlib.Path('scripts/quality_gates.json').read_text(encoding='utf-8'))
g['min_health'] = 0.99
(ev / 'tmp-expired-gates.json').write_text(json.dumps(g), encoding='utf-8')
ex = json.loads(pathlib.Path('scripts/gate_exemptions.json').read_text(encoding='utf-8'))
ex['exemptions'].append({'gate': 'min_health', 'owner': 'repo-maintainer',
                         'expires': '2026-12-31', 'reason': 'tmp negative test'})
(ev / 'tmp-expired-exemptions.json').write_text(json.dumps(ex), encoding='utf-8')
g2 = json.loads(pathlib.Path('scripts/quality_gates.json').read_text(encoding='utf-8'))
g2.pop('enforce_gates', None)
(ev / 'tmp-legacy-gates.json').write_text(json.dumps(g2), encoding='utf-8')
PY
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-expired-gates.json" --exemptions "$EV/tmp-expired-exemptions.json" \
  --today 2026-12-25 --output "$EV/gate-exempted-report.json" > "$EV/gate-exempted.log" 2>&1
RC_EXEMPT=$?
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-expired-gates.json" --exemptions "$EV/tmp-expired-exemptions.json" \
  --today 2027-02-01 --output "$EV/gate-expired-report.json" > "$EV/gate-expired.log" 2>&1
RC_EXPIRED=$?
python3 scripts/quality_metrics.py --pass-rate 1.0 --diff-coverage 0.5 \
  --gates "$EV/tmp-legacy-gates.json" --output "$EV/gate-legacy-report.json" > "$EV/gate-legacy.log" 2>&1
RC_LEGACY=$?
python3 - <<'PY' > "$EV/gate-cases-summary.txt" 2>&1
import json, pathlib
ev = pathlib.Path('.csiv/s8/evidence')
for n in ['gate-negative', 'gate-warn', 'gate-exempted', 'gate-expired', 'gate-legacy']:
    r = json.loads((ev / f'{n}-report.json').read_text(encoding='utf-8'))['gates']
    print('%-14s mode=%-7s policy=%-6s verdict=%-5s blocking=%s failed=%s exempted=%s expired=%s' % (
        n, r['mode'], r['policy'], r['verdict'], r['blocking'], r['failed'], r['exempted'], r['expired_exemptions']))
PY
cat "$EV/gate-cases-summary.txt"

echo "=== value dashboard ==="
python3 scripts/value_dashboard.py > "$EV/value-dashboard.log" 2>&1
RC_DASH=$?
python3 scripts/value_dashboard.py --check >> "$EV/value-dashboard.log" 2>&1
RC_DASHCHK=$?
cat "$EV/value-dashboard.log"
python3 - <<'PY'
import json, pathlib
led = json.loads(pathlib.Path('docs/value-ledger.json').read_text(encoding='utf-8'))
led['seams'][0]['evidence'].append('docs/does-not-exist-s8.md')
pathlib.Path('.csiv/s8/evidence/tmp-broken-ledger.json').write_text(json.dumps(led, ensure_ascii=False), encoding='utf-8')
PY
python3 scripts/value_dashboard.py --check --ledger "$EV/tmp-broken-ledger.json" > "$EV/value-negative.log" 2>&1
RC_VNEG=$?
echo "value_negative_rc=$RC_VNEG (expect non-zero)"; tail -2 "$EV/value-negative.log"

echo "=== doc audit ==="
{
  echo "-- stale --build-dir in testing-system (expect 0):"
  grep -c -- '--build-dir' docs/testing-system.md
  echo "-- enforce_gates documented (expect >=1):"
  grep -c 'enforce_gates' docs/testing-system.md docs/decisions.md docs/s8-dual-loop-audit.md docs/sprints.md
  echo "-- D10 / S8 / archive / dashboard sections:"
  grep -c '^## D10' docs/decisions.md
  grep -c '### S8' docs/sprints.md
  grep -c '^## 10\. 淘汰/归档记录' docs/roadmap.md
  grep -c 'value-dashboard.md' README.md docs/README.zh-CN.md
  echo "-- stale 51-test claims in live testing-system (expect only historical none):"
  grep -c '51 项' docs/testing-system.md || true
true
} > "$EV/doc-audit.log" 2>&1
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== clang-format (repo-wide) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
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
  echo "self_test=$RC_SELF"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "example=$RC_EXAMPLE"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "gate_negative_rc=$RC_NEG (expect 2)"
  echo "gate_warn_rc=$RC_WARN (expect 0)"
  echo "gate_active_exemption_rc=$RC_EXEMPT (expect 0)"
  echo "gate_expired_rc=$RC_EXPIRED (expect 2)"
  echo "gate_legacy_rc=$RC_LEGACY (expect 2)"
  echo "value_dashboard=$RC_DASH"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "value_negative_rc=$RC_VNEG (expect non-zero)"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "asan_configure=$RC_ASAN_CFG"
  echo "asan_build=$RC_ASAN_BUILD"
  echo "asan_tests=$RC_ASAN"
} | tee "$EV/verify-summary.txt"