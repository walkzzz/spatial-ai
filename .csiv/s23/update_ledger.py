import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
if d.get('sprint') not in ('S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN', 'S23-RSTAR-BULK-LOAD'):
    raise SystemExit('unexpected ledger sprint: ' + str(d.get('sprint')))
d['sprint'] = 'S23-RSTAR-BULK-LOAD'
d['updated'] = '2026-12-27'
sp = [s for s in d['seams'] if s['seam'] == 'ISpatialIndex'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    raise SystemExit('unexpected ISpatialIndex level/criterion_met')

target_add = '；S23 显式 RStarTreeBulkLoad 外部 STR 批量装载后端（复用 S16 自适应分桶，经 IDataStream 调用 createAndBulkLoadNewRTree(BLM_STR, RV_RSTAR)；Auto 不自动切换；ASan 修复 getData/流载荷所有权泄漏）✅'
if target_add not in sp['target']:
    sp['target'] += target_add

rationale_add = (' S23 新增显式 SpatialIndexBackend::RStarTreeBulkLoad（name rstar_bulk）：RStarTreeSpatialIndex '
                 '构造参数 bulk_load=false，build() 复用 S16 自适应分桶与退化 expanded_high，经 BucketBulkStream : '
                 'sidx::IDataStream 每桶返回一个 RTree::Data，调用 RTree::createAndBulkLoadNewRTree(BLM_STR, stream, '
                 '*storage_, 0.7, 16, 16, 2, RV_RSTAR, root_id_) 批量装载桶目录；返回空则释放并保持 dirty；非 bulk 路径逐桶 '
                 'insertData 不变；工厂在有 libspatialindex 时返回 RStarTreeSpatialIndex(true)，零依赖返回 nullptr，Auto 仍选 '
                 'rtree/flat；read_payload/read_cell_payload 对 IData::getData 调用方拥有拷贝执行 delete[]，BucketBulkStream 以 '
                 'unique_ptr<uint8_t[]> 持有同步 bulk load 载荷，ASan/UBSan with libspatialindex 156/156 无泄漏；'
                 '公开 GeoNames cities1000 degree/metric 两套 parity=ok、build_speedup=2.98/2.81，如实披露 bulk 查询 P50 '
                 '慢于逐桶 RStarTree，不宣称查询加速；ISpatialIndex 维持 L2。')
if 'S23 新增显式 SpatialIndexBackend::RStarTreeBulkLoad' not in sp['level_rationale']:
    sp['level_rationale'] += rationale_add

criterion_add = ('; S23 附加（预登记未下调）：新增 SpatialIndexBackend::RStarTreeBulkLoad（name rstar_bulk），'
                 'make_spatial_index 在有 libspatialindex 时返回非空后端、零依赖返回 nullptr，Auto 仍为 rtree/flat 不选新后端；'
                 'build() 复用 S16 自适应分桶（每桶目标 32 点）并经 IDataStream 调用 '
                 'createAndBulkLoadNewRTree(BLM_STR, 0.7, 16, 16, 2, RV_RSTAR)，返回空指针释放并保持 dirty，未 build 时查询惰性触发，'
                 '重复 build 幂等，build 后插入/clear 重插与 RStarTree 一致；度制/米制夹具与 Flat/RStarTree 的 radius/bbox/nearest '
                 'parity（距离 ≤1e-9），覆盖闭区间、重复/负 id、空、单点、全同坐标退化；公开 GeoNames cities1000（135,233 城市、'
                 '100 查询）bench_spatial_index_rstar_bulk 在 degree 与 ×10,000 metric 两套均要求 rstar_available=1 '
                 'rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok metric_parity=ok '
                 'metric_availability_criterion=ok criterion=ok 且 rstar_bulk_build_ms <= rstar_build_ms（build_speedup >= 1.00），'
                 '零依赖/无库允许 rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok '
                 'availability_criterion=ok criterion=ok；ASan/UBSan 启用 libspatialindex 需 detect_leaks=1 无泄漏；'
                 '零依赖/SpatialIndex=OFF 156/156、全后端 /WX 167/167、Clang 18+PostGIS 156/156、ASan/UBSan+libspatialindex 156/156；'
                 '全仓 clang-format 0；S16 RStarTree 与 S22 geography 持久化回归不回退')
if 'S23 附加（预登记未下调）' not in sp['criterion']:
    sp['criterion'] += criterion_add

measured_add = ('; S23 RStarTreeBulkLoad（build/s23-postgis，cities=135233 accepted=135233 skipped=0 queries=100 '
                'city_queries=80 uniform_queries=20）：degree Flat build 1.945446 ms、RStarTree build 12.878882 ms'
                '（insert 1.337263 + finalize 11.541619）、RStarTreeBulkLoad build 4.320424 ms（insert 1.229866 + finalize '
                '3.090558）、build_speedup=2.980930112；P50 radius/bbox/nearest RStarTree 0.0069405/0.007085/0.0078555 ms、'
                'Bulk 0.0097375/0.012367/0.018577 ms（hits 308.87/378.85 三后端一致）；metric RStarTree build 12.599262 ms、'
                'Bulk 4.490270 ms、metric_build_speedup=2.805902986，P50 RStarTree 0.007138/0.007615/0.0080645 ms、Bulk '
                '0.0136405/0.012438/0.011361 ms；两套 parity=ok metric_parity=ok availability_criterion=ok '
                'metric_availability_criterion=ok criterion=ok overall_criterion=ok；如实披露 bulk 构建快约 2.8–3.0× 但本次查询 '
                'P50 慢于既有 RStarTree，不宣称查询加速、不设过紧速度阈值；零依赖/无库 rstar_available=0 rstar_bulk_available=0 '
                'rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok（metric 同）退出 0；四套构建：零依赖 156/156、'
                '全后端 /WX 167/167、Clang 18+PostGIS 156/156、ASan/UBSan+libspatialindex 156/156（detect_leaks=1 无泄漏；'
                '修复前 getData 40,412 bytes/1973 allocations 与流载荷 24 bytes/6 allocations）；S16 bench_spatial_index_dataset '
                '回归零依赖与全后端 rc=0；S22 bench_spatial_index_postgis_geography_persistent 回归 sphere_parity=ok '
                'spheroid_parity=ok reopen_count_ok=ok parity=ok criterion=ok；全仓格式 0')
if 'S23 RStarTreeBulkLoad（build/s23-postgis' not in sp['measured']:
    sp['measured'] += measured_add

sp['gap'] = ('S23 新增显式 RStarTreeBulkLoad（rstar_bulk）外部 STR 批量装载后端并修复 libspatialindex getData/流载荷泄漏；'
             '仍无完整 geography PostGIS 函数面；公开真实数据集仍仅 GeoNames cities1000 一个（metric ×10,000 套件为同一数据缩放，'
             '不冒充第二数据集）；兼容 RTree/Auto 仍为点级 R*-tree（不自动切换 RStarTree/RStarTreeBulkLoad/PostGIS/'
             'PostGISGeography/PostGISGeographySpheroid/PostGISPersistent/PostGISGeographyPersistent/'
             'PostGISGeographySpheroidPersistent）；bulk-load 仅内存存储管理器一次性装载，未接入外部文件流式索引/磁盘存储，'
             '且本次查询 P50 慢于既有 RStarTree；连接池仅进程内、后端实例生命周期持有一条租约，无外部/跨进程 PgBouncer 协议或异步/流水线租借；'
             'PostGIS 平面/持久化查询 P50 约 0.23–0.49 ms、慢于进程内 Flat 约 3.0–4.0×；geography 临时表构建约 1.94–2.60 s、'
             '持久化表构建约 7.40–7.49 s，查询走本机 TCP，均如实披露、不设速度阈值。')
sp['next_action'] = ('扩展第二公开真实数据集（如 OSM POI）对照、完整 geography 函数面；'
                     '评估外部/跨进程连接池与异步/流水线租借模型；评估 bulk-load 查询延迟回退（若查询延迟成为目标，复核树拓扑/桶参数或回退逐桶 RStarTree）；'
                     '若显式 RStarTreeBulkLoad 桶策略/装载方式或公开基准变更，复跑 bench_spatial_index_rstar_bulk 与 bench_spatial_index_dataset（D25 revisit trigger）；'
                     '若 geography 持久化表结构/索引/事务语义变更，复跑 bench_spatial_index_postgis_geography_persistent（D24 revisit trigger）；'
                     '若连接池配置/分桶/清理语义或公开基准变更，复跑 bench_spatial_index_postgis_pool（D23 revisit trigger）；'
                     '若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography、'
                     'bench_spatial_index_postgis_spheroid、bench_spatial_index_postgis_persistent、bench_spatial_index_postgis_pool 与 '
                     'bench_spatial_index_postgis_geography_persistent（D19–D24）；'
                     '若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）。')
for ev in ('benchmarks/bench_spatial_index_rstar_bulk.cpp',
           'docs/s23-rstar-bulk-load-report.md'):
    if ev not in sp['evidence']:
        sp['evidence'].append(ev)

p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('ledger updated:', d['sprint'], sp['level'], sp['criterion_met'], len(sp['evidence']))