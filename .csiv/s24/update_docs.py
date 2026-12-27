#!/usr/bin/env python3
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def write(rel, text):
    (ROOT / rel).write_text(text, encoding='utf-8')


def rep(text, old, new, label, count=1):
    n = text.count(old)
    if n != count:
        raise SystemExit(f'{label}: expected {count}, got {n}')
    return text.replace(old, new)


# ---------------- roadmap ----------------
p = 'docs/roadmap.md'
t = read(p)
t = rep(t, '## 1. 现状基线（Baseline，2026-12-27 S23 复核）',
        '## 1. 现状基线（Baseline，2026-12-27 S24 复核）', 'roadmap heading')
t = rep(t, 'docs/decisions.md` D4–D25', 'docs/decisions.md` D4–D26', 'roadmap D range')
t = rep(t, '| 测试 | **167 项**用例全绿（双后端 167 = 零依赖 156 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 156 项 = 154 项既有 + 2 项 S23 RStarTreeBulkLoad 用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S23 收口见 `.csiv/s23/evidence/`） | `tests/`，CI，`.csiv/s23/evidence/s23-postgis-tests.log` |',
        '| 测试 | **170 项**用例全绿（双后端 170 = 零依赖 159 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 159 项 = 156 项既有 + 3 项 S24 OurAirports 解析器用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S24 收口见 `.csiv/s24/evidence/`） | `tests/`，CI，`.csiv/s24/evidence/s24-postgis-tests.log` |', 'roadmap test counts')
t = rep(t, 'S1–S23 见 sprints 记录；', 'S1–S24 见 sprints 记录；', 'roadmap sprint range')
t = rep(t, 'S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载及公开基准落地；',
        'S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 OurAirports 第二公开真实数据集零依赖 CSV 解析器/拉取脚本与公开基准落地；', 'roadmap dependency S24')
t = rep(t, '`docs/environment-matrix.md` §8–§27、`docs/sprints.md` S1–S23 |',
        '`docs/environment-matrix.md` §8–§28、`docs/sprints.md` S1–S24 |', 'roadmap env/sprint refs')
t = rep(t, 'S23 `RStarTreeBulkLoad` 显式工厂/后端按三级中英规范迁移完成 |',
        'S23 `RStarTreeBulkLoad` 显式工厂/后端、S24 OurAirports CSV 解析器/基准按三级中英规范迁移完成 |', 'roadmap comments')
t = rep(t, 'S23 补齐显式 `RStarTreeBulkLoad` 外部 STR 批量装载；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md`、`docs/s23-rstar-bulk-load-report.md` |',
        'S23 补齐显式 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 补齐 OurAirports 第二公开真实数据集解析器与公开基准；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md`、`docs/s23-rstar-bulk-load-report.md`、`docs/s24-ourairports-second-dataset-report.md` |', 'roadmap slow loop')
s24_roadmap = ('S24（2026-12-27）：`ISpatialIndex` 维持 **L2**（补齐第二公开真实数据集 `OurAirports airports.csv` 解析器/拉取脚本/公开基准）——'
               '新增零依赖 RFC4180 CSV 解析器 `ourairports.hpp/cpp`（表头映射、引号/换行/CRLF、畸形行跳过、缺列/未闭合引号错误）与固定 commit/blob/SHA-256/bytes/lines 的 `scripts/fetch_ourairports_global.sh`；'
               'README 说明缓存 `benchmarks/data/airports.csv` 不 vendor；新增 `bench_spatial_index_airports`（86,611 机场、100 查询 = 80 机场 + 20 全球均匀，degree 与 ×10,000 metric 两套对照 Flat/RStarTree/RStarTreeBulkLoad，PostGIS 构建且 DSN 已配置时追加平面 PostGIS 对照）与 CI 步骤/artifact；'
               '新增 3 项测试（159/170）；公开基准两套 `airports=86611 accepted=86611 skipped=0`、`parity=ok`、`metric_parity=ok`、`criterion=ok`、`metric_criterion=ok`、`overall_criterion=ok`，PostGIS 平面 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_criterion=ok`（不设 PostGIS 速度阈值）；'
               '既有后端实现与 `Auto` 不变；文档新增 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md) 与 D26。\n')
t = rep(t, 'Roadmap 目标维持 **L3**', s24_roadmap + 'Roadmap 目标维持 **L3**', 'roadmap S24 bullet')
t = rep(t, '**当前判级（S23）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）、S23 `RStarTreeBulkLoad` 外部 STR 批量装载与公开基准落地）。**',
        '**当前判级（S24）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）、S23 `RStarTreeBulkLoad` 外部 STR 批量装载、S24 OurAirports 第二公开真实数据集解析器与公开基准落地）。**',
        'roadmap current grade')
write(p, t)

# ---------------- sprints ----------------
p = 'docs/sprints.md'
t = read(p)
s24_sprints = '''### S24（2026-12-27，S24-OURAIRPORTS-SECOND-DATASET）
- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复披露公开真实数据集仍仅 GeoNames cities1000 一个。
- **Delivery**：`modules/gis/include/spatialai/gis/ourairports.hpp` 与 `modules/gis/src/ourairports.cpp` 新增零依赖 RFC4180 CSV 解析器 `parse_ourairports_airports` / `load_ourairports_airports`（`AirportPoint`、`OurairportsLoadStats`；按表头名映射 `id,ident,type,name,latitude_deg,longitude_deg`，支持引号逗号/双引号转义/引号内换行、CRLF/LF、UTF-8 BOM、空行；非法 id/空 ident/type/name/非有限或越界坐标/列数不符计入 skipped；缺必需列、未闭合引号、null 非零 size 返回 INVALID_ARGUMENT，文件缺失 NOT_FOUND），完整 OurAirports `airports.csv` 解析 86,611 accepted/0 skipped ✅；`scripts/fetch_ourairports_global.sh` 固定 OurAirports 仓库 `davidmegginson/ourairports-data` commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`、GitHub API blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，校验 12,794,777 bytes、86,612 lines、SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，支持 `--verify-only`/缓存，不 vendor 数据 ✅；新增 `tests/data/tiny_ourairports.csv` 夹具与 3 项测试 `ourairports_parser_reads_quoted_rows`、`ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`、`ourairports_loader_reads_fixture_and_reports_missing`（零依赖/Clang/ASan **159/159**，全后端 `/WX` **170/170**）✅；新增 `benchmarks/bench_spatial_index_airports.cpp` 与 CMake 目标（OurAirports 86,611 机场、固定种子 100 查询 = 80 机场 + 20 全球均匀，degree 与 ×10,000 metric 两套对照 `Flat`/`RStarTree`/`RStarTreeBulkLoad`，校验半径/bbox checksum 与最近邻距离 parity；radius P50 加速 ≥2×、bbox P50 加速 ≥5×、`build_speedup >= 1.00`；PostGIS 构建且 DSN 已配置时追加平面 `PostGIS` 对照，仅 parity/availability 判据、不设速度阈值；零依赖/无 DSN 允许 available=0 expected=0 且判据 ok）✅；CI `spatialindex-backend` 与 `postgis-backend` 两个作业均新增 OurAirports 拉取、基准步骤、token 校验与 `ourairports-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md) + D26 + environment-matrix §28 + build/modules/testing-system/README/README.zh/CHANGELOG/过程概要更新 ✅。
- **DoD**：零依赖 + bench（`PostGIS=OFF`、`SpatialIndex=OFF`，`/WX`）**159/159** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**170/170** ✅、Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**159/159** ✅、Debug ASan/UBSan + libspatialindex（PostGIS=OFF）**159/159** 无泄漏 ✅；3 项 `ourairports_*` 用例全 `[PASS]`；全仓格式 0 ✅；拉取脚本 `--verify-only` rc=0 ✅；公开基准：`airports=86611 accepted=86611 skipped=0`、两套 `parity=ok`/`metric_parity=ok`、`criterion=ok`/`metric_criterion=ok`、`overall_criterion=ok`；PostGIS 构建+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok metric_parity=ok postgis_parity=ok overall_criterion=ok`；S23 bulk-load、S16 dataset、S22 geography 持久化回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，第二公开真实数据集 OurAirports 解析器/拉取脚本/基准落地并接入 CI；不改任何后端实现与 `Auto`；不做版本 bump；剩余 gap 为完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略、第二数据集上的 geography/persistent/pool 对照与 bulk-load 查询延迟回退。
- **Θ 修订**：确立「固定 commit/blob/SHA-256/bytes/lines 拉取真实第二公开数据集 + 零依赖 RFC4180 解析器严格错误映射 + 预登记 memory parity/加速/构建判据 + PostGIS 仅 parity/availability 不设速度阈值 + 数据缓存不 vendor + 既有后端零修改」口径（[decisions.md](decisions.md) D26）；过程问题记录并关闭。

'''
t = rep(t, '## 5. 回溯案例对照（来自理论第 12 章）', s24_sprints + '## 5. 回溯案例对照（来自理论第 12 章）', 'sprints insert S24')
write(p, t)

# ---------------- testing-system ----------------
p = 'docs/testing-system.md'
t = read(p)
t = rep(t, '`tests/test_*.cpp`（167 项；零依赖构建 156 项；11 项为 GTSAM 条件用例',
        '`tests/test_*.cpp`（170 项；零依赖构建 159 项；11 项为 GTSAM 条件用例', 'testing unit counts')
t = rep(t, 'S23 新增 2 项 RStarTreeBulkLoad 选择/parity 与生命周期用例）',
        'S23 新增 2 项 RStarTreeBulkLoad 选择/parity 与生命周期用例；S24 新增 3 项 OurAirports CSV 解析器/文件加载用例）', 'testing unit S24')
t = rep(t, '| 2 分层经济 | 167 项单测（零依赖 156）构成塔基',
        '| 2 分层经济 | 170 项单测（零依赖 159）构成塔基', 'testing law 2')
t = rep(t, '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 167 项单测（零依赖 156）塔基',
        '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 170 项单测（零依赖 159）塔基', 'testing inversion')
t = rep(t, '**当前位置（S23，2026-12-27）**：167 项测试（双后端；零依赖 156 项 = 154 既有 + 2 项 S23 RStarTreeBulkLoad 用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 167、Clang+PostGIS 156、ASan+libspatialindex 156）',
        '**当前位置（S24，2026-12-27）**：170 项测试（双后端；零依赖 159 项 = 156 既有 + 3 项 S24 OurAirports 解析器用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 170、Clang+PostGIS 159、ASan+libspatialindex 159）', 'testing current position counts')
t = rep(t, 'S23 RStarTree bulk-load 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化、连接池与 geography 持久化基准步骤）与 `spatialindex-backend` 真实库作业（含 bulk-load 基准步骤） |',
        'S23 RStarTree bulk-load 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`、S24 OurAirports 第二数据集基准 `airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`）、CI `postgis-backend` 真实服务作业（含持久化、连接池、geography 持久化与 OurAirports 基准步骤）与 `spatialindex-backend` 真实库作业（含 bulk-load 与 OurAirports 基准步骤） |', 'testing M3+ S24')
write(p, t)

# ---------------- decisions ----------------
p = 'docs/decisions.md'
t = read(p)
d26 = '''## D26 — OurAirports 第二公开真实数据集解析器与空间索引基准（S24，2026-12-27）

- **背景**: `docs/value-ledger.json` `ISpatialIndex.next_action` 首项为「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复披露公开真实数据集仅 GeoNames cities1000 一个（metric ×10,000 仅为同一数据缩放）。OurAirports `airports.csv` 为公开领域（public domain/CC0）全球机场点数据集，固定 commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d` / blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`（12,794,777 bytes、86,612 lines、86,611 机场行、SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`），含引号内逗号/换行等真实 CSV 形态。S24 预登记：零依赖/Clang/ASan 159/159、全后端 `/WX` 170/170；新增 3 项测试；公开基准在 86,611 机场上 memory 后端 parity/加速与构建判据、PostGIS 平面 parity/availability 判据；不 vendor 数据集、不改任何后端实现、不做版本 bump、`ISpatialIndex` 维持 L2。
- **Decision**:
  1. **解析器 API**：新增 `spatialai/gis/ourairports.hpp`：`AirportPoint{airport_id, ident, type, name, position}`、`OurairportsLoadStats{total_rows, accepted, skipped}`、`parse_ourairports_airports(data, size, stats=nullptr)`、`load_ourairports_airports(path, stats=nullptr)`；RFC4180 CSV 解析（引号逗号、`""` 转义、引号内换行、CRLF/LF、UTF-8 BOM、空行忽略），按表头名定位 `id,ident,type,name,latitude_deg,longitude_deg`，不依赖列顺序；id 非正/越界、ident/type/name 为空、经纬度非有限或越界（|lat|>90、|lon|>180）、字段数不匹配计入 `skipped`；缺必需列、未闭合引号、`data==nullptr && size>0` 返回 `INVALID_ARGUMENT`；文件不存在返回 `NOT_FOUND`；空输入但合法表头返回空结果。
  2. **固定数据集拉取**：`scripts/fetch_ourairports_global.sh` 默认经 GitHub API immutable blob raw 端点拉取固定 commit/blob（`raw.githubusercontent.com` 在实测 WSL 环境易超时），缓存到 `benchmarks/data/airports.csv`（不提交进仓库，保持最小仓库与可复现拉取），严格校验 SHA-256/bytes/lines，支持 `--verify-only`，失败非零退出；公开领域数据仅用于本地/CI 基准，不改变项目许可证。
  3. **公开基准与预登记判据**：新增 `bench_spatial_index_airports [airports.csv] [queries=100]`：OurAirports 86,611 机场、固定种子 20261227 生成 80 机场 + 20 全球均匀查询；degree 与 ×10,000 metric 两套坐标；对照 `Flat`/`RStarTree`/`RStarTreeBulkLoad`，校验半径 1°/bbox 2° 命中 checksum 与最近邻最小距离 parity（≤1e-9）；有 libspatialindex 时两套 `airports=86611 accepted=86611 skipped=0`、`rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok`、radius P50 加速 ≥2×、bbox P50 加速 ≥5×（`query_criterion=ok`）、`build_speedup >= 1.00`（`build_criterion=ok`）、`criterion=ok` 与 `metric_*` 同口径、`overall_criterion=ok`；PostGIS 构建且 `SPATIALAI_POSTGIS_DSN` 已配置时追加平面 `PostGIS` 对照，要求 `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`，不设 PostGIS 速度阈值；零依赖/无 DSN 允许对应 `available=0 expected=0 parity=ok criterion=ok`。
  4. **CI 与不变量**：`.github/workflows/ci.yml` 的 `spatialindex-backend` 与 `postgis-backend` 均拉取 OurAirports、运行基准、按作业能力 grep 相应 token 并上传 `ourairports-benchmark.txt` artifact（作业总数维持 12）；既有 GeoNames 解析器/基准、后端实现、`Auto`、全部既有契约/回归语义不变；不再改生产后端。
- **Alternatives**: (a) 用 OSM POI 数据（需 Overpass/巨大可变文件、许可与固定校验复杂，弃）；(b) 将 `airports.csv` vendor 进仓库（12.8MB 二进制/数据膨胀且需同步，弃）；(c) 从 `raw.githubusercontent.com` 直接拉取（实测 WSL 长时间超时，改用 GitHub API blob 端点，弃）；(d) 放宽 CSV 解析为简单按逗号切分（真实数据含引号内逗号/换行，会错列，弃）；(e) 对 PostGIS 平面设速度阈值或宣称其优于/慢于内存后端（跨进程/本机 TCP 抖动且本轮仅补齐第二数据集 parity，弃）；(f) 修改后端实现或换 `Auto`（超出第二数据集目标，弃）；(g) 把 OurAirports 扩展到 geography/persistent/pool 第二数据集对照（S24 非目标，留作剩余 gap）。
- **Consequences**: 测试计数零依赖/Clang/ASan 156→159、全后端 `/WX` 167→170；新增 `ourairports_*` 3 项用例；拉取脚本固定校验通过；公开基准在 86,611 机场上两套 memory 后端 parity/加速/构建判据与 PostGIS 平面 parity 判据均 `ok`（具体数值见报告与证据），零依赖回退 `available=0 expected=0` 判据 `ok`；CI 增加两个作业的拉取/基准/artifact（作业总数维持 12）；既有后端口径不变。限制：第二数据集仅覆盖平面 memory 后端与可选平面 PostGIS，未覆盖 geography/spheroid/persistent/pool 后端，未替换 bulk-load 查询延迟回退，未做版本 bump，`ISpatialIndex` 维持 **L2**。报告 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)。
- **Revisit trigger**: 若需把第二数据集扩展到 geography/spheroid/persistent/pool 后端、更新 OurAirports commit/SHA-256、修改基准查询生成/阈值或升级 libspatialindex/PostGIS 主版本，另开 ADR 并复跑 `bench_spatial_index_airports`、`bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset` 与 S17–S24 回归；若 CI 运行环境导致 memory 加速阈值或 PostGIS parity 失败，复核预登记判据与文档披露。

---

'''
t = rep(t, '---\n\n## 决断对现有计划的影响', d26 + '## 决断对现有计划的影响', 'decisions insert D26')
write(p, t)

# ---------------- environment-matrix ----------------
p = 'docs/environment-matrix.md'
t = read(p)
s28 = '''## 28. S24 实测结果：OurAirports 第二公开真实数据集解析器与空间索引基准（2026-12-27）
- 环境：沿用 S23 实测（§27）WSL2 Ubuntu 24.04.1 LTS；libspatialindex `1.9.3-3build1`；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线；**第二公开数据集 OurAirports `airports.csv`**（仓库 `davidmegginson/ourairports-data`，commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`，blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，12,794,777 bytes，86,612 lines，86,611 机场行，SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，public domain/CC0），缓存 `benchmarks/data/airports.csv` 不 vendor。
- 构建配置：`build/s24-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s24-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s24-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s24-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF）。
- 基准口径：`bench_spatial_index_airports benchmarks/data/airports.csv 100`（86,611 机场，80 机场 + 20 全球均匀查询，degree 与 ×10,000 metric 两套，Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS 对照）；预登记判据：有库时两套 `airports=86611 accepted=86611 skipped=0`、`rstar_available=1`、`rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`metric_parity=ok`、`metric_availability_criterion=ok`、`criterion=ok`、`metric_criterion=ok`、radius P50 加速 ≥2×、bbox P50 加速 ≥5×、`build_speedup >= 1.00`；PostGIS+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`（不设 PostGIS 速度阈值）；零依赖/无 DSN 对应 available=0 expected=0 且判据 ok；总 token `overall_criterion=ok`。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s24-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**159/159**（156 既有 + 3 项 S24 OurAirports 用例）；3 项 `ourairports_*` `[PASS]`；零依赖基准 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok metric_parity=ok metric_criterion=ok postgis_dsn=none postgis_available=0 postgis_expected=0 postgis_parity=ok postgis_criterion=ok overall_criterion=ok` |
| 全后端构建（`build/s24-postgis`，`/WX`，DSN 已设） | 通过；**170/170**（159 + 5 IMU + 6 ISAM2）；3 项 `ourairports_*` `[PASS]`；OurAirports 基准两套 memory 后端 parity/availability/query/build/criterion 与平面 PostGIS `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_criterion=ok` 均 ok，`overall_criterion=ok`；S23/S16/S22 回归 rc=0 |
| Clang 18 + PostGIS（`build/s24-clang`） | 通过；**159/159**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s24-asan`） | 通过；**159/159**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误 |
| 公开 OurAirports 基准（`build/s24-postgis`，DSN 已设） | `airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；degree 与 metric 两套 Flat/RStarTree/RStarTreeBulkLoad checksum/nearest parity=ok，RStarTree 半径/bbox P50 加速 ≥2×/≥5×，bulk `build_speedup >= 1.00`，`criterion=ok metric_criterion=ok`；平面 PostGIS 追加对照 `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；`overall_criterion=ok`，退出 0；数值见 `.csiv/s24/evidence/ourairports-public.log` 与报告 |
| 零依赖基准（无 libspatialindex/无 PostGIS） | `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok metric_parity=ok postgis_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`，退出 0 |
| 数据拉取校验 | `bash scripts/fetch_ourairports_global.sh --verify-only` -> SHA-256/bytes/lines 校验通过 |
| S23/S16/S22 回归 | `bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset`、`bench_spatial_index_postgis_geography_persistent` 在对应构建均 rc=0，判据 token 不回退 |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && bash scripts/fetch_ourairports_global.sh --verify-only && ./build/s24-postgis/tests/spatialai_tests && ./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100` |

**结论与边界**：S24 落地 OurAirports 第二公开真实数据集零依赖 RFC4180 CSV 解析器、固定 commit/blob/SHA-256/bytes/lines 拉取脚本与公开基准；86,611 机场真实数据在 degree/metric 两套下完成 `Flat`/`RStarTree`/`RStarTreeBulkLoad` parity、查询加速与构建判据，并在 PostGIS 构建+DSN 下追加平面 `PostGIS` parity 对照（不设速度阈值）；零依赖/无库回退 `available=0 expected=0` 判据 ok。既有后端实现、`Auto`、GeoNames 基准与 `ISpatialIndex` L2 不变。限制：第二数据集未覆盖 geography/spheroid/persistent/pool 后端，未修改 bulk-load 查询延迟回退，未做版本 bump；数据缓存不 vendor（见 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)、D26）。

> 注：S24 结束后双后端测试总数为 170 项、默认零依赖构建为 159 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154、S23 的 167/156 及更早计数为当时历史记录）。
'''
t = t.rstrip() + '\n\n' + s28
write(p, t)

# ---------------- build.md ----------------
p = 'docs/build.md'
t = read(p)
s24_build = '''## OurAirports second public dataset parser and benchmark (S24)

`spatialai/gis/ourairports.hpp` adds a zero-dependency RFC4180 CSV parser for
the public-domain OurAirports `airports.csv` dataset (`parse_ourairports_airports`
/ `load_ourairports_airports`, `AirportPoint`, `OurairportsLoadStats`). It maps
columns by header name (`id,ident,type,name,latitude_deg,longitude_deg`), handles
quoted commas, escaped double quotes, embedded newlines, CRLF/LF, UTF-8 BOM and
blank lines, counts malformed rows in `skipped`, and returns `INVALID_ARGUMENT`
for missing required columns/unclosed quotes/null data with non-zero size and
`NOT_FOUND` for missing files. `scripts/fetch_ourairports_global.sh` downloads
the pinned commit/blob (`davidmegginson/ourairports-data` commit
`6dfdbfb11daf271248891a6f43faa57bbe4d512d`, blob
`91e2e52af01ed13da78b56d0bc13031e5ce194e6`) through the GitHub API raw blob
endpoint into the git-ignored cache `benchmarks/data/airports.csv`, verifying
12,794,777 bytes, 86,612 lines and SHA-256
`ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`
(`--verify-only` supported; data is not vendored).

```bash
bash scripts/fetch_ourairports_global.sh --verify-only
cmake -S . -B build/postgis -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WITH_POSTGIS=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/postgis -j
./build/postgis/tests/spatialai_tests
./build/postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
```

`bench_spatial_index_airports` loads 86,611 airports and runs 100 fixed-seed
queries (80 airport + 20 uniform global) in degree and x10,000 metric suites
over Flat, RStarTree and RStarTreeBulkLoad, checking radius/bbox checksums and
nearest-distance parity. With libspatialindex it requires
`airports=86611 accepted=86611 skipped=0`, `rstar_available=1`,
`rstar_bulk_available=1`, `rstar_bulk_expected=1`, `parity=ok`,
`availability_criterion=ok`, radius P50 speedup >= 2x, bbox P50 speedup >= 5x,
`build_speedup >= 1.00`, `criterion=ok`, the same `metric_*` tokens and
`overall_criterion=ok`. When PostGIS is compiled and `SPATIALAI_POSTGIS_DSN` is
set it appends a planar PostGIS parity/availability suite
(`postgis_dsn=configured postgis_available=1 postgis_expected=1
postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`) with
no PostGIS speed threshold; zero-dependency/no-DSN builds accept `available=0
expected=0` with criteria ok. Both CI backend jobs fetch the dataset, run the
benchmark, validate their applicable tokens and upload
`ourairports-benchmark.txt` (12 jobs total). See
[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)
and §28 of [environment-matrix.md](environment-matrix.md).

'''
t = rep(t, '## Radiance field / 3DGS PLY (S4)', s24_build + '## Radiance field / 3DGS PLY (S4)', 'build insert S24')
write(p, t)

# ---------------- modules.md ----------------
p = 'docs/modules.md'
t = read(p)
anchor = '// names: "rstar_bulk" for RStarTreeBulkLoad; existing "rstar" per-bucket path is unchanged\n'
s24_mod = '''
// S24: zero-dependency OurAirports CSV parser and fixed-dataset loader (GIS)
OurairportsLoadStats airport_stats;
auto airports = load_ourairports_airports("benchmarks/data/airports.csv", &airport_stats);
// airports: expected<vector<AirportPoint>> with airport_id/ident/type/name/position;
// airport_stats: total_rows / accepted / skipped (full OurAirports file: 86611 / 86611 / 0)
for (const auto& airport : *airports) {
  Vec2 point{static_cast<Scalar>(airport.position.lon),
             static_cast<Scalar>(airport.position.lat)};
  // feed Flat / RStarTree / RStarTreeBulkLoad / PostGIS spatial indexes
}
// quoted commas, escaped quotes, embedded newlines, CRLF/LF and UTF-8 BOM are supported;
// missing required columns / unclosed quotes -> INVALID_ARGUMENT, missing file -> NOT_FOUND
'''
t = rep(t, anchor, anchor + s24_mod, 'modules insert S24')
write(p, t)

# ---------------- README.md ----------------
p = 'README.md'
t = read(p)
s24_en = '''- [S24 OurAirports second dataset report](docs/s24-ourairports-second-dataset-report.md) — zero-dependency RFC4180 CSV parser (`parse_ourairports_airports` / `load_ourairports_airports`) and pinned fetch script (`scripts/fetch_ourairports_global.sh`: commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`, blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`, 12,794,777 bytes, 86,612 lines, SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`, cache not vendored) for public-domain OurAirports `airports.csv` (86,611 airports); new public benchmark `bench_spatial_index_airports` (80 airport + 20 global uniform queries, degree and x10,000 metric suites, Flat/RStarTree/RStarTreeBulkLoad parity + speedup criteria, optional planar PostGIS parity when compiled with DSN, zero-dependency fallback available=0 expected=0) wired into both CI backend jobs; 3 new tests (zero 159 / dual 170); existing backends and `Auto` unchanged, `ISpatialIndex` stays L2
'''
t = rep(t, '- [Design & development process overview]', s24_en + '- [Design & development process overview]', 'README insert S24')
t = rep(t, 'S0–S23 evolution', 'S0–S24 evolution', 'README evolution range')
write(p, t)

# ---------------- README.zh-CN.md ----------------
p = 'docs/README.zh-CN.md'
t = read(p)
s24_zh = '''[s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)（S24：新增 OurAirports 公开领域 `airports.csv` 零依赖 RFC4180 CSV 解析器 `parse_ourairports_airports`/`load_ourairports_airports`（表头映射、引号逗号/双引号/引号内换行、CRLF/LF/BOM，畸形行 skipped，缺列/未闭合引号 `INVALID_ARGUMENT`，文件缺失 `NOT_FOUND`）与固定 commit/blob/SHA-256/bytes/lines 拉取脚本 `scripts/fetch_ourairports_global.sh`（缓存不 vendor，完整数据 86,611 机场 0 skipped）；新增 `bench_spatial_index_airports`（80 机场+20 全球均匀查询，degree 与 ×10,000 metric 两套对照 Flat/RStarTree/RStarTreeBulkLoad parity/加速/构建判据，PostGIS 构建且 DSN 已配置时追加平面 PostGIS parity 对照、不设速度阈值，零依赖回退 available=0 expected=0）并接入两个 CI 后端作业；新增 3 项测试（零依赖/Clang/ASan 159、全后端 170）；既有后端实现与 `Auto` 不变，`ISpatialIndex` 维持 L2）、
'''
needle = '[design-development-process-overview.md](design-development-process-overview.md)'
t = rep(t, needle, s24_zh + needle, 'zh insert S24')
t = rep(t, 'S0–S23 演进', 'S0–S24 演进', 'zh evolution range')
write(p, t)

# ---------------- CHANGELOG.md ----------------
p = 'CHANGELOG.md'
t = read(p)
s24_change = '''
- S24: OurAirports second public real dataset parser, fetch script and spatial-index benchmark
  (`ISpatialIndex` stays **L2**) — new zero-dependency GIS RFC4180 CSV parser
  `modules/gis/include/spatialai/gis/ourairports.hpp` /
  `modules/gis/src/ourairports.cpp` exposing `AirportPoint`,
  `OurairportsLoadStats`, `parse_ourairports_airports(data, size, stats)` and
  `load_ourairports_airports(path, stats)`. Columns (`id,ident,type,name,
  latitude_deg,longitude_deg`) are located by header name; quoted commas,
  escaped double quotes, embedded newlines, CRLF/LF, UTF-8 BOM and blank lines
  are supported. Invalid/out-of-range ids, empty ident/type/name, non-finite or
  out-of-range coordinates and field-count mismatch are counted as `skipped`;
  missing required columns, unclosed quotes and null data with non-zero size
  return `INVALID_ARGUMENT`; missing files return `NOT_FOUND`. The full
  OurAirports `airports.csv` parses to 86,611 accepted / 0 skipped rows. New
  `scripts/fetch_ourairports_global.sh` pins `davidmegginson/ourairports-data`
  commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`, GitHub API blob
  `91e2e52af01ed13da78b56d0bc13031e5ce194e6`, 12,794,777 bytes, 86,612 lines
  and SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`,
  supports `--verify-only` and caches to git-ignored
  `benchmarks/data/airports.csv` (dataset not vendored). New fixture
  `tests/data/tiny_ourairports.csv` and 3 tests
  (`ourairports_parser_reads_quoted_rows`,
  `ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`,
  `ourairports_loader_reads_fixture_and_reports_missing`); builds: zero
  dependency + benchmarks 159/159, PostGIS+Ceres+GTSAM+libspatialindex `/WX`
  170/170 (DSN set), Clang 18+PostGIS 159/159, Debug ASan/UBSan+
  libspatialindex 159/159 leak-free; clang-format clean. New
  `bench_spatial_index_airports` on 86,611 airports with 100 fixed-seed
  queries (80 airport + 20 uniform global), degree and x10,000 metric suites,
  Flat/RStarTree/RStarTreeBulkLoad parity, radius P50 speedup >= 2x, bbox P50
  speedup >= 5x, `build_speedup >= 1.00`, optional planar PostGIS parity when
  compiled with DSN (no PostGIS speed threshold), and zero-dependency/no-DSN
  fallback (`available=0 expected=0`, criteria ok): two memory suites and
  `overall_criterion=ok`. Both CI backend jobs fetch OurAirports, run the
  benchmark and upload `ourairports-benchmark.txt` (12 jobs total). Existing
  backend implementations, `Auto`, GeoNames datasets/benchmarks and
  `ISpatialIndex` L2 unchanged. Report
  `docs/s24-ourairports-second-dataset-report.md`, ADR D26,
  environment-matrix section 28, build/modules/roadmap/sprints/
  testing-system/README/README.zh-CN/ledger/dashboard/process overview updated;
  evidence in `.csiv/s24/`.

'''
t = rep(t, '### Fixed', s24_change + '### Fixed', 'changelog insert S24')
write(p, t)

# ---------------- design-development-process-overview.md ----------------
p = 'docs/design-development-process-overview.md'
t = read(p)
t = rep(t, '> 本文回答「每个 sprint（S0–S23）是怎么从问题走到设计、实现与验收的」。',
        '> 本文回答「每个 sprint（S0–S24）是怎么从问题走到设计、实现与验收的」。', 'overview intro')
t = rep(t, '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)。\n> 更新日期：2026-12-27（S23 收口，补全 S0–S23 逐版本设计过程）。',
        '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)。\n> 更新日期：2026-12-27（S24 收口，补全 S0–S24 逐版本设计过程）。', 'overview header')
t = rep(t, '## 3. S0–S23 演进概要', '## 3. S0–S24 演进概要', 'overview section3')
row_s23 = '| S23 | 2026-12-27 | RStarTree 外部 STR 批量装载 | 显式 `RStarTreeBulkLoad`（`rstar_bulk`）复用 S16 自适应分桶 + `createAndBulkLoadNewRTree(BLM_STR, RV_RSTAR)`；156/167；build 2.8–3.0× 快、查询 P50 如实披露略慢；ASan 修复 `getData`/流载荷泄漏；公开基准 parity/`criterion=ok`（D25） |'
row_s24 = '| S24 | 2026-12-27 | OurAirports 第二公开真实数据集 | 零依赖 RFC4180 CSV 解析器 + 固定 commit/SHA-256 拉取脚本（86,611 机场，缓存不 vendor）+ `bench_spatial_index_airports`（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS）；159/170；两套 parity/加速/构建判据 `overall_criterion=ok`；不动后端/`Auto`（D26） |'
t = rep(t, row_s23, row_s23 + '\n' + row_s24, 'overview table row')
t = rep(t, '> 版本编号说明：S0–S23 是主线迭代号；', '> 版本编号说明：S0–S24 是主线迭代号；', 'overview version note')
t = rep(t, '## 4. 各版本设计开发过程（S0–S23）', '## 4. 各版本设计开发过程（S0–S24）', 'overview section4')
s426 = '''### 4.26 S24 — OurAirports 第二公开真实数据集解析器与空间索引基准（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复将「公开真实数据集仍仅 GeoNames cities1000 一个」列为剩余 gap。
- **范围限定**：仅新增 OurAirports 公开领域 `airports.csv` 零依赖 CSV 解析器、固定校验拉取脚本与第二公开真实数据集基准（平面 memory 后端 + 可选平面 PostGIS 对照）；不改任何后端实现/`Auto`，不做第二数据集上的 geography/spheroid/persistent/pool 对照，不 vendor 数据，不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.48.0）**：锁定规格卡 S24-R1..R4、任务卡 T1–T3 与 VM-2401..2409，预登记零依赖/Clang/ASan **159**、全后端 **170**；公开基准预登记 86,611 机场、80 机场 + 20 全球均匀查询、degree/metric 两套 memory 后端 parity、radius P50 加速 ≥2×/bbox ≥5×、`build_speedup >= 1.00`，PostGIS+DSN 仅 parity/availability 不设速度阈值，零依赖/无 DSN `available=0 expected=0` 判据 ok。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 `ourairports_parser_reads_quoted_rows`、`ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`、`ourairports_loader_reads_fixture_and_reports_missing` 与夹具 `tests/data/tiny_ourairports.csv`，未改生产代码时旧构建编译失败（`ourairports.hpp: No such file or directory`），证据 `.csiv/s24/evidence/red-build.log`。
- **实现**：
  - 解析器：`modules/gis/include/spatialai/gis/ourairports.hpp` / `modules/gis/src/ourairports.cpp`：`AirportPoint{airport_id, ident, type, name, position}`、`OurairportsLoadStats{total_rows, accepted, skipped}`、`parse_ourairports_airports` / `load_ourairports_airports`；RFC4180 状态机支持引号逗号、`""` 转义、引号内换行、CRLF/LF、UTF-8 BOM、空行、表头乱序映射；非法 id/空 ident/type/name/非有限或越界坐标/列数不符计入 skipped；缺必需列、未闭合引号、null 非零 size 返回 `INVALID_ARGUMENT`，文件缺失 `NOT_FOUND`；完整 OurAirports 数据 86,611 accepted/0 skipped。
  - 拉取：`scripts/fetch_ourairports_global.sh` 固定 GitHub API blob 端点（`raw.githubusercontent.com` 在 WSL 实测易超时）、commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`、blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，校验 12,794,777 bytes、86,612 lines、SHA-256 `ee6189b7…909a`，支持 `--verify-only`/缓存到 `benchmarks/data/airports.csv`（不 vendor）。
  - 基准/CI：新增 `bench_spatial_index_airports.cpp` 与 CMake 目标（86,611 机场、100 查询、degree/metric 两套、Flat/RStarTree/RStarTreeBulkLoad、可选平面 PostGIS、parity checksum/最近邻距离 ≤1e-9、加速/构建判据与零依赖回退）；`.github/workflows/ci.yml` 两个后端作业新增拉取、基准步骤、按作业能力 token 校验与 `ourairports-benchmark.txt` artifact（作业总数维持 12）。
- **过程问题与纠偏**：见 `.csiv/s24/执行报告.md` 与 issues 台账（全部关闭）。
- **验证**：零依赖 + bench 159/159、全后端 `/WX` 170/170、Clang 18+PostGIS 159/159、ASan/UBSan + libspatialindex 159/159 无泄漏；3 项 `ourairports_*` 用例全 PASS；全仓格式 0；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；详见 `.csiv/s24/evidence/`。
- **公开基准**：`airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20`；两套 memory 后端 parity/availability/query/build/criterion 与整体 `overall_criterion=ok`；PostGIS 构建+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；具体耗时/加速见报告与 `ourairports-public.log`。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「公开真实数据集仍仅 GeoNames 一个」gap；`docs/s24-ourairports-second-dataset-report.md`、ADR D26、§28 环境矩阵、执行报告落盘；剩余 gap：完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略、第二数据集上的 geography/spheroid/persistent/pool 对照、bulk-load 查询延迟回退。

'''
t = rep(t, '## 5. 交付前验证与质量门禁', s426 + '## 5. 交付前验证与质量门禁', 'overview insert 4.26')
t = rep(t, 'S23 收口把前面各轮的验证经验固化为可复跑门禁：', 'S24 收口把前面各轮的验证经验固化为可复跑门禁：', 'overview section5 intro')
t = rep(t, '## 6. 当前状态与后续（2026-12-27 S23）', '## 6. 当前状态与后续（2026-12-27 S24）', 'overview section6 heading')
t = rep(t, '- **主线位置**：S0–S23 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；',
        '- **主线位置**：S0–S24 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；', 'overview section6 mainline')
t = rep(t, '- **测试计数**：全后端 167 项（零依赖 156 项）；四套构建矩阵与 `/WX` 通过。',
        '- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过。', 'overview section6 counts')
t = rep(t, '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；',
        '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；', 'overview section6 value')
t = rep(t, '- **S23 遗留与下一步候选**：第二公开真实数据集、完整 geography 函数面、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；bulk-load 查询 P50 慢于逐桶 `RStarTree`（已披露），如后续以查询延迟为优先目标应单独评估；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。',
        '- **S24 遗留与下一步候选**：完整 geography 函数面、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；第二数据集上的 geography/spheroid/persistent/pool 对照；bulk-load 查询 P50 慢于逐桶 `RStarTree`（已披露），如后续以查询延迟为优先目标应单独评估；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。', 'overview section6 next')
t = rep(t, '# 2) S23 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s23/verify.sh\n\n# 3) 单独复跑公开 RStarTree bulk-load 基准\n./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100',
        '# 2) S24 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s24/verify.sh\n\n# 3) 单独复跑公开 OurAirports 基准\nbash scripts/fetch_ourairports_global.sh --verify-only && ./build/s24-postgis/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100', 'overview section7')
t = rep(t, '  [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)\n',
        '  [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)、\n  [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)\n', 'overview section8')
write(p, t)

print('docs updated')