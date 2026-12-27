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
t = rep(t, '## 1. 现状基线（Baseline，2026-12-27 S22 复核）',
        '## 1. 现状基线（Baseline，2026-12-27 S23 复核）', 'roadmap heading')
t = rep(t, 'docs/decisions.md` D4–D24', 'docs/decisions.md` D4–D25', 'roadmap D range')
t = rep(t, '| 测试 | **165 项**用例全绿（双后端 165 = 零依赖 154 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 154 项 = 148 项既有 + 6 项 S22 PostGIS geography 持久化/事务用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S22 收口见 `.csiv/s22/evidence/`） | `tests/`，CI，`.csiv/s22/evidence/s22-postgis-tests.log` |',
        '| 测试 | **167 项**用例全绿（双后端 167 = 零依赖 156 + 5 项 GTSAM IMU 守卫 + 6 项 S13 ISAM2 条件用例；零依赖构建 156 项 = 154 项既有 + 2 项 S23 RStarTreeBulkLoad 用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S23 收口见 `.csiv/s23/evidence/`） | `tests/`，CI，`.csiv/s23/evidence/s23-postgis-tests.log` |', 'roadmap test counts')
t = rep(t, 'S1–S22 见 sprints 记录；', 'S1–S23 见 sprints 记录；', 'roadmap sprint range')
t = rep(t, 'S22 PostGIS geography 持久化业务表/显式事务（球面与 WGS84 椭球）及公开基准落地；',
        'S22 PostGIS geography 持久化业务表/显式事务（球面与 WGS84 椭球）、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载及公开基准落地；', 'roadmap dependency S23')
t = rep(t, '`docs/environment-matrix.md` §8–§26、`docs/sprints.md` S1–S22 |',
        '`docs/environment-matrix.md` §8–§27、`docs/sprints.md` S1–S23 |', 'roadmap env/sprint refs')
t = rep(t, 'S21 PostGIS 连接池配置/统计/重置 API、S22 geography 持久化业务表/显式事务 API 按三级中英规范迁移完成 |',
        'S21 PostGIS 连接池配置/统计/重置 API、S22 geography 持久化业务表/显式事务 API、S23 `RStarTreeBulkLoad` 显式工厂/后端按三级中英规范迁移完成 |', 'roadmap comments')
t = rep(t, 'S21 补齐进程级 PostGIS 连接池与生命周期管理、S22 补齐 geography 持久化业务表/显式事务；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md` |',
        'S21 补齐进程级 PostGIS 连接池与生命周期管理、S22 补齐 geography 持久化业务表/显式事务、S23 补齐显式 `RStarTreeBulkLoad` 外部 STR 批量装载；见 [value-dashboard.md](value-dashboard.md)） | `docs/value-ledger.json`、`docs/s16-rstar-adaptive-report.md`、`docs/s17-postgis-backend-report.md`、`docs/s18-postgis-geography-report.md`、`docs/s19-postgis-geography-spheroid-report.md`、`docs/s20-postgis-persistent-txn-report.md`、`docs/s21-postgis-connection-pool-report.md`、`docs/s22-postgis-geography-persistent-txn-report.md`、`docs/s23-rstar-bulk-load-report.md` |', 'roadmap slow loop')
s23_roadmap = ('S23（2026-12-27）：`ISpatialIndex` 维持 **L2**（新增显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端）——'
               '`SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`）复用 S16 自适应分桶，`build()` 通过 `IDataStream` 调用 '
               'libspatialindex `RTree::createAndBulkLoadNewRTree(BLM_STR, ..., RV_RSTAR)`；`Auto` 仍为 `rtree`/`flat` 不选新后端；'
               '`RStarTree` 逐桶路径与全部查询/生命周期语义不变；零依赖/无 libspatialindex 返回 `nullptr`；新增 2 项测试（156/167）；'
               '公开 GeoNames cities1000 基准 degree/metric 两套 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok '
               'availability_criterion=ok criterion=ok`，bulk 构建 4.320/4.490 ms 对比 RStarTree 12.879/12.599 ms（`build_speedup=2.98/2.81`）；'
               '如实披露本次查询 P50 慢于既有 RStarTree（不宣称查询加速）；ASan 修复 `getData` 载荷泄漏与流载荷所有权；'
               '文档新增 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) 与 D25。\n')
t = rep(t, 'Roadmap 目标维持 **L3**', s23_roadmap + 'Roadmap 目标维持 **L3**', 'roadmap S23 bullet')
t = rep(t, '**当前判级（S22）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）落地）。**',
        '**当前判级（S23）：双环成熟度 L3；接缝能力 3/5 ≥L1、2/5 ≥L2/L3（`NavigationPolicy` L1、`PoseGraphSolver` L3、`ISpatialIndex` L2；Phase 3 未退出；G5 公开全球基准已由 S12 闭环，ISAM2 增量平滑由 S13 闭环，H3 多分辨率/纬度带快速路径由 S14 落地，`ISpatialIndex` L2 由 S15 显式 R*-tree 公开平面基准闭环、S16 自适应分桶与双尺度基准补强、S17 PostGIS 客户端分支补齐、S18/S19 geography 球面/椭球与公开基准落地、S20 平面持久化/事务、S21 连接池与生命周期、S22 geography 持久化/事务（球面与椭球）、S23 `RStarTreeBulkLoad` 外部 STR 批量装载与公开基准落地）。**',
        'roadmap current grade')
write(p, t)

# ---------------- sprints ----------------
p = 'docs/sprints.md'
t = read(p)
s23_sprints = '''### S23（2026-12-27，S23-RSTAR-BULK-LOAD）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 的「评估 libspatialindex 外部 bulk-load 接口」；S16 起 `RStarTree` 的自适应分桶仍逐桶 `insertData`，未使用 libspatialindex `RTree::createAndBulkLoadNewRTree(..., BLM_STR, ...)`。
- **Delivery**：`SpatialIndexBackend` 在 `RStarTree` 后新增 `RStarTreeBulkLoad`（名称 `rstar_bulk`）及三级中英注释；`make_spatial_index(RStarTreeBulkLoad)` 在 libspatialindex 可用时返回 `new RStarTreeSpatialIndex(true)`，零依赖返回 `nullptr`，`Auto` 仍 `rtree`/`flat` 不选新后端 ✅；`RStarTreeSpatialIndex` 构造增加 `bulk_load=false` 参数，`build()` 复用 S16 自适应分桶（目标每桶 32 点、包围盒归一、退化 `expanded_high`），通过 `BucketBulkStream : public sidx::IDataStream` 调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, stream, storage, 0.7, 16, 16, 2, RV_RSTAR, root_id)` 批量装载桶目录；返回空指针时释放并保持 dirty；普通 `RStarTree` 逐桶 `insertData` 不变 ✅；`read_payload`/`read_cell_payload` 对 `getData` 调用方拥有拷贝执行 `delete[]`，`BucketBulkStream` 以 `unique_ptr<uint8_t[]>` 持有同步 bulk load 载荷（修复 S15 泄漏与流载荷所有权）✅；新增 2 项测试 `rstar_bulk_load_backend_selection`、`rstar_bulk_load_parity_and_lifecycle` ✅；新增 `bench_spatial_index_rstar_bulk`（GeoNames 135,233 城市、100 查询；degree 与 ×10,000 metric 两套；Flat/RStarTree/RStarTreeBulkLoad 三后端 checksum/最近邻距离 parity，输出 `build_speedup`/`criterion`/`overall_criterion`）✅；CI `spatialindex-backend` 新增 bulk-load 基准步骤与 `rstar-bulk-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) + D25 + environment-matrix §27 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（SpatialIndex=OFF）**156/156** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX` **167/167** ✅、Clang 18+PostGIS **156/156** ✅、ASan/UBSan + libspatialindex **156/156** 无泄漏 ✅；全仓格式 0 ✅；公开 bulk-load 基准 degree `backend=flat build_ms=1.945446`、`rstar insert_ms=1.337263 finalize_ms=11.541619 build_ms=12.878882`、`rstar_bulk insert_ms=1.229866 finalize_ms=3.090558 build_ms=4.320424`、`build_speedup=2.980930112`，P50（radius1deg/bbox2deg/nearest）RStarTree 0.0069405/0.007085/0.0078555 ms、Bulk 0.0097375/0.012367/0.018577 ms；metric `metric_rstar_build_ms=12.599262`、`metric_rstar_bulk_build_ms=4.49027`、`metric_build_speedup=2.805902986`，P50 RStarTree 0.007138/0.007615/0.0080645 ms、Bulk 0.0136405/0.012438/0.011361 ms；两套 `parity=ok`、`metric_parity=ok`、`availability_criterion=ok`、`metric_availability_criterion=ok`、`criterion=ok`、`overall_criterion=ok`；如实披露 bulk 查询 P50 慢于既有 RStarTree、不宣称查询加速 ✅；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`（metric 同）✅；S16 `bench_spatial_index_dataset` 与 S22 geography 持久化回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，新增显式外部 STR bulk-load 后端并保持既有 `Auto`/`RStarTree`/`RTree`/`Flat`/PostGIS 后端全部语义；bulk 构建快约 2.8–3.0×，但查询 P50 略慢于 `RStarTree`（如实披露）；不替换现有后端、不接入外部文件流式索引或磁盘存储、不引入第二数据集，剩余 gap 为第二公开数据集、完整 geography 函数面、外部/跨进程连接池与 `Auto` 切换。
- **Θ 修订**：确立「显式新增 `RStarTreeBulkLoad` 不替换 `RStarTree`/`Auto` + 复用同一自适应桶/过滤语义 + `BLM_STR` 外部流式装载 + 预登记 parity 与 build 不劣化 + 如实披露查询延迟 + ASan 泄漏门禁覆盖 libspatialindex 路径」口径（[decisions.md](decisions.md) D25）；过程问题记录并关闭。

'''
t = rep(t, '## 5. 回溯案例对照（来自理论第 12 章）', s23_sprints + '## 5. 回溯案例对照（来自理论第 12 章）', 'sprints insert S23')
write(p, t)

# ---------------- testing-system ----------------
p = 'docs/testing-system.md'
t = read(p)
t = rep(t, '`tests/test_*.cpp`（165 项；零依赖构建 154 项；11 项为 GTSAM 条件用例',
        '`tests/test_*.cpp`（167 项；零依赖构建 156 项；11 项为 GTSAM 条件用例', 'testing unit counts')
t = rep(t, 'S22 新增 6 项 PostGIS geography 持久化/事务用例）',
        'S22 新增 6 项 PostGIS geography 持久化/事务用例；S23 新增 2 项 RStarTreeBulkLoad 选择/parity 与生命周期用例）', 'testing unit S23')
t = rep(t, '| 2 分层经济 | 165 项单测（零依赖 154）构成塔基',
        '| 2 分层经济 | 167 项单测（零依赖 156）构成塔基', 'testing law 2')
t = rep(t, '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 165 项单测（零依赖 154）塔基',
        '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 167 项单测（零依赖 156）塔基', 'testing inversion')
t = rep(t, '**当前位置（S22，2026-12-27）**：165 项测试（双后端；零依赖 154 项 = 148 既有 + 6 项 S22 PostGIS geography 持久化/事务用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 165、Clang+PostGIS 154、ASan+PostGIS 154）',
        '**当前位置（S23，2026-12-27）**：167 项测试（双后端；零依赖 156 项 = 154 既有 + 2 项 S23 RStarTreeBulkLoad 用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 167、Clang+PostGIS 156、ASan+libspatialindex 156）', 'testing current position counts')
t = rep(t, 'S22 geography 持久化基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化、连接池与 geography 持久化基准步骤） |',
        'S22 geography 持久化基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S23 RStarTree bulk-load 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`、CI `postgis-backend` 真实服务作业（含持久化、连接池与 geography 持久化基准步骤）与 `spatialindex-backend` 真实库作业（含 bulk-load 基准步骤） |', 'testing M3+ S23')
write(p, t)

# ---------------- decisions ----------------
p = 'docs/decisions.md'
t = read(p)
d25 = '''## D25 — RStarTree 外部 STR 批量装载后端（S23，2026-12-27）

- **背景**: S16 `RStarTree` 的自适应分桶（目标每桶 32 点、`choose_cell_size`、包围盒原点归一）在 `build()` 中逐桶调用 `tree_->insertData(...)` 写 `RV_RSTAR` 目录，构建耗时约 12–14 ms（135,233 城市）；`docs/value-ledger.json` `ISpatialIndex.next_action` 包含「评估 libspatialindex 外部 bulk-load 接口」。libspatialindex 1.9.3-3build1 提供 `RTree::createAndBulkLoadNewRTree(BLM_STR, IDataStream&, ...)`；S23 预登记判据：零依赖/Clang/ASan 156/156、全后端 `/WX` 167/167、全仓格式 0；新增显式 `RStarTreeBulkLoad` 与 2 项测试；公开 GeoNames cities1000 基准 degree 与 ×10,000 metric 两套 `parity=ok` 且 `rstar_bulk_build_ms <= rstar_build_ms`，零依赖/无库回退 `available=0 expected=0 parity=ok criterion=ok`，不设过紧速度阈值；ASan 必须覆盖 libspatialindex 路径。
- **Decision**:
  1. **公共 API**：`SpatialIndexBackend` 在 `RStarTree` 后新增显式 `RStarTreeBulkLoad`（`name()=="rstar_bulk"`）；`make_spatial_index` 对应分支在 `SPATIALAI_USE_SPATIALINDEX` 时返回复用自适应分桶的 `new RStarTreeSpatialIndex(true)`，否则 `nullptr`；`Auto` 保持 `rtree`/`flat`，不返回新后端；既有 `RStarTree` 名称/逐桶路径不变。
  2. **批量装载**：`RStarTreeSpatialIndex(bool bulk_load=false)` 在 `build()` 复用同一自适应分桶与退化 range 处理；bulk 模式不预先 `createNewRTree`，将非空桶收集为 `BulkBucket`（桶包围盒 + `uint32_t bucket` 载荷），通过 `BucketBulkStream : public sidx::IDataStream` 调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, stream, *storage_, 0.7, 16, 16, 2, RV_RSTAR, root_id_)`；返回空指针时 `release_index()` 并保持 `dirty_=true`；未调用 `build()` 时查询惰性触发，重复 `build()` 幂等；build 后插入重新标记 dirty 并在下次 build/查询重建（与 `RStarTree` 一致）。
  3. **内存所有权**：`libspatialindex` `IData::getData` 返回调用方拥有的 `new[]` 拷贝，`read_payload`/`read_cell_payload` 复制后无条件 `delete[] bytes`（修复 S15 起既有泄漏）；`BulkLoader` 不接管载荷释放，`BucketBulkStream` 以 `std::vector<std::unique_ptr<uint8_t[]>> payloads_` 持有同步 bulk load 期间全部载荷；ASan/UBSan `detect_leaks=1` 覆盖 bulk 路径。
  4. **语义与兼容**：桶内精确闭区间半径/bbox 过滤、nearest 候选与精确距离、重复/负 id、空/单点/全同坐标、clear 重插与 `Flat`/`RStarTree` parity；`RTree`/`Flat`/PostGIS 各后端与 `Auto` 语义不变；不接入外部文件流式索引或磁盘存储管理器，不替换 `RStarTree`。
  5. **基准与 CI**：新增 `bench_spatial_index_rstar_bulk`（GeoNames cities1000、100 查询 = 80 城市 + 20 均匀；degree 与 ×10,000 metric 两套，Flat/RStarTree/RStarTreeBulkLoad 三后端），校验半径/bbox 命中 checksum 与最近邻最小距离 parity；配置 libspatialindex 时要求 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok` 与 `metric_*` 同口径、`rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`）；零依赖允许两套 `available=0 expected=0 parity=ok criterion=ok`；CI `spatialindex-backend` 新增该步骤与 `rstar-bulk-benchmark.txt` artifact（作业总数 12）。
- **Alternatives**: (a) 直接把 `RStarTree` 改为 bulk load 并删除逐桶路径——会改变既有后端性能画像并丢掉逐桶回退对照，否决；(b) 让 `Auto` 自动选 `RStarTreeBulkLoad`——会改变 `Auto` 既有行为且查询 P50 本次略慢，否决；(c) 用外部文件/磁盘存储管理器做 bulk load——超出本轮 L2 范围与零依赖基线，否决；(d) 把 bulk 载荷所有权交给 `BulkLoader`——实测其不释放 `IData` 载荷导致 ASan 泄漏，改由 `BucketBulkStream` 持有；(e) 对查询延迟设加速阈值或宣称查询优势——本次 bulk 查询 P50 慢于逐桶 RStarTree，如实披露，否决；(f) 以 1.00× 以上更紧阈值绑定构建速度——CI 抖动风险，预登记只要求不劣化，否决。
- **Consequences**: 零依赖 154→156、全后端 165→167（新增 2 项 `rstar_bulk_load_*` 用例）；四套构建 156/156、167/167、156/156、156/156，ASan 无泄漏；全仓格式 0。公开基准（`.csiv/s23/evidence/rstar-bulk-public.log`）：degree Flat build 1.945446 ms、RStarTree 12.878882 ms、Bulk 4.320424 ms（`build_speedup=2.980930112`），P50 radius/bbox/nearest RStarTree 0.0069405/0.007085/0.0078555 ms vs Bulk 0.0097375/0.012367/0.018577 ms；metric RStarTree build 12.599262 ms、Bulk 4.490270 ms（`metric_build_speedup=2.805902986`），P50 0.007138/0.007615/0.0080645 vs 0.0136405/0.012438/0.011361 ms；两套 `parity=ok metric_parity=ok availability_criterion=ok metric_availability_criterion=ok criterion=ok overall_criterion=ok`；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；S16 与 S22 回归 rc=0；报告 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)。限制：bulk 构建快约 2.8–3.0× 但查询 P50 慢于 RStarTree（如实披露），未接入外部文件流式索引/磁盘存储、第二公开数据集、完整 geography 函数面或外部连接池，`ISpatialIndex` 维持 **L2**。
- **Revisit trigger**: 若需替换 `RStarTree`/`Auto`、接入外部文件流式索引或磁盘存储、改变桶尺寸/占用或升级 libspatialindex 主版本，另开 ADR 并复跑 `bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset` 与 S17–S22 回归；若公开基准或 CI 运行环境变更导致 `build_speedup` 或查询 P50 显著漂移，复核预登记判据与文档披露。

---

'''
t = rep(t, '---\n\n## 决断对现有计划的影响', d25 + '## 决断对现有计划的影响', 'decisions insert D25')
write(p, t)

# ---------------- environment-matrix ----------------
p = 'docs/environment-matrix.md'
t = read(p)
s27 = '''## 27. S23 实测结果：RStarTree 外部 STR 批量装载后端（2026-12-27）
- 环境：沿用 S22 实测（§26）WSL2 Ubuntu 24.04.1 LTS；**libspatialindex-dev/libspatialindex6 `1.9.3-3build1`**；PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 在线（S17–S22 回归）；公开数据 `cities1000.txt` 135,233 城市固定 SHA-256。
- 构建配置：`build/s23-zero-bench`（零依赖 + bench，SpatialIndex=OFF/PostGIS=OFF，`/WX`）；`build/s23-postgis`（PostGIS+Ceres+GTSAM+libspatialindex，`/WX`，BENCHMARKS=ON，DSN 已设）；`build/s23-clang`（Clang 18 + PostGIS，SpatialIndex=OFF，`/WX`）；`build/s23-asan`（Debug ASan/UBSan + libspatialindex，PostGIS=OFF，覆盖 bulk 路径）。
- 基准口径：`bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100`（80 真实城市 + 20 全球均匀；degree 与 ×10,000 metric 两套，Flat/RStarTree/RStarTreeBulkLoad 三后端）；预登记判据：有库时两套 `rstar_available=1`、`rstar_bulk_available=1`、`rstar_bulk_expected=1`、`parity=ok`、`availability_criterion=ok`、`metric_parity=ok`、`metric_availability_criterion=ok`、`criterion=ok`，且 `rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`）；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；不设过紧速度阈值。

| 检查 | 实测 |
|---|---|
| 零依赖构建（`build/s23-zero-bench`，SpatialIndex=OFF，bench ON） | `/WX` 通过；**156/156**（154 既有 + 2 项 S23 RStarTreeBulkLoad 用例）；`Ceres=OFF GTSAM=OFF SpatialIndex=OFF PostGIS=OFF` |
| 全后端构建（`build/s23-postgis`，`/WX`，DSN 已设） | 通过；**167/167**（156 + 5 IMU + 6 ISAM2）；`Ceres=ON GTSAM=ON SpatialIndex=ON PostGIS=ON`；2 项 `rstar_bulk_load_*` 用例 `[PASS]`；S22 geography 持久化基准回归 rc=0 |
| Clang 18 + PostGIS（`build/s23-clang`） | 通过；**156/156**，`/WX`，SpatialIndex=OFF |
| ASan/UBSan + libspatialindex（`build/s23-asan`） | 通过；**156/156**，`ASAN_OPTIONS=detect_leaks=1` 无泄漏/内存错误；修复前暴露 `getData` 载荷 40,412 bytes/1973 allocations 泄漏与流载荷 24 bytes/6 allocations 泄漏，修复后 0 |
| 公开 bulk-load 基准（`build/s23-postgis`，DSN 已设） | `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；degree Flat build 1.945446 ms、RStarTree 12.878882 ms（insert 1.337263 + finalize 11.541619）、Bulk 4.320424 ms（insert 1.229866 + finalize 3.090558），`build_speedup=2.980930112`，P50 radius/bbox/nearest RStarTree **0.0069405/0.007085/0.0078555 ms** vs Bulk **0.0097375/0.012367/0.018577 ms**；metric RStarTree 12.599262 ms、Bulk 4.490270 ms，`metric_build_speedup=2.805902986`，P50 **0.007138/0.007615/0.0080645** vs **0.0136405/0.012438/0.011361 ms**；两套 `parity=ok metric_parity=ok availability_criterion=ok metric_availability_criterion=ok criterion=ok overall_criterion=ok`，退出 0；查询 P50 慢于既有 RStarTree 如实披露、不宣称查询加速 |
| 零依赖/无库基准（无 libspatialindex） | `backend=rstar available=0`、`backend=rstar_bulk available=0`；`rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；metric 同口径，退出 0 |
| S16 RStarTree 回归 | `bench_spatial_index_dataset` 在零依赖与全后端构建均 rc=0，`criterion=ok`/`metric_criterion=ok` |
| S22 geography 持久化回归 | `bench_spatial_index_postgis_geography_persistent` rc=0，`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` |
| 价值看板 | `ISpatialIndex=L2`；`seams=5 l1_plus=3 l2_plus=2 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |
| 复现命令 | `wsl.exe -u root -e bash .csiv/s18/setup-db.sh && export SPATIALAI_POSTGIS_DSN="host=127.0.0.1 port=5432 user=spatialai password=spatialai dbname=spatialai_test connect_timeout=3" && ./build/s23-postgis/tests/spatialai_tests && ./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100` |

**结论与边界**：S23 新增显式 `RStarTreeBulkLoad`（`rstar_bulk`）后端，复用 S16 自适应分桶并以 libspatialindex `BLM_STR` 外部流式批量装载桶目录；`Auto` 与 `RStarTree`/`RTree`/`Flat`/PostGIS 全部语义与行为不变。公开 GeoNames 基准两套 `build_speedup=2.98/2.81`（构建 4.320/4.490 ms 对比 12.879/12.599 ms），但查询 P50 略慢于既有 RStarTree（如实披露、不宣称查询加速）。ASan/UBSan 发现并修复 S15 `getData` 载荷泄漏与流载荷所有权问题。限制：未接入外部文件流式索引/磁盘存储、不替换 `RStarTree`/`Auto`、未实现第二公开数据集或完整 geography 函数面；`ISpatialIndex` 维持 **L2**（见 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)、D25）。

> 注：S23 结束后双后端测试总数为 167 项、默认零依赖构建为 156 项（S12 的 127/122、S13 的 133/122、S14 的 134/123、S15 的 136/125、S16 的 137/126、S17 的 141/130、S18 的 145/134、S19 的 149/138、S20 的 154/143、S21 的 159/148、S22 的 165/154 及更早计数为当时历史记录）。
'''
t = t.rstrip() + '\n\n' + s27
write(p, t)

# ---------------- build.md ----------------
p = 'docs/build.md'
t = read(p)
s23_build = '''## RStarTree external STR bulk-load backend (S23)

`SpatialIndexBackend::RStarTreeBulkLoad` adds an explicit libspatialindex
external bulk-load backend (`name() == "rstar_bulk"`). It reuses the S16
adaptive point buckets (target 32 points per bucket, bounding-box-relative
cells, degenerate-range expansion) and, during `build()` or the first query,
loads the bucket directory with
`RTree::createAndBulkLoadNewRTree(RTree::BLM_STR, stream, storage, 0.7, 16, 16,
2, RTree::RV_RSTAR, root_id)`. A `sidx::IDataStream` implementation feeds one
`RTree::Data` per non-empty bucket and owns each payload buffer until the
synchronous bulk load returns; `read_payload`/`read_cell_payload` release the
caller-owned copy returned by `IData::getData`. Without libspatialindex the
factory returns `nullptr` (zero-dependency fallback); `Auto` still selects
`rtree` (with the library) or `flat` (without it), and the existing
`RStarTree` per-bucket `insertData` path and all query/lifecycle semantics are
unchanged.

```bash
cmake -S . -B build/spatialindex -G Ninja -DCMAKE_BUILD_TYPE=Release \\
  -DSPATIALAI_WITH_SPATIALINDEX=ON -DSPATIALAI_BUILD_BENCHMARKS=ON \\
  -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/spatialindex -j
./build/spatialindex/tests/spatialai_tests
./build/spatialindex/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100
```

The S23 benchmark measures Flat, RStarTree and RStarTreeBulkLoad over pinned
GeoNames cities1000 (135,233 cities, 100 queries) in degree and x10,000 metric
suites, checking radius/bbox checksums and nearest-distance parity. It
requires `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok
availability_criterion=ok criterion=ok` and `rstar_bulk_build_ms <=
rstar_build_ms` for both suites when libspatialindex is present, and accepts
`rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok
availability_criterion=ok criterion=ok` without it. Bulk build was ~2.8-3.0x
faster than per-bucket RStarTree in the recorded run while query P50 was
slower; this is disclosed honestly and no query speed advantage is claimed.
See [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) and §27 of
[environment-matrix.md](environment-matrix.md).

'''
t = rep(t, '## Radiance field / 3DGS PLY (S4)', s23_build + '## Radiance field / 3DGS PLY (S4)', 'build insert S23')
write(p, t)

# ---------------- modules.md ----------------
p = 'docs/modules.md'
t = read(p)
anchor = 'auto geo_spheroid_persist_enum = make_spatial_index(SpatialIndexBackend::PostGISGeographySpheroidPersistent);\n'
s23_mod = '''// S23: explicit RStarTree external STR bulk-load backend (reuses adaptive buckets)
auto rstar_bulk = make_spatial_index(SpatialIndexBackend::RStarTreeBulkLoad);
// returns nullptr when libspatialindex is not compiled in; Auto still selects rtree/flat
if (rstar_bulk) {
  rstar_bulk->insert(1, {116.4, 39.9});
  rstar_bulk->build();  // createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)
  auto hits = rstar_bulk->within_radius({116.4, 39.9}, 1.0);
}
// names: "rstar_bulk" for RStarTreeBulkLoad; existing "rstar" per-bucket path is unchanged
'''
t = rep(t, anchor, anchor + s23_mod, 'modules insert S23')
write(p, t)

# ---------------- README.md ----------------
p = 'README.md'
t = read(p)
t = rep(t, '`make_spatial_index(SpatialIndexBackend::Flat/RTree/RStarTree/PostGIS/PostGISPersistent)` or',
        '`make_spatial_index(SpatialIndexBackend::Flat/RTree/RStarTree/RStarTreeBulkLoad/PostGIS/PostGISPersistent)` or', 'README factory list')
s23_en = '''- [S23 RStarTree bulk-load report](docs/s23-rstar-bulk-load-report.md) — explicit `SpatialIndexBackend::RStarTreeBulkLoad` (`rstar_bulk`) reusing S16 adaptive buckets and loading the directory through libspatialindex `createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)`; `Auto` still selects `rtree`/`flat`, existing `RStarTree` per-bucket path and all query/lifecycle semantics are unchanged; zero-dependency factory returns `nullptr`; ASan/UBSan leak fix for `IData::getData` caller-owned payloads and bulk stream ownership; 2 new tests (zero 156 / dual 167), public GeoNames benchmark `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok` with bulk build 4.32/4.49 ms vs RStarTree 12.88/12.60 ms (`build_speedup=2.98/2.81`; query P50 slightly slower, honestly disclosed, no query-speed claim), `ISpatialIndex` stays L2
'''
t = rep(t, '- [Design & development process overview]', s23_en + '- [Design & development process overview]', 'README insert S23')
t = rep(t, 'S0–S22 evolution', 'S0–S23 evolution', 'README evolution range')
write(p, t)

# ---------------- README.zh-CN.md ----------------
p = 'docs/README.zh-CN.md'
t = read(p)
s23_zh = '''[s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)（S23：新增显式 `SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`），复用 S16 自适应分桶并通过 libspatialindex `createAndBulkLoadNewRTree(BLM_STR, ... RV_RSTAR)` 外部批量装载桶目录；`Auto` 仍为 `rtree`/`flat`，既有 `RStarTree` 逐桶路径与查询/生命周期语义不变，零依赖工厂返回 `nullptr`；修复 `IData::getData` 调用方拥有载荷与 bulk 流载荷泄漏并经 ASan/UBSan 156/156 无泄漏验证；新增 2 项测试（零依赖 156/双后端 167）；公开 GeoNames 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`，bulk 构建 4.32/4.49 ms 对比 RStarTree 12.88/12.60 ms（`build_speedup=2.98/2.81`），查询 P50 略慢于既有 RStarTree 如实披露、不宣称查询加速；`ISpatialIndex` 维持 L2）、
'''
needle = '[design-development-process-overview.md](design-development-process-overview.md)'
t = rep(t, needle, s23_zh + needle, 'zh insert S23')
t = rep(t, 'S0–S22 演进', 'S0–S23 演进', 'zh evolution range')
write(p, t)

# ---------------- CHANGELOG.md ----------------
p = 'CHANGELOG.md'
t = read(p)
s23_change = '''
- S23: RStarTree external STR bulk-load backend (`ISpatialIndex` stays **L2**) — new explicit
  `SpatialIndexBackend::RStarTreeBulkLoad` (`name() == "rstar_bulk"`). `make_spatial_index`
  returns a `RStarTreeSpatialIndex` configured for bulk loading when libspatialindex is
  available and `nullptr` in zero-dependency builds; `Auto` still selects `rtree` or `flat`
  and never the new backend. `build()` reuses the S16 adaptive point buckets (32 points per
  bucket target, bounding-box-relative cells, degenerate-range expansion) and feeds one
  `RTree::Data` per non-empty bucket through a `sidx::IDataStream` into
  `RTree::createAndBulkLoadNewRTree(RTree::BLM_STR, stream, storage, 0.7, 16, 16, 2,
  RV_RSTAR, root_id)`; a null return releases the index and keeps it dirty. The existing
  per-bucket `RStarTree` path, `RTree`/`Flat`/PostGIS backends, `Auto`, and all
  radius/bbox/nearest closed-interval, duplicate/negative-id, empty/single-point/degenerate,
  build-idempotence, insert-after-build and clear/reinsert semantics are unchanged.
  ASan/UBSan with libspatialindex exposed and fixed two leaks: callers now `delete[]` the
  caller-owned copy returned by `IData::getData`, and `BucketBulkStream` owns its payload
  buffers until the synchronous bulk load returns. 2 new tests
  (`rstar_bulk_load_backend_selection`, `rstar_bulk_load_parity_and_lifecycle`); builds:
  zero-dependency 156/156 (`SpatialIndex=OFF`, benchmarks ON), PostGIS+Ceres+GTSAM+
  libspatialindex `/WX` 167/167 (DSN set), Clang 18+PostGIS 156/156, Debug ASan/UBSan+
  libspatialindex 156/156 leak-free; clang-format clean. New
  `bench_spatial_index_rstar_bulk` on pinned GeoNames cities1000 (135,233 cities, 100
  queries, degree and x10,000 metric suites, Flat/RStarTree/RStarTreeBulkLoad):
  `rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok
  availability_criterion=ok criterion=ok` with `build_speedup=2.98` (degree: RStarTree
  12.879 ms vs bulk 4.320 ms) and `metric_build_speedup=2.81` (12.599 ms vs 4.490 ms);
  bulk query P50 was slower than per-bucket RStarTree (degree radius/bbox/nearest
  0.0097375/0.012367/0.018577 vs 0.0069405/0.007085/0.0078555 ms; metric 0.0136405/
  0.012438/0.011361 vs 0.007138/0.007615/0.0080645 ms), honestly disclosed without any
  query-speed claim. Zero-dependency/no-library prints `rstar_available=0
  rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok
  criterion=ok`; S16 and S22 benchmarks do not regress. CI `spatialindex-backend` adds the
  bulk-load benchmark step and `rstar-bulk-benchmark.txt` artifact (12 jobs total). Report
  `docs/s23-rstar-bulk-load-report.md`, ADR D25, environment-matrix section 27,
  build/modules/roadmap/sprints/testing-system/README/README.zh-CN/ledger/dashboard/process
  overview updated; evidence in `.csiv/s23/`.

'''
t = rep(t, '### Fixed', s23_change + '### Fixed', 'changelog insert S23')
write(p, t)

# ---------------- design-development-process-overview.md ----------------
p = 'docs/design-development-process-overview.md'
t = read(p)
t = rep(t, '> 本文回答「每个 sprint（S0–S22）是怎么从问题走到设计、实现与验收的」。',
        '> 本文回答「每个 sprint（S0–S23）是怎么从问题走到设计、实现与验收的」。', 'overview intro')
t = rep(t, '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)。\n> 更新日期：2026-12-27（S22 收口，补全 S0–S22 逐版本设计过程）。',
        '> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)。\n> 更新日期：2026-12-27（S23 收口，补全 S0–S23 逐版本设计过程）。', 'overview header')
t = rep(t, '## 3. S0–S22 演进概要', '## 3. S0–S23 演进概要', 'overview section3')
row_s22 = '| S22 | 2026-12-27 | PostGIS geography 持久化与事务 | `PostGISGeographyPersistent`/`PostGISGeographySpheroidPersistent` + `IPostGISPersistentIndex`；154/165；普通表 + `_geom`/`_geog` GiST、重开恢复、显式事务；球面/椭球公开基准 parity（D24） |'
row_s23 = '| S23 | 2026-12-27 | RStarTree 外部 STR 批量装载 | 显式 `RStarTreeBulkLoad`（`rstar_bulk`）复用 S16 自适应分桶 + `createAndBulkLoadNewRTree(BLM_STR, RV_RSTAR)`；156/167；build 2.8–3.0× 快、查询 P50 如实披露略慢；ASan 修复 `getData`/流载荷泄漏；公开基准 parity/`criterion=ok`（D25） |'
t = rep(t, row_s22, row_s22 + '\n' + row_s23, 'overview table row')
t = rep(t, '> 版本编号说明：S0–S22 是主线迭代号；', '> 版本编号说明：S0–S23 是主线迭代号；', 'overview version note')
t = rep(t, '## 4. 各版本设计开发过程（S0–S22）', '## 4. 各版本设计开发过程（S0–S23）', 'overview section4')
s425 = '''### 4.25 S23 — RStarTree 外部 STR 批量装载后端（2026-12-27，`ISpatialIndex` 维持 L2）

- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 的「评估 libspatialindex 外部 bulk-load 接口」；S16 起 `RStarTree` 的自适应点桶在 `build()` 中逐桶 `insertData`，未使用 libspatialindex `RTree::createAndBulkLoadNewRTree(BLM_STR, ...)`。
- **范围限定**：仅新增显式 `SpatialIndexBackend::RStarTreeBulkLoad`（`rstar_bulk`）做内存存储管理器上的外部 STR 批量装载；不替换现有 `RStarTree`/`Auto`，不接入外部文件流式索引或磁盘存储管理器，不做第二公开数据集、完整 geography 函数面或外部连接池；不做版本 bump；`ISpatialIndex` 维持 L2。
- **规则与预检（CSIV 1.48.0）**：锁定规格卡 S23-R1..R5、任务卡 T1–T2 与 VM-2301..2309，预登记零依赖/Clang/ASan **156**、全后端 **167**；公开基准 degree/metric 两套 `parity=ok` 且 `rstar_bulk_build_ms <= rstar_build_ms`（`build_speedup >= 1.00`），不设过紧速度阈值。
- **RED 证据**：先向 `tests/test_gis.cpp` 追加 `rstar_bulk_load_backend_selection` 与 `rstar_bulk_load_parity_and_lifecycle`，未改生产代码时旧 `build/s22-postgis` 编译失败（`RStarTreeBulkLoad is not a member of spatialai::SpatialIndexBackend`，`test_gis.cpp:445/463`），证据 `.csiv/s23/evidence/red-build.log`；红灯期间未改生产代码。
- **实现**：
  - 公开 API：`SpatialIndexBackend` 在 `RStarTree` 后新增 `RStarTreeBulkLoad`（名称 `rstar_bulk`）；`make_spatial_index` 分支在有 libspatialindex 时返回 `new RStarTreeSpatialIndex(true)`，零依赖返回 `nullptr`；`Auto` 仍 `rtree`/`flat`，不选新后端。
  - 批量装载：`RStarTreeSpatialIndex(bool bulk_load=false)`；`build()` 复用 S16 `choose_cell_size` 自适应分桶与退化 `expanded_high`，bulk 模式收集 `BulkBucket{low, high, bucket}` 后由 `BucketBulkStream : public sidx::IDataStream` 调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, stream, *storage_, 0.7, 16, 16, 2, RV_RSTAR, root_id_)`；返回空则释放并保持 dirty；非 bulk 路径逐桶 `insertData` 不变；查询惰性触发、重复 build 幂等、build 后插入重建，与 `RStarTree` 一致。
  - 内存安全：`read_payload`/`read_cell_payload` 对 `IData::getData` 返回的调用方拥有拷贝执行 `delete[]`（修复 S15 起既有 `RTree`/`RStarTree` 泄漏）；`BucketBulkStream` 以 `std::vector<std::unique_ptr<uint8_t[]>> payloads_` 持有同步 bulk load 载荷，修复 `BulkLoader` 不释放载荷导致的 24 bytes/6 allocations 泄漏；ASan/UBSan `detect_leaks=1` + libspatialindex 156/156 无泄漏。
  - 基准/CI：新增 `bench_spatial_index_rstar_bulk`（GeoNames cities1000、100 查询、degree 与 ×10,000 metric 两套、Flat/RStarTree/RStarTreeBulkLoad 三后端，校验 checksum 与最近邻最小距离 parity，输出 `build_speedup`/`criterion`/`metric_*`/`overall_criterion`）；`.github/workflows/ci.yml` `spatialindex-backend` 新增步骤与 `rstar-bulk-benchmark.txt` artifact（作业总数 12）。
- **过程问题与纠偏（2 项均关闭）**：major/VERIFY ASan 启用 libspatialindex 后暴露 `getData` 调用方拥有载荷未释放（40,412 bytes/1973 allocations）及 bulk 流载荷所有权（24 bytes/6 allocations），修复后 ASan 156/156 无泄漏；minor/process 设计过程 SPECIFY 条目首次因 PowerShell 引号/变量展开漏记，改用 `.csiv/s23/add_design_process.py` 脚本补记 SPECIFY 并继续用脚本追加 GREEN/VERIFY/RETRO。
- **验证**：零依赖 + bench 156/156、全后端 `/WX` 167/167（2 项 S23 用例全 PASS）、Clang 18+PostGIS 156/156、ASan/UBSan + libspatialindex 156/156 无泄漏；全仓格式 0；`verify.sh` 全链 rc=0、`DOC AUDIT OK`、看板 `--check` rc=0；详见 `.csiv/s23/evidence/`。
- **公开基准（权威矩阵日志）**：`cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20`；degree Flat build 1.945446 ms、RStarTree 12.878882 ms、Bulk 4.320424 ms（`build_speedup=2.980930112`），P50 radius/bbox/nearest RStarTree 0.0069405/0.007085/0.0078555 ms vs Bulk 0.0097375/0.012367/0.018577 ms；metric RStarTree 12.599262 ms、Bulk 4.490270 ms（`metric_build_speedup=2.805902986`），P50 RStarTree 0.007138/0.007615/0.0080645 ms vs Bulk 0.0136405/0.012438/0.011361 ms；两套 `parity=ok metric_parity=ok availability_criterion=ok metric_availability_criterion=ok criterion=ok overall_criterion=ok`；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`；如实披露 bulk 构建快约 2.8–3.0× 但查询 P50 慢于既有 RStarTree，不宣称查询加速；S16 与 S22 回归 rc=0。
- **收敛**：`ISpatialIndex` 维持 **L2**，关闭「未引入 libspatialindex 外部流式 bulk-load」gap；`docs/s23-rstar-bulk-load-report.md`、ADR D25、§27 环境矩阵、执行报告与过程问题闭环落盘；剩余 gap：第二公开真实数据集、完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略。

'''
t = rep(t, '## 5. 交付前验证与质量门禁', s425 + '## 5. 交付前验证与质量门禁', 'overview insert 4.25')
t = rep(t, 'S22 收口把前面各轮的验证经验固化为可复跑门禁：', 'S23 收口把前面各轮的验证经验固化为可复跑门禁：', 'overview section5 intro')
t = rep(t, '## 6. 当前状态与后续（2026-12-27 S22）', '## 6. 当前状态与后续（2026-12-27 S23）', 'overview section6 heading')
t = rep(t, '- **主线位置**：S0–S22 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；',
        '- **主线位置**：S0–S23 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；', 'overview section6 mainline')
t = rep(t, '- **测试计数**：全后端 165 项（零依赖 154 项）；四套构建矩阵与 `/WX` 通过。',
        '- **测试计数**：全后端 167 项（零依赖 156 项）；四套构建矩阵与 `/WX` 通过。', 'overview section6 counts')
t = rep(t, '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池均以公开 GeoNames 基准验证 parity/生命周期判据；',
        '- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；', 'overview section6 value')
t = rep(t, '- **S22 遗留与下一步候选**：完整 geography 函数面、第二公开真实数据集、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。',
        '- **S23 遗留与下一步候选**：第二公开真实数据集、完整 geography 函数面、`Auto` 后端切换策略、外部/跨进程连接池与异步/流水线租借；bulk-load 查询 P50 慢于逐桶 `RStarTree`（已披露），如后续以查询延迟为优先目标应单独评估；\n  `ISpatialIndex` 下一步仍按 `docs/value-ledger.json` 的 `next_action` 评估。', 'overview section6 next')
t = rep(t, '# 2) S22 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s22/verify.sh\n\n# 3) 单独复跑公开 geography 持久化基准\n./build/s22-postgis/benchmarks/bench_spatial_index_postgis_geography_persistent benchmarks/data/cities1000.txt 100',
        '# 2) S23 全链验证（配置、四套矩阵复测、质量门禁、格式化、文档审计与公开基准）\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s23/verify.sh\n\n# 3) 单独复跑公开 RStarTree bulk-load 基准\n./build/s23-postgis/benchmarks/bench_spatial_index_rstar_bulk benchmarks/data/cities1000.txt 100', 'overview section7')
t = rep(t, '  [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)',
        '  [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)、\n  [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md)\n', 'overview section8')
write(p, t)

print('docs updated')