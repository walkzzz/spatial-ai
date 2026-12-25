# 价值兑现率看板（自动生成）

> 数据源：`docs/value-ledger.json`（schema 1，更新于 2026-12-25，冲刺 S13-POSE-ISAM2-L3）。由 `scripts/value_dashboard.py` 生成，请勿手工编辑本文。

## 1. 汇总指标

| 指标 | 口径 | 值 |
|---|---|---|
| 接缝覆盖率 | ≥L1 的接缝 ÷ 5 | **60%**（3/5） |
| 价值兑现率 | 判据在真实后端/公开数据上兑现 ÷ 5 | **60%**（3/5） |
| 判据登记率 | 已登记可证伪价值判据 ÷ 5 | **100%**（5/5） |
| 达 L2 接缝数 | 生产后端 | 1/5 |

等级口径：**L0** 参考算法（内置零依赖实现）；**L1** 可用后端：真实后端 /WX 通过全部测试 + 至少一个公开数据集或基准对照报告 + 默认零依赖构建不受影响 + 双语三级注释齐备；**L2** 生产后端：面向生产形态的真实后端（如 GTSAM 因子图含 IMU）；**L3** 前沿：公开数据上可量化显著收益的增量/前沿能力（如 GTSAM ISAM2 增量平滑）

## 2. 五接缝逐项记账

| 接缝 | 模块 | 当前等级 | 目标 | 价值判据 | 兑现 | 实测值（摘要） | 缺口与下一步 |
|---|---|---|---|---|---|---|---|
| `PoseGraphSolver` | slam | L3 | L3（增量平滑 ISAM2）✅ S13 | D4：公开数据集对照 + 合成基准：成对报告初值/终值残差（P50/P85/P95）、reduction 与延迟 P50/P85/P95，且真后端与内置松弛 parity、Ceres 与 GTSAM 终值相对差 ≤10⁻³；L2 附加判据（S10）：IMU 因子图在解析螺旋轨迹上 ATE 相对初值下降 ≥4×、相对纯位姿图 ≥2×，常值陀螺/加计偏置估计误差有界，固定节点零漂移，零依赖预积分 delta 与 GTSAM PIM 一致（≤10⁻⁵）；L3 附加判据（S13）：公开 parking-garage.g2o（1661 节点/6275 边/1 固定）上同一 ISAM2 流式分块相对每块冷启动批量 GTSAM 全图重优化，最终总误差相对差 ≤10⁻³、固定漂移 0、parity=ok，且 P50 加速 ≥5×、累计加速 ≥5× | 是 | 公开 g2o 数据集（S9）：parking-garage.g2o（SE3:QUAT，1661 顶点/6275 边）初值 16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69，P50 延迟 485/140/39 ms；pose2example.txt 初值 6.852 → Ceres 1.09893 / GTSAM 1.09903 / 松弛 1.5644；victoriaPark/cityTrees reduced 1k 为隐式纯链（初值残差 0，仅证规模与延迟）。IMU 因子图（S10，合成螺旋 17 节点/16 IMU 边/4 稀疏关键帧边）：ATE 初值 0.1219 m、纯位姿图 0.0977 m、IMU 因子图 0.0075 m（下降 16.2×，相对纯位姿图 0.077×），旋转 ATE 0.0360 → 0.0053 rad；陀螺偏置误差 0.0023 rad/s、加计偏置误差 0.0206 m/s²、首节点速度误差已由单测断言 <0.05 m/s；优化延迟 P50 3.49 / P85 5.35 / P95 6.75 ms（纯位姿图 P50 0.36 ms）；零依赖预积分与 GTSAM PIM 在变输入流上最大差 |dR|=3.7×10⁻⁷、|dV|=9.1×10⁻⁷、|dP|=1.8×10⁻⁷（常值输入 2×10⁻¹⁵）。ISAM2 流式（S13，parking-garage.g2o 25 节点/块、67 块、10 轮/块，末尾同图 refine）：一次性对照批量 GTSAM 1.268388183 / 全新 ISAM2 1.268388180（相对差 2.82×10⁻⁹，134.58 / 92.16 ms）；流式最终误差 1.268388179 对批量冷启动终值 1.268388183（相对差 3.04×10⁻⁹），固定漂移 0；流式增量延迟 P50 4.59 / P85 16.71 / P95 21.94 ms、累计 520.65 ms（含 refine 46.47 ms）vs 批量冷启动 P50 70.59 / P85 116.06 / P95 133.40 ms、累计 3904.65 ms，P50 加速 15.39×、累计加速 7.50×（开发期重复 7.06–7.50×），parity=ok criterion=ok | ISAM2 仅支持追加扩展（图编辑/删除变量/边缘化未接）；信息矩阵两后端仍仅对角白化；增量 IMU 因子图未接；公开基准仅 parking-garage.g2o 一个含回环 3D 图；IMU 仅合成螺旋轨迹验证（未接 KITTI/公开 IMU 数据集）；KITTI 原始子集、EDGE3/VERTEX2 方言未覆盖；下一步：Phase 4：接增量 IMU 因子图/边缘化或更多公开数据集复核 L3；接公开 IMU 数据集（如 KITTI 子集）复核 L2 结论 |
| `ISpatialIndex` | gis | L1 | L2（R*-tree / PostGIS 客户端） | D5：固定 10⁵ 点固定种子索引基准：至少两档选择率 + 最近邻 + 插入构建耗时成对报告，且先校验与 flat 后端 parity; S12/G5 附加：公开 GeoNames cities1000（135,233 城市、固定 commit+SHA-256）上 geohash/H3/暴力参考逐项 parity=ok，并成对报告构建与查询延迟 P50/P85/P95; S14 附加（预登记未下调）：H3 可用时同一公开数据上 parity=ok，且 10/100/1000 km 半径 P50 加速各 ≥5×、2° bbox P50 加速 ≥3×、nearest P50 加速 ≥5×，H3 构建耗时 ≤3× S12 基线（≤500.6 ms），任一不满足 criterion=fail 非零退出；H3 未编译时只要求 geohash parity=ok | 是 | 紧半径 4.08×、紧包围盒 13.75×、中包围盒 4.18×、中半径 0.99×（持平）、最近邻 1.45×；构建 5925 ms vs 2.99 ms（约 2000×，必须成对报告）; S12 公开全球：cities=135233 queries=100(80 城市+20 全球均匀) parity=ok；geohash 构建 47.90 ms/10km P50 15 µs/100km 67.8 µs/1000km P50 0.94 ms；H3 构建 151.28 ms，半径 >6.8 km 全表回退 P50 16.9 ms（慢于暴力 5.50 ms）；bbox geohash 55.5 µs vs 暴力 134 µs；nearest 均线性扫描（geohash 4.57 ms、H3 5.91 ms）；S14 H3 多分辨率 + 0.25° 纬度带快速路径公开全球基准（build/s14，cities=135233 queries=100，parity=ok criterion=ok）：H3 构建 238.11 ms（S12 166.86 ms 的 1.43×，≤3× 判据）；10 km P50 9.42 µs（P85 12.37 / P95 16.36，暴力 5.4792 ms，581.8×）；100 km P50 194.98 µs（P85 280.96 / P95 366.57，暴力 5.4691 ms，28.0×）；1000 km P50 501.27 µs（P85 1712.53 / P95 2050.38，暴力 5.5368 ms，11.0×）；2° bbox P50 30.18 µs（暴力 0.12753 ms，4.2×）；nearest P50 41.12 µs （暴力 5.6393 ms，137.2×）；geohash 路径不改（10 km 13.6 µs、100 km 59.7 µs、1000 km 922.7 µs、bbox 53.0 µs、nearest 4.58 ms）且与暴力参考逐项 parity；零依赖 H3=OFF h3_available=0 parity=ok criterion=ok | 平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）；H3 加速依赖 libh3 与 {9,6,3,0} 四档多分辨率（1.3× 平均边长 +2 环，k≤40），构建 238.11 ms 高于 geohash 47.03 ms（约 5.1×）；H3 未编译时退回 geohash/flat 参考；公开基准仍仅 GeoNames cities1000 一个数据集；下一步：Phase 4：评估 ISpatialIndex L2（R*-tree/PostGIS 平面索引后端）；扩展公开真实数据集（如 OSM POI）对照；若 H3 版本/档位或 pitch 系数变更，复跑环形几何探针与公开基准（D16 revisit trigger） |
| `RadianceField` | reconstruction | L0 | L1（NeRF 小型 MLP） | D6：渲染质量对照：固定场景/相机同时报告 PSNR、MAE、覆盖率、耗时（至少两档采样），基准三条曲线与 parity，且公开 3DGS 数据集对照 | 否 | 小场景 12 vs 96 samples/ray：覆盖率 0.747、PSNR 18.99 dB、MAE 0.0731、耗时 9.33 ms vs 80.76 ms；缓存+6σ 截断相对旧路径约 5.45×（query_batch 相对标量 0.999×持平） | 缺真实神经后端与公开 3DGS 数据集（Mip-NeRF 360 等）对照（D6 明确未满足前不宣称 L1）；下一步：Phase 4：接入小型 NeRF 后端 + 公开数据集场景对照 |
| `Generator` | generation | L0 | L1（点扩散/简单 LRM） | D7：结构化 latent 无损表达：三类返回形态（点云/latent/payload）+ 二进制/JSON 逐位对照 + 下游消费样例 | 否 | 示例 3 体素 × 2 维：payload 112 B vs JSON 232 B，双路径逐位一致（含 NaN/±Inf/±0/int32 极值） | 价值判据已能执行，但没有真实生成后端（LRM/TRELLIS）消费该 latent，价值未在真实模型上兑现；下一步：Phase 4：接入点扩散或小型 LRM 后端并在同一判据下报告 |
| `NavigationPolicy` | embodied | L1 | L2（OpenVLA/RT-2 真实 VLA 后端） | D8：仿真任务成功率及相对仅位置基线的 value_gap，且观测通过契约校验、位姿与位置一致、重复运行逐字段一致；L1 附加判据（S11）：语言 token 颜色条件策略在多色信标套件上成功率 ≥0.75 且严格高于语言盲 BeaconVLAPolicy 与仅位置基线，既有 S6 套件不回退 | 是 | 既有套件（S6）：BeaconVLAPolicy 1.00（4/4，66 步）vs PositionOnlyBaseline 0.50（2/4，31 步），value_gap=0.5；语言套件（S11，4 任务红/蓝双信标）：LanguageTokenVLAPolicy 1.00（4/4，66 步）vs BeaconVLAPolicy 0.50（2/4，114 步，蓝色目标任务 step_limit）vs PositionOnlyBaseline 0.50（2/4，31 步），language_value_gap=0.5、language_position_gap=0.5；重复运行历史/位置逐字段一致 | 语言策略是 L1 规则+单颜色词参考实现（仅 red/green/blue/yellow 目标选择，无组合/多跳语言推理）；无真实 VLA 后端（OpenVLA/RT-2）在真实观测与模型权重上兑现价值；下一步：Phase 4：经 SimulatedVLAPolicy 接 OpenVLA/RT-2 真实后端，或扩展组合语言指令推理并报告对照（L2） |

## 3. 等级依据与证据

### PoseGraphSolver（L3）

- **等级依据**：Ceres 2.2.0 与 GTSAM 4.2.0 真库均通过 /WX 构建与全部测试，默认零依赖构建不受影响；S9 补齐公开 g2o 数据集对照（4 个公开数据集，含回环 1661 节点 3D 图上 Ceres/GTSAM 终值相对差 3.0×10⁻⁷）；S10 接入 GTSAM IMU 预积分因子（ImuFactor + ConstantBias + 速度先验 + LM）并在合成解析螺旋轨迹上给出成对 ATE/偏置/延迟证据：ATE 0.1219 m → 0.0075 m（相对初值 16.2×，相对纯位姿图 0.077×），陀螺偏置误差 0.0023 rad/s、加计偏置误差 0.0206 m/s²，满足 L2「GTSAM 因子图（含 IMU）」定义；S13 新增显式 GtsamIsam2 增量后端（const optimize 下复用 Bayes 树、追加扩展/重建规则、固定零漂移与异常转 Status），公开 parking-garage.g2o 上流式增量相对每块冷启动批量 GTSAM 全图重优化终值相对差 3.04×10⁻⁹、固定漂移 0、P50 加速 15.39×、累计加速 7.50×，满足 L3「增量平滑 ISAM2」；Auto 工厂与显式回退有测试锁定；双语三级注释齐备。
- **判据**：D4 — 公开数据集对照 + 合成基准：成对报告初值/终值残差（P50/P85/P95）、reduction 与延迟 P50/P85/P95，且真后端与内置松弛 parity、Ceres 与 GTSAM 终值相对差 ≤10⁻³；L2 附加判据（S10）：IMU 因子图在解析螺旋轨迹上 ATE 相对初值下降 ≥4×、相对纯位姿图 ≥2×，常值陀螺/加计偏置估计误差有界，固定节点零漂移，零依赖预积分 delta 与 GTSAM PIM 一致（≤10⁻⁵）；L3 附加判据（S13）：公开 parking-garage.g2o（1661 节点/6275 边/1 固定）上同一 ISAM2 流式分块相对每块冷启动批量 GTSAM 全图重优化，最终总误差相对差 ≤10⁻³、固定漂移 0、parity=ok，且 P50 加速 ≥5×、累计加速 ≥5×
- **实测**：公开 g2o 数据集（S9）：parking-garage.g2o（SE3:QUAT，1661 顶点/6275 边）初值 16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69，P50 延迟 485/140/39 ms；pose2example.txt 初值 6.852 → Ceres 1.09893 / GTSAM 1.09903 / 松弛 1.5644；victoriaPark/cityTrees reduced 1k 为隐式纯链（初值残差 0，仅证规模与延迟）。IMU 因子图（S10，合成螺旋 17 节点/16 IMU 边/4 稀疏关键帧边）：ATE 初值 0.1219 m、纯位姿图 0.0977 m、IMU 因子图 0.0075 m（下降 16.2×，相对纯位姿图 0.077×），旋转 ATE 0.0360 → 0.0053 rad；陀螺偏置误差 0.0023 rad/s、加计偏置误差 0.0206 m/s²、首节点速度误差已由单测断言 <0.05 m/s；优化延迟 P50 3.49 / P85 5.35 / P95 6.75 ms（纯位姿图 P50 0.36 ms）；零依赖预积分与 GTSAM PIM 在变输入流上最大差 |dR|=3.7×10⁻⁷、|dV|=9.1×10⁻⁷、|dP|=1.8×10⁻⁷（常值输入 2×10⁻¹⁵）。ISAM2 流式（S13，parking-garage.g2o 25 节点/块、67 块、10 轮/块，末尾同图 refine）：一次性对照批量 GTSAM 1.268388183 / 全新 ISAM2 1.268388180（相对差 2.82×10⁻⁹，134.58 / 92.16 ms）；流式最终误差 1.268388179 对批量冷启动终值 1.268388183（相对差 3.04×10⁻⁹），固定漂移 0；流式增量延迟 P50 4.59 / P85 16.71 / P95 21.94 ms、累计 520.65 ms（含 refine 46.47 ms）vs 批量冷启动 P50 70.59 / P85 116.06 / P95 133.40 ms、累计 3904.65 ms，P50 加速 15.39×、累计加速 7.50×（开发期重复 7.06–7.50×），parity=ok criterion=ok
- **缺口**：ISAM2 仅支持追加扩展（图编辑/删除变量/边缘化未接）；信息矩阵两后端仍仅对角白化；增量 IMU 因子图未接；公开基准仅 parking-garage.g2o 一个含回环 3D 图；IMU 仅合成螺旋轨迹验证（未接 KITTI/公开 IMU 数据集）；KITTI 原始子集、EDGE3/VERTEX2 方言未覆盖
- **证据**：`docs/sprints.md`、`docs/decisions.md`、`benchmarks/bench_pose_graph.cpp`、`modules/slam/include/spatialai/slam/slam.hpp`、`docs/s9-pose-g2o-report.md`、`benchmarks/bench_pose_graph_dataset.cpp`、`scripts/fetch_g2o_datasets.sh`、`modules/slam/include/spatialai/slam/g2o.hpp`、`docs/s10-imu-factor-graph-report.md`、`modules/slam/include/spatialai/slam/imu.hpp`、`modules/slam/src/imu.cpp`、`benchmarks/bench_imu_factor_graph.cpp`、`docs/s13-isam2-incremental-report.md`、`benchmarks/bench_pose_graph_isam2.cpp`、`tests/test_slam.cpp`

### ISpatialIndex（L1）

- **等级依据**：libspatialindex 1.9.3 R-tree 真库通过 /WX 与全部测试；平面接缝与球面接缝均与参考实现 parity；默认零依赖构建不受影响。
- **判据**：D5 — 固定 10⁵ 点固定种子索引基准：至少两档选择率 + 最近邻 + 插入构建耗时成对报告，且先校验与 flat 后端 parity; S12/G5 附加：公开 GeoNames cities1000（135,233 城市、固定 commit+SHA-256）上 geohash/H3/暴力参考逐项 parity=ok，并成对报告构建与查询延迟 P50/P85/P95; S14 附加（预登记未下调）：H3 可用时同一公开数据上 parity=ok，且 10/100/1000 km 半径 P50 加速各 ≥5×、2° bbox P50 加速 ≥3×、nearest P50 加速 ≥5×，H3 构建耗时 ≤3× S12 基线（≤500.6 ms），任一不满足 criterion=fail 非零退出；H3 未编译时只要求 geohash parity=ok
- **实测**：紧半径 4.08×、紧包围盒 13.75×、中包围盒 4.18×、中半径 0.99×（持平）、最近邻 1.45×；构建 5925 ms vs 2.99 ms（约 2000×，必须成对报告）; S12 公开全球：cities=135233 queries=100(80 城市+20 全球均匀) parity=ok；geohash 构建 47.90 ms/10km P50 15 µs/100km 67.8 µs/1000km P50 0.94 ms；H3 构建 151.28 ms，半径 >6.8 km 全表回退 P50 16.9 ms（慢于暴力 5.50 ms）；bbox geohash 55.5 µs vs 暴力 134 µs；nearest 均线性扫描（geohash 4.57 ms、H3 5.91 ms）；S14 H3 多分辨率 + 0.25° 纬度带快速路径公开全球基准（build/s14，cities=135233 queries=100，parity=ok criterion=ok）：H3 构建 238.11 ms（S12 166.86 ms 的 1.43×，≤3× 判据）；10 km P50 9.42 µs（P85 12.37 / P95 16.36，暴力 5.4792 ms，581.8×）；100 km P50 194.98 µs（P85 280.96 / P95 366.57，暴力 5.4691 ms，28.0×）；1000 km P50 501.27 µs（P85 1712.53 / P95 2050.38，暴力 5.5368 ms，11.0×）；2° bbox P50 30.18 µs（暴力 0.12753 ms，4.2×）；nearest P50 41.12 µs （暴力 5.6393 ms，137.2×）；geohash 路径不改（10 km 13.6 µs、100 km 59.7 µs、1000 km 922.7 µs、bbox 53.0 µs、nearest 4.58 ms）且与暴力参考逐项 parity；零依赖 H3=OFF h3_available=0 parity=ok criterion=ok
- **缺口**：平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）；H3 加速依赖 libh3 与 {9,6,3,0} 四档多分辨率（1.3× 平均边长 +2 环，k≤40），构建 238.11 ms 高于 geohash 47.03 ms（约 5.1×）；H3 未编译时退回 geohash/flat 参考；公开基准仍仅 GeoNames cities1000 一个数据集
- **证据**：`docs/sprints.md`、`docs/decisions.md`、`benchmarks/bench_spatial_index.cpp`、`modules/gis/include/spatialai/gis/spherical_index.hpp`、`docs/s12-global-index-benchmark-report.md`、`scripts/fetch_geonames_global.sh`、`benchmarks/bench_spherical_index_dataset.cpp`、`modules/gis/include/spatialai/gis/geonames.hpp`、`docs/s14-h3-fastpath-report.md`、`modules/gis/src/spherical_index_h3.cpp`、`tests/test_gis.cpp`

### RadianceField（L0）

- **等级依据**：零依赖 GaussianSplatRadianceField 加载标准 3DGS PLY（S4）并带基准与渲染质量基线，但仍是参考算法（高斯泼溅）；未接入神经辐射场真实后端。
- **判据**：D6 — 渲染质量对照：固定场景/相机同时报告 PSNR、MAE、覆盖率、耗时（至少两档采样），基准三条曲线与 parity，且公开 3DGS 数据集对照
- **实测**：小场景 12 vs 96 samples/ray：覆盖率 0.747、PSNR 18.99 dB、MAE 0.0731、耗时 9.33 ms vs 80.76 ms；缓存+6σ 截断相对旧路径约 5.45×（query_batch 相对标量 0.999×持平）
- **缺口**：缺真实神经后端与公开 3DGS 数据集（Mip-NeRF 360 等）对照（D6 明确未满足前不宣称 L1）
- **证据**：`docs/s4-radiance-field-report.md`、`docs/decisions.md`、`benchmarks/bench_radiance_field.cpp`、`modules/reconstruction/include/spatialai/reconstruction/representation.hpp`

### Generator（L0）

- **等级依据**：ProceduralBoxGenerator 为参考实现；S5 交付 SLAT 兼容结构化 latent 双形态编解码与下游消费样例，但未接入真实生成后端。
- **判据**：D7 — 结构化 latent 无损表达：三类返回形态（点云/latent/payload）+ 二进制/JSON 逐位对照 + 下游消费样例
- **实测**：示例 3 体素 × 2 维：payload 112 B vs JSON 232 B，双路径逐位一致（含 NaN/±Inf/±0/int32 极值）
- **缺口**：价值判据已能执行，但没有真实生成后端（LRM/TRELLIS）消费该 latent，价值未在真实模型上兑现
- **证据**：`docs/sprints.md`、`docs/decisions.md`、`examples/structured_latent.cpp`、`modules/generation/include/spatialai/generation/generation.hpp`

### NavigationPolicy（L1）

- **等级依据**：按 roadmap §3 的 NavigationPolicy 阶梯，L1 定义为「规则 + 语言 token」（真实神经后端为 L2）。S11 交付 ASCII tokenizer + 颜色词解析（red/green/blue/yellow，冲突色与空指令报错）、多色地标渲染和 LanguageTokenVLAPolicy；在 4 个红/蓝双信标语言任务上语言策略 1.00（4/4，66 步），语言盲 BeaconVLAPolicy 与仅位置基线均 0.50（2/4），既有 4 任务 Beacon 1.00 vs 仅位置 0.50 不回退；默认零依赖 /WX 全绿、ASan 干净、双语三级注释齐备。仍无真实 VLA 后端，故不宣称 L2。
- **判据**：D8 — 仿真任务成功率及相对仅位置基线的 value_gap，且观测通过契约校验、位姿与位置一致、重复运行逐字段一致；L1 附加判据（S11）：语言 token 颜色条件策略在多色信标套件上成功率 ≥0.75 且严格高于语言盲 BeaconVLAPolicy 与仅位置基线，既有 S6 套件不回退
- **实测**：既有套件（S6）：BeaconVLAPolicy 1.00（4/4，66 步）vs PositionOnlyBaseline 0.50（2/4，31 步），value_gap=0.5；语言套件（S11，4 任务红/蓝双信标）：LanguageTokenVLAPolicy 1.00（4/4，66 步）vs BeaconVLAPolicy 0.50（2/4，114 步，蓝色目标任务 step_limit）vs PositionOnlyBaseline 0.50（2/4，31 步），language_value_gap=0.5、language_position_gap=0.5；重复运行历史/位置逐字段一致
- **缺口**：语言策略是 L1 规则+单颜色词参考实现（仅 red/green/blue/yellow 目标选择，无组合/多跳语言推理）；无真实 VLA 后端（OpenVLA/RT-2）在真实观测与模型权重上兑现价值
- **证据**：`docs/s6-vla-navigation-report.md`、`docs/decisions.md`、`docs/s11-language-token-vln-report.md`、`examples/vln_sim.cpp`、`modules/embodied/include/spatialai/embodied/vla.hpp`、`modules/embodied/src/vla.cpp`、`tests/test_embodied.cpp`
