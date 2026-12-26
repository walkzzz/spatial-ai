import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
if d.get('sprint') not in ('S20-POSTGIS-PERSISTENT-TXN', 'S21-POSTGIS-CONNECTION-POOL'):
    raise SystemExit('unexpected ledger sprint: ' + str(d.get('sprint')))
d['sprint'] = 'S21-POSTGIS-CONNECTION-POOL'
d['updated'] = '2026-12-26'
sp = [s for s in d['seams'] if s['seam'] == 'ISpatialIndex'][0]
if not sp['level'] == 'L2' or not sp.get('criterion_met'):
    raise SystemExit('unexpected ISpatialIndex level/criterion_met')

target_add = '；S21 PostGIS 进程级连接池与生命周期管理（PostGISConnectionPoolConfig/Stats、configure/reset/stats API、四类 PostGIS 后端池化租约、健康校验、空闲/寿命淘汰、容量超时、ROLLBACK+DISCARD TEMP 隔离）✅'
if target_add not in sp['target']:
    sp['target'] += target_add

rationale_add = (' S21 新增进程级 PostGIS 连接池与生命周期管理：PostGISConnectionPoolConfig（max_connections=4、'
                 'checkout_timeout_ms=3000、idle_timeout_ms=60000、max_lifetime_ms=300000）、'
                 'PostGISConnectionPoolStats（max_connections/idle/in_use/created/reused/closed/discarded/timed_out）、'
                 'configure_postgis_connection_pool/reset_postgis_connection_pool/postgis_connection_pool_stats；'
                 'S17 PostGIS、S18 PostGISGeography、S19 PostGISGeographySpheroid、S20 PostGISPersistent 全部改为从'
                 '按规范化 DSN 分桶的进程级池租借 RAII 连接；容量上限 + checkout 超时、空闲/最大寿命淘汰、'
                 '锁外 PQstatus+SELECT 1 健康校验与失效连接丢弃重建、归还前 ROLLBACK 未决事务 + DISCARD TEMP '
                 '临时表隔离；有活动租约时 configure/reset 返回 false，零依赖桩返回 false/全 0 统计；'
                 '公开 GeoNames cities1000（135,233 城市、100 查询）上 pool_created=1 pool_reused=3 '
                 'temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok；'
                 'Auto、枚举与 S17–S20 查询/表结构/事务语义不变；ISpatialIndex 维持 L2。')
if 'S21 新增进程级 PostGIS 连接池与生命周期管理' not in sp['level_rationale']:
    sp['level_rationale'] += rationale_add

criterion_add = ('; S21 附加（预登记未下调）：有效 DSN 时 make_spatial_index(PostGIS/PostGISGeography/PostGISGeographySpheroid) '
                 '与 make_postgis_persistent_spatial_index 全部从进程级连接池租借连接；PostGISConnectionPoolConfig '
                 '默认 max_connections=4、checkout_timeout_ms=3000、idle_timeout_ms=60000、max_lifetime_ms=300000；'
                 'configure 拒绝 max_connections=0 或负毫秒值、有活动租约时 configure/reset 返回 false 且状态不变；'
                 '顺序创建/销毁平面、geography、persistent 后端复用同一物理连接（created=1、reused 递增），临时表新实例 '
                 'size=0/查询为空（DISCARD TEMP），持久化表重开保留行；max_connections=1 时第二实例超时返回 nullptr 且 '
                 'timed_out 递增，释放后复用；idle_timeout_ms/max_lifetime_ms 超时后淘汰并新建（closed 递增、reused=0）；'
                 '独立 libpq 会话 pg_terminate_backend 后新实例丢弃失效连接（discarded/closed 递增、created=2、'
                 'reused=0）并成功返回有效后端；公开 GeoNames cities1000（135,233 城市、100 查询）上 '
                 'pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1、'
                 'pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok '
                 'postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok，'
                 '不设速度阈值；零依赖/无 DSN 构建允许 postgis_pool_available=0 postgis_pool_expected=0 '
                 'temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok；'
                 '零依赖 148/148、全后端 /WX 159/159、Clang 18+PostGIS 148/148、ASan/UBSan+PostGIS 148/148；'
                 '全仓 clang-format 0；Auto 与 S17–S20 语义不变；S20 持久化、S19 椭球、S18 球面、S17 平面、S16 RStarTree '
                 '公开基准与旧合成 bench_spatial_index（Auto/RTree 仍 rtree）不回退')
if 'S21 附加（预登记未下调）' not in sp['criterion']:
    sp['criterion'] += criterion_add

measured_add = ('; S21 连接池生命周期（build/s21-postgis，DSN 已设，cities=135233 accepted=135233 skipped=0 queries=100 '
                'city_queries=80 uniform_queries=20）：pool_backend=postgis_persistent available=1 built_rows=135233 '
                'reopened_rows=135233 dropped=1；pool_config_max=4 pool_checkout_timeout_ms=3000 '
                'pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000；pool_created=1 pool_reused=3 '
                'pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1；temp_isolation_ok=ok '
                'reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok '
                'availability_criterion=ok criterion=ok；构建 3048.579783 ms（insert 0.897987 + finalize 3047.681796），'
                '池化重开 reopen_ms=8.634986；1° 半径 P50 0.4091115 ms（P85 1.0222883 / P95 1.22529105；命中 217.65）；'
                '2° bbox P50 0.440293 ms（P85 0.8472961 / P95 1.32804265；命中 263.82）；nearest P50 0.353809 ms'
                '（P85 0.47580055 / P95 0.5818545）；Flat 对照 insert 1.815937 ms、半径 P50 0.1204505 ms、bbox P50 '
                '0.133559 ms、nearest P50 0.1179895 ms；如实披露本机 TCP + 普通表 WAL 写使构建约 3.05 s、查询慢于'
                '进程内 Flat 约 3.0–3.4×，不设速度阈值、不宣称速度优势；零依赖/无 DSN 基准 postgis_pool_available=0 '
                'postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok '
                'availability_criterion=ok criterion=ok 退出 0；四套构建：零依赖 148/148、PostGIS+Ceres+GTSAM+'
                'libspatialindex /WX 159/159、Clang 18+PostGIS 148/148、ASan/UBSan+PostGIS 148/148；S20 持久化回归 '
                'postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok（构建 2848.677343 ms、'
                '重开 8.989024 ms）；S19 椭球回归 postgis_geography_spheroid_available=1 parity=ok criterion=ok'
                '（构建 1789.719017 ms，100 km P50 1.1241475 ms、500 km 5.476343 ms、bbox 0.47331 ms、nearest 0.84274 ms）；'
                'S18 球面 geography 回归 postgis_geography_available=1 parity=ok criterion=ok（构建 2051.504491 ms，'
                '100 km 0.685305 ms、500 km 2.7007885 ms、bbox 0.4476685 ms、nearest 0.4249485 ms）；S17 平面 PostGIS '
                '回归 postgis_available=1 parity=ok criterion=ok（构建 1064.754899 ms，半径 0.4779405 ms、bbox 0.4933335 ms、'
                'nearest 0.314671 ms）；S16 公开基准回归 degree 构建 14.539215 ms、metric 构建 12.122937 ms，均 '
                'parity=ok criterion=ok；旧合成 bench_spatial_index points=100000 queries=200 parity=ok，Auto/RTree 仍 rtree')
if 'S21 连接池生命周期（build/s21-postgis' not in sp['measured']:
    sp['measured'] += measured_add

sp['gap'] = ('S21 已实现进程级 PostGIS 连接池与生命周期管理（PostGISConnectionPoolConfig/Stats/configure/reset/stats；'
             '四类 PostGIS 后端池化租约；按规范化 DSN 分桶 max=4/checkout=3000/idle=60000/lifetime=300000；'
             '容量超时、空闲/寿命淘汰、SELECT 1 健康校验、失效重建、归还 ROLLBACK + DISCARD TEMP 隔离；'
             'pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok parity=ok criterion=ok）；'
             '仍无 geography 持久化业务表/事务（PostGISGeography/PostGISGeographySpheroid 仍仅会话临时表，持久化/事务仅平面 PostGISPersistent）；'
             'geography 未实现完整 PostGIS 函数面（椭球模式覆盖 within_radius 与 nearest 的 use_spheroid=true 距离口径）；'
             '公开真实数据集仍仅 GeoNames cities1000 一个（metric ×10,000 套件为同一数据缩放，不冒充第二数据集）；'
             '兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree/PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent）；'
             '未引入 libspatialindex createAndBulkLoadNewRTree 外部流式 bulk-load；RStarTree 构建约 12.1–14.5 ms 仍高于 Flat 约 1.4–2.7 ms；'
             '连接池仅进程内、后端实例生命周期持有一条租约，无外部/跨进程 PgBouncer 协议或异步/流水线租借；'
             'PostGIS 平面/持久化查询 P50 约 0.31–0.49 ms、慢于进程内 Flat 约 3.0–4.0×；geography 构建约 1.79–2.05 s、查询走本机 TCP，均如实披露、不设速度阈值。')
sp['next_action'] = ('补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）；扩展第二公开真实数据集（如 OSM POI）对照、完整 geography 函数面；'
                     '评估外部/跨进程连接池与异步/流水线租借模型；评估 libspatialindex 外部 bulk-load 接口；'
                     '若连接池配置/分桶/清理语义或公开基准变更，复跑 bench_spatial_index_postgis_pool（D23 revisit trigger）；'
                     '若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography、'
                     'bench_spatial_index_postgis_spheroid、bench_spatial_index_postgis_persistent 与 bench_spatial_index_postgis_pool（D19–D23）；'
                     '若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）。')
for ev in ('benchmarks/bench_spatial_index_postgis_pool.cpp', 'docs/s21-postgis-connection-pool-report.md'):
    if ev not in sp['evidence']:
        sp['evidence'].append(ev)

p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('ledger updated:', d['sprint'], sp['level'], sp['criterion_met'], len(sp['evidence']))