import json
import pathlib
import re
import sys


def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


errors = []
EV = '.csiv/s23/evidence'
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S23 复核' not in roadmap:
    errors.append('roadmap missing S23 baseline heading')
if '167 项' not in roadmap or '零依赖 156' not in roadmap:
    errors.append('roadmap missing 167/156 test counts')
if 'D4–D25' not in roadmap or '§8–§27' not in roadmap or 'S1–S23' not in roadmap:
    errors.append('roadmap missing S23 dependency/D range tokens')
for stale in ('S22 复核', 'S21 复核', 'S20 复核', 'S19 复核', 'S18 复核', 'S17 复核', 'S16 复核', 'S15 复核',
              'S14 复核', '165 项', '159 项', '149 项', '145 项', '141 项', '零依赖 154', '零依赖 148',
              '零依赖 143', '零依赖 138', '零依赖 134', '零依赖 130'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if 'S23，2026-12-27' not in testing:
    errors.append('testing-system missing S23 M3+ current position')
if '167 项' not in testing or '零依赖 156' not in testing:
    errors.append('testing-system missing 167/156 counts')
if 'rstar_bulk_available=1' not in testing or 'rstar_bulk_expected=1' not in testing:
    errors.append('testing-system missing S23 benchmark tokens')
for stale in ('S22，2026-12-27', 'S21，2026-12-26', '165 项', '零依赖 154', '零依赖 148',
              '零依赖 143', '159 项', '149 项', '零依赖 138', '145 项', '零依赖 134'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
for path, pat, name in [
    ('docs/decisions.md', r'^## D25 — RStarTree 外部 STR 批量装载后端', 'D25'),
    ('docs/sprints.md', r'^### S23（2026-12-27，S23-RSTAR-BULK-LOAD）', 'S23 section'),
    ('docs/environment-matrix.md', r'^## 27\. S23 实测结果：RStarTree 外部 STR 批量装载后端', 'environment-matrix section 27'),
    ('docs/s23-rstar-bulk-load-report.md', r'^# S23 执行报告 — RStarTree 外部 STR 批量装载后端', 'S23 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S23', 'process overview S23 evolution'),
    ('docs/design-development-process-overview.md', r'^### 4\.25 S23 — RStarTree 外部 STR 批量装载后端', 'process overview 4.25'),
    ('docs/build.md', r'^## RStarTree external STR bulk-load backend \(S23\)', 'build.md S23 section'),
    ('docs/modules.md', r'RStarTreeBulkLoad', 'modules.md S23 API'),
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
    if 's23-rstar-bulk-load-report.md' not in body:
        errors.append(f'{f} missing s23 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
for f in ('README.md', 'docs/README.zh-CN.md'):
    body = text(f)
    if 'S0–S23' not in body:
        errors.append(f'{f} missing S0–S23 token')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s23-rstar-bulk-load-report.md',
           'benchmarks/bench_spatial_index_rstar_bulk.cpp',
           'modules/gis/include/spatialai/gis/index.hpp',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if '未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims no external bulk-load')
if 'S23 附加' not in sp.get('criterion', '') or 'rstar_bulk_build_ms <= rstar_build_ms' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S23 criterion')
if 'RStarTreeBulkLoad' not in sp.get('target', '') or 'RStarTreeBulkLoad' not in sp.get('level_rationale', ''):
    errors.append('ISpatialIndex ledger target/rationale missing S23 API')
if 'S23 RStarTreeBulkLoad（build/s23-postgis' not in sp.get('measured', ''):
    errors.append('ISpatialIndex ledger missing S23 measured evidence')
if 'bench_spatial_index_rstar_bulk' not in sp.get('next_action', ''):
    errors.append('ISpatialIndex ledger next_action missing S23 revisit trigger')
if led.get('sprint') != 'S23-RSTAR-BULK-LOAD':
    errors.append('ledger sprint is not S23-RSTAR-BULK-LOAD')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
header = text('modules/gis/include/spatialai/gis/index.hpp')
if header.count('RStarTreeBulkLoad') < 1:
    errors.append('index.hpp missing RStarTreeBulkLoad')
for token in ('RStarTree', 'RStarTreeBulkLoad', 'PostGISGeographyPersistent',
              'PostGISGeographySpheroidPersistent', 'PostGISPersistent',
              'IPostGISPersistentIndex', 'make_spatial_index'):
    if token not in header:
        errors.append('index.hpp missing token: ' + token)
modules_md = text('docs/modules.md')
for token in ('RStarTreeBulkLoad', 'rstar_bulk'):
    if token not in modules_md:
        errors.append('modules.md missing S23 token: ' + token)
ci_yml = text('.github/workflows/ci.yml')
for token in ('bench_spatial_index_rstar_bulk',
              'rstar-bulk-benchmark.txt',
              'rstar_bulk_available=1', 'rstar_bulk_expected=1',
              'availability_criterion=ok', 'criterion=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S23 token: ' + token)
if "grep -qx 'rstar_bulk_available=1'" not in ci_yml:
    errors.append('ci.yml missing -qx check for rstar_bulk_available=1')
if "grep -qx 'criterion=ok'" not in ci_yml:
    errors.append('ci.yml missing -qx check for criterion=ok')
for f, expected in [
    (f'{EV}/s23-postgis-tests.log', '167 test(s), 0 failure(s)'),
    (f'{EV}/s23-zero-bench-tests.log', '156 test(s), 0 failure(s)'),
    (f'{EV}/s23-clang-tests.log', '156 test(s), 0 failure(s)'),
    (f'{EV}/s23-asan-tests.log', '156 test(s), 0 failure(s)'),
    (f'{EV}/s23-asan-tests-after-leakfix.log', '156 test(s), 0 failure(s)'),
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
        if f != f'{EV}/s23-asan-tests-after-leakfix.log':
            for t in ('rstar_bulk_load_backend_selection', 'rstar_bulk_load_parity_and_lifecycle'):
                if f'[PASS] {t}' not in body:
                    errors.append(f'{f} missing [PASS] {t}')
        if 'LeakSanitizer' in body or 'AddressSanitizer' in body:
            errors.append(f'{f} contains sanitizer error output')
for f in [
    f'{EV}/rstar-bulk-public.log', f'{EV}/zero-rstar-bulk-public.log',
    f'{EV}/rstar-regression-zero.log', f'{EV}/rstar-regression-postgis.log',
    f'{EV}/s22-geo-persist-regression.log',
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
    if f == f'{EV}/rstar-bulk-public.log':
        for token in (
            'cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20',
            'backend=flat', 'backend=rstar', 'backend=rstar_bulk',
            'rstar_available=1', 'rstar_bulk_available=1', 'rstar_bulk_expected=1',
            'availability_criterion=ok', 'rstar_build_ms=', 'rstar_bulk_build_ms=',
            'build_speedup=', 'build_criterion=ok', 'criterion=ok',
            'metric_backend=flat', 'metric_backend=rstar', 'metric_backend=rstar_bulk',
            'metric_rstar_available=1', 'metric_rstar_bulk_available=1',
            'metric_rstar_bulk_expected=1', 'metric_parity=ok',
            'metric_availability_criterion=ok', 'metric_rstar_build_ms=',
            'metric_rstar_bulk_build_ms=', 'metric_build_speedup=',
            'metric_build_criterion=ok', 'metric_criterion=ok', 'overall_criterion=ok',
        ):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-rstar-bulk-public.log':
        for token in ('rstar_available=0', 'rstar_bulk_available=0',
                      'rstar_bulk_expected=0', 'availability_criterion=ok',
                      'metric_rstar_available=0', 'metric_rstar_bulk_available=0',
                      'metric_rstar_bulk_expected=0', 'metric_availability_criterion=ok',
                      'metric_parity=ok', 'metric_criterion=ok', 'overall_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-regression-zero.log':
        for token in ('rstar_available=0', 'parity=ok', 'criterion=ok',
                      'metric_parity=ok', 'metric_criterion=ok'):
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
for token in ('RStarTreeBulkLoad', 'rstar_bulk_load_backend_selection',
              'rstar_bulk_load_parity_and_lifecycle'):
    if token not in red_body:
        errors.append('missing RED build evidence token: ' + token)
for token in ('libspatialindex-dev', '1.9.3-3build1', 'RStarTreeBulkLoad',
              'createAndBulkLoadNewRTree', 'BLM_STR'):
    if token not in text('docs/environment-matrix.md'):
        errors.append('environment-matrix.md missing S23 token: ' + token)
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
        if obj.get('task_id') == 'S23-RSTAR-BULK-LOAD':
            phases.add(obj.get('phase'))
    for phase in ('SPECIFY', 'PLAN', 'GREEN', 'VERIFY', 'RETRO'):
        if phase not in phases:
            errors.append('design process ledger missing S23 phase: ' + phase)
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