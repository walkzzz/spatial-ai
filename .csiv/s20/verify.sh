#!/usr/bin/env bash
# S20 VERIFY: zero-dependency ci preset (143 tests) + PostGIS full build (154 tests, DSN set)
# + enforced gate report + value dashboard check + repo-wide clang-format + doc audit
# + pinned dataset verify + fresh persistent/zero-persistent/spheroid/geography/planar/S16/legacy benchmark runs.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s20/evidence
mkdir -p "$EV"
DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
export SPATIALAI_POSTGIS_DSN="$DSN"

if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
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
    --output-junit "/mnt/d/forWorkbuddy/spatial-ai/$EV/ctest-junit.xml" > "$EV/ci-ctest.log" 2>&1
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

echo "=== PostGIS full build tests (DSN set, 154) ==="
if [ -x build/s20-postgis/tests/spatialai_tests ]; then
  ./build/s20-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] postgis_persistent_|^\[FAIL\] postgis_persistent_" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s20-postgis/tests/spatialai_tests"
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
r = json.loads(pathlib.Path('.csiv/s20/evidence/quality-report.json').read_text(encoding='utf-8'))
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

echo "=== clang-format (repo-wide, pre-audit) ==="
files=$(find modules apps examples tests benchmarks \
  -type f \( -name '*.hpp' -o -name '*.h' -o -name '*.cpp' -o -name '*.cc' \))
clang-format --dry-run --Werror $files > "$EV/format-check.log" 2>&1
RC_FORMAT=$?
echo "format_lines=$(wc -l < "$EV/format-check.log")"

echo "=== doc audit ==="
python3 - <<'PY' > "$EV/doc-audit.log" 2>&1
import json, pathlib, re, sys

def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')

errors = []
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S20 复核' not in roadmap:
    errors.append('roadmap missing S20 baseline heading')
if '154 项' not in roadmap or '零依赖 143' not in roadmap:
    errors.append('roadmap missing 154/143 test counts')
for stale in ('S19 复核', 'S18 复核', 'S17 复核', 'S16 复核', 'S15 复核', 'S14 复核',
              '149 项', '零依赖 138', '145 项', '零依赖 134', '141 项', '零依赖 130',
              '137 项', '零依赖 126'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
for stale in ('149 项', '零依赖 138', '145 项', '零依赖 134', '141 项', '零依赖 130',
              '137 项', '零依赖 126', 'S19，2026-12-26'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
if 'S20，2026-12-26' not in testing:
    errors.append('testing-system missing S20 M3+ current position')
if '154 项' not in testing or '零依赖 143' not in testing:
    errors.append('testing-system missing 154/143 counts')
for path, pat, name in [
    ('docs/decisions.md', r'^## D22', 'D22'),
    ('docs/sprints.md', r'^### S20', 'S20 section'),
    ('docs/environment-matrix.md', r'^## 24\. S20', 'environment-matrix section 24'),
    ('docs/s20-postgis-persistent-txn-report.md', r'^# S20 执行报告', 'S20 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S20', 'process overview S20 evolution'),
    ('docs/build.md', r'^## PostGIS persistent business-table backend and explicit transactions \(S20\)', 'build.md S20 section'),
]:
    if not re.search(pat, text(path), re.M):
        errors.append(f'{path} missing {name}')
ref_files = [
    'README.md', 'docs/README.zh-CN.md', 'docs/roadmap.md', 'docs/sprints.md',
    'docs/decisions.md', 'docs/environment-matrix.md', 'docs/value-ledger.json',
    'docs/value-dashboard.md', 'CHANGELOG.md', 'docs/design-development-process-overview.md',
    'docs/build.md',
]
for f in ref_files:
    body = text(f)
    if 's20-postgis-persistent-txn-report.md' not in body:
        errors.append(f'{f} missing s20 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s20-postgis-persistent-txn-report.md',
           'benchmarks/bench_spatial_index_postgis_persistent.cpp',
           'modules/gis/include/spatialai/gis/index.hpp',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if '无持久化业务表/连接池/事务 API' in sp.get('gap', '') or '无持久化/连接池/事务 API' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims no persistent table/transaction API')
if 'S20 附加' not in sp.get('criterion', '') or 'postgis_persistent_available=1' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S20 persistent criterion')
if 'PostGISPersistent' not in sp.get('target', ''):
    errors.append('ISpatialIndex ledger target missing S20 PostGISPersistent')
if led.get('sprint') != 'S20-POSTGIS-PERSISTENT-TXN':
    errors.append('ledger sprint is not S20-POSTGIS-PERSISTENT-TXN')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
for token in ('PostGISPersistent', 'IPostGISPersistentIndex', 'make_postgis_persistent_spatial_index',
              'begin_transaction', 'commit_transaction', 'rollback_transaction', 'pending_inserts',
              'drop_table'):
    if token not in header:
        errors.append('index.hpp missing S20 token: ' + token)
for token in ('PostGISGeographySpheroid', 'make_postgis_geography_spheroid_spatial_index',
              'PostGISGeography', 'make_postgis_geography_spatial_index', 'make_postgis_spatial_index',
              'virtual void build()'):
    if token not in header:
        errors.append('index.hpp missing prior token: ' + token)
modules_md = text('docs/modules.md')
if 'PostGISPersistent' not in modules_md or 'IPostGISPersistentIndex' not in modules_md:
    errors.append('modules.md missing S20 persistent API example')
ci_yml = text('.github/workflows/ci.yml')
for token in ('bench_spatial_index_postgis_persistent', 'postgis-persistent-benchmark.txt',
              'postgis_persistent_available=1', 'reopen_count_ok=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S20 token: ' + token)
for f, expected in [
    ('.csiv/s20/evidence/s20-postgis-tests.log', '154 test(s), 0 failure(s)'),
    ('.csiv/s20/evidence/s20-zero-bench-tests.log', '143 test(s), 0 failure(s)'),
    ('.csiv/s20/evidence/s20-clang-tests.log', '143 test(s), 0 failure(s)'),
    ('.csiv/s20/evidence/s20-asan-tests.log', '143 test(s), 0 failure(s)'),
]:
    p = pathlib.Path(f)
    line = p.read_text(encoding='utf-8').strip().splitlines()[-1] if p.exists() else 'MISSING'
    print('%s: %s' % (f, line))
    if not p.exists():
        errors.append('missing test log: ' + f)
    elif expected not in line:
        errors.append(f'{f} expected {expected!r}, got: {line}')
    else:
        body = p.read_text(encoding='utf-8')
        for t in ('postgis_persistent_backend_selection', 'postgis_persistent_matches_reference',
                  'postgis_persistent_survives_reopen', 'postgis_persistent_transactions',
                  'postgis_persistent_invalid_inputs'):
            if f'[PASS] {t}' not in body:
                errors.append(f'{f} missing [PASS] {t}')
for f in [
    '.csiv/s20/evidence/persistent-public.log',
    '.csiv/s20/evidence/zero-persistent-public.log',
    '.csiv/s20/evidence/spheroid-public.log',
    '.csiv/s20/evidence/geography-public.log',
    '.csiv/s20/evidence/postgis-public.log',
    '.csiv/s20/evidence/zero-spheroid-public.log',
    '.csiv/s20/evidence/zero-geography-public.log',
    '.csiv/s20/evidence/zero-postgis-public.log',
    '.csiv/s20/evidence/rstar-public-postgis.log',
    '.csiv/s20/evidence/rstar-regression.log',
    '.csiv/s20/evidence/legacy-bench.log',
    '.csiv/s20/evidence/legacy-zero.log',
]:
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing benchmark log: ' + f)
        continue
    body = p.read_text(encoding='utf-8')
    print('%s: parity=%s criterion=%s' % (
        f, 'ok' if ('parity=ok' in body) else 'BAD',
        ('ok' if 'criterion=ok' in body else 'BAD') if 'legacy' not in f else 'n/a'))
    if 'legacy' not in f and 'parity=ok' not in body:
        errors.append(f'{f} parity not ok')
    if f == '.csiv/s20/evidence/persistent-public.log':
        for token in ('cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured',
                      'persistent_backend=postgis_persistent', 'built_rows=135233', 'reopened_rows=135233',
                      'dropped=1', 'postgis_persistent_available=1', 'postgis_persistent_expected=1',
                      'reopen_count_ok=ok', 'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/zero-persistent-public.log':
        for token in ('postgis_dsn=none', 'postgis_persistent_available=0', 'postgis_persistent_expected=0',
                      'reopen_count_ok=ok', 'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/spheroid-public.log':
        for token in ('postgis_dsn=configured', 'reference_backend=bruteforce_wgs84_vincenty',
                      'postgis_geography_spheroid_available=1', 'postgis_geography_spheroid_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/zero-spheroid-public.log':
        for token in ('postgis_dsn=none', 'postgis_geography_spheroid_available=0',
                      'postgis_geography_spheroid_expected=0', 'parity=ok', 'availability_criterion=ok',
                      'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/geography-public.log':
        for token in ('postgis_geography_available=1', 'postgis_geography_expected=1', 'parity=ok',
                      'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/zero-geography-public.log':
        for token in ('postgis_geography_available=0', 'postgis_geography_expected=0', 'parity=ok',
                      'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/postgis-public.log':
        for token in ('postgis_available=1', 'postgis_expected=1', 'parity=ok', 'availability_criterion=ok',
                      'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/zero-postgis-public.log':
        for token in ('postgis_available=0', 'postgis_expected=0', 'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/rstar-public-postgis.log':
        for token in ('rstar_available=1', 'parity=ok', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/rstar-regression.log':
        for token in ('rstar_available=0', 'parity=ok', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s20/evidence/legacy-bench.log':
        for token in ('backend=flat', 'backend=rtree', 'parity=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
red = pathlib.Path('.csiv/s20/evidence/red-build.log')
red_body = red.read_text(encoding='utf-8') if red.exists() else ''
if 'PostGISPersistent' not in red_body or 'make_postgis_persistent_spatial_index' not in red_body:
    errors.append('missing RED build evidence with PostGISPersistent compile error')
env = pathlib.Path('.csiv/s20/evidence/env-versions.log')
env_body = env.read_text(encoding='utf-8') if env.exists() else ''
for token in ('accepting connections', 'postgresql-16 16.16', 'postgis 3.4.2', 'libpq-dev 16.16',
              '3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1', 's20_persistent_ddl_probe',
              'persisted_rows_after_rollback', 'visible_inside_tx'):
    if token not in env_body:
        errors.append('env-versions.log missing: ' + token)
probe = pathlib.Path('.csiv/s20/evidence/env-probe.log')
probe_body = probe.read_text(encoding='utf-8') if probe.exists() else ''
for token in ('in_tx_rows', 'after_rollback_rows', 'after_commit_rows', 'postgis_version'):
    if token not in probe_body:
        errors.append('env-probe.log missing: ' + token)
explain = pathlib.Path('.csiv/s20/evidence/env-explain.log')
explain_body = explain.read_text(encoding='utf-8') if explain.exists() else ''
for token in ('s20_probe_gist', 'st_expand', 'Bitmap Index Scan', 'Index Scan using s20_probe_gist'):
    if token not in explain_body:
        errors.append('env-explain.log missing: ' + token)
fmt = pathlib.Path('.csiv/s20/evidence/format-check.log')
if not fmt.exists() or fmt.read_text(encoding='utf-8').strip():
    errors.append('format-check.log missing or non-empty')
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

echo "=== fresh S20 PostGISPersistent public benchmark (DSN set) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-persistent-public.log" 2>&1
  RC_PERSISTENT_BENCH=$?
  for token in 'postgis_persistent_available=1' 'postgis_persistent_expected=1' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-persistent-public.log" || RC_PERSISTENT_BENCH=1
  done
  grep -q 'dropped=1' "$EV/verify-persistent-public.log" || RC_PERSISTENT_BENCH=1
  echo "persistent_bench_rc=$RC_PERSISTENT_BENCH"
  grep -E '^dataset=|^flat_backend=|^persistent_backend=|^postgis_persistent_available=|^postgis_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-persistent-public.log"
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index_postgis_persistent"
  RC_PERSISTENT_BENCH=99
fi

echo "=== fresh zero-dependency persistent benchmark (no DSN) ==="
if [ -x build/s20-zero-bench/benchmarks/bench_spatial_index_postgis_persistent ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s20-zero-bench/benchmarks/bench_spatial_index_postgis_persistent benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-persistent-public.log" 2>&1
  RC_ZERO_PERSISTENT_BENCH=$?
  for token in 'postgis_persistent_available=0' 'postgis_persistent_expected=0' 'reopen_count_ok=ok' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-zero-persistent-public.log" || RC_ZERO_PERSISTENT_BENCH=1
  done
  echo "zero_persistent_bench_rc=$RC_ZERO_PERSISTENT_BENCH"
  grep -E '^dataset=|^postgis_persistent_available=|^postgis_persistent_expected=|^reopen_count_ok=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-persistent-public.log"
else
  echo "missing build/s20-zero-bench/benchmarks/bench_spatial_index_postgis_persistent"
  RC_ZERO_PERSISTENT_BENCH=99
fi

echo "=== fresh S19 WGS84 spheroid public regression (DSN set) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index_postgis_spheroid ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100 > "$EV/verify-spheroid-public.log" 2>&1
  RC_SPHEROID_BENCH=$?
  for token in 'postgis_geography_spheroid_available=1' 'postgis_geography_spheroid_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-spheroid-public.log" || RC_SPHEROID_BENCH=1
  done
  echo "spheroid_bench_rc=$RC_SPHEROID_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_spheroid_backend=|^postgis_geography_spheroid_available=|^postgis_geography_spheroid_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-spheroid-public.log"
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index_postgis_spheroid"
  RC_SPHEROID_BENCH=99
fi

echo "=== fresh S18 spherical geography public regression (DSN set) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index_postgis_geography ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100 > "$EV/verify-geography-public.log" 2>&1
  RC_GEO_BENCH=$?
  for token in 'postgis_geography_available=1' 'postgis_geography_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-geography-public.log" || RC_GEO_BENCH=1
  done
  echo "geography_bench_rc=$RC_GEO_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_backend=|^postgis_geography_available=|^postgis_geography_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-geography-public.log"
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index_postgis_geography"
  RC_GEO_BENCH=99
fi

echo "=== fresh S17 planar PostGIS public benchmark (DSN set) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index_postgis ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 > "$EV/verify-postgis-public.log" 2>&1
  RC_PG_BENCH=$?
  for token in 'postgis_available=1' 'postgis_expected=1' 'parity=ok' 'availability_criterion=ok' 'criterion=ok'; do
    grep -qx "$token" "$EV/verify-postgis-public.log" || RC_PG_BENCH=1
  done
  echo "postgis_bench_rc=$RC_PG_BENCH"
  grep -E '^dataset=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-postgis-public.log"
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index_postgis"
  RC_PG_BENCH=99
fi

echo "=== fresh S16 RStarTree public regression (SpatialIndex=ON) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public-postgis.log" 2>&1
  RC_RSTAR_BENCH=$?
  for token in 'rstar_available=1' 'parity=ok' 'criterion=ok' 'metric_parity=ok' 'metric_criterion=ok'; do
    grep -qx "$token" "$EV/verify-rstar-public-postgis.log" || RC_RSTAR_BENCH=1
  done
  echo "rstar_regression_bench_rc=$RC_RSTAR_BENCH"
  grep -E '^dataset=|^rstar_available=|^parity=|^criterion=|metric_parity=|metric_criterion=' "$EV/verify-rstar-public-postgis.log" | head -20
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index_dataset"
  RC_RSTAR_BENCH=99
fi

echo "=== fresh legacy synthetic benchmark (PostGIS build, Auto/RTree) ==="
if [ -x build/s20-postgis/benchmarks/bench_spatial_index ]; then
  ./build/s20-postgis/benchmarks/bench_spatial_index > "$EV/verify-legacy-bench.log" 2>&1
  RC_LEGACY=$?
  for token in 'backend=flat' 'backend=rtree' 'parity=ok'; do
    grep -q "$token" "$EV/verify-legacy-bench.log" || RC_LEGACY=1
  done
  echo "legacy_bench_rc=$RC_LEGACY"
  grep -E '^backend=|^parity=' "$EV/verify-legacy-bench.log" | head -10
else
  echo "missing build/s20-postgis/benchmarks/bench_spatial_index"
  RC_LEGACY=99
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
  echo "persistent_bench=$RC_PERSISTENT_BENCH"
  echo "zero_persistent_bench=$RC_ZERO_PERSISTENT_BENCH"
  echo "spheroid_bench=$RC_SPHEROID_BENCH"
  echo "geography_bench=$RC_GEO_BENCH"
  echo "postgis_bench=$RC_PG_BENCH"
  echo "rstar_regression_bench=$RC_RSTAR_BENCH"
  echo "legacy_bench=$RC_LEGACY"
} | tee "$EV/verify-summary.txt"

if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0