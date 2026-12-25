# S10 GTSAM IMU 预积分因子图报告（`S10-IMU-FACTOR-GRAPH`）

> 日期：2026-12-25｜档位：M（CSIV 1.4.23）｜基线 `3ac4a64`（S9 收口，106/106，CI 连续三绿）
> 对应：`docs/roadmap.md` §4 Phase 3/§10 Phase 4 backlog **G4 余项**（GTSAM IMU 预积分因子）；
> `docs/value-ledger.json` PoseGraphSolver 判据 D4（L2 附加判据）
> 代码：`modules/slam/include/spatialai/slam/imu.hpp`、`modules/slam/src/imu.cpp`、
> `tests/test_imu.cpp`、`benchmarks/bench_imu_factor_graph.cpp`；ADR：`docs/decisions.md` D12

## 1. 摘要

S9 把 `PoseGraphSolver` 的公开 g2o 数据集对照补齐后，严格口径仍维持在 **L1**：L2 目标是
「GTSAM 因子图（含 IMU）」，而 IMU 预积分因子尚未接入（G4 余项）。S10 在同一 `slam` 模块交付：

1. **零依赖 IMU 预积分**（`preintegrate_imu_samples`，右端点欧拉，扣除常值偏置，校验有限性与
   严格递增时间戳，噪声/先验 σ>0，<2 样本返回 `InvalidArgument`）；始终编译，不引入新依赖。
2. **GTSAM IMU 因子图后端**（`make_imu_factor_graph_solver()` 返回 `"gtsam-imu"`，仅在
   `SPATIALAI_USE_GTSAM` 下编译；零依赖构建返回 `nullptr` 并由 `ImuPoseGraph` 报
   `FailedPrecondition`，不破坏默认构建）。
3. **合成解析螺旋轨迹验证**：`ImuPoseGraph`（位姿节点 + 相对位姿边 + IMU 边）在 17 节点 /
   16 段 IMU / 4 条稀疏关键帧位姿边上，IMU 因子图把平移 ATE 从初值 **0.1219 m**、纯位姿图
   **0.0977 m** 降到 **0.0075 m**（相对初值 **16.2×**，相对纯位姿图 **0.077×**）；常值偏置估计
   误差陀螺 **0.0023 rad/s**、加计 **0.0206 m/s²**；固定节点优化前后逐位不变。
4. **测试 106 → 118**（零依赖 113：7 项零依赖 IMU 用例；双后端 118：+5 项 GTSAM 守卫用例），
   零依赖 / ASan / 双后端 / Clang 18 全部通过，`/WX` 零告警，格式零违规。

**结论**：L2「GTSAM 因子图（含 IMU）」定义达成，`PoseGraphSolver` 在价值账本中升 **L2**
（保留原 L1/D4 判据并增补 L2 附加判据），价值看板 `l2_plus` 由 0 变为 1（5 个接缝中 1 个达 L2）。

## 2. 接口与语义

| 符号 | 说明 |
|---|---|
| `ImuSample{timestamp, gyro, accel}` | 机体系角速度（rad/s）与比力（m/s²），时间戳严格递增 |
| `ImuPreintegrationParams` | 世界系重力（默认 `(0,0,-9.81)`）、初始陀螺/加计偏置、陀螺/加计/积分噪声密度、偏置先验 σ、首节点速度先验 σ（均须有限且 >0） |
| `ImuPreintegration{delta_R, delta_v, delta_p, duration, samples, valid}` | 零依赖预积分结果（i 系增量，右端点欧拉：`Δp += Δv·dt + 0.5·ΔR·a·dt²；Δv += ΔR·a·dt；ΔR = ΔR·so3_exp(ω·dt)`，`a/ω` 已扣偏置） |
| `preintegrate_imu_samples(samples, params, out)` | 校验失败返回 `InvalidArgument` |
| `ImuEdge{from, to, samples}` | 节点 `from→to` 之间的 IMU 样本序列 |
| `ImuFactorGraphSolver` | 接缝：`name()`、`optimize(nodes, edges, imu_edges, params, iterations, result*)` |
| `make_imu_factor_graph_solver()` | 仅 GTSAM 构建返回 `"gtsam-imu"`，否则 `nullptr` |
| `ImuPoseGraph` | `add_node`、`add_edge`×2（校验索引与有限性）、`add_imu_edge`（校验索引与自环）、`optimize`、`last_result`、`params` 公开可写、`solver()` |

GTSAM 后端键布局：位姿 `[0, N)`、速度 `[N, 2N)`、常值偏置 `2N`；因子 = `BetweenFactor<Pose3>`（位姿边，
对角线精度）+ `ImuFactor`（`PreintegratedImuMeasurements`，`PreintegrationParams(gravity)`、三噪声协方差）
+ 偏置先验 `PriorFactor<ConstantBias>`（σ 顺序 `[accel×3, gyro×3]`）+ 首节点速度先验
`PriorFactor<Vector3>` + 固定节点 `Constrained::All(6)` 先验；`LevenbergMarquardtOptimizer` 求解后
固定节点逐位恢复。实现细节与踩坑见 §3 与 D12。

## 3. 实现要点与调试记录

1. **孤立键与 LM 消元一致性问题**：GTSAM 4.2 的 LM 在 `Values` 含因子图未引用键时会抛
   `InconsistentEliminationRequested`。修复：仅把「被固定先验/合法位姿边/合法 IMU 边引用」的位姿键与
   「首节点速度先验 + 合法 IMU 边端点」的速度键写入 `Values`，其余节点保持原位姿/原速度估计。
2. **初始速度公式**：先用 `v_i = (p_j - p_i)/dt - 0.5·g·dt - R_i·Δp_imu/dt`，再按
   `v_j = v_i + g·dt + R_i·Δv_imu` 传播，对多边端点取平均。遗漏 `R_i·Δp_imu/dt` 时 z 向初速误差约
   1.23 m/s，LM 从 ~5.4×10⁶ 代价出发 4 次迭代即停、ATE 停留在 0.125~0.129；修复后相同初值
   3 次迭代收敛。
3. **一次预积分复用**：有效 IMU 边（索引合法、非自环、≥2 样本、时间戳严格递增且有限、总时长 >0）
   先构造 `PreparedImuEdge{from, to, duration, pim}` 供初速估计与 `ImuFactor` 共用，非法边计入
   `imu_edges_skipped`（单测用 1 合法 + 5 非法边验证 `used=1, skipped=5`）。
4. **零依赖 delta 与 GTSAM PIM 一致性**：同一变输入流（100 步，含时变角速度/比力与常值偏置）上
   最大绝对差 `|dR|=3.7×10⁻⁷`、`|dV|=9.1×10⁻⁷`、`|dP|=1.8×10⁻⁷`（来自 GTSAM
   `TangentPreintegration` 内部偏置切空间级数）；常值输入流上差 ≤2×10⁻¹⁵（同一条右端点欧拉规则）。
   测试容差定为 `1e-5` 并注释实测值（初版 `1e-9` 过严）。
5. **测试/基准数据设计**：所有位姿节点使用确定性噪声（平移 ~0.08–0.12 m、旋转 ~0.025–0.035 rad）；
   位姿边改为每 4 节点一条稀疏关键帧边，附加小噪声（平移 ~0.008–0.012 m、旋转 ~0.002–0.004 rad），
   信息对角旋转 400 / 平移 100（σ=0.05 rad / 0.1 m）。这样 IMU 主导轨迹、偏置由稀疏精确锚点可观，
   纯位姿图只修正关键帧而中间节点仍受初值噪声影响。测试与基准共用同一组数据设计。

## 4. 结果

### 4.1 合成螺旋基准（`bench_imu_factor_graph --intervals 16 --repeats 7`）

场景：半径 2.0 m、ω=0.4 rad/s、上升 0.5 m/s，17 位姿节点（`pose_dt=0.25 s`），16 段 IMU
（`imu_dt=0.01 s`，每段 25 样本），重力 `(0,0,-9.81)`，真值陀螺偏置 `(0.02,-0.015,0.03)` rad/s、
加计偏置 `(0.08,-0.05,0.06)` m/s²，LM 迭代上限 40。

| 指标 | 初值 | 纯位姿图 | IMU 因子图 |
|---|---|---|---|
| 平移 ATE（m） | 0.121889 | 0.097707 | **0.007532** |
| 旋转 ATE（rad） | 0.036022 | 0.032093 | **0.005329** |
| 延迟 P50 / P85 / P95（ms） | — | 0.356 / 0.638 / 1.034 | 3.492 / 5.350 / 6.754 |
| IMU 边 used / skipped | — | 0 / 0 | 16 / 0 |

- 平移 ATE：IMU 因子图相对初值下降 **16.18×**，相对纯位姿图比值 **0.0771**；旋转 ATE 下降约 6.76×。
- 偏置估计：陀螺 `(0.021097, -0.014872, 0.027975)`，误差范数 **0.002307 rad/s**；
  加计 `(0.089148, -0.031631, 0.062101)`，误差范数 **0.020628 m/s²**；固定节点 0 优化后逐位不变。
- 首节点速度误差由单测 `imu_pose_graph_recovers_helix_pose_and_bias` 断言 `< 0.05 m/s`（通过）。

### 4.2 单测（12 项新增，106 → 118）

零依赖构建 113 项（7 项零依赖 IMU 用例）：零测量恒等、常值纯旋转解析、常值纯平移解析、偏置扣除、
非法输入（空/单样本/非递增/非有限/非正噪声与 σ）、`ImuPoseGraph` 容器校验、工厂契约。

双后端 118 项（+5 项 GTSAM 守卫）：零依赖 delta 与 GTSAM PIM 一致性、非法参数/空图/无固定节点拒绝、
非法 IMU 边跳过计数与空结果指针、螺旋轨迹位姿与偏置恢复、IMU 因子图相对初值与纯位姿图下降及固定节点锚定。

### 4.3 构建与门禁

| 构建 | 编译器 | 测试 | 结论 |
|---|---|---|---|
| 零依赖 `ci` preset（全 `WITH_*=OFF`） | g++ 13.3.0 | 113/113 | 通过，`/WX` 零告警 |
| 零依赖 `asan` preset | g++ 13.3.0 | 113/113 | 无 ASan/泄漏报错 |
| 双后端 `build/s10`（Ceres+GTSAM+BENCH，`/WX`） | g++ 13.3.0 | 118/118 | 通过，基准可运行 |
| GTSAM-only 本地复现（`build/s10-gtsam`，与 CI GTSAM 作业同参数） | g++ 13.3.0 | 118/118 | 通过（修复 `std::vector<bool>` 触发的 `-Werror=null-dereference` 后） |
| 零依赖 Clang 18 本地复现 | Clang 18.1.3 | 113/113 | 通过（含 BENCHMARKS=ON） |
| clang-format 全仓 | — | — | 0 违规 |

## 5. 限制与诚实声明

1. **仅合成数据**：L2 判据在本轮基于解析螺旋轨迹（确定解析真值）兑现，尚未在 KITTI 等公开 IMU
   数据集上复核；不宣称公开数据级泛化，已列入 `value-ledger.json` gap 与 Phase 4。
2. **信息矩阵仅对角白化**：`ImuFactor` 使用对角噪声协方差（陀螺/加计/积分噪声密度），位姿边仅取
   `Mat6` 对角线精度；非对角信息仍忽略（与 S9 限制一致）。
3. **离散步长**：零依赖与 GTSAM 都使用右端点欧拉；相对连续解析轨迹存在 O(dt) 离散误差
   （`imu_dt=0.01 s` 下单步残差小量级），偏置估计误差 0.0023/0.0206 部分来自该离散化与稀疏锚点噪声。
4. **固定节点实现**：GTSAM 无常量参数块，固定节点用 `Constrained::All(6)` 先验并在优化后逐位恢复；
   至少需要一个固定节点，否则返回 `FailedPrecondition`（已由测试锁定）。
5. **零依赖无 IMU 优化**：未编译 GTSAM 时 `make_imu_factor_graph_solver()` 返回 `nullptr`，
   `ImuPoseGraph::optimize()` 返回 `FailedPrecondition`；零依赖构建仅提供预积分与容器/接缝，不谎称可优化。
6. **延迟口径**：WSL2 单机 7 次重复的 P50/P85/P95；IMU 因子图 P50 3.49 ms 高于纯位姿图 0.36 ms
   属正常（16 个 IMU 因子 + 偏置/速度变量），延迟仅作量级参照，不作性能宣称。

## 6. 价值兑现与 Θ 修订

- **D4 L2 附加判据兑现**：螺旋轨迹上 ATE 相对初值 16.2×（≥4×）、相对纯位姿图 0.077×（≥2×），
  陀螺/加计偏置误差有界（0.0023 rad/s / 0.0206 m/s²），固定节点零漂移，零依赖 delta 与 GTSAM PIM
  一致（≤10⁻⁵）。`value-ledger.json` 中 `PoseGraphSolver` 由 L1 → **L2**，`value_dashboard.py`
  重生成后 `l2_plus=1`（`seam_coverage=0.40`、`value_realization_rate=0.40`、
  `criterion_registration_rate=1.00` 不变）。
- **Θ 修订（D12）**：
  1. IMU 预积分口径：右端点欧拉、i 系增量、扣除常值偏置；零依赖与 GTSAM `TangentPreintegration`
     允许 ≤10⁻⁵ 数值差（实测 ≤9.1×10⁻⁷）。
  2. GTSAM IMU 因子图：位姿/速度/偏置键布局、固定节点 `Constrained::All(6)` + 事后逐位恢复、
     至少一个固定节点、孤立键不写入 `Values`（避免 `InconsistentEliminationRequested`）。
  3. 初始速度由预积分校正估计（含 `R_i·Δp_imu/dt` 与重力项）；非法 IMU 边跳过并计数。
  4. 默认零依赖构建不引入 IMU 优化依赖（工厂返回 `nullptr`，`optimize` 报 `FailedPrecondition`）。
- **下一步**：G4 已闭环；Phase 4 剩余 G1（RadianceField 真实后端）、G2（Generator 后端）、
  G3（语言/VLA 策略）、G5（全球索引基准）与 L3 方向（ISAM2 增量平滑）。

## 7. 复算命令

```bash
# 1) 双后端构建（WSL Ubuntu 24.04，Ceres 2.2.0 + GTSAM 4.2.0，/WX）
bash .csiv/s10/dual-build.sh          # 或手工：
cmake -S . -B build/s10 -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON \
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON
cmake --build build/s10 -j && ./build/s10/tests/spatialai_tests
# 2) 基准
./build/s10/benchmarks/bench_imu_factor_graph --intervals 16 --repeats 7
# 3) 零依赖 / ASan / Clang 18 / 格式
bash .csiv/s10/build-ci.sh && bash .csiv/s10/asan-build.sh \
  && bash .csiv/s10/clang-build.sh && bash .csiv/s10/format-check.sh
```

原始证据：`.csiv/s10/evidence/{dual-tests.log,dual-build.log,bench-imu.log,tests.log,asan-tests.log,clang-tests.log,format-check.log,value-dashboard.log}`。