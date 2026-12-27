import json
import pathlib
import re
import sys


def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


errors = []
EV = '.csiv/s22/evidence'
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S22 复核' not in roadmap:
    errors.append('roadmap missing S22 baseline heading')
if '165 项' not in roadmap or '零依赖 154' not in roadmap:
    errors.append('roadmap missing 165/154 test counts')
if 'D4–D24' not in roadmap or '§8–§26' not in roadmap or 'S1–S22' not in roadmap:
    errors.append('roadmap missing S22 dependency/D range tokens')
for stale in ('S21 复核', 'S20 复核', 'S19 复核', 'S18 复核', 'S17 复核', 'S16 复核', 'S15 复核',
              'S14 复核', '159 项', '零依赖 148', '零依赖 143', '149 项', '零依赖 138',
              '145 项', '零依赖 134', '141 项', '零依赖 130'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if re.search(r'(?<!零依赖构建 )(?<!零依赖 )154 项', roadmap):
    errors.append('roadmap has stale token: full-suite 154 项')
if 'S22，2026-12-27' not in testing:
    errors.append('testing-system missing S22 M3+ current position')
if '165 项' not in testing or '零依赖 154' not in testing:
    errors.append('testing-system missing 165/154 counts')
if 'geography_persistent_available=1' not in testing or 'geography_spheroid_persistent_available=1' not in testing:
    errors.append('testing-system missing S22 benchmark tokens')
for stale in ('S21，2026-12-26', '159 项', '零依赖 148', '零依赖 143',
              '149 项', '零依赖 138', '145 项', '零依赖 134'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
if re.search(r'(?<!零依赖构建 )(?<!零依赖 )154 项', testing):
    errors.append('testing-system has stale token: full-suite 154 项')
for path, pat, name in [
    ('docs/decisions.md', r'^## D24 — PostGIS geography 持久化业务表与显式事务', 'D24'),
    ('docs/sprints.md', r'^### S22（2026-12-27，S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN）', 'S22 section'),
    ('docs/environment-matrix.md', r'^## 26\. S22 实测结果：PostGIS geography 持久化业务表与显式事务', 'environment-matrix section 26'),
    ('docs/s22-postgis-geography-persistent-txn-report.md', r'^# S22 执行报告 — PostGIS geography 持久化业务表与显式事务', 'S22 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S22', 'process overview S22 evolution'),
    ('docs/design-development-process-overview.md', r'^### 4\.24 S22 — PostGIS geography 持久化业务表与显式事务', 'process overview 4.24'),
    ('docs/build.md', r'^## PostGIS geography persistent business-table backend and explicit transactions \(S22\)', 'build.md S22 section'),
    ('docs/modules.md', r'make_postgis_geography_spheroid_persistent_spatial_index', 'modules.md S22 API'),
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
    if 's22-postgis-geography-persistent-txn-report.md' not in body:
        errors.append(f'{f} missing s22 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
for f in ('README.md', 'docs/README.zh-CN.md'):
    body = text(f)
    if 'S0–S22' not in body:
        errors.append(f'{f} missing S0–S22 token')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s22-postgis-geography-persistent-txn-report.md',
           'benchmarks/bench_spatial_index_postgis_geography_persistent.cpp',
           'modules/gis/include/spatialai/gis/index.hpp',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if 'geography 持久化业务表/事务' in sp.get('gap', '') or '无持久化业务表' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims no geography persistence')
if 'S22 附加' not in sp.get('criterion', '') or 'geography_persistent_available=1' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S22 criterion')
if 'PostGISGeographyPersistent' not in sp.get('target', ''):
    errors.append('ISpatialIndex ledger target missing S22 API')
if led.get('sprint') != 'S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN':
    errors.append('ledger sprint is not S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if '第二公开真实数据集' not in sp.get('next_action', '') or '完整 geography 函数面' not in sp.get('next_action', ''):
    errors.append('ISpatialIndex ledger next_action missing remaining gaps')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
for token in ('PostGISGeographyPersistent', 'PostGISGeographySpheroidPersistent',
              'make_postgis_geography_persistent_spatial_index',
              'make_postgis_geography_spheroid_persistent_spatial_index',
              'spatialai_geo_persistent_points', '_geom', '_geog'):
    if token not in header:
        errors.append('index.hpp missing S22 token: ' + token)
for token in ('PostGISPersistent', 'IPostGISPersistentIndex', 'make_postgis_persistent_spatial_index',
              'PostGISGeographySpheroid', 'PostGISGeography', 'PostGISConnectionPoolConfig',
              'configure_postgis_connection_pool', 'postgis_connection_pool_stats',
              'begin_transaction', 'drop_table'):
    if token not in header:
        errors.append('index.hpp missing prior token: ' + token)
modules_md = text('docs/modules.md')
for token in ('make_postgis_geography_persistent_spatial_index',
              'make_postgis_geography_spheroid_persistent_spatial_index',
              'PostGISGeographyPersistent', 'PostGISGeographySpheroidPersistent'):
    if token not in modules_md:
        errors.append('modules.md missing S22 token: ' + token)
ci_yml = text('.github/workflows/ci.yml')
for token in ('bench_spatial_index_postgis_geography_persistent',
              'postgis-geography-persistent-benchmark.txt',
              'geography_persistent_available=1',
              'geography_spheroid_persistent_available=1',
              'reopen_count_ok=ok', 'parity=ok', 'criterion=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S22 token: ' + token)
if "grep -qx 'geography_persistent_available=1'" not in ci_yml:
    errors.append('ci.yml missing -qx check for geography_persistent_available=1')
if "grep -qx 'criterion=ok'" not in ci_yml:
    errors.append('ci.yml missing -qx check for criterion=ok')
for f, expected in [
    (f'{EV}/s22-postgis-tests.log', '165 test(s), 0 failure(s)'),
    (f'{EV}/s22-zero-bench-tests.log', '154 test(s), 0 failure(s)'),
    (f'{EV}/s22-clang-tests.log', '154 test(s), 0 failure(s)'),
    (f'{EV}/s22-asan-tests.log', '154 test(s), 0 failure(s)'),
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
        for t in ('postgis_geography_persistent_backend_selection',
                  'postgis_geography_persistent_matches_reference',
                  'postgis_geography_persistent_survives_reopen',
                  'postgis_geography_persistent_transactions',
                  'postgis_geography_spheroid_persistent_roundtrip',
                  'postgis_geography_persistent_invalid_inputs'):
            if f'[PASS] {t}' not in body:
                errors.append(f'{f} missing [PASS] {t}')
for f in [
    f'{EV}/geo-persist-public.log', f'{EV}/zero-geo-persist-public.log',
    f'{EV}/pool-public.log', f'{EV}/zero-pool-public.log',
    f'{EV}/persistent-public.log', f'{EV}/zero-persistent-public.log',
    f'{EV}/spheroid-public.log', f'{EV}/zero-spheroid-public.log',
    f'{EV}/geography-public.log', f'{EV}/zero-geography-public.log',
    f'{EV}/postgis-public.log', f'{EV}/zero-postgis-public.log',
    f'{EV}/rstar-public-postgis.log', f'{EV}/rstar-regression.log',
    f'{EV}/legacy-bench.log', f'{EV}/legacy-zero.log',
]:
    p = pathlib.Path(f)
    if not p.exists():
        errors.append('missing benchmark log: ' + f)
        continue
    body = p.read_text(encoding='utf-8')
    print('%s: parity=%s criterion=%s' % (
        f, ('ok' if 'parity=ok' in body else 'BAD') if 'legacy' not in f else 'n/a',
        ('ok' if 'criterion=ok' in body else 'BAD') if 'legacy' not in f else 'n/a'))
    if 'legacy' not in f and 'parity=ok' not in body:
        errors.append(f'{f} parity not ok')
    if 'legacy' not in f and f != f'{EV}/zero-persistent-public.log' and 'criterion=ok' not in body:
        errors.append(f'{f} criterion not ok')
    if f == f'{EV}/geo-persist-public.log':
        for token in (
            'cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured',
            'geography_persistent_backend=postgis_geography_persistent',
            'geography_spheroid_persistent_backend=postgis_geography_spheroid_persistent',
            'available=1', 'built_rows=135233', 'reopened_rows=135233', 'dropped=1',
            'geography_persistent_available=1', 'geography_spheroid_persistent_available=1',
            'geography_persistent_expected=1', 'geography_spheroid_persistent_expected=1',
            'sphere_parity=ok', 'spheroid_parity=ok', 'reopen_count_ok=ok',
            'parity=ok', 'availability_criterion=ok', 'criterion=ok',
        ):
            if token not in body:
                errors.append(f'{f} missing {token}')
        if body.count('dropped=1') < 2:
            errors.append(f'{f} expected dropped=1 for both modes')
    if f == f'{EV}/zero-geo-persist-public.log':
        for token in ('postgis_dsn=none', 'geography_persistent_available=0',
                      'geography_spheroid_persistent_available=0',
                      'geography_persistent_expected=0', 'geography_spheroid_persistent_expected=0',
                      'reopen_count_ok=ok', 'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f in (f'{EV}/pool-public.log', f'{EV}/zero-pool-public.log'):
        for token in ('postgis_pool_available=1' if 'zero' not in f else 'postgis_pool_available=0',
                      'postgis_pool_expected=1' if 'zero' not in f else 'postgis_pool_expected=0',
                      'temp_isolation_ok=ok', 'reopen_count_ok=ok', 'pool_reuse_ok=ok',
                      'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f in (f'{EV}/persistent-public.log', f'{EV}/zero-persistent-public.log'):
        for token in ('postgis_persistent_available=1' if 'zero' not in f else 'postgis_persistent_available=0',
                      'postgis_persistent_expected=1' if 'zero' not in f else 'postgis_persistent_expected=0',
                      'reopen_count_ok=ok', 'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f in (f'{EV}/spheroid-public.log', f'{EV}/zero-spheroid-public.log'):
        for token in ('postgis_geography_spheroid_available=1' if 'zero' not in f else 'postgis_geography_spheroid_available=0',
                      'postgis_geography_spheroid_expected=1' if 'zero' not in f else 'postgis_geography_spheroid_expected=0',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f in (f'{EV}/geography-public.log', f'{EV}/zero-geography-public.log'):
        for token in ('postgis_geography_available=1' if 'zero' not in f else 'postgis_geography_available=0',
                      'postgis_geography_expected=1' if 'zero' not in f else 'postgis_geography_expected=0',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f in (f'{EV}/postgis-public.log', f'{EV}/zero-postgis-public.log'):
        for token in ('postgis_available=1' if 'zero' not in f else 'postgis_available=0',
                      'postgis_expected=1' if 'zero' not in f else 'postgis_expected=0',
                      'parity=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-public-postgis.log':
        for token in ('rstar_available=1', 'parity=ok', 'criterion=ok',
                      'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/rstar-regression.log':
        for token in ('rstar_available=0', 'parity=ok', 'criterion=ok',
                      'metric_parity=ok', 'metric_criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/legacy-bench.log':
        for token in ('backend=flat', 'backend=rtree', 'parity=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
red = pathlib.Path(f'{EV}/red-build.log')
red_body = red.read_text(encoding='utf-8') if red.exists() else ''
for token in ('PostGISGeographyPersistent', 'PostGISGeographySpheroidPersistent',
              'make_postgis_geography_persistent_spatial_index',
              'make_postgis_geography_spheroid_persistent_spatial_index'):
    if token not in red_body:
        errors.append('missing RED build evidence token: ' + token)
env = pathlib.Path(f'{EV}/env-versions.log')
env_body = env.read_text(encoding='utf-8') if env.exists() else ''
for token in ('accepting connections', 'postgresql-16 16.16', 'postgis 3.4.2',
              'libpq-dev 16.16', 's22_geography_persistent_probe',
              'spheroid_one_degree_m', 'sphere_dwithin', 'spheroid_dwithin'):
    if token not in env_body:
        errors.append('env-versions.log missing: ' + token)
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