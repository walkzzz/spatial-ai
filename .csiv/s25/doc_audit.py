import json
import pathlib
import re
import subprocess
import sys


def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


errors = []
EV = '.csiv/s25/evidence'
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S25 复核' not in roadmap:
    errors.append('roadmap missing S25 baseline heading')
if '170 项' not in roadmap or '零依赖 159' not in roadmap:
    errors.append('roadmap missing 170/159 test counts')
if 'D4–D27' not in roadmap or '§8–§29' not in roadmap or 'S1–S25' not in roadmap:
    errors.append('roadmap missing S25 dependency/D/range tokens')
for stale in ('S24 复核', 'S23 复核', 'S22 复核', 'S21 复核', 'S20 复核', 'S19 复核', 'S18 复核',
              'S17 复核', 'S16 复核', 'S15 复核', 'S14 复核', '167 项', '165 项', '149 项',
              '145 项', '141 项', '零依赖 156', '零依赖 154', '零依赖 148', '零依赖 143',
              '零依赖 138', '零依赖 134', '零依赖 130'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if 'S25，2026-12-27' not in testing:
    errors.append('testing-system missing S25 current position')
if '170 项' not in testing or '零依赖 159' not in testing:
    errors.append('testing-system missing 170/159 counts')
for token in ('airports=86611 accepted=86611 skipped=0',
              'postgis_persistent_built_rows=86611',
              'postgis_geography_persistent_parity=ok',
              'postgis_geography_spheroid_persistent_parity=ok',
              'postgis_pool_temp_isolation_ok=ok',
              'postgis_pool_criterion=ok', 'overall_criterion=ok'):
    if token not in testing:
        errors.append('testing-system missing S25 benchmark token: ' + token)
if 'S24，2026-12-27' in testing:
    errors.append('testing-system still has S24 current position')
for path, pat, name in [
    ('docs/decisions.md', r'^## D27 — OurAirports 第二公开数据集 PostGIS 后端对照基准（S25，2026-12-27）', 'D27'),
    ('docs/sprints.md', r'^### S25（2026-12-27，S25-OURAIRPORTS-POSTGIS-BACKENDS）', 'S25 section'),
    ('docs/environment-matrix.md', r'^## 29\. S25 实测结果：OurAirports PostGIS 后端对照基准（2026-12-27）', 'environment-matrix section 29'),
    ('docs/s25-ourairports-postgis-backends-report.md', r'^# S25 执行报告 — OurAirports 第二公开数据集 PostGIS 后端对照基准', 'S25 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S25', 'process overview S25 evolution'),
    ('docs/design-development-process-overview.md', r'^### 4\.27 S25 — OurAirports PostGIS 后端对照基准', 'process overview 4.27'),
    ('docs/build.md', r'^## OurAirports PostGIS backends and lifecycle checks \(S25\)', 'build.md S25 section'),
    ('docs/modules.md', r'postgis_persistent_built_rows=86611', 'modules.md S25 API/benchmark mention'),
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
    if 's25-ourairports-postgis-backends-report.md' not in body:
        errors.append(f'{f} missing s25 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
for f in ('README.md', 'docs/README.zh-CN.md'):
    body = text(f)
    if 'S0–S25' not in body:
        errors.append(f'{f} missing S0–S25 token')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s25-ourairports-postgis-backends-report.md',
           'benchmarks/bench_spatial_index_airports.cpp',
           'docs/s24-ourairports-second-dataset-report.md',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if 'S25 附加' not in sp.get('criterion', '') or 'postgis_geography_spheroid_persistent_parity' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S25 criterion')
if 'S25 OurAirports PostGIS' not in sp.get('target', '') or 'S25 在 OurAirports' not in sp.get('level_rationale', ''):
    errors.append('ISpatialIndex ledger target/rationale missing S25 evidence')
if 'S25 OurAirports PostGIS' not in sp.get('measured', '') or 'postgis_persistent_built_rows=86611' not in sp.get('measured', ''):
    errors.append('ISpatialIndex ledger missing S25 measured evidence')
if 'D27 revisit trigger' not in sp.get('next_action', ''):
    errors.append('ISpatialIndex ledger next_action missing D27 revisit trigger')
if led.get('sprint') != 'S25-OURAIRPORTS-POSTGIS-BACKENDS':
    errors.append('ledger sprint is not S25-OURAIRPORTS-POSTGIS-BACKENDS')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
index_header = text('modules/gis/include/spatialai/gis/index.hpp')
for token in ('RStarTree', 'RStarTreeBulkLoad', 'PostGISGeographyPersistent',
              'PostGISGeographySpheroidPersistent', 'PostGISPersistent',
              'IPostGISPersistentIndex', 'make_spatial_index',
              'PostGISConnectionPoolStats'):
    if token not in index_header:
        errors.append('index.hpp missing token: ' + token)
ci_yml = text('.github/workflows/ci.yml')
for token in ('fetch_ourairports_global.sh', 'bench_spatial_index_airports',
              'ourairports-benchmark.txt', 'airports=86611 accepted=86611 skipped=0',
              'postgis_persistent_built_rows=86611',
              'postgis_geography_persistent_reopen_count_ok=ok',
              'postgis_geography_spheroid_persistent_criterion=ok',
              'reference_backend=bruteforce_wgs84_vincenty',
              'postgis_pool_temp_isolation_ok=ok', 'postgis_pool_criterion=ok',
              'overall_criterion=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S25 token: ' + token)
for token in ("grep -qx 'postgis_persistent_parity=ok'", "grep -qx 'postgis_pool_criterion=ok'",
              "grep -qx 'postgis_criterion=ok'"):
    if token not in ci_yml:
        errors.append('ci.yml missing token check: ' + token)
for f, expected in [
    (f'{EV}/s25-postgis-tests.log', '170 test(s), 0 failure(s)'),
    (f'{EV}/s25-zero-bench-tests.log', '159 test(s), 0 failure(s)'),
    (f'{EV}/s25-clang-tests.log', '159 test(s), 0 failure(s)'),
    (f'{EV}/s25-asan-tests.log', '159 test(s), 0 failure(s)'),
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
        for t in ('ourairports_parser_reads_quoted_rows',
                  'ourairports_parser_skips_malformed_rows_and_rejects_bad_schema',
                  'ourairports_loader_reads_fixture_and_reports_missing'):
            if f'[PASS] {t}' not in body:
                errors.append(f'{f} missing [PASS] {t}')
        if 'LeakSanitizer' in body or 'AddressSanitizer' in body:
            errors.append(f'{f} contains sanitizer error output')
for mode, log in (('postgis', f'{EV}/ourairports-public.log'),
                  ('zero', f'{EV}/zero-ourairports-public.log')):
    p = pathlib.Path(log)
    if not p.exists():
        errors.append('missing benchmark log: ' + log)
        continue
    r = subprocess.run([sys.executable, '.csiv/s25/check_tokens.py', '--mode', mode, '--log', log],
                       cwd='.', text=True, capture_output=True)
    print('check_tokens %s rc=%d %s' % (mode, r.returncode, r.stdout.strip().splitlines()[0] if r.stdout else ''))
    if r.returncode != 0:
        errors.append('check_tokens failed for %s: %s' % (log, r.stdout.replace('\n', ' | ')))
for f in [
    f'{EV}/rstar-bulk-regression-postgis.log', f'{EV}/rstar-bulk-regression-zero.log',
    f'{EV}/rstar-regression-postgis.log', f'{EV}/s22-geo-persist-regression.log',
]:
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing benchmark log: ' + f)
        continue
    body = p.read_text(encoding='utf-8')
    print('%s: %s' % (f, 'ok' if 'parity=ok' in body else 'BAD'))
    for token in ('parity=ok', 'criterion=ok'):
        if token not in body:
            errors.append(f'{f} missing {token}')
    if f.endswith('s22-geo-persist-regression.log'):
        for token in ('geography_persistent_available=1',
                      'geography_spheroid_persistent_available=1',
                      'sphere_parity=ok', 'spheroid_parity=ok', 'reopen_count_ok=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
for f in (f'{EV}/red-tokens-postgis.log', f'{EV}/red-tokens-zero.log'):
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing RED token log: ' + f)
    else:
        body = p.read_text(encoding='utf-8')
        if 'missing=' not in body or 'missing=0' in body:
            errors.append(f'{f} does not record missing target tokens')
for token in ('libspatialindex-dev', '1.9.3-3build1', 'OurAirports', '6dfdbfb11daf271248891a6f43faa57bbe4d512d',
              'ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a', '86611',
              'postgis_persistent_built_rows=86611', 'postgis_pool_criterion=ok'):
    if token not in text('docs/environment-matrix.md'):
        errors.append('environment-matrix.md missing S25 token: ' + token)
for token in ('S25', 'OurAirports', 'postgis_persistent', 'postgis_geography_persistent',
              'postgis_pool', 'D27'):
    if token not in text('docs/design-development-process-overview.md'):
        errors.append('process overview missing S25 token: ' + token)
dp = pathlib.Path('.csiv/设计过程.jsonl')
if dp.exists():
    phases = set()
    for line in dp.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if obj.get('task_id') == 'S25-OURAIRPORTS-POSTGIS-BACKENDS':
            phases.add(obj.get('phase'))
    for phase in ('SPECIFY', 'PLAN', 'GREEN', 'VERIFY', 'RETRO'):
        if phase not in phases:
            errors.append('design process ledger missing S25 phase: ' + phase)
else:
    errors.append('missing .csiv/设计过程.jsonl')
fmt = pathlib.Path(f'{EV}/format-check.log')
if not fmt.exists() or fmt.read_text(encoding='utf-8').strip():
    errors.append('format-check.log missing or non-empty')
print('report refs checked: %d files' % len(ref_files))
if errors:
    print('DOC AUDIT FAILED:')
    for e in errors:
        print(' -', e)
    sys.exit(1)
print('DOC AUDIT OK')