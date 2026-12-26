#!/usr/bin/env bash
# S19 VERIFY: zero-dependency ci preset (138 tests) + PostGIS full build (149 tests, DSN set)
# + enforced gate report + value dashboard check + doc audit + repo-wide clang-format
# + pinned dataset verify + fresh spheroid/spherical/planar/S16/legacy public benchmark runs.
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"
export TMPDIR="$HOME/tmp"
EV=.csiv/s19/evidence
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

echo "=== PostGIS full build tests (DSN set, 149) ==="
if [ -x build/s19-postgis/tests/spatialai_tests ]; then
  ./build/s19-postgis/tests/spatialai_tests > "$EV/verify-postgis-tests.log" 2>&1
  RC_PG_TESTS=$?
  echo "postgis_tests_rc=$RC_PG_TESTS"
  tail -1 "$EV/verify-postgis-tests.log"
  grep -E "^\[PASS\] postgis_geography_spheroid_|^\[FAIL\] postgis_geography_spheroid_" "$EV/verify-postgis-tests.log" || true
else
  echo "missing build/s19-postgis/tests/spatialai_tests"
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
r = json.loads(pathlib.Path('.csiv/s19/evidence/quality-report.json').read_text(encoding='utf-8'))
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
if 'S19 复核' not in roadmap:
    errors.append('roadmap missing S19 baseline heading')
if '149 项' not in roadmap or '零依赖 138' not in roadmap:
    errors.append('roadmap missing 149/138 test counts')
for stale in ('S18 复核', 'S17 复核', 'S16 复核', 'S15 复核', 'S14 复核',
              '145 项', '零依赖 134', '141 项', '零依赖 130', '137 项', '零依赖 126'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
for stale in ('145 项', '零依赖 134', '141 项', '零依赖 130', '137 项', '零依赖 126',
              'S18，2026-12-26'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
if 'S19，2026-12-26' not in testing:
    errors.append('testing-system missing S19 M3+ current position')
if '149 项' not in testing or '零依赖 138' not in testing:
    errors.append('testing-system missing 149/138 counts')
for path, pat, name in [
    ('docs/decisions.md', r'^## D21', 'D21'),
    ('docs/sprints.md', r'^### S19', 'S19 section'),
    ('docs/environment-matrix.md', r'^## 23\. S19', 'environment-matrix section 23'),
    ('docs/s19-postgis-geography-spheroid-report.md', r'^# S19 执行报告', 'S19 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S19', 'process overview S19 evolution'),
    ('docs/build.md', r'^## PostGIS SRID 4326 geography WGS84 spheroid backend \(S19\)', 'build.md S19 section'),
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
    if 's19-postgis-geography-spheroid-report.md' not in body:
        errors.append(f'{f} missing s19 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s19-postgis-geography-spheroid-report.md', 'benchmarks/bench_spatial_index_postgis_spheroid.cpp',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if '未实现 WGS84 椭球' in sp.get('gap', '') or '固定球面半径 6371008.8 m（use_spheroid=false），未实现' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims WGS84 spheroid not implemented')
if 'S19 附加' not in sp.get('criterion', '') or 'postgis_geography_spheroid_available=1' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S19 spheroid criterion')
if sp.get('sprint') == 'S18-POSTGIS-GEOGRAPHY':
    errors.append('ISpatialIndex ledger still pinned to S18 sprint')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if led.get('sprint') != 'S19-POSTGIS-GEOGRAPHY-SPHEROID':
    errors.append('ledger sprint is not S19-POSTGIS-GEOGRAPHY-SPHEROID')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
if 'virtual void build()' not in header:
    errors.append('index.hpp missing ISpatialIndex::build()')
if 'PostGISGeographySpheroid' not in header or 'make_postgis_geography_spheroid_spatial_index' not in header:
    errors.append('index.hpp missing PostGISGeographySpheroid API')
if 'PostGISGeography' not in header or 'make_postgis_geography_spatial_index' not in header:
    errors.append('index.hpp missing S18 PostGISGeography API')
if 'make_postgis_spatial_index' not in header:
    errors.append('index.hpp missing planar PostGIS API')
for f, expected in [
    ('.csiv/s19/evidence/s19-postgis-tests.log', '149 test(s), 0 failure(s)'),
    ('.csiv/s19/evidence/s19-zero-bench-tests.log', '138 test(s), 0 failure(s)'),
    ('.csiv/s19/evidence/s19-clang-tests.log', '138 test(s), 0 failure(s)'),
    ('.csiv/s19/evidence/s19-asan-tests.log', '138 test(s), 0 failure(s)'),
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
        for t in ('postgis_geography_spheroid_backend_selection', 'postgis_geography_spheroid_matches_reference',
                  'postgis_geography_spheroid_metric_semantics', 'postgis_geography_spheroid_invalid_inputs'):
            if f'[PASS] {t}' not in body:
                errors.append(f'{f} missing [PASS] {t}')
for f in [
    '.csiv/s19/evidence/spheroid-public.log',
    '.csiv/s19/evidence/zero-spheroid-public.log',
    '.csiv/s19/evidence/geography-public.log',
    '.csiv/s19/evidence/zero-geography-public.log',
    '.csiv/s19/evidence/postgis-public.log',
    '.csiv/s19/evidence/zero-postgis-public.log',
    '.csiv/s19/evidence/rstar-public-postgis.log',
    '.csiv/s19/evidence/rstar-regression.log',
    '.csiv/s19/evidence/legacy-bench.log',
    '.csiv/s19/evidence/legacy-zero.log',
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
    if f == '.csiv/s19/evidence/spheroid-public.log':
        for token in ('postgis_dsn=configured', 'reference_backend=bruteforce_wgs84_vincenty',
                      'postgis_geography_spheroid_available=1', 'postgis_geography_spheroid_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/zero-spheroid-public.log':
        for token in ('postgis_dsn=none', 'postgis_geography_spheroid_available=0',
                      'postgis_geography_spheroid_expected=0', 'parity=ok', 'availability_criterion=ok',
                      'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/geography-public.log':
        for token in ('postgis_geography_available=1', 'postgis_geography_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/zero-geography-public.log':
        for token in ('postgis_geography_available=0', 'postgis_geography_expected=0',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/postgis-public.log':
        for token in ('postgis_available=1', 'postgis_expected=1', 'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/zero-postgis-public.log':
        for token in ('postgis_available=0', 'postgis_expected=0', 'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/rstar-public-postgis.log':
        for token in ('rstar_available=1', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/rstar-regression.log':
        for token in ('rstar_available=0', 'parity=ok', 'criterion=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == '.csiv/s19/evidence/legacy-bench.log':
        for token in ('backend=rtree', 'parity=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
red = pathlib.Path('.csiv/s19/evidence/red-build.log')
red_body = red.read_text(encoding='utf-8') if red.exists() else ''
if 'PostGISGeographySpheroid' not in red_body or 'make_postgis_geography_spheroid_spatial_index' not in red_body:
    errors.append('missing RED build evidence with PostGISGeographySpheroid compile error')
env = pathlib.Path('.csiv/s19/evidence/env-versions.log')
env_body = env.read_text(encoding='utf-8') if env.exists() else ''
for token in ('accepting connections', 'postgresql-16 16.16', 'postgis 3.4.2', 'libpq-dev 16.16',
              '3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1'):
    if token not in env_body:
        errors.append('env-versions.log missing: ' + token)
probe = pathlib.Path('.csiv/s19/evidence/env-versions.log')
probe_body = probe.read_text(encoding='utf-8') if probe.exists() else ''
for token in ('111195.07973463', '111319.49079327', '110574.3885578', '55799.47039326',
              '27798.703777411058'):
    if token not in probe_body:
        errors.append('env-versions.log missing semantic probe: ' + token)
explain = pathlib.Path('.csiv/s19/evidence/env-explain.log')
explain_body = explain.read_text(encoding='utf-8') if explain.exists() else ''
if '_st_expand' not in explain_body:
    errors.append('env-explain.log missing GiST _st_expand evidence')
fmt = pathlib.Path('.csiv/s19/evidence/format-check.log')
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

echo "=== fresh PostGIS geography spheroid public benchmark (DSN set) ==="
if [ -x build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid ]; then
  ./build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100 > "$EV/verify-spheroid-public.log" 2>&1
  RC_SPHEROID_BENCH=$?
  echo "spheroid_bench_rc=$RC_SPHEROID_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_spheroid_backend=|^postgis_geography_spheroid_available=|^postgis_geography_spheroid_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-spheroid-public.log"
else
  echo "missing build/s19-postgis/benchmarks/bench_spatial_index_postgis_spheroid"
  RC_SPHEROID_BENCH=99
fi

echo "=== fresh zero-dependency spheroid benchmark (no DSN) ==="
if [ -x build/s19-zero-bench/benchmarks/bench_spatial_index_postgis_spheroid ]; then
  env -u SPATIALAI_POSTGIS_DSN ./build/s19-zero-bench/benchmarks/bench_spatial_index_postgis_spheroid benchmarks/data/cities1000.txt 100 > "$EV/verify-zero-spheroid-public.log" 2>&1
  RC_ZERO_SPHEROID_BENCH=$?
  echo "zero_spheroid_bench_rc=$RC_ZERO_SPHEROID_BENCH"
  grep -E '^dataset=|^postgis_geography_spheroid_available=|^postgis_geography_spheroid_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-zero-spheroid-public.log"
else
  echo "missing build/s19-zero-bench/benchmarks/bench_spatial_index_postgis_spheroid"
  RC_ZERO_SPHEROID_BENCH=99
fi

echo "=== fresh S18 spherical geography public regression (DSN set) ==="
if [ -x build/s19-postgis/benchmarks/bench_spatial_index_postgis_geography ]; then
  ./build/s19-postgis/benchmarks/bench_spatial_index_postgis_geography benchmarks/data/cities1000.txt 100 > "$EV/verify-geography-public.log" 2>&1
  RC_GEO_BENCH=$?
  echo "geography_bench_rc=$RC_GEO_BENCH"
  grep -E '^dataset=|^reference_backend=|^postgis_geography_backend=|^postgis_geography_available=|^postgis_geography_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-geography-public.log"
else
  echo "missing build/s19-postgis/benchmarks/bench_spatial_index_postgis_geography"
  RC_GEO_BENCH=99
fi

echo "=== fresh S17 planar PostGIS public benchmark (DSN set) ==="
if [ -x build/s19-postgis/benchmarks/bench_spatial_index_postgis ]; then
  ./build/s19-postgis/benchmarks/bench_spatial_index_postgis benchmarks/data/cities1000.txt 100 > "$EV/verify-postgis-public.log" 2>&1
  RC_PG_BENCH=$?
  echo "postgis_bench_rc=$RC_PG_BENCH"
  grep -E '^dataset=|^postgis_available=|^postgis_expected=|^parity=|^availability_criterion=|^criterion=' "$EV/verify-postgis-public.log"
else
  echo "missing build/s19-postgis/benchmarks/bench_spatial_index_postgis"
  RC_PG_BENCH=99
fi

echo "=== fresh S16 RStarTree public regression (SpatialIndex=ON) ==="
if [ -x build/s19-postgis/benchmarks/bench_spatial_index_dataset ]; then
  ./build/s19-postgis/benchmarks/bench_spatial_index_dataset benchmarks/data/cities1000.txt 100 > "$EV/verify-rstar-public-postgis.log" 2>&1
  RC_RSTAR_BENCH=$?
  echo "rstar_regression_bench_rc=$RC_RSTAR_BENCH"
  grep -E '^dataset=|^rstar_available=|^parity=|^criterion=|metric_parity=|metric_criterion=' "$EV/verify-rstar-public-postgis.log" | head -20
else
  echo "missing build/s19-postgis/benchmarks/bench_spatial_index_dataset"
  RC_RSTAR_BENCH=99
fi

echo "=== fresh legacy synthetic benchmark (PostGIS build, Auto/RTree) ==="
if [ -x build/s19-postgis/benchmarks/bench_spatial_index ]; then
  ./build/s19-postgis/benchmarks/bench_spatial_index > "$EV/verify-legacy-bench.log" 2>&1
  RC_LEGACY=$?
  echo "legacy_bench_rc=$RC_LEGACY"
  grep -E '^backend=|^parity=' "$EV/verify-legacy-bench.log" | head -10
else
  echo "missing build/s19-postgis/benchmarks/bench_spatial_index"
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
  echo "spheroid_bench=$RC_SPHEROID_BENCH"
  echo "zero_spheroid_bench=$RC_ZERO_SPHEROID_BENCH"
  echo "geography_bench=$RC_GEO_BENCH"
  echo "postgis_bench=$RC_PG_BENCH"
  echo "rstar_regression_bench=$RC_RSTAR_BENCH"
  echo "legacy_bench=$RC_LEGACY"
} | tee "$EV/verify-summary.txt"

if grep -vq '=0$' "$EV/verify-summary.txt"; then exit 1; fi
exit 0