#!/usr/bin/env bash
# S17 VERIFY: PostGIS environment + zero-dependency ci preset (130 tests) + PostGIS full build
# (141 tests, DSN set) + enforced gate report + value dashboard check + doc audit + repo-wide
# clang-format + pinned dataset verify + fresh PostGIS/zero/S16 public benchmark runs.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s17/evidence
mkdir -p "$EV"
DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
export SPATIALAI_POSTGIS_DSN="$DSN"

# The WSL PostgreSQL cluster may have been stopped when the previous WSL session ended.
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  sudo -n pg_ctlcluster 16 main start >/dev/null 2>&1 || true
  if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
    (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s17/setup-postgis.sh) >/dev/null 2>&1 || true
  fi
  for _ in $(seq 1 20); do
    pg_isready -h 127.0.0.1 -p 5432 -q && break
    sleep 1
  done
fi
echo "=== postgres ==="
pg_isready -h 127.0.0.1 -p 5432
RC_PGREADY=$?

echo "=== quality self-test ==="
python3 scripts/quality_metrics.py --self-test > "$EV/self-test.log" 2>&1
RC_SELF=$?
echo "self_test_rc=$RC_SELF"
tail -1 "$EV/self-test.log"

echo "=== ci configure (zero-dependency, PostGIS OFF) ==="
cmake --preset ci \
  -DSPATIALAI_BUILD_BENCHMARKS=OFF \
  -DSPATIALAI_WITH_POSTGIS=OFF \
  -DSPATIALAI_WITH_CERES=OFF \
  -DSPATIALAI_WITH_GTSAM=OFF \
  -DSPATIALAI_WITH_SPATIALINDEX=OFF \
  -DSPATIALAI_WITH_OPENCV=OFF \
  -DSPATIALAI_WITH_OPEN3D=OFF \
  -DSPATIALAI_WITH_H3=OFF > "$EV/ci-configure.log" 2>&1
RC_CFG=$?
echo "configure_rc=$RC_CFG"
grep -E "Optional deps|H3=|SpatialIndex=|PostGIS=" "$EV/ci-configure.log" | tail -1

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

echo "=== PostGIS full build tests (DSN set, 141) ==="
if [ -x build/s17-postgis/tests/spatialai_tests ]; then
  ./build/s17-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] postgis_|^\[FAIL\] postgis_" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s17-postgis/tests/spatialai_tests"
  RC_PG_TESTS=99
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
r = json.loads(pathlib.Path('.csiv/s17/evidence/quality-report.json').read_text(encoding='utf-8'))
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
if 'S17 复核' not in roadmap:
    errors.append('roadmap missing S17 baseline heading')
if '141 项' not in roadmap or '零依赖 130' not in roadmap:
    errors.append('roadmap missing 141/130 test counts')
for stale in ('S16 复核', 'S15 复核', 'S14 复核', 'S13 复核', '137 项', '零依赖 126'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
for stale in ('137 项', '零依赖 126', 'S16，2026-12-26'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
if 'S17，2026-12-26' not in testing:
    errors.append('testing-system missing S17 M3+ current position')
for path, pat, name in [
    ('docs/decisions.md', r'^## D19', 'D19'),
    ('docs/sprints.md', r'^### S17', 'S17 section'),
    ('docs/environment-matrix.md', r'^## 21\. S17', 'environment-matrix section 21'),
    ('docs/s17-postgis-backend-report.md', r'^# S17 执行报告', 'S17 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S17', 'process overview S17 evolution'),
    ('docs/build.md', r'^## PostGIS spatial index backend', 'build.md PostGIS section'),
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
    if 's17-postgis-backend-report.md' not in body:
        errors.append(f'{f} missing s17 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s17-postgis-backend-report.md', 'benchmarks/bench_spatial_index_postgis.cpp',
           'scripts/setup_postgis_test_db.sh', 'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if 'PostGIS 客户端未接' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims PostGIS not wired')
if 'S17 附加' not in sp.get('criterion', '') or 'postgis_available=1' not in sp.get('criterion', '') \
        or 'PostGIS' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S17 PostGIS criterion')
if sp.get('sprint') == 'S16-RSTAR-ADAPTIVE-BUILD':
    errors.append('ISpatialIndex ledger still pinned to S16 sprint')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if led.get('sprint') != 'S17-POSTGIS-BACKEND':
    errors.append('ledger sprint is not S17-POSTGIS-BACKEND')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
if 'virtual void build()' not in header:
    errors.append('index.hpp missing ISpatialIndex::build()')
if 'PostGIS' not in header or 'make_postgis_spatial_index' not in header:
    errors.append('index.hpp missing PostGIS API')
for f in [
    '.csiv/s17/evidence/s17-postgis-tests.log',
    '.csiv/s17/evidence/s17-zero-bench-tests.log',
    '.csiv/s17/evidence/s17-clang-tests.log',
    '.csiv/s17/evidence/s17-asan-tests.log',
]:
    p = pathlib.Path(f)
    line = p.read_text(encoding='utf-8').strip().splitlines()[-1] if p.exists() else 'MISSING'
    print('%s: %s' % (f, line))
    if not p.exists():
        errors.append('missing test log: ' + f)
    elif f.endswith('s17-postgis-tests.log') and '141 test(s), 0 failure(s)' not in line:
        errors.append(f'{f} expected 141/0, got: {line}')
    elif not f.endswith('s17-postgis-tests.log') and '130 test(s), 0 failure(s)' not in line:
        errors.append(f'{f} expected 130/0, got: {line}')
for f in [
    '.csiv/s17/evidence/postgis-public.log',
    '.csiv/s17/evidence/zero-postgis-public.log',
    '.csiv/s17/evidence/rstar-public-postgis.log',
    '.csiv/s17/evidence/rstar-public-regression.log',
    '.csiv/s17/evidence/legacy-bench.log',
]:
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing benchmark log: ' + f)
        continue
    body = p.read_text(encoding='utf-8')
    print('%s: parity=%s criterion=%s' % (
        f, 'ok' if 'parity=ok' in body else 'BAD',
        ('ok' if 'criterion=ok' in body else 'BAD') if 'legacy' not in f else 'n/a'))
    if 'parity=ok' not in body:
        errors.append(f'{f} parity not ok')
    if f == '.csiv/s17/evidence/postgis-public.log':
        for token in ('postgis_dsn=configured', 'postgis_available=1', 'postgis_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s17/evidence/zero-postgis-public.log':
        for token in ('postgis_dsn=none', 'postgis_available=0', 'postgis_expected=0',
                      'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s17/evidence/rstar-public-postgis.log':
        for token in ('rstar_available=1', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s17/evidence/rstar-public-regression.log':
        for token in ('rstar_available=0', 'parity=ok', 'criterion=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s17/evidence/legacy-bench.log' and 'backend=rtree' not in body:
        errors.append(f'{f} missing backend=rtree')
red = pathlib.Path('.csiv/s17/evidence/red-build.log')
if not red.exists() or 'PostGIS' not in red.read_text(encoding='utf-8'):
    errors.append('missing RED build evidence with PostGIS compile error')
env = pathlib.Path('.csiv/s17/evidence/env-versions.log')
env_body = env.read_text(encoding='utf-8') if env.exists() else ''
for token in ('online', 'postgresql-16 16.16', 'postgis 3.4.2', 'libpq-dev 16.16',
              '3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1'):
    if token not in env_body:
        errors.append('env-versions.log missing: ' + token)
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

echo "=== fresh PostGIS public benchmark (DSN set) ==="
if [ -x build/s17-postgis/benchmarks/bench_spatial_index_postgis ]; then
  ./build/s17-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 > "$EV/verify-postgis-public.log" 2>&1
  RC_PG_BENCH=$?
  echo "postgis_bench_rc=$RC_PG_BENCH"
  grep -E '^dataset=|^flat_backend=|^postgis_backend=|^postgis_dsn=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-postgis-public.log"
else
  echo "missing build/s17-postgis/benchmarks/bench_spatial_index_postgis"
  RC_PG_BENCH=99
fi

echo "=== fresh zero-dependency PostGIS benchmark (no DSN) ==="
if [ -x build/s17-zero-bench/benchmarks/bench_spatial_index_postgis ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s17-zero-bench/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-postgis-public.log" 2>&1
  RC_ZERO_BENCH=$?
  echo "zero_postgis_bench_rc=$RC_ZERO_BENCH"
  grep -E '^dataset=|^postgis_dsn=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-postgis-public.log"
else
  echo "missing build/s17-zero-bench/benchmarks/bench_spatial_index_postgis"
  RC_ZERO_BENCH=99
fi

echo "=== fresh S16 public regression (SpatialIndex=ON) ==="
if [ -x build/s17-postgis/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s17-postgis/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public-postgis.log" 2>&1
  RC_RSTAR_BENCH=$?
  echo "rstar_regression_bench_rc=$RC_RSTAR_BENCH"
  grep -E '^dataset=|^rstar_available=|^parity=|^criterion=|_speedup=|^rstar_build_ms=|^metric_rstar_build_ms=|^metric_parity=|^metric_criterion=' "$EV/verify-rstar-public-postgis.log" | head -30
else
  echo "missing build/s17-postgis/benchmarks/bench_spatial_index_dataset"
  RC_RSTAR_BENCH=99
fi

{
  echo "self_test=$RC_SELF"
  echo "postgres_ready=$RC_PGREADY"
  echo "configure=$RC_CFG"
  echo "build=$RC_BUILD"
  echo "ctest=$RC_CTEST"
  echo "tests=$RC_TESTS"
  echo "postgis_tests=$RC_PG_TESTS"
  echo "quality_report=$RC_QUALITY"
  echo "gate_summary=$RC_GSUM"
  echo "value_dashboard_check=$RC_DASHCHK"
  echo "doc_audit=$RC_DOC"
  echo "format=$RC_FORMAT"
  echo "fetch_verify=$RC_FETCH"
  echo "postgis_bench=$RC_PG_BENCH"
  echo "zero_postgis_bench=$RC_ZERO_BENCH"
  echo "rstar_regression_bench=$RC_RSTAR_BENCH"
} | tee "$EV/verify-summary.txt"

if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0