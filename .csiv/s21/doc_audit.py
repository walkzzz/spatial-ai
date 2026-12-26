import json
import pathlib
import re
import sys


def text(path):
    return pathlib.Path(path).read_text(encoding='utf-8')


errors = []
EV = '.csiv/s21/evidence'
roadmap = text('docs/roadmap.md')
testing = text('docs/testing-system.md')
if 'S21 复核' not in roadmap:
    errors.append('roadmap missing S21 baseline heading')
if '159 项' not in roadmap or '零依赖 148' not in roadmap:
    errors.append('roadmap missing 159/148 test counts')
if 'D4–D23' not in roadmap or '§8–§25' not in roadmap or 'S1–S21' not in roadmap:
    errors.append('roadmap missing S21 dependency/D range tokens')
for stale in ('S20 复核', 'S19 复核', 'S18 复核', 'S17 复核', 'S16 复核', 'S15 复核', 'S14 复核',
              '154 项', '零依赖 143', '149 项', '零依赖 138', '145 项', '零依赖 134',
              '141 项', '零依赖 130', '137 项', '零依赖 126'):
    if stale in roadmap:
        errors.append('roadmap has stale token: ' + stale)
if 'S21，2026-12-26' not in testing:
    errors.append('testing-system missing S21 M3+ current position')
if '159 项' not in testing or '零依赖 148' not in testing:
    errors.append('testing-system missing 159/148 counts')
if 'postgis_pool_available=1' not in testing or 'temp_isolation_ok=ok' not in testing:
    errors.append('testing-system missing S21 pool benchmark tokens')
for stale in ('S20，2026-12-26', '154 项', '零依赖 143', '149 项', '零依赖 138',
              '145 项', '零依赖 134', '141 项', '零依赖 130', '137 项', '零依赖 126'):
    if stale in testing:
        errors.append('testing-system has stale token: ' + stale)
for path, pat, name in [
    ('docs/decisions.md', r'^## D23 — PostGIS 进程级连接池与生命周期管理', 'D23'),
    ('docs/sprints.md', r'^### S21（2026-12-26，S21-POSTGIS-CONNECTION-POOL）', 'S21 section'),
    ('docs/environment-matrix.md', r'^## 25\. S21 实测结果：PostGIS 连接池与生命周期管理', 'environment-matrix section 25'),
    ('docs/s21-postgis-connection-pool-report.md', r'^# S21 执行报告 — PostGIS 连接池与生命周期管理', 'S21 report heading'),
    ('docs/design-development-process-overview.md', r'^## 3\. S0–S21', 'process overview S21 evolution'),
    ('docs/design-development-process-overview.md', r'^### 4\.23 S21 — PostGIS 连接池与生命周期管理', 'process overview 4.23'),
    ('docs/build.md', r'^## PostGIS connection-pool lifecycle management \(S21\)', 'build.md S21 section'),
    ('docs/modules.md', r'configure_postgis_connection_pool', 'modules.md S21 pool API'),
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
    if 's21-postgis-connection-pool-report.md' not in body:
        errors.append(f'{f} missing s21 report link')
    if f in ('README.md', 'docs/README.zh-CN.md', 'CHANGELOG.md') and \
            'design-development-process-overview.md' not in body:
        errors.append(f'{f} missing process overview link')
for f in ('README.md', 'docs/README.zh-CN.md'):
    body = text(f)
    if 'S0–S21' not in body:
        errors.append(f'{f} missing S0–S21 token')
led = json.loads(text('docs/value-ledger.json'))
sp = [s for s in led['seams'] if s['seam'] == 'ISpatialIndex'][0]
pg = [s for s in led['seams'] if s['seam'] == 'PoseGraphSolver'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    errors.append(f"ISpatialIndex ledger mismatch: level={sp['level']} criterion_met={sp.get('criterion_met')}")
for ev in ('docs/s21-postgis-connection-pool-report.md',
           'benchmarks/bench_spatial_index_postgis_pool.cpp',
           'modules/gis/include/spatialai/gis/index.hpp',
           'docs/design-development-process-overview.md'):
    if ev not in sp['evidence']:
        errors.append('ISpatialIndex ledger missing evidence ' + ev)
if '仍无连接池' in sp.get('gap', '') or '无连接池' in sp.get('gap', ''):
    errors.append('ISpatialIndex ledger gap still claims no connection pool')
if 'S21 附加' not in sp.get('criterion', '') or 'pool_created=1' not in sp.get('criterion', ''):
    errors.append('ISpatialIndex ledger missing S21 pool criterion')
if 'PostGISConnectionPoolConfig' not in sp.get('target', ''):
    errors.append('ISpatialIndex ledger target missing S21 pool API')
if led.get('sprint') != 'S21-POSTGIS-CONNECTION-POOL':
    errors.append('ledger sprint is not S21-POSTGIS-CONNECTION-POOL')
if pg['level'] != 'L3':
    errors.append('PoseGraphSolver ledger level changed unexpectedly')
if 'geography 持久化' not in sp.get('next_action', ''):
    errors.append('ISpatialIndex ledger next_action missing geography persistence')
print('ledger: sprint=%s ISpatialIndex=%s criterion_met=%s PoseGraphSolver=%s' % (
    led.get('sprint'), sp['level'], sp.get('criterion_met'), pg['level']))
header = text('modules/gis/include/spatialai/gis/index.hpp')
for token in ('PostGISConnectionPoolConfig', 'PostGISConnectionPoolStats',
              'configure_postgis_connection_pool', 'reset_postgis_connection_pool',
              'postgis_connection_pool_stats', 'max_connections', 'checkout_timeout_ms',
              'idle_timeout_ms', 'max_lifetime_ms', 'timed_out', 'discarded'):
    if token not in header:
        errors.append('index.hpp missing S21 token: ' + token)
for token in ('PostGISPersistent', 'IPostGISPersistentIndex', 'make_postgis_persistent_spatial_index',
              'PostGISGeographySpheroid', 'PostGISGeography', 'make_postgis_spatial_index',
              'begin_transaction', 'drop_table'):
    if token not in header:
        errors.append('index.hpp missing prior token: ' + token)
modules_md = text('docs/modules.md')
for token in ('PostGISConnectionPoolConfig', 'configure_postgis_connection_pool',
              'postgis_connection_pool_stats', 'reset_postgis_connection_pool'):
    if token not in modules_md:
        errors.append('modules.md missing S21 pool token: ' + token)
ci_yml = text('.github/workflows/ci.yml')
for token in ('bench_spatial_index_postgis_pool', 'postgis-pool-benchmark.txt',
              'postgis_pool_available=1', 'temp_isolation_ok=ok',
              'reopen_count_ok=ok', 'pool_reuse_ok=ok'):
    if token not in ci_yml:
        errors.append('ci.yml missing S21 token: ' + token)
if "grep -qx 'pool_created=1'" in ci_yml:
    errors.append('ci.yml uses whole-line grep -qx on inline pool_created=1 token')
if "grep -q 'pool_created=1'" not in ci_yml:
    errors.append('ci.yml missing substring grep -q pool_created=1 check')
for f, expected in [
    (f'{EV}/s21-postgis-tests.log', '159 test(s), 0 failure(s)'),
    (f'{EV}/s21-zero-bench-tests.log', '148 test(s), 0 failure(s)'),
    (f'{EV}/s21-clang-tests.log', '148 test(s), 0 failure(s)'),
    (f'{EV}/s21-asan-tests.log', '148 test(s), 0 failure(s)'),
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
        for t in ('postgis_connection_pool_config_validation',
                  'postgis_connection_pool_reuses_and_isolates_temp_tables',
                  'postgis_connection_pool_limit_and_timeout',
                  'postgis_connection_pool_idle_and_lifetime_eviction',
                  'postgis_connection_pool_recovers_stale_connection'):
            if f'[PASS] {t}' not in body:
                errors.append(f'{f} missing [PASS] {t}')
for f in [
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
    if f == f'{EV}/pool-public.log':
        for token in (
            'cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured',
            'pool_backend=postgis_persistent', 'available=1', 'built_rows=135233',
            'reopened_rows=135233', 'dropped=1',
            'pool_config_max=4', 'pool_checkout_timeout_ms=3000',
            'pool_idle_timeout_ms=60000', 'pool_max_lifetime_ms=300000',
            'pool_created=1', 'pool_reused=3', 'pool_closed=0', 'pool_discarded=0',
            'pool_timed_out=0', 'pool_in_use=0', 'pool_idle=1',
            'temp_isolation_ok=ok', 'reopen_count_ok=ok', 'pool_reuse_ok=ok',
            'postgis_pool_available=1', 'postgis_pool_expected=1',
            'parity=ok', 'availability_criterion=ok', 'criterion=ok',
        ):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-pool-public.log':
        for token in ('postgis_dsn=none', 'pool_backend=postgis_persistent', 'available=0',
                      'postgis_pool_available=0', 'postgis_pool_expected=0',
                      'temp_isolation_ok=ok', 'reopen_count_ok=ok', 'pool_reuse_ok=ok',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/persistent-public.log':
        for token in ('postgis_dsn=configured', 'persistent_backend=postgis_persistent',
                      'postgis_persistent_available=1', 'postgis_persistent_expected=1',
                      'reopen_count_ok=ok', 'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-persistent-public.log':
        for token in ('postgis_dsn=none', 'postgis_persistent_available=0',
                      'postgis_persistent_expected=0', 'reopen_count_ok=ok', 'parity=ok',
                      'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/spheroid-public.log':
        for token in ('postgis_dsn=configured', 'reference_backend=bruteforce_wgs84_vincenty',
                      'postgis_geography_spheroid_available=1', 'postgis_geography_spheroid_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-spheroid-public.log':
        for token in ('postgis_dsn=none', 'postgis_geography_spheroid_available=0',
                      'postgis_geography_spheroid_expected=0', 'parity=ok',
                      'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/geography-public.log':
        for token in ('postgis_geography_available=1', 'postgis_geography_expected=1',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-geography-public.log':
        for token in ('postgis_geography_available=0', 'postgis_geography_expected=0',
                      'parity=ok', 'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/postgis-public.log':
        for token in ('postgis_available=1', 'postgis_expected=1', 'parity=ok',
                      'availability_criterion=ok', 'criterion=ok'):
            if token not in body:
                errors.append(f'{f} missing {token}')
    if f == f'{EV}/zero-postgis-public.log':
        for token in ('postgis_available=0', 'postgis_expected=0', 'parity=ok', 'criterion=ok'):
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
for token in ('PostGISConnectionPoolConfig', 'configure_postgis_connection_pool',
              'reset_postgis_connection_pool'):
    if token not in red_body:
        errors.append('missing RED build evidence token: ' + token)
env = pathlib.Path(f'{EV}/env-versions.log')
env_body = env.read_text(encoding='utf-8') if env.exists() else ''
for token in ('accepting connections', 'postgresql-16 16.16', 'postgis 3.4.2',
              'libpq-dev 16.16', '3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1',
              's21_pool_capability_probe', 'DISCARD TEMP', 'select_one_healthcheck'):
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