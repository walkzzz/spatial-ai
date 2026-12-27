import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
if d.get('sprint') not in ('S21-POSTGIS-CONNECTION-POOL', 'S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN'):
    raise SystemExit('unexpected ledger sprint: ' + str(d.get('sprint')))
d['sprint'] = 'S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN'
d['updated'] = '2026-12-27'
sp = [s for s in d['seams'] if s['seam'] == 'ISpatialIndex'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    raise SystemExit('unexpected ISpatialIndex level/criterion_met')

target_add = '；S22 PostGIS geography 持久化业务表与显式事务（PostGISGeographyPersistent/PostGISGeographySpheroidPersistent、make_postgis_geography_persistent_spatial_index/make_postgis_geography_spheroid_persistent_spatial_index 返回 IPostGISPersistentIndex、普通表 + _geom/_geog 双 GiST、同名重开恢复行数、begin/commit/rollback 事务、clear/drop_table）✅'
if target_add not in sp['target']:
    sp['target'] += target_add

rationale_add = (' S22 将 S20 持久化业务表/显式事务 API 扩展到 S18/S19 geography 后端（球面与 WGS84 椭球）：新增枚举 '
                 'PostGISGeographyPersistent/PostGISGeographySpheroidPersistent 与两个返回 std::unique_ptr<IPostGISPersistentIndex> '
                 '的工厂（名称 postgis_geography_persistent/postgis_geography_spheroid_persistent；表名白名单 '
                 '[a-z_][a-z0-9_]{0,57} 拒绝 pg_，默认 spatialai_geo_persistent_points，环境变量 SPATIALAI_POSTGIS_TABLE）；'
                 'PostGISGeographySpatialIndex 改继承 IPostGISPersistentIndex：普通表 (entry_id, lon, lat, geom geometry(Point,4326), '
                 'geog geography(Point,4326)) + GiST <table>_geom/<table>_geog，schema 探针拒绝不兼容同名表，SELECT count(*) 恢复 size_，'
                 '析构保留表与同名重开直接查询，clear() 仅 TRUNCATE，drop_table() 显式删表并失效；显式事务 begin/commit/rollback '
                 '（事务内 build 只 flush 不提交、clear 可回滚、rollback 恢复 size 快照并清 pending、事务中 drop_table false）；'
                 '查询 SQL 使用白名单校验后的动态表名，球面 S18 与 WGS84 椭球 S19 查询语义/闭区间/米制距离不变，S17/S20/S21 与 Auto 不变；'
                 '公开 GeoNames cities1000 基准两模式 available=1 reopen_count_ok=ok parity=ok criterion=ok；ISpatialIndex 维持 L2。')
if 'S22 将 S20 持久化业务表/显式事务 API 扩展到 S18/S19 geography 后端' not in sp['level_rationale']:
    sp['level_rationale'] += rationale_add

criterion_add = ('; S22 附加（预登记未下调）：新增 SpatialIndexBackend::PostGISGeographyPersistent / '
                 'PostGISGeographySpheroidPersistent 与 make_postgis_geography_persistent_spatial_index(dsn, table) / '
                 'make_postgis_geography_spheroid_persistent_spatial_index(dsn, table) 返回 std::unique_ptr<IPostGISPersistentIndex>，'
                 'name() 分别为 postgis_geography_persistent / postgis_geography_spheroid_persistent；table==nullptr 读 '
                 'SPATIALAI_POSTGIS_TABLE 否则默认 spatialai_geo_persistent_points，表名白名单 [a-z_][a-z0-9_]{0,57} 拒绝 pg_ 前缀，'
                 '非法表名/坏 DSN/同名不兼容平面表/零依赖返回 nullptr；普通表 + <table>_geom/<table>_geog 双 GiST，析构保留同名重开恢复 '
                 'count(*) 行数并直接查询，clear() 仅 TRUNCATE，drop_table() 删除并使对象失效且事务中返回 false；显式 begin/commit/rollback '
                 '事务（事务外 commit/rollback false、重复 begin false、事务内未提交行可见/rollback 消失且 size 恢复、事务内 build 不提交、'
                 'commit 先刷 pending、事务内 clear 可回滚、未刷 pending 回滚丢弃）；球面持久化与 geo_ref_radius/bbox/nearest、椭球持久化与 '
                 'geo_ref_spheroid_radius/nearest 用例逐项 parity（椭球距离容差 1e-2）；公开 GeoNames cities1000（135,233 城市、100 查询）'
                 'geography persistent benchmark 配置 DSN 时要求 geography_persistent_available=1 geography_spheroid_persistent_available=1 '
                 'geography_persistent_expected=1 geography_spheroid_persistent_expected=1、两模式 built_rows=reopened_rows=135233 dropped=1、'
                 'reopen_count_ok=ok sphere_parity=ok spheroid_parity=ok parity=ok availability_criterion=ok criterion=ok，不设速度阈值；'
                 '零依赖/无 DSN 允许两模式 available=0 expected=0 且 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok；'
                 '零依赖 154/154、全后端 /WX 165/165、Clang 18+PostGIS 154/154、ASan/UBSan+PostGIS 154/154；全仓 clang-format 0；'
                 'S21 连接池、S20 持久化、S19 椭球、S18 球面、S17 平面、S16 RStarTree 公开基准与旧合成 bench_spatial_index 不回退')
if 'S22 附加（预登记未下调）' not in sp['criterion']:
    sp['criterion'] += criterion_add

measured_add = ('; S22 geography 持久化（build/s22-postgis，DSN 已设，cities=135233 accepted=135233 skipped=0 queries=100 '
                'city_queries=80 uniform_queries=20）：球面 geography_persistent_available=1 built_rows=135233 '
                'reopened_rows=135233 dropped=1，构建 7402.587515 ms（insert 1.019232 + finalize 7401.568283），重开 '
                'reopen_ms=11.440752；100 km 命中均值 335.99、P50 0.6765105 ms（P85 1.61870775 / P95 2.3681911）；500 km '
                '命中均值 4783.81、P50 4.642254 ms（P85 17.20224025 / P95 23.24816625）；2° bbox 命中均值 378.85、P50 '
                '0.454007 ms（P85 0.94003765 / P95 1.18880635）；nearest P50 0.3666505 ms（P85 0.4842955 / P95 0.61709595）；'
                '椭球 geography_spheroid_persistent_available=1 built_rows=135233 reopened_rows=135233 dropped=1，构建 '
                '7485.457273 ms（insert 1.043395 + finalize 7484.413878），重开 reopen_ms=11.906775；100 km 命中均值 335.7、'
                'P50 1.18266 ms（P85 3.7112639 / P95 5.52441485）；500 km 命中均值 4774.34、P50 10.1917185 ms（P85 '
                '47.4423689 / P95 64.9809125）；2° bbox P50 0.505618 ms（P85 0.99622955 / P95 1.3225547）；nearest P50 '
                '0.917642 ms（P85 1.39626935 / P95 1.75741125）；sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok '
                'parity=ok availability_criterion=ok criterion=ok；如实披露本机 TCP + 普通表 WAL + 双 GiST 使全量构建约 7.40 s'
                '（球面）/7.49 s（椭球）、高于临时表后端约 1.94–2.60 s，重开约 11.4–11.9 ms，不设速度阈值、不宣称速度优势；'
                '零依赖/无 DSN 两模式 available=0 expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok '
                '退出 0；四套构建：零依赖 154/154、PostGIS+Ceres+GTSAM+libspatialindex /WX 165/165、Clang 18+PostGIS 154/154、'
                'ASan/UBSan+PostGIS 154/154；S21 连接池回归 postgis_pool_available=1 pool_reuse_ok=ok parity=ok criterion=ok'
                '（构建 3047.220998 ms、重开 9.444837 ms）；S20 持久化回归 postgis_persistent_available=1 parity=ok criterion=ok'
                '（构建 3021.195248 ms、重开 10.156878 ms）；S19 椭球回归 postgis_geography_spheroid_available=1 parity=ok '
                'criterion=ok（构建 1943.285999 ms，100 km/500 km/2° bbox/nearest P50 0.929974/5.311947/0.4143745/0.620422 ms）；'
                'S18 球面回归 postgis_geography_available=1 parity=ok criterion=ok（构建 2595.766763 ms，P50 '
                '0.655052/2.249893/0.412043/0.379301 ms）；S17 平面回归 postgis_available=1 parity=ok criterion=ok（构建 '
                '1362.471511 ms）；S16 公开基准回归 parity=ok criterion=ok/metric_parity=ok metric_criterion=ok；旧合成 '
                'bench_spatial_index parity=ok，Auto/RTree 仍 rtree')
if 'S22 geography 持久化（build/s22-postgis' not in sp['measured']:
    sp['measured'] += measured_add

sp['gap'] = ('S22 将 S20 持久化业务表/显式事务 API 扩展到 geography 球面与 WGS84 椭球（PostGISGeographyPersistent/'
             'PostGISGeographySpheroidPersistent、普通表 + <table>_geom/<table>_geog 双 GiST、同名重开恢复行数、显式 begin/commit/rollback、'
             'clear/drop_table；公开 GeoNames 两模式 available=1 reopen_count_ok=ok parity=ok criterion=ok）；'
             '仍无完整 geography PostGIS 函数面；公开真实数据集仍仅 GeoNames cities1000 一个（metric ×10,000 套件为同一数据缩放，不冒充第二数据集）；'
             '兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree/PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent/'
             'PostGISGeographyPersistent/PostGISGeographySpheroidPersistent）；未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load；'
             '连接池仅进程内、后端实例生命周期持有一条租约，无外部/跨进程 PgBouncer 协议或异步/流水线租借；'
             'PostGIS 平面/持久化查询 P50 约 0.23–0.49 ms、慢于进程内 Flat 约 3.0–4.0×；geography 临时表构建约 1.94–2.60 s、持久化表构建约 7.40–7.49 s，'
             '查询走本机 TCP，均如实披露、不设速度阈值。')
sp['next_action'] = ('扩展第二公开真实数据集（如 OSM POI）对照、完整 geography 函数面；'
                     '评估外部/跨进程连接池与异步/流水线租借模型；评估 libspatialindex 外部 bulk-load 接口；'
                     '若 geography 持久化表结构/索引/事务语义变更，复跑 bench_spatial_index_postgis_geography_persistent（D24 revisit trigger）；'
                     '若连接池配置/分桶/清理语义或公开基准变更，复跑 bench_spatial_index_postgis_pool（D23 revisit trigger）；'
                     '若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography、'
                     'bench_spatial_index_postgis_spheroid、bench_spatial_index_postgis_persistent、bench_spatial_index_postgis_pool 与 '
                     'bench_spatial_index_postgis_geography_persistent（D19–D24）；'
                     '若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）。')
for ev in ('benchmarks/bench_spatial_index_postgis_geography_persistent.cpp',
           'docs/s22-postgis-geography-persistent-txn-report.md'):
    if ev not in sp['evidence']:
        sp['evidence'].append(ev)

p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('ledger updated:', d['sprint'], sp['level'], sp['criterion_met'], len(sp['evidence']))