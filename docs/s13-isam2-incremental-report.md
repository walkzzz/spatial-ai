# S13 公开 g2o 流式基准报告：GTSAM ISAM2 增量平滑（L3）

- Sprint：`S13-POSE-ISAM2-L3`（基线 `69e82d8`）
- 日期：2026-12-25
- 关联决策：D15（`docs/decisions.md`）；关联价值判据：`docs/value-ledger.json` `PoseGraphSolver`（D4 L1/L2 + L3 附加判据）
- 数据与证据：`.csiv/s13/evidence/`（`dual-tests.log`、`gtsam-only-tests.log`、`tests.log`、`isam2-bench.log`、`zero-bench.log`、`clang-tests.log`、`asan-tests.log`、`gate-report-summary.txt`、`value-dashboard.log`、`verify-summary.txt`）

## 1. 摘要

S13 把 `PoseGraphSolver` 从 L2「GTSAM 批量因子图（含 IMU）」推进到 **L3「增量平滑 ISAM2」**：
新增显式后端 `PoseGraphBackend::GtsamIsam2` 与 `GtsamIsam2PoseGraphSolver`，在公开
`parking-garage.g2o`（1661 节点 / 6275 边 / 1 固定）上做「同一 ISAM2 实例流式分块」对比
「每块冷启动批量 GTSAM 全图重优化」。最终流式误差与批量 GTSAM 相对差 `3.04×10⁻⁹`（判据 ≤10⁻³），
固定节点漂移 `0`；流式增量相对批量冷启动 **P50 加速 15.39×、累计加速 7.50×**（预登记判据均 ≥5×），
`parity=ok criterion=ok`。`Auto` 仍保持历史 GTSAM 批量优先行为，不静默切换。

## 2. 方法

### 2.1 增量契约

- 公开 API：`PoseGraphBackend::GtsamIsam2`；`make_pose_graph_solver(GtsamIsam2)` 在 `SPATIALAI_USE_GTSAM`
  构建返回增量后端（`name() == "gtsam_isam2"`），零依赖构建返回 `nullptr`。
- `optimize` 为 `const`，内部用 `mutable` 保存 ISAM2 Bayes 树与上次输入/估计基线。若当前图是上次状态的
  严格追加扩展（旧节点固定标志与位姿、旧边测量前缀一致，旧非固定节点位姿等于上次写回估计），只把新增
  因子/变量提交 `ISAM2::update`；否则（图缩短、旧边/固定标志改变、旧节点外部扰动）丢弃状态从零重建。
- 契约与批量 GTSAM 对齐：空图 `FailedPrecondition`、负迭代 `InvalidArgument`、`iterations == 0` 无副作用、
  越界/非有限边跳过、固定节点 `Constrained::All(6)` 锚定并逐位恢复、孤立自由节点不插入 ISAM2、
  异常转换为 `Status::Internal`。
- 轮数策略：大图（有效边数 > 64）追加扩展 1 轮 update；小图（≤64 边）与重建最多
  `min(iterations, 10)` 轮；同图重复调用且 `iterations > 1` 时最多 `min(iterations, 3)` 轮以继续
  重线性化（已收敛图保持幂等）。ISAM2 参数固定 `relinearizeThreshold=0.01`、`relinearizeSkip=2`。

### 2.2 公开数据与基准

- 数据：`benchmarks/data/parking-garage.g2o`（`scripts/fetch_g2o_datasets.sh --verify-only` 校验
  SHA-256；1661 显式顶点、6275 边、1 固定），不 vendor。
- 基准：`benchmarks/bench_pose_graph_isam2.cpp`，参数 `<file.g2o> [chunk_nodes=25] [iterations=10]`。
  - 一次性对照：批量 `Gtsam` vs 全新 `GtsamIsam2` 总误差、相对差与固定漂移；
  - 流式对照（67 块 × 25 节点）：同一 `GtsamIsam2` 逐块 `optimize(10)`，末尾对完整图再做一次
    同图 refine；批量基线每块从原始初值新建 `Gtsam` 对当前前缀全图重优化（`batch_cold`）；
  - 输出 P50/P85/P95、累计耗时、P50/累计加速与 `parity`/`criterion`；未编译 GTSAM 时输出
    `available=0` 并退出 0。
- **L3 预登记判据**（S13 规格卡，未下调）：最终总误差相对差 ≤`1e-3`、固定漂移 `0`、`parity=ok`，
  且流式增量相对批量冷启动 **P50 加速 ≥5×、累计加速 ≥5×**。

## 3. 结果（`build/s13`，Release，GCC 13.3.0，GTSAM 4.2.0）

数据：`vertices=1661 explicit_vertices=1661 implicit_vertices=0 edges=6275 fixed=1
chunk_nodes=25 chunks=67 iterations=10 available=1`（`.csiv/s13/evidence/isam2-bench.log`）。

### 3.1 一次性全图对照

| 后端 | 总误差 | 耗时 (ms) |
|---|---:|---:|
| 批量 GTSAM | 1.268388183 | 134.579 |
| 全新 GtsamIsam2 | 1.268388180 | 92.163 |
| 相对差 / 固定漂移 | `2.82×10⁻⁹` / `0` | — |

### 3.2 流式分块（同一 ISAM2 vs 每块冷启动批量）

| 指标 | 流式增量 ISAM2 | 批量冷启动 GTSAM | 加速 |
|---|---:|---:|---:|
| 更新延迟 P50 (ms) | **4.586** | 70.589 | **15.39×** |
| P85 (ms) | 16.714 | 116.061 | 6.94× |
| P95 (ms) | 21.941 | 133.398 | 6.08× |
| 累计耗时 (ms) | **520.648**（含末尾 refine 46.469） | 3904.651 | **7.50×** |
| 最终总误差 | 1.268388179 | 1.268388183 | 相对差 `3.04×10⁻⁹` |
| 固定节点漂移 | 0 | — | — |

结论：`parity=ok criterion=ok`。增量优势来自跨块复用 Bayes 树，避免每块对前缀全图从零构建与求解；
`relinearizeSkip=2` 在保持终值 parity（`3.04×10⁻⁹`）的同时把重线性化开销压到可接受范围。
开发期重复运行累计加速在 `7.06–7.50×`、P50 加速 `10.73–15.39×` 区间，累计判据余量约 50%。

### 3.3 单元测试与构建矩阵

| 检查 | 结果 | 证据 |
|---|---|---|
| 零依赖 `ci` preset | **122/122** 全绿（6 项 ISAM2 用例由 `SPATIALAI_TEST_HAS_GTSAM` 条件编译），`/WX` 零告警 | `evidence/tests.log` |
| 双后端（Ceres+GTSAM+H3） | **133/133**（122 + 5 S10 IMU + 6 S13 ISAM2），`/WX` | `evidence/dual-tests.log` |
| GTSAM-only | **133/133** | `evidence/gtsam-only-tests.log` |
| Clang 18 | **122/122** | `evidence/clang-tests.log` |
| ASan | **122/122**，无 sanitizer 报错 | `evidence/asan-tests.log` |
| 零依赖基准 | `available=0`，退出 0，不造数 | `evidence/zero-bench.log` |
| 格式 / 质量门禁 | clang-format 0 违规；`H=1.0 completeness=0.15 mode=enforce verdict=pass` | `evidence/format-check.log`、`evidence/gate-report-summary.txt` |
| 价值看板 | `PoseGraphSolver` 升 **L3**；`seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 | `evidence/value-dashboard.log`、`evidence/doc-audit.log` |

新增 6 项 GTSAM 条件用例：增量追加 parity、图变更重建、同图重复调用幂等、非有限边跳过、孤立节点保持、
多固定节点零漂移；`pose_graph_solver_contract_all_backends` 覆盖 ISAM2 契约，`Auto` 优先级测试保持
`gtsam` 不变。

## 4. 结论与等级

- `PoseGraphSolver` 在 `docs/value-ledger.json` 由 **L2 升 L3**：保留 D4 的 L1/L2 判据与全部既有证据
  （公开 g2o 对照、IMU 因子图），追加 L3 判据「公开 g2o 流式增量 vs 批量冷启动：误差相对差 ≤10⁻³、
  固定零漂移、P50 与累计加速均 ≥5×」与 S13 实测。
- 看板复算：`l1_plus=3`、`l2_plus=1`（L3 计入 ≥L2）、`seam_coverage=0.60`、
  `value_realization_rate=0.60`、`criterion_registration_rate=1.00` 不变。
- 零依赖默认构建不提供 ISAM2 回退（显式返回 `nullptr`），不虚报 L3 在零依赖可用；`Auto` 行为不变。

## 5. 限制与未决

- 增量只支持**追加扩展**；图编辑（删除变量/边、边缘化 `marginalizeLeaves`、固定滞后平滑）不在 S13
  范围，图变更时整体重建。
- 信息矩阵与批量 GTSAM 后端一致，仅取对角线精度；未接入增量 IMU 因子图。
- 大图追加每块 1 轮 update，未收敛图需调用方重复 `optimize`（最多 `min(iterations,3)` 轮）做重线性化；
  基准末尾显式做了一次同图 refine（已计入流式累计耗时）。
- 公开基准仅 `parking-garage.g2o` 一个含回环 3D 图；其余公开数据（pose2/victoriaPark/cityTrees）未纳入
  本次 L3 判据。
- 度量仅采集到通过率 p；diff coverage / defect density / escape rate / MTTR / feedback / flaky
  未采集，`status=insufficient-data`（不填 0 不估造）。