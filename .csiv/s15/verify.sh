#!/usr/bin/env bash
# S15 VERIFY: zero-dependency ci preset + 125 tests, enforced gate report, value dashboard check,
# doc audit, repo-wide clang-format, pinned dataset verify, fresh public/zero-dep benchmark runs.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s15/evidence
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
r = json.loads(pathlib.Path('.csiv/s15/evidence/quality-report.json').read_text(encoding='utf-8'))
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
if 'S15 复核' not in roadmap:
    errors.append('roadmap missing S15 baseline heading')
if '136 项' not in roadmap or '零依赖 125' not in roadmap:
    errors.append('roadmap missing 136/125 test counts')
for stale in ('S14 复核', 'S13 复核', '134 项', '零依赖 123'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if '134 项' in testing or '零依赖 123' in testing:
    errors.append('testing-system has stale 134/123 counts')
for path, pat, name in [
    ('docs/decisions.md', r'^## D17', 'D17'),
    ('docs/sprints.md', r'^### S15', 'S15 section'),
    ('docs/environment-matrix.md', r'^## 19\. S15', 'environment-matrix section 19'),
]:
    if not re.search(pat, text(path), re.M):
        errors.append(f'{path} missing {name}')
ref_files = [
    'README.md', 'docs/README.zh-CN.md', 'docs/roadmap.md', 'docs/sprints.md',
    'docs/decisions.md', 'docs/environment-matrix.md', 'docs/value-ledger.json',
    'docs/value-dashboard.md',
]
for f in ref_files:
    if 's15-rstar-l2-report.md' not in text(f):
        errors.append(f'{f} missing s15 report link')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
if 'docs/s15-rstar-l2-report.md' not in sp['evidence']:
    errors.append('ISpatialIndex ledger missing s15 report evidence')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if led.get('sprint') != 'S15-RSTAR-L2-PUBLIC':
    errors.append('ledger sprint is not S15-RSTAR-L2-PUBLIC')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
if not re.search(r'RStarTree', header) or not re.search(r'rstar', header):
    errors.append('index.hpp missing RStarTree docs')
for f in [
    '.csiv/s15/evidence/s15-rstar-tests.log',
    '.csiv/s15/evidence/s15-gtsam-tests.log',
    '.csiv/s15/evidence/s15-zero-bench-tests.log',
    '.csiv/s15/evidence/s15-clang-tests.log',
    '.csiv/s15/evidence/s15-asan-tests.log',
]:
    p = pathlib.Path(f)
    print('%s: %s' % (f, p.read_text(encoding='utf-8').strip().splitlines()[-1] if p.exists() else 'MISSING'))
    if not p.exists():
        errors.append('missing test log: ' + f)
for f in [
    '.csiv/s15/evidence/rstar-public.log',
    '.csiv/s15/evidence/zero-rstar-public.log',
    '.csiv/s15/evidence/legacy-bench.log',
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

echo "=== fresh public benchmark (SpatialIndex=ON) ==="
if [ -x build/s15-rstar/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s15-rstar/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public.log" 2>&1
  RC_BENCH_ON=$?
  echo "rstar_bench_rc=$RC_BENCH_ON"
  grep -E '^dataset=|^backend=|^rstar_available=|^parity=|^criterion=|_speedup=|^build_slowdown=' "$EV/verify-rstar-public.log" | head -30
else
  echo "missing build/s15-rstar/benchmarks/bench_spatial_index_dataset"
  RC_BENCH_ON=99
fi

echo "=== fresh zero-dependency benchmark ==="
if [ -x build/s15-zero-bench/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s15-zero-bench/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-rstar-public.log" 2>&1
  RC_BENCH_ZERO=$?
  echo "zero_bench_rc=$RC_BENCH_ZERO"
  grep -E '^dataset=|^backend=|^rstar_available=|^parity=|^criterion=' "$EV/verify-zero-rstar-public.log"
else
  echo "missing build/s15-zero-bench/benchmarks/bench_spatial_index_dataset"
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

# exit non-zero if any chain step failed
grep -q '=0$' "$EV/verify-summary.txt" || true
if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0