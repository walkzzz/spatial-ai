#!/usr/bin/env bash
# S16 VERIFY: zero-dependency ci preset + 126 tests, enforced gate report, value dashboard check,
# doc audit, repo-wide clang-format, pinned dataset verify, fresh degree+metric public / zero-dep
# benchmark runs.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s16/evidence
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
  -DSPATIALAI_WITH_H3=OFF > "$EV/ci-configure.log" 2>&1
RC_CFG=$?
echo "configure_rc=$RC_CFG"
grep -E "Optional deps|H3=|SpatialIndex=" "$EV/ci-configure.log" | tail -1

echo "=== ci build ==="
cmake --build build/ci -j > "$EV/ci-build.log" 2>&1
RC_BUILD=$?
echo "build_rc=$RC_BUILD"
tail -2 "$EV/ci-build.log"
if [ "$RC_BUILD" -ne 0 ]; then
  grep -E "error|错误" "$EV/ci-build.log" | head -20
fi

echo "=== ctest + tests ==="
if [ "$RC_BUILD" -eq 0 ]; then
  ctest --test-dir build/ci --output-on-failure \
    --output-junit /mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml > "$EV/ci-ctest.log" 2>&1
  RC_CTEST=$?
  echo "ctest_rc=$RC_CTEST"
  tail -3 "$EV/ci-ctest.log"
  ./build/ci/tests/spatialai_tests > "$EV/ci-tests.log" 2>&1
  RC_TESTS=$?
  echo "tests_rc=$RC_TESTS"
  tail -1 "$EV/ci-tests.log"
  grep -E "^\[FAIL\]" "$EV/ci-tests.log" | head -20 || true
else
  RC_CTEST=99; RC_TESTS=99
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
r = json.loads(pathlib.Path('.csiv/s16/evidence/quality-report.json').read_text(encoding='utf-8'))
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
python3 scripts/value_dashboard.py --check > "$EV/value-dashboard-verify.log" 2>&1
RC_DASHCHK=$?
echo "value_dashboard_check_rc=$RC_DASHCHK"
cat "$EV/value-dashboard-verify.log"

echo "=== doc audit ==="
python3 - <<'PY' > "$EV/doc-audit.log" 2>&1
import json, pathlib, re, sys

def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')

errors = []
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S16 复核' not in roadmap:
    errors.append('roadmap missing S16 baseline heading')
if '137 项' not in roadmap or '零依赖 126' not in roadmap:
    errors.append('roadmap missing 137/126 test counts')
for stale in ('S15 复核', 'S14 复核', 'S13 复核', '136 项', '零依赖 125'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if '136 项' in testing or '零依赖 125' in testing:
    errors.append('testing-system has stale 136/125 counts')
if 'S16，2026-12-26' not in testing:
    errors.append('testing-system missing S16 M3+ current position')
for path, pat, name in [
    ('docs/decisions.md', r'^## D18', 'D18'),
    ('docs/sprints.md', r'^### S16', 'S16 section'),
    ('docs/environment-matrix.md', r'^## 20\. S16', 'environment-matrix section 20'),
    ('docs/s16-rstar-adaptive-report.md', r'^# S16 执行报告', 'S16 report heading'),
    ('docs/design-development-process-overview.md', r'^# SpatialAI 设计开发过程概要', 'process overview heading'),
]:
    if not re.search(pat, text(path), re.M):
        errors.append(f'{path} missing {name}')
ref_files = [
    'README.md', 'docs/README.zh-CN.md', 'docs/roadmap.md', 'docs/sprints.md',
    'docs/decisions.md', 'docs/environment-matrix.md', 'docs/value-ledger.json',
    'docs/value-dashboard.md', 'CHANGELOG.md',
]
for f in ref_files:
    body = text(f)
    if 's16-rstar-adaptive-report.md' not in body:
        errors.append(f'{f} missing s16 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s16-rstar-adaptive-report.md', 'docs/design-development-process-overview.md',
           'modules/gis/src/index.cpp'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if sp.get('sprint') == 'S15-RSTAR-L2-PUBLIC':
    errors.append('ISpatialIndex ledger still pinned to S15 sprint')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if led.get('sprint') != 'S16-RSTAR-ADAPTIVE-BUILD':
    errors.append('ledger sprint is not S16-RSTAR-ADAPTIVE-BUILD')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
if 'virtual void build()' not in header:
    errors.append('index.hpp missing ISpatialIndex::build()')
for f in [
    '.csiv/s16/evidence/s16-rstar-tests.log',
    '.csiv/s16/evidence/s16-gtsam-tests.log',
    '.csiv/s16/evidence/s16-zero-bench-tests.log',
    '.csiv/s16/evidence/s16-clang-tests.log',
    '.csiv/s16/evidence/s16-asan-tests.log',
]:
    p = pathlib.Path(f)
    line = p.read_text(encoding='utf-8').strip().splitlines()[-1] if p.exists() else 'MISSING'
    print('%s: %s' % (f, line))
    if not p.exists():
        errors.append('missing test log: ' + f)
for f in [
    '.csiv/s16/evidence/rstar-public.log',
    '.csiv/s16/evidence/zero-rstar-public.log',
    '.csiv/s16/evidence/legacy-bench.log',
]:
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing benchmark log: ' + f)
        continue
    body = p.read_text(encoding='utf-8')
    print('%s: parity=%s criterion=%s' % (
        f, 'ok' if 'parity=ok' in body else 'BAD',
        ('ok' if 'criterion=ok' in body else 'n/a') if 'legacy' not in f else 'n/a'))
    if 'parity=ok' not in body:
        errors.append(f'{f} parity not ok')
    if f == '.csiv/s16/evidence/rstar-public.log':
        for token in ('rstar_available=1', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok',
                      'build_criterion=ok', 'metric_build_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s16/evidence/zero-rstar-public.log':
        for token in ('rstar_available=0', 'criterion=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s16/evidence/legacy-bench.log' and 'backend=rtree' not in body:
        errors.append(f'{f} missing backend=rtree')
print('report refs checked: %d files' % len(ref_files))
if errors:
    print('DOC AUDIT FAILED:')
    for e in errors:
        print(' -', e)
    sys.exit(1)
print('DOC AUDIT OK')
PY
RC_DOC=$?
cat "$EV/doc-audit.log"

echo "=== clang-format (repo-wide) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
echo "format_lines=$(wc -l < "$EV/format-check.log")"

echo "=== fetch script verify-only ==="
bash scripts/fetch_geonames_global.sh --verify-only > "$EV/fetch-geonames-verify.log" 2>&1
RC_FETCH=$?
echo "fetch_verify_rc=$RC_FETCH"
cat "$EV/fetch-geonames-verify.log"

echo "=== fresh public benchmark (SpatialIndex=ON, degree+metric) ==="
if [ -x build/s16-rstar/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s16-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public.log" 2>&1
  RC_BENCH_ON=$?
  echo "rstar_bench_rc=$RC_BENCH_ON"
  grep -E '^dataset=|^backend=|^rstar_available=|^parity=|^criterion=|_speedup=|^build_slowdown=|^rstar_build_ms=|^metric_rstar_build_ms=|^metric_parity=|^metric_criterion=' "$EV/verify-rstar-public.log" | head -40
else
  echo "missing build/s16-rstar/benchmarks/bench_spatial_index_dataset"
  RC_BENCH_ON=99
fi

echo "=== fresh zero-dependency benchmark ==="
if [ -x build/s16-zero-bench/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s16-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-rstar-public.log" 2>&1
  RC_BENCH_ZERO=$?
  echo "zero_bench_rc=$RC_BENCH_ZERO"
  grep -E '^dataset=|^backend=|^rstar_available=|^parity=|^criterion=|^metric_parity=|^metric_criterion=' "$EV/verify-zero-rstar-public.log"
else
  echo "missing build/s16-zero-bench/benchmarks/bench_spatial_index_dataset"
  RC_BENCH_ZERO=99
fi

{
  echo "self_test=$RC_SELF"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "fetch_verify=$RC_FETCH"
  echo "rstar_bench=$RC_BENCH_ON"
  echo "zero_rstar_bench=$RC_BENCH_ZERO"
} | tee "$EV/verify-summary.txt"

if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0