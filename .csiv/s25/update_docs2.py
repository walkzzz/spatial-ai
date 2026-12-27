from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')


def rw(rel, fn):
    p = ROOT / rel
    s = p.read_text(encoding='utf-8')
    s2 = fn(s)
    if s2 == s:
        raise SystemExit(f'no change: {rel}')
    p.write_text(s2, encoding='utf-8')
    print('updated', rel)


def once(s, old, new, label):
    if old not in s:
        raise SystemExit(f'missing anchor: {label}')
    if s.count(old) != 1:
        raise SystemExit(f'non-unique anchor: {label} count={s.count(old)}')
    return s.replace(old, new, 1)


def upd_roadmap(s):
    s = once(s, '## 1. 现状基线（Baseline，2026-12-27 S24 复核）', '## 1. 现状基线（Baseline，2026-12-27 S25 复核）', 'heading')
    s = once(s, '`docs/decisions.md` D4–D26', '`docs/decisions.md` D4–D27', 'D range')
    s = once(s, 'S24 收口见 `.csiv/s24/evidence/`', 'S25 收口见 `.csiv/s25/evidence/`', 'evidence path')
    s = once(s, '`.csiv/s24/evidence/s24-postgis-tests.log`', '`.csiv/s25/evidence/s25-postgis-tests.log`', 'evidence log')
    s = once(s, 'S1–S24 见 sprints 记录', 'S1–S25 见 sprints 记录', 'sprint range')
    s = once(s, '`docs/environment-matrix.md` §8–§28、`docs/sprints.md` S1–S24',
             '`docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S25', 'env/sprints range')
    s = once(s, '、S24 OurAirports 第二公开真实数据集零依赖 CSV 解析器/拉取脚本与公开基准落地；默认零依赖',
             '、S24 OurAirports 第二公开真实数据集零依赖 CSV 解析器/拉取脚本与公开基准落地、S25 OurAirports PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照延伸；默认零依赖', 'dep wiring')
    s = once(s, '、S24 OurAirports CSV 解析器/基准按三级中英规范迁移完成',
             '、S24 OurAirports CSV 解析器/基准、S25 OurAirports PostGIS 后端基准扩展按三级中英规范完成', 'docs comments')
    s = once(s, '、S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准；见 [value-dashboard.md](value-dashboard.md)',
             '、S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准、S25 补齐 OurAirports 第二数据集 PostGIS 后端对照基准（平面持久化/geography 球面与椭球临时与持久化/连接池生命周期）；见 [value-dashboard.md](value-dashboard.md)', 'slow loop')
    s24_line = 'S24（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐第二公开真实数据集 `OurAirports airports.csv` 解析器/拉取脚本/公开基准）'
    idx = s.find(s24_line)
    if idx < 0:
        raise SystemExit('S24 line missing')
    end = s.find('\n', idx)
    s25_line = ('S25（2026-12-27）：`ISpatialIndex` 维持 **L2**（把 OurAirports 第二公开数据集基准扩展到 PostGIS 平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池生命周期）'
                '——仅改 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档，不改库生产代码/解析器/后端实现/`Auto`、不 vendor 数据、不做版本 bump；86,611 机场/public domain 数据；'
                '基准新增 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_created=1 postgis_pool_reused=10 postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`、`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty`、`overall_criterion=ok`；'
                '如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值；四套构建 159/159、170/170、159/159、159/159；文档新增 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md) 与 D27。')
    s = s[:end + 1] + s25_line + '\n' + s[end + 1:]
    s = once(s, '**当前判级（S24）：双环成熟度 L3', '**当前判级（S25）：双环成熟度 L3', 'grade')
    s = once(s, '、S24 OurAirports 第二公开真实数据集解析器与公开基准落地）。**',
             '、S24 OurAirports 第二公开真实数据集解析器与公开基准落地、S25 第二数据集 PostGIS 平面持久化/geography 球面与椭球临时与持久化/连接池生命周期对照落地）。**', 'grade detail')
    return s


rw('docs/roadmap.md', upd_roadmap)


def upd_testing(s):
    s = once(s, 'S24 新增 3 项 OurAirports CSV 解析器/文件加载用例）',
             'S24 新增 3 项 OurAirports CSV 解析器/文件加载用例；S25 扩展 OurAirports PostGIS 后端基准但不新增库测试）', 'testing row')
    s = once(s, '**当前位置（S24，2026-12-27）**', '**当前位置（S25，2026-12-27）**', 'testing pos')
    s = once(s, '`airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`）、',
             '`airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`），S25 扩展 OurAirports PostGIS 后端对照 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_temp_isolation_ok=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`（零依赖对应 `available=0 expected=0` 且判据 ok）、', 'testing tokens')
    return s


rw('docs/testing-system.md', upd_testing)

BUILD_S25 = '''## OurAirports PostGIS backends and lifecycle checks (S25)

S25 extends `bench_spatial_index_airports` without touching any library
production code, parser, backend implementation or `Auto`. On the same 86,611
OurAirports airports it now adds: planar `PostGISPersistent` (unique table
`spatialai_bench_airport_p_<ticks>`, destroy/reopen with `reopen_ms` and
`postgis_persistent_built_rows=86611`), independent brute-force spherical
Haversine and WGS84 Vincenty references (`reference_backend=`), temporary
`PostGISGeography` / `PostGISGeographySpheroid` parity against those
references, persistent `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
tables (`_gp_` / `_gpe_` table names, reopen row count and same-mode temporary
parity), and a connection-pool lifecycle probe (`postgis_pool_created=1`,
`postgis_pool_reused=10`, `postgis_pool_temp_isolation_ok=ok`,
`postgis_pool_criterion=ok`). All existing memory/planar criteria remain in
`overall_criterion=ok`. No PostGIS speed threshold is asserted; recorded
PostGIS build/query times are slower than in-process Flat/RStarTree and are
disclosed as such.

```bash
export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3"
./build/s25-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
python3 .csiv/s25/check_tokens.py --mode postgis --log .csiv/s25/evidence/ourairports-public.log
```

With PostGIS and DSN configured the benchmark requires every new backend to
report `available=1 expected=1 parity=ok` (persistent also
`built_rows=86611 reopened_rows=86611 dropped=1 reopen_count_ok=ok`) and
`criterion=ok`, and the pool to report `created>=1 reused>=3 in_use=0
temp_isolation_ok=ok reuse_ok=ok criterion=ok`; zero-dependency/no-DSN builds
accept `available=0 expected=0 parity=ok criterion=ok` with pool statistics
zeroed. Both CI backend jobs validate their applicable tokens and upload
`ourairports-benchmark.txt` (12 jobs total). See
[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)
and §29 of [environment-matrix.md](environment-matrix.md).

'''


def upd_build(s):
    return once(s, '## Radiance field / 3DGS PLY (S4)', BUILD_S25 + '## Radiance field / 3DGS PLY (S4)', 'build insert')


rw('docs/build.md', upd_build)

MODULES_ADD = '''// S25: OurAirports benchmark now covers PostGIS backends and lifecycle
// bench_spatial_index_airports reports postgis_persistent_built_rows=86611,
// postgis_geography_persistent_parity=ok, postgis_geography_spheroid_persistent_parity=ok,
// postgis_pool_temp_isolation_ok=ok, postgis_pool_criterion=ok, overall_criterion=ok;
// independent bruteforce_spherical / bruteforce_wgs84_vincenty references and
// connection-pool lifecycle checks are benchmark-only (no library API change).
'''


def upd_modules(s):
    anchor = 'ISpatialIndex& backend = *index;  // H3 uses its own spherical seam;'
    if anchor not in s:
        raise SystemExit('modules anchor missing')
    return s.replace(anchor, MODULES_ADD + anchor, 1)


rw('docs/modules.md', upd_modules)


def upd_readme(s):
    s24 = '- [S24 OurAirports second dataset report](docs/s24-ourairports-second-dataset-report.md)'
    idx = s.find(s24)
    if idx < 0:
        raise SystemExit('readme S24 missing')
    end = s.find('\n', idx)
    s25 = ('- [S25 OurAirports PostGIS backends report](docs/s25-ourairports-postgis-backends-report.md) — extends the OurAirports 86,611-airport benchmark to planar `PostGISPersistent`, geodesic `PostGISGeography` / `PostGISGeographySpheroid` temporary and persistent tables, independent spherical Haversine and WGS84 Vincenty brute-force references, and a connection-pool lifecycle probe; planar persistent reopens report `postgis_persistent_built_rows=86611`, geography persistent parity reports `postgis_geography_persistent_parity=ok` / `postgis_geography_spheroid_persistent_parity=ok`, pool reports `postgis_pool_temp_isolation_ok=ok postgis_pool_criterion=ok`, and `overall_criterion=ok`; zero-dependency/no-DSN runs accept `available=0 expected=0` with criteria ok; no library/backend/`Auto` changes, no PostGIS speed threshold, 159/170 tests unchanged, `ISpatialIndex` stays L2')
    s = s[:end + 1] + s25 + '\n' + s[end + 1:]
    s = once(s, 'architecture seams, S0–S24 evolution', 'architecture seams, S0–S25 evolution', 'readme range')
    return s


rw('README.md', upd_readme)


def upd_readme_zh(s):
    s24 = '[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)'
    idx = s.find(s24)
    if idx < 0:
        raise SystemExit('readme zh S24 missing')
    end = s.find('\n', idx)
    s25 = ('[s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)（S25：在 OurAirports 86,611 机场基准上扩展到平面 `PostGISPersistent`、geography 球面/椭球临时与持久化表、独立 Haversine/Vincenty 暴力参考及连接池生命周期探针；平面持久化重开 `postgis_persistent_built_rows=86611`，geography 持久化 parity `postgis_geography_persistent_parity=ok`/`postgis_geography_spheroid_persistent_parity=ok`，连接池 `postgis_pool_temp_isolation_ok=ok`/`postgis_pool_criterion=ok`，末行 `overall_criterion=ok`；零依赖/无 DSN 允许 `available=0 expected=0` 且判据 ok；不改库实现/`Auto`，不设 PostGIS 速度阈值，测试计数 159/170 不变，`ISpatialIndex` 维持 L2）、')
    s = s[:end + 1] + s25 + '\n' + s[end + 1:]
    s = once(s, 'S0–S24 演进', 'S0–S25 演进', 'readme zh range')
    return s


rw('docs/README.zh-CN.md', upd_readme_zh)

CHANGELOG_S25 = '''- S25: OurAirports second-dataset PostGIS backends and lifecycle benchmark
  (`ISpatialIndex` stays **L2**) — `bench_spatial_index_airports` now appends
  planar `PostGISPersistent` (`spatialai_bench_airport_p_<ticks>`, destroy/reopen
  and `postgis_persistent_built_rows=86611`), temporary `PostGISGeography` /
  `PostGISGeographySpheroid` parity against independent brute-force spherical
  Haversine and WGS84 Vincenty references (`reference_backend=`), persistent
  `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`
  (`_gp_`/`_gpe_` tables, reopen row count, same-mode temporary parity), and a
  connection-pool lifecycle probe (`postgis_pool_created=1`,
  `postgis_pool_reused=10`, `postgis_pool_in_use=0`,
  `postgis_pool_temp_isolation_ok=ok`, `postgis_pool_criterion=ok`) with
  `overall_criterion=ok`. No library production code, parser, backend
  implementation or `Auto` changes; dataset not vendored; no version bump.
  Four build matrix passes keep 159/159, 170/170, 159/159 and 159/159 with
  all 3 `ourairports_*` tests passing; PostGIS build/query times are honestly
  disclosed as slower than in-process Flat/RStarTree and no PostGIS speed
  threshold is asserted. Both CI backend jobs validate the new tokens and
  upload `ourairports-benchmark.txt` (12 jobs total). Report
  `docs/s25-ourairports-postgis-backends-report.md`, ADR D27,
  environment-matrix section 29, build/modules/roadmap/sprints/
  testing-system/README/README.zh-CN/ledger/dashboard/process overview
  (`docs/design-development-process-overview.md`) updated; evidence in
  `.csiv/s25/`.
'''


def upd_changelog(s):
    if not s.endswith('\n'):
        s += '\n'
    return s + CHANGELOG_S25


rw('CHANGELOG.md', upd_changelog)
print('docs2 updated')