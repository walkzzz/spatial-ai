#!/usr/bin/env python3
import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
sp = next(s for s in d['seams'] if s['seam'] == 'ISpatialIndex')
assert sp['level'] == 'L2'
assert 'S20 持久化' not in sp['target']

sp['target'] += '；S20 PostGISPersistent 持久化普通表 + 显式事务 API ✅'
sp['level_rationale'] += (
    ' S20 新增显式 SpatialIndexBackend::PostGISPersistent（名称 postgis_persistent）与 '
    'make_postgis_persistent_spatial_index(dsn, table) / IPostGISPersistentIndex（table_name、'
    'begin_transaction、commit_transaction、rollback_transaction、in_transaction、pending_inserts、'
    'drop_table）；表名白名单 [a-z_][a-z0-9_]{0,57}（≤58 字节、拒绝 pg_ 前缀）校验，普通表 '
    '<table>(entry_id,x,y,geom geometry(Point,0)) + <table>_gist GiST；析构保留表与行、同名重开 '
    'SELECT count(*) 恢复 size_ 并直接查询，clear() 仅 TRUNCATE、drop_table() DROP 并失效；显式事务内 '
    'insert 缓冲、build COPY 不提交且事务内可见、commit 先刷 pending 再提交、rollback 恢复行与 size_、'
    '事务内 clear 参与事务、无事务 build 单事务提交、失败安全回滚不抛异常；公开 GeoNames cities1000'
    '（135,233 城市、100 查询）上 postgis_persistent_available=1 reopen_count_ok=ok parity=ok '
    'criterion=ok；零依赖/无 DSN 返回 nullptr、Auto 不自动选 PostGISPersistent、S17/S18/S19 语义不变；'
    'ISpatialIndex 维持 L2。'
)
sp['criterion'] += (
    '; S20 附加（预登记未下调）：有效 DSN 时 make_spatial_index(PostGISPersistent) 非空且 '
    'name()==postgis_persistent，make_postgis_persistent_spatial_index(dsn, table) 仅接受小写 ASCII '
    '表名 [a-z_][a-z0-9_]{0,57}（≤58 字节，拒绝 pg_ 前缀、空串、大写、分号、连字符、数字开头、超长），'
    '非法表名或缺失/非法 DSN 返回 nullptr；table==nullptr 时读 SPATIALAI_POSTGIS_TABLE 否则默认 '
    'spatialai_persistent_points；持久化普通表 (entry_id,x,y,geom geometry(Point,0)) + <table>_gist GiST，'
    '析构保留表、同名重开恢复 size_ 并直接查询；clear() 仅 TRUNCATE、drop_table() DROP 并失效；'
    '显式 begin/commit/rollback 事务状态机（事务内 insert 缓冲、build COPY 不提交且事务内可见、'
    'commit 先刷 pending 再提交、rollback 恢复行与 size、事务内 clear 参与事务、无事务 build 单事务提交、'
    '失败安全回滚不抛异常）；与 Flat 在 radius/bbox 闭区间、nearest 容差 1e-9、重复/负 id、空索引、'
    'NaN/Inf 输入上 parity；Auto 与 S17/S18/S19 行为不变；公开 GeoNames cities1000（135,233 城市、100 查询）'
    '上 postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok '
    'availability_criterion=ok criterion=ok 退出 0，如实报告构建/重开/查询分位数，不设速度阈值；'
    '零依赖/无 DSN 构建允许 postgis_persistent_available=0 postgis_persistent_expected=0 '
    'reopen_count_ok=ok parity=ok criterion=ok 退出 0；零依赖 143/143、全后端 /WX 154/154、'
    'Clang 18 143/143、ASan 143/143；全仓 clang-format 0；S19 椭球、S18 球面、S17 平面 PostGIS、'
    'S16 RStarTree 公开基准与旧合成 bench_spatial_index（Auto/RTree 仍 rtree）不回退'
)
sp['measured'] += (
    '; S20 PostGISPersistent（普通表 <table>(entry_id, x, y, geom geometry(Point,0)) + <table>_gist；'
    '析构保留、同名重开；显式 BEGIN/COPY/COMMIT/ROLLBACK 状态机）公开 GeoNames 持久化基准'
    '（build/s20-postgis，DSN 已设，cities=135233 accepted=135233 skipped=0 queries=100 '
    'city_queries=80 uniform_queries=20）：postgis_persistent_available=1 postgis_persistent_expected=1 '
    'reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok，退出 0；'
    'built_rows=135233 reopened_rows=135233 dropped=1；构建 2021.007411 ms（insert 0.856131 + '
    'finalize 2020.15128），销毁后同名重开 reopen_ms=22.758549；1° 半径 P50 0.3552455 ms'
    '（P85 0.81502965 / P95 1.2081692；命中均值 217.65）；2° bbox P50 0.324323 ms（P85 0.66385445 / '
    'P95 0.93082745；命中均值 263.82）；nearest P50 0.214694 ms（P85 0.26558135 / P95 0.3389986）；'
    'Flat 对照 insert 1.406446 ms、半径 P50 0.102593 ms、bbox P50 0.114394 ms、nearest P50 0.099807 ms；'
    '如实披露本机 TCP + 普通表 WAL 写使构建约 2.02 s、查询慢于进程内 Flat 约 2.1–3.5×，'
    '不设速度阈值、不宣称速度优势；零依赖/无 DSN 基准 postgis_persistent_available=0 '
    'postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok '
    '退出 0；四套构建：零依赖 143/143、PostGIS+Ceres+GTSAM+libspatialindex /WX 154/154、'
    'Clang 18+PostGIS 143/143、ASan/UBSan+PostGIS 143/143；S19 椭球回归 '
    'postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok '
    'availability_criterion=ok criterion=ok（构建 1583.499697 ms，100 km P50 0.871343 ms、'
    '500 km 4.3776265 ms、bbox 0.350981 ms、nearest 0.58133 ms）；S18 球面 geography 回归 '
    'postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok '
    'criterion=ok（构建 1616.757385 ms，100 km P50 0.5832135 ms、500 km 2.001796 ms、'
    'bbox 0.352018 ms、nearest 0.307868 ms）；S17 平面 PostGIS 回归 postgis_available=1 '
    'postgis_expected=1 parity=ok availability_criterion=ok criterion=ok（构建 815.759139 ms，'
    '半径 P50 0.452588 ms、bbox 0.380067 ms、nearest 0.2417975 ms）；S16 公开基准回归 degree '
    '半径 16.14005861×/bbox 18.13139771×/nearest 12.07303037×、metric 19.58940457×/17.23024162×/'
    '13.35910026×，构建 11.973861/11.679069 ms，均 parity=ok criterion=ok；旧合成 bench_spatial_index '
    'points=100000 queries=200 parity=ok，Auto/RTree 仍 rtree'
)
old_gap_start = 'PostGIS/PostGISGeography/PostGISGeographySpheroid 后端仍仅临时表 + 单连接，无持久化业务表/连接池/事务 API；'
assert sp['gap'].startswith(old_gap_start), sp['gap'][:200]
sp['gap'] = (
    'S20 已为平面 PostGIS 增加持久化业务表与显式事务 API（PostGISPersistent：普通表、GiST、析构保留/同名重开、'
    'begin/commit/rollback、pending_inserts、clear/drop_table）；postgis_persistent_available=1 '
    'reopen_count_ok=ok parity=ok criterion=ok，构建约 2.02 s、重开约 22.8 ms、查询慢于进程内 Flat 约 2.1–3.5×；'
    '仍无连接池，且 PostGIS/PostGISGeography/PostGISGeographySpheroid 仍仅会话临时表 + 单连接'
    '（持久化/事务仅覆盖平面 PostGISPersistent）；'
) + sp['gap'][len(old_gap_start):]
sp['next_action'] = (
    'Phase 4：实现连接池与生命周期管理；将持久化业务表/事务 API 扩展到 PostGISGeography/'
    'PostGISGeographySpheroid；扩展第二公开真实数据集（如 OSM POI）对照、完整 geography 函数面；'
    '评估 libspatialindex 外部 bulk-load 接口；若分桶目标/容量或公开平面基准变更，复跑 '
    'bench_spatial_index_dataset（D17/D18 revisit trigger）；若 PostGIS 方案或 libpq/PostGIS 主版本变更，'
    '复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography、'
    'bench_spatial_index_postgis_spheroid 与 bench_spatial_index_postgis_persistent'
    '（D19/D20/D21/D22 revisit trigger）；若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准'
    '（D16 revisit trigger）'
)
for ev in ('benchmarks/bench_spatial_index_postgis_persistent.cpp', 'docs/s20-postgis-persistent-txn-report.md'):
    if ev not in sp['evidence']:
        sp['evidence'].append(ev)
d['sprint'] = 'S20-POSTGIS-PERSISTENT-TXN'
d['updated'] = '2026-12-26'
p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('ledger updated:', d['sprint'], sp['level'], sp['criterion_met'], len(sp['evidence']), 'evidence')