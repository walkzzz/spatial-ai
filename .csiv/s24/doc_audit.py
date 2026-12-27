import json
import pathlib
import re
import sys


def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


errors = []
EV = '.csiv/s24/evidence'
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S24 复核' not in roadmap:
    errors.append('roadmap missing S24 baseline heading')
if '170 项' not in roadmap or '零依赖 159' not in roadmap:
    errors.append('roadmap missing 170/159 test counts')
if 'D4–D26' not in roadmap or '§8–§28' not in roadmap or 'S1–S24' not in roadmap:
    errors.append('roadmap missing S24 dependency/D range tokens')
for stale in ('S23 复核', 'S22 复核', 'S21 复核', 'S20 复核', 'S19 复核', 'S18 复核', 'S17 复核', 'S16 复核',
              'S15 复核', 'S14 复核', '167 项', '165 项', '149 项', '145 项', '141 项',
              '零依赖 156', '零依赖 154', '零依赖 148', '零依赖 143', '零依赖 138', '零依赖 134', '零依赖 130'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if 'S24，2026-12-27' not in testing:
    errors.append('testing-system missing S24 current position')
if '170 项' not in testing or '零依赖 159' not in testing:
    errors.append('testing-system missing 170/159 counts')
for token in ('airports=86611 accepted=86611 skipped=0', 'rstar_bulk_expected=1',
              'postgis_availability_criterion=ok', 'overall_criterion=ok'):
    if token not in testing:
        errors.append('testing-system missing S24 benchmark token: ' + token)
for stale in ('S23，2026-12-27', 'S22，2026-12-27', 'S21，2026-12-26', '167 项', '零依赖 156',
              '165 项', '零依赖 154', '零依赖 148', '零依赖 143', '149 项', '零依赖 138',
              '145 项', '零依赖 134'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
for path, pat, name in [
    ('docs/decisions.md', r'^## D26 — OurAirports 第二公开真实数据集解析器与空间索引基准（S24，2026-12-27）', 'D26'),
    ('docs/sprints.md', r'^### S24（2026-12-27，S24-OURAIRPORTS-SECOND-DATASET）', 'S24 section'),
    ('docs/environment-matrix.md', r'^## 28\. S24 实测结果：OurAirports 第二公开真实数据集解析器与空间索引基准（2026-12-27）', 'environment-matrix section 28'),
    ('docs/s24-ourairports-second-dataset-report.md', r'^# S24 执行报告 — OurAirports 第二公开真实数据集解析器与空间索引基准', 'S24 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S24', 'process overview S24 evolution'),
    ('docs/design-development-process-overview.md', r'^### 4\.26 S24 — OurAirports 第二公开真实数据集解析器与空间索引基准', 'process overview 4.26'),
    ('docs/build.md', r'^## OurAirports second public dataset parser and benchmark \(S24\)', 'build.md S24 section'),
    ('docs/modules.md', r'load_ourairports_airports', 'modules.md S24 API'),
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
    if 's24-ourairports-second-dataset-report.md' not in body:
        errors.append(f'{f} missing s24 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
for f in ('README.md', 'docs/README.zh-CN.md'):
    body = text(f)
    if 'S0–S24' not in body:
        errors.append(f'{f} missing S0–S24 token')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s24-ourairports-second-dataset-report.md',
           'benchmarks/bench_spatial_index_airports.cpp',
           'modules/gis/include/spatialai/gis/ourairports.hpp',
           'modules/gis/src/ourairports.cpp',
           'scripts/fetch_ourairports_global.sh',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if '公开真实数据集仍仅 GeoNames cities1000 一个' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims only GeoNames dataset')
if 'S24 附加' not in sp.get('criterion', '') or 'bench_spatial_index_airports' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S24 criterion')
if 'OurAirports' not in sp.get('target', '') or 'OurAirports' not in sp.get('level_rationale', ''):
    errors.append('ISpatialIndex ledger target/rationale missing S24 API')
if 'S24 OurAirports' not in sp.get('measured', '') or 'airports=86611 accepted=86611 skipped=0' not in sp.get('measured', ''):
    errors.append('ISpatialIndex ledger missing S24 measured evidence')
if 'bench_spatial_index_airports' not in sp.get('next_action', ''):
    errors.append('ISpatialIndex ledger next_action missing S24 revisit trigger')
if led.get('sprint') != 'S24-OURAIRPORTS-SECOND-DATASET':
    errors.append('ledger sprint is not S24-OURAIRPORTS-SECOND-DATASET')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
header = text('modules/gis/include/spatialai/gis/ourairports.hpp')
for token in ('AirportPoint', 'OurairportsLoadStats', 'parse_ourairports_airports', 'load_ourairports_airports'):
    if token not in header:
        errors.append('ourairports.hpp missing token: ' + token)
index_header = text('modules/gis/include/spatialai/gis/index.hpp')
for token in ('RStarTree', 'RStarTreeBulkLoad', 'PostGISGeographyPersistent',
              'PostGISGeographySpheroidPersistent', 'PostGISPersistent',
              'IPostGISPersistentIndex', 'make_spatial_index'):
    if token not in index_header:
        errors.append('index.hpp missing token: ' + token)
modules_md = text('docs/modules.md')
for token in ('load_ourairports_airports', 'OurairportsLoadStats', '86611'):
    if token not in modules_md:
        errors.append('modules.md missing S24 token: ' + token)
fetch_sh = text('scripts/fetch_ourairports_global.sh')
for token in ('raw.githubusercontent.com', 'codeload.github.com', 'api.github.com',
              'ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a'):
    if token not in fetch_sh:
        errors.append('fetch_ourairports_global.sh missing token: ' + token)
ci_yml = text('.github/workflows/ci.yml')
for token in ('52069379192', '52070512821', '52071085876', '403', 'codeload.github.com',
              'ci-ourairports-rstar-benchmark-extract.txt', 'ci-ourairports-rstar-benchmark-extract-run3.txt',
              '109/109', '连续两绿'):
    if token not in text('docs/s24-ourairports-second-dataset-report.md'):
        errors.append('S24 report missing CI 403/fallback token: ' + token)
for token in ('fetch_ourairports_global.sh', 'bench_spatial_index_airports',
              'ourairports-benchmark.txt', 'airports=86611 accepted=86611 skipped=0',
              'rstar_bulk_available=1', 'rstar_bulk_expected=1', 'postgis_dsn=configured',
              'postgis_criterion=ok', 'overall_criterion=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S24 token: ' + token)
if "grep -qx 'rstar_available=1'" not in ci_yml:
    errors.append('ci.yml missing -qx check for rstar_available=1')
if "grep -qx 'criterion=ok'" not in ci_yml:
    errors.append('ci.yml missing -qx check for criterion=ok')
for f, expected in [
    (f'{EV}/s24-postgis-tests.log', '170 test(s), 0 failure(s)'),
    (f'{EV}/s24-zero-bench-tests.log', '159 test(s), 0 failure(s)'),
    (f'{EV}/s24-clang-tests.log', '159 test(s), 0 failure(s)'),
    (f'{EV}/s24-asan-tests.log', '159 test(s), 0 failure(s)'),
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
for f in [
    f'{EV}/ourairports-public.log', f'{EV}/zero-ourairports-public.log',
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
    if f == f'{EV}/ourairports-public.log':
        for token in (
            'airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20',
            'backend=flat', 'backend=rstar', 'backend=rstar_bulk',
            'rstar_available=1', 'rstar_bulk_available=1', 'rstar_bulk_expected=1',
            'availability_criterion=ok', 'metric_parity=ok', 'metric_availability_criterion=ok',
            'metric_criterion=ok', 'postgis_dsn=configured', 'postgis_available=1',
            'postgis_expected=1', 'postgis_parity=ok', 'postgis_availability_criterion=ok',
            'postgis_criterion=ok', 'overall_criterion=ok',
        ):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-ourairports-public.log':
        for token in ('airports=86611 accepted=86611 skipped=0', 'rstar_available=0',
                      'rstar_bulk_available=0', 'rstar_bulk_expected=0',
                      'metric_parity=ok', 'metric_criterion=ok', 'postgis_dsn=none',
                      'postgis_available=0', 'postgis_expected=0', 'postgis_parity=ok',
                      'postgis_criterion=ok', 'overall_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-bulk-regression-zero.log':
        for token in ('rstar_available=0', 'rstar_bulk_available=0', 'rstar_bulk_expected=0',
                      'parity=ok', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-bulk-regression-postgis.log':
        for token in ('rstar_available=1', 'rstar_bulk_available=1', 'rstar_bulk_expected=1',
                      'parity=ok', 'criterion=ok', 'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-regression-postgis.log':
        for token in ('rstar_available=1', 'parity=ok', 'criterion=ok',
                      'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/s22-geo-persist-regression.log':
        for token in ('geography_persistent_available=1',
                      'geography_spheroid_persistent_available=1',
                      'sphere_parity=ok', 'spheroid_parity=ok', 'reopen_count_ok=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
red = pathlib.Path(f'{EV}/red-build.log')
red_body = red.read_text(encoding='utf-8') if red.exists() else ''
for token in ('tests/test_gis.cpp', 'ourairports.hpp: No such file or directory'):
    if token not in red_body:
        errors.append('missing RED build evidence token: ' + token)
for token in ('libspatialindex-dev', '1.9.3-3build1', 'OurAirports', '6dfdbfb11daf271248891a6f43faa57bbe4d512d',
              'ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a', '86611'):
    if token not in text('docs/environment-matrix.md'):
        errors.append('environment-matrix.md missing S24 token: ' + token)
for token in ('52069379192', '52070512821', '403', 'codeload.github.com'):
    if token not in text('docs/design-development-process-overview.md'):
        errors.append('process overview missing S24 CI token: ' + token)
for token in ('52071085876', '连续两绿', '109/109'):
    if token not in text('docs/design-development-process-overview.md'):
        errors.append('process overview missing S24 two-green token: ' + token)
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
        if obj.get('task_id') == 'S24-OURAIRPORTS-SECOND-DATASET':
            phases.add(obj.get('phase'))
    for phase in ('SPECIFY', 'PLAN', 'GREEN', 'VERIFY', 'RETRO'):
        if phase not in phases:
            errors.append('design process ledger missing S24 phase: ' + phase)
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