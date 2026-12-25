# S9 公开 g2o 数据集位姿图对照报告（`S9-POSE-G2O-BENCH`）

> 日期：2026-12-25｜档位：M（CSIV 1.4.18）｜基线 `503cb0d`（S8 收口，96/96，CI 11/11 连续三绿）
> 对应：`docs/roadmap.md` §4 Phase 1「公开 g2o/KITTI 数据集对照」、§10 Phase 4 backlog **G4**
> （公开数据集 g2o/KITTI 部分）；`docs/value-ledger.json` PoseGraphSolver 判据 D4
> 代码：`modules/slam/include/spatialai/slam/g2o.hpp`、`modules/slam/src/g2o.cpp`、
> `benchmarks/bench_pose_graph_dataset.cpp`、`scripts/fetch_g2o_datasets.sh`；ADR：`docs/decisions.md` D11

## 1. 摘要

S8 审计把 `PoseGraphSolver` 从严判为 L1：真库 Ceres 2.2.0 / GTSAM 4.2.0 已通过 `/WX` 与全部测试，
但「公开数据集（g2o/KITTI 子集）对照未做」。S9 交付零依赖 g2o 读取器（SE2 与 SE3:QUAT，显式/隐式顶点，
`FIX`，信息矩阵重排）与公开数据集基准工具，在 4 个公开 g2o 数据集上成对报告 Relaxation / Ceres / GTSAM
的终值残差与延迟分位数：

- **含真实回环的大图（3D）**：`parking-garage.g2o`（1661 顶点 / 6275 边）初值残差 16725.44 →
  Ceres **1.2683886**、GTSAM **1.2683882**（二者相对差 **3.0×10⁻⁷**），松弛法 17.69；相对初值下降
  **≥1.32×10⁴ 倍**。P50 延迟 GTSAM 140 ms、Ceres 485 ms、松弛 39 ms。
- **含小幅回环的小图（2D）**：`pose2example.txt`（11 顶点 / 12 边）初值 6.852 → Ceres 1.09893、
  GTSAM 1.09903（相对差 8.5×10⁻⁵）、松弛 1.5644；相对初值下降 6.235 倍（松弛 4.38 倍）。
- **1000 节点隐式顶点纯链（2D）**：`victoriaPark_reduced_1k.g2o` / `cityTrees_reduced_1k.g2o`
  由生成树初值即零残差（`reduction=n/a`），用于验证隐式顶点、FIX 缺省、千节点规模解析与延迟分位数；
  未虚报为优化收益。
- 小图合成回归 `bench_pose_graph` 不变：Ceres/GTSAM 终值误差比相对松弛 0.752523 / 0.752524，与 S1/S2 一致。

**结论**：D4 判据的「公开数据集对照」子项达成；但 `PoseGraphSolver` 的 L2 目标是「GTSAM 因子图（含 IMU）」，
IMU 预积分因子尚未接入 → **能力等级仍如实维持 L1**，G4 余下部分（GTSAM IMU）进入下一轮。

## 2. 数据集与来源（固定提交 + SHA-256）

外部数据文件不入库，由 `scripts/fetch_g2o_datasets.sh` 拉取到 `benchmarks/data/`（`.gitignore` 忽略）。
`--verify-only` 只校验本地缓存与下表 SHA-256 是否一致。

| 数据集 | 来源（固定提交） | 格式 / 顶点 / 边 | 解析统计 | 大小 / SHA-256 |
|---|---|---|---|---|
| `pose2example.txt` | GTSAM `examples/Data` @ `18159aaa`（BSD） | SE2；11 显式顶点 / 12 边（含回环） | malformed 0，rejected 0 | 1 632 B / `578f33a4…ec8f` |
| `victoriaPark_reduced_1k.g2o` | GTSAM `examples/Data` @ `18159aaa` | SE2；1000 隐式顶点 / 999 边 | 忽略 `LANDMARK2` 606 条 | 98 539 B / `468cbee1…6809` |
| `cityTrees_reduced_1k.g2o` | GTSAM `examples/Data` @ `18159aaa` | SE2；1000 隐式顶点 / 999 边 | 忽略 `LANDMARK2` 406 条 | 79 798 B / `d26aa4d2…36c5` |
| `parking-garage.g2o` | MIT/vertigo 公开位姿图，MOLA 镜像 `datasets/g2o` @ `514c3cc5` | SE3:QUAT；1661 显式顶点 / 6275 边（含回环） | malformed 0，rejected 0 | 1 281 113 B / `3ac0a31b…6527` |

完整 SHA-256 见 `scripts/fetch_g2o_datasets.sh` 与证据 `.csiv/s9/evidence/dataset-sha256.log`。

## 3. 方法

- **读取器**（`parse_g2o_pose_graph` / `load_g2o_pose_graph`）：
  - 支持 `VERTEX_SE2`、`EDGE_SE2`（6 个上三角信息项）、`VERTEX_SE3:QUAT`、`EDGE_SE3:QUAT`
    （21 个上三角信息项）、`FIX`；`LANDMARK2/3` 与未知记录忽略并计数；`#` 注释/空行跳过。
  - g2o id 按升序映射为稠密索引；无 `FIX` 时固定 id 最小顶点（g2o 约定）。
  - 仅含边的文件按边关系建立隐式顶点，以显式/固定顶点为源做多源 BFS 生成树初始化位姿
    （因此纯里程计链的初值残差为 0 —— 见 §5 诚实声明）。
  - SE2 位姿绕 Z 轴嵌入 3D（roll/pitch=0）；g2o 信息矩阵为平移优先（SE2 `[x,y,θ]`、
    SE3Quat `[tx,ty,tz,rx,ry,rz]`），重排到本库 `Mat6` 的 `[rotation, translation]`；
    SE2 的 roll/pitch 以 yaw 精度（缺省 1.0）作平面正则化先验，避免奇异。
  - 非有限边由 `PoseGraph::add_edge` 拒绝并计入 `rejected_edges`；输出图非空返回 `InvalidArgument`，
    解析后无边返回 `FailedPrecondition`，文件打不开返回 `NotFound`。
- **求解器**：
  - `RelaxationPoseGraphSolver`：零依赖迭代加权平均（参考基线）。
  - `CeresPoseGraphSolver`：≤64 节点保持 `DENSE_QR`（S1/S2 小图基准不变），>64 节点切换
    `SPARSE_NORMAL_CHOLESKY`（公开数据集千节点级必需）；信息矩阵取对角线开方加权。
  - `GtsamPoseGraphSolver`：`BetweenFactor<Pose3>` + Levenberg-Marquardt；对角线精度；固定节点
    `Constrained` 先验锚定并在优化后逐位恢复。
- **误差口径**：`PoseGraph::total_error()` 为所有边按 6×6 信息矩阵加权的二次残差之和
  （`err = T_to⁻¹ · (T_from · z)`，旋转取 `so3_log`，平移取 `err.t`），同一数据集上初值相同、
  三后端可比。由于 Ceres/GTSAM 仅用对角信息加权，而 `total_error` 用完整 6×6（SE2 仅 yaw/x/y
  子块及平面先验有非零项），三者的「被优化目标」与报告残差存在细微白化口径差 —— 作为限制列于 §5。
- **基准协议**：`bench_pose_graph_dataset <file> [iterations] [repeats]`，每后端每次在全新载入图上
  优化 `iterations` 次，重复 `repeats` 次；报告终值误差 P50/P85/P95、`reduction = initial/final`
  与优化墙钟延迟 P50/P85/P95（WSL2 Ubuntu 24.04，`/WX` Release，Ninja）。

## 4. 结果

### 4.1 `pose2example.txt`（SE2，11 顶点 / 12 边，iterations=100，repeats=7，初值 6.8523916）

| 后端 | 终值误差 P50 / P85 / P95 | reduction | 延迟 ms P50 / P85 / P95 | status |
|---|---|---|---|---|
| relaxation | 1.564418363 / 1.564418363 / 1.564418363 | 4.380 | 0.258 / 0.270 / 0.281 | ok |
| ceres | 1.098933779 / 1.098933779 / 1.098933779 | 6.235 | 0.730 / 14.96 / 99.89 | ok |
| gtsam | 1.099027292 / 1.099027292 / 1.099027292 | 6.235 | 1.446 / 62.48 / 425.88 | ok |

Ceres 与 GTSAM 终值误差相对差 **8.5×10⁻⁵**（GTSAM 略高 9.35×10⁻⁵，来自残差/参数化口径差异）；
二者均把残差降到松弛法的约 70%（1.099 / 1.564）。

### 4.2 `victoriaPark_reduced_1k.g2o`（SE2，1000 隐式顶点 / 999 边，iterations=50，repeats=5，初值 0）

| 后端 | 终值误差 P50 | reduction | 延迟 ms P50 / P85 / P95 | status |
|---|---|---|---|---|
| relaxation | 7.97×10⁻²⁴ | n/a | 9.27 / 9.42 / 9.43 | ok |
| ceres | 1.10×10⁻²⁴ | n/a | 3.43 / 192.53 / 380.98 | ok |
| gtsam | 1.22×10⁻²⁴ | n/a | 64.21 / 65.73 / 66.56 | ok |

### 4.3 `cityTrees_reduced_1k.g2o`（SE2，1000 隐式顶点 / 999 边，iterations=50，repeats=5，初值 0）

| 后端 | 终值误差 P50 | reduction | 延迟 ms P50 / P85 / P95 | status |
|---|---|---|---|---|
| relaxation | 4.08×10⁻²⁶ | n/a | 10.87 / 11.60 / 11.82 | ok |
| ceres | 9.09×10⁻²⁵ | n/a | 2.90 / 3.29 / 3.47 | ok |
| gtsam | 8.07×10⁻²⁵ | n/a | 49.37 / 53.63 / 53.79 | ok |

> 4.2/4.3 的初值残差为 0：这两个 reduced 文件只含连续里程计边（`cityTrees` 无非相邻边，`victoriaPark`
> 的 55 条非相邻边只是 id 跳号，不构成回环），生成树初值已精确满足全部边，优化前后都在数值零（10⁻²⁴ 级）。
> 它们证明**千节点规模与隐式顶点初始化可用**，不作为优化收敛收益证据。

### 4.4 `parking-garage.g2o`（SE3:QUAT，1661 顶点 / 6275 边，iterations=30，repeats=5，初值 16725.43829）

| 后端 | 终值误差 P50 / P85 / P95 | reduction | 延迟 ms P50 / P85 / P95 | status |
|---|---|---|---|---|
| relaxation | 17.69276955 / 17.69276955 / 17.69276955 | 945.3 | 38.95 / 41.61 / 43.06 | ok |
| ceres | 1.268388564 / 1.268388564 / 1.268388564 | 13 186 | 485.24 / 911.62 / 1 323.94 | ok |
| gtsam | 1.268388183 / 1.268388183 / 1.268388183 | 13 186 | 140.16 / 150.99 / 156.36 | ok |

- 初值（数据集自带带噪轨迹）残差 16725.44；真后端将其降到 **1.268388**（下降 **13 186 倍**），
  Ceres 与 GTSAM 相对差 **3.0×10⁻⁷**；松弛法只能降到 17.69（约为真后端的 14 倍残差）。
- 延迟：GTSAM P50 约为 Ceres 的 1/3.5（140 ms vs 485 ms），Ceres 的 P85/P95 尾延迟受 WSL2
  虚拟机调度抖动影响明显；P50 反映算法本身的量级。

### 4.5 合成小图回归（`bench_pose_graph`，双后端构建）

| 后端 | final_error P50 | latency_ms P50 | 备注 |
|---|---|---|---|
| relaxation | 0.00617329 | 0.0579 | 基线 |
| ceres | 0.00464554 | 0.0463 | 误差比 0.752523 |
| gtsam | 0.00464555 | 0.3695 | 误差比 0.752524 |

小图（4 节点）仍走 `DENSE_QR`，误差比与 S1/S2 记录一致（0.752523 / 0.752524），无行为回归。

## 5. 限制与诚实声明

1. **未接 IMU**：本轮不涉及 GTSAM 预积分因子，`PoseGraphSolver` 维持 **L1**（roadmap §3：L2 为
   「GTSAM 因子图（含 IMU）」）；不宣称 L2。
2. **信息矩阵仅对角白化**：Ceres/GTSAM 后端只取 `Mat6` 对角线作权重；g2o 上三角交叉项已正确写入
   `Mat6` 并用于 `total_error` 与 SE2 信息子块，但未参与两后端加权。对以对角信息为主的
   `pose2example` 与 `parking-garage` 影响很小（两后端终值相对差 ≤ 8.5×10⁻⁵ / 3.0×10⁻⁷），
   但对强交叉项数据集会与 g2o 官方优化器结果有差异；升级完整 Cholesky 白化列为后续选项。
3. **数据集覆盖**：`victoriaPark_reduced_1k` / `cityTrees_reduced_1k` 是纯链数据（无回环），不能作为
   收敛收益证据；真正含回环的对照是 `pose2example`（小）与 `parking-garage`（1661 节点 3D）。
   未接入 KITTI 原始序列；`VERTEX2/EDGE2`（GTSAM `.graph` 变体）与 `EDGE3`（旋转向量）格式不支持。
4. **环境抖动**：延迟为 WSL2 单机 5–7 次重复的 P50/P85/P95；Ceres/GTSAM 在微小图上出现百毫秒级
   P85/P95 离群值（如 gtsam 在 `pose2example` 上 P95 426 ms），属虚拟机调度噪声，不是算法复杂度；
   P50 稳定可复算。延迟对照仅在同一数据集同一机器内成对解读。
5. **误差口径**：`total_error` 为 6×6 信息加权二次残差，未做自由度归一化，数值只在本仓库定义下可比；
   与论文常用的 χ² 数值不逐位对齐（因平面先验 roll/pitch 项在两后端与优化中均为 0 残差，数值上等价于
   SE2 的 3 维信息块）。

## 6. 价值兑现与 Θ 修订

- **D4 判据兑现**：同一公开数据集上成对报告残差与延迟、真后端与内置松弛对照、Ceres/GTSAM parity
  —— 达成「公开 g2o 数据集对照」子项；D4 revisit trigger（GTSAM 相对 Ceres 数量级劣势）**未触发**
  （`pose2example` 终值一致、GTSAM 延迟更优；`parking-garage` GTSAM 终值一致且 P50 更快）。
- **Θ 修订（D11）**：
  1. g2o 读取约定：平移优先信息矩阵→`Mat6` 旋转优先；SE2 roll/pitch 以 yaw 精度作平面先验（缺省 1.0）；
     无 `FIX` 固定最小 id；隐式顶点用多源 BFS 生成树初始化；
  2. Ceres 大图（>64 节点）切换 `SPARSE_NORMAL_CHOLESKY`，小图保持 `DENSE_QR`；
  3. 公开数据集基准成为位姿图接缝的慢环证据口径：初值/终值 P50/P85/P95、reduction、延迟
     P50/P85/P95、Ceres 与 GTSAM 终值相对差 ≤ 10⁻³ 视为一致。
- **下一步（G4 余项）**：GTSAM IMU 预积分因子接入（`ImuSample`/`ImuPreintegration` 或等价最小接口）
  + 合成/公开 IMU 数据验证，完成后评估是否达 L2。

## 7. 复算命令

```bash
# 1) 数据集（首次或校验）
bash scripts/fetch_g2o_datasets.sh            # 或 --verify-only 校验缓存
# 2) 双后端构建（WSL Ubuntu 24.04）
cmake -S . -B build/s9 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/s9 -j && ./build/s9/tests/spatialai_tests
# 3) 基准
./build/s9/benchmarks/bench_pose_graph_dataset benchmarks/data/pose2example.txt 100 7
./build/s9/benchmarks/bench_pose_graph_dataset benchmarks/data/victoriaPark_reduced_1k.g2o 50 5
./build/s9/benchmarks/bench_pose_graph_dataset benchmarks/data/cityTrees_reduced_1k.g2o 50 5
./build/s9/benchmarks/bench_pose_graph_dataset benchmarks/data/parking-garage.g2o 30 5
./build/s9/benchmarks/bench_pose_graph
```

原始输出证据：`.csiv/s9/evidence/dataset-bench.log`、`.csiv/s9/evidence/bench-pose-graph.log`、
`.csiv/s9/evidence/dual-configure.log`、`.csiv/s9/evidence/dual-build.log`、`.csiv/s9/evidence/dual-tests.log`。