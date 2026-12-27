import json
from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/value-ledger.json')
d = json.loads(p.read_text(encoding='utf-8'))
if d.get('sprint') not in ('S23-RSTAR-BULK-LOAD', 'S24-OURAIRPORTS-SECOND-DATASET'):
    raise SystemExit('unexpected ledger sprint: ' + str(d.get('sprint')))
d['sprint'] = 'S24-OURAIRPORTS-SECOND-DATASET'
d['updated'] = '2026-12-27'
sp = [s for s in d['seams'] if s['seam'] == 'ISpatialIndex'][0]
if sp['level'] != 'L2' or not sp.get('criterion_met'):
    raise SystemExit('unexpected ISpatialIndex level/criterion_met')

target_add = '；S24 第二公开真实数据集 OurAirports airports.csv 零依赖 RFC4180 CSV 解析器/固定 commit/SHA-256 拉取脚本/86,611 机场公开基准（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS parity，缓存不 vendor，既有后端零修改）✅'
if target_add not in sp['target']:
    sp['target'] += target_add

rationale_add = (' S24 新增 OurAirports 第二公开真实数据集支持：modules/gis/include/spatialai/gis/ourairports.hpp 与 '
                 'modules/gis/src/ourairports.cpp 提供零依赖 RFC4180 CSV 解析器 parse_ourairports_airports/'
                 'load_ourairports_airports（AirportPoint/OurairportsLoadStats，表头名映射 id,ident,type,name,'
                 'latitude_deg,longitude_deg，支持引号逗号/双引号转义/引号内换行/CRLF/LF/BOM/空行，畸形行 skipped，'
                 '缺必需列/未闭合引号/非法参数 INVALID_ARGUMENT，文件缺失 NOT_FOUND），完整文件解析 86,611 accepted/0 skipped；'
                 'scripts/fetch_ourairports_global.sh 固定 davidmegginson/ourairports-data commit 6dfdbfb11daf271248891a6f43faa57bbe4d512d、'
                 'GitHub API blob 91e2e52af01ed13da78b56d0bc13031e5ce194e6，校验 12,794,777 bytes/86,612 lines/SHA-256 ee6189b7...909a，'
                 '缓存 benchmarks/data/airports.csv 不 vendor；bench_spatial_index_airports 在 86,611 机场（100 查询 = 80 机场 + 20 全球均匀）'
                 '上 degree 与 x10,000 metric 两套验证 Flat/RStarTree/RStarTreeBulkLoad parity、查询加速与构建判据，'
                 'PostGIS 构建+DSN 时追加平面 PostGIS parity 对照（不设速度阈值）；测试 159/170，四套构建与 ASan 通过；'
                 '既有后端实现/Auto/ISpatialIndex L2 不变。')
if 'S24 新增 OurAirports 第二公开真实数据集支持' not in sp['level_rationale']:
    sp['level_rationale'] += rationale_add

criterion_add = ('; S24 附加（预登记未下调）：新增 OurAirports 零依赖 RFC4180 CSV 解析器 '
                 'parse_ourairports_airports/load_ourairports_airports（AirportPoint、OurairportsLoadStats），按表头名映射必需列，'
                 '支持引号逗号/双引号转义/引号内换行/CRLF/LF/BOM/空行，畸形行计入 skipped，缺必需列/未闭合引号/null 非零 size 返回 '
                 'INVALID_ARGUMENT、缺失文件 NOT_FOUND；新增 3 项 ourairports_* 测试使零依赖/Clang/ASan 159/159、全后端 /WX 170/170；'
                 'scripts/fetch_ourairports_global.sh 固定 commit/blob 并校验 SHA-256/bytes/lines（缓存不 vendor）；'
                 '公开基准 bench_spatial_index_airports 在 OurAirports 86,611 机场、100 查询（80 机场+20 全球均匀）上 degree 与 '
                 'x10,000 metric 两套对照 Flat/RStarTree/RStarTreeBulkLoad：有 libspatialindex 时要求 airports=86611 accepted=86611 '
                 'skipped=0、rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1、parity=ok、availability_criterion=ok、'
                 'radius P50 加速 >=2x、bbox P50 加速 >=5x（query_criterion=ok）、build_speedup >= 1.00（build_criterion=ok）、'
                 'criterion=ok 与 metric_* 同口径、overall_criterion=ok；PostGIS 构建且 DSN 已配置时要求 postgis_dsn=configured '
                 'postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok'
                 '（不设 PostGIS 速度阈值）；零依赖/无 DSN 允许 available=0 expected=0 parity=ok criterion=ok；'
                 '既有后端实现与 Auto 不变；S23/S16/S22 回归不回退；全仓 clang-format 0')
if 'S24 附加（预登记未下调）' not in sp['criterion']:
    sp['criterion'] += criterion_add

measured_add = ('; S24 OurAirports（build/s24-postgis，DSN 已设，airports=86611 accepted=86611 skipped=0 queries=100 '
                'airport_queries=80 uniform_queries=20，hits 117.32/138.69 各后端一致）：degree Flat build 0.929264 ms、'
                'RStarTree build 9.622770 ms（insert 0.908227 + finalize 8.714543）、RStarTreeBulkLoad build 4.001182 ms'
                '（insert 1.056895 + finalize 2.944287），build_speedup=2.404981828、radius_speedup=24.49877412、'
                'bbox_speedup=14.46715777，P50 radius/bbox/nearest Flat 0.1149115/0.0824845/0.065445 ms、RStarTree '
                '0.0046905/0.0057015/0.0071795 ms、Bulk 0.005031/0.0065705/0.0162445 ms；metric Flat build 0.922676 ms、'
                'RStarTree 8.643916 ms、Bulk 3.222127 ms、metric_build_speedup=2.682673898、metric_radius_speedup=15.02262757、'
                'metric_bbox_speedup=15.67381664，P50 Flat 0.065063/0.0759945/0.065343 ms、RStarTree 0.004331/0.0048485/0.0072935 ms、'
                'Bulk 0.00511/0.0052015/0.0084775 ms；两套 parity=ok metric_parity=ok availability_criterion=ok '
                'metric_availability_criterion=ok criterion=ok metric_criterion=ok overall_criterion=ok；PostGIS 平面'
                '（postgis_dsn=configured postgis_available=1 postgis_expected=1）build 894.584122 ms（finalize 894.105808）、'
                'P50 0.3062595/0.2799145/0.241286 ms、postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok，'
                '不设速度阈值、如实披露慢于进程内 Flat/RStarTree；零依赖/无 DSN rstar_available=0 rstar_bulk_available=0 '
                'rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok metric_parity=ok metric_criterion=ok '
                'postgis_dsn=none postgis_available=0 postgis_expected=0 postgis_parity=ok postgis_criterion=ok '
                'overall_criterion=ok 退出 0；四套构建零依赖 159/159、全后端 /WX 170/170、Clang 18+PostGIS 159/159、'
                'ASan/UBSan+libspatialindex 159/159；fetch_ourairports_global.sh --verify-only -> SHA-256 ee6189b7...909a '
                'bytes=12794777 lines=86612；S23/S16/S22 回归 rc=0；全仓格式 0')
if 'S24 OurAirports（build/s24-postgis' not in sp['measured']:
    sp['measured'] += measured_add

sp['gap'] = ('S24 已补齐 OurAirports 第二公开真实数据集（86,611 机场）零依赖 CSV 解析器/固定校验拉取脚本/公开基准；'
             '第二数据集仅覆盖平面内存后端（Flat/RStarTree/RStarTreeBulkLoad）与可选平面 PostGIS 对照，未在第二数据集上覆盖 '
             'geography/spheroid/persistent/pool 后端；仍无完整 geography PostGIS 函数面；兼容 RTree/Auto 仍为点级 R*-tree'
             '（不自动切换 RStarTree/RStarTreeBulkLoad/PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent/'
             'PostGISGeographyPersistent/PostGISGeographySpheroidPersistent）；bulk-load 仅内存存储管理器一次性装载，'
             '未接入外部文件流式索引/磁盘存储，且查询 P50 慢于既有 RStarTree；连接池仅进程内，无外部/跨进程 PgBouncer 协议或'
             '异步/流水线租借；PostGIS 平面构建约 0.89 s、查询 P50 约 0.24–0.31 ms（慢于进程内 Flat/RStarTree），'
             'geography 临时表构建约 1.94–2.60 s、持久化表构建约 7.40–7.49 s，查询走本机 TCP，均如实披露、不设速度阈值。')
sp['next_action'] = ('补全 geography 函数面；评估外部/跨进程连接池与异步/流水线租借模型；'
                     '评估 bulk-load 查询延迟回退（若查询延迟成为目标，复核树拓扑/桶参数或回退逐桶 RStarTree）；'
                     '如需在第二数据集（OurAirports）上覆盖 geography/spheroid/persistent/pool 后端，另开 ADR 并扩展基准（D26 revisit trigger）；'
                     '若 OurAirports commit/SHA-256、查询生成或阈值变更，复跑 bench_spatial_index_airports（D26 revisit trigger）；'
                     '若显式 RStarTreeBulkLoad 桶策略/装载方式或公开基准变更，复跑 bench_spatial_index_rstar_bulk 与 bench_spatial_index_dataset（D25 revisit trigger）；'
                     '若 geography 持久化表结构/索引/事务语义变更，复跑 bench_spatial_index_postgis_geography_persistent（D24 revisit trigger）；'
                     '若连接池配置/分桶/清理语义或公开基准变更，复跑 bench_spatial_index_postgis_pool（D23 revisit trigger）；'
                     '若 PostGIS 方案或 libpq/PostGIS 主版本变更，复跑 bench_spatial_index_postgis、bench_spatial_index_postgis_geography、'
                     'bench_spatial_index_postgis_spheroid、bench_spatial_index_postgis_persistent、bench_spatial_index_postgis_pool 与 '
                     'bench_spatial_index_postgis_geography_persistent（D19–D24）；'
                     '若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger）。')
for ev in ('benchmarks/bench_spatial_index_airports.cpp',
           'scripts/fetch_ourairports_global.sh',
           'modules/gis/include/spatialai/gis/ourairports.hpp',
           'modules/gis/src/ourairports.cpp',
           'docs/s24-ourairports-second-dataset-report.md'):
    if ev not in sp['evidence']:
        sp['evidence'].append(ev)

p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('ledger updated:', d['sprint'], sp['level'], sp['criterion_met'], len(sp['evidence']))