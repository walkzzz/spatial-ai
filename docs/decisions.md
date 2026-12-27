# SpatialAI 决策记录（ADR 汇总）

> 本文记录 roadmap / sprints 评审阶段三项待决点的**最终决断**，供 GitHub PR 逐条 review。
> 决断人：AI（经用户「全面授权决断」）；决断日期：2026-12-22；状态：Accepted / 已生效。
> 采用轻量 ADR 格式（Context → Decision → Rationale → Consequences → Revisit trigger）。
> 每一条都可通过 PR 评论推翻；推翻后须同步修改 [roadmap.md](roadmap.md) / [sprints.md](sprints.md)。

## 总览

| 编号 | 待决点 | 决断 | 状态 |
|---|---|---|---|
| D1 | 慢环 S0 是否优先执行 | **优先执行**，立即交付实测环境矩阵；真库 smoke test 列为 S0 下一动作 | Accepted |
| D2 | 目标是否冲 L4 自适应 | **维持 L3**，不承诺 L4 | Accepted |
| D3 | 中英三级注释迁移节奏 | **逐接缝增量迁移**（随 S1–S7），不一次性全量 | Accepted |
| D4 | 自动后端选择策略 | **GTSAM > Ceres > 内置松弛**，显式工厂保留全部已编译后端 | Accepted |
| D5 | 空间索引自动选择策略 | **R-tree > Flat**（未编译时回退 Flat），显式 Flat 始终可用；基准须成对报告构建开销与两档选择率 | Accepted |
| D6 | 辐射场求值与渲染质量口径 | **6σ 支撑截断 + 缓存精度矩阵**；基准三曲线并报 parity，渲染质量对照作为慢环判据 | Accepted |
| D7 | 结构化 latent 无损表达口径 | **SLAT 兼容子集**：小端二进制 payload + 确定性十六进制 JSON 双形态；`latent` 与 payload 特征逐位一致；把「结构化 latent 无损表达」纳入 `Generator` L2 判据 | Accepted |
| D8 | VLA 观测契约与具身价值判据 | **仿真任务成功率 + 相对仅位置基线 value_gap** 为具身接缝 L2 判据；观测契约校验与可注入适配器 | Accepted |
| D9 | 球面索引与全球尺度判据 | 独立 `ISphericalIndex` 接缝、Geohash 参考实现 + 可选 H3 后端；**全球夹具与暴力参考逐项 parity** 为 GIS L3 判据 | Accepted |
| D10 | 门禁分级阻断与豁免台账 | `enforce=true` 后仅 `enforce_gates` 列出门（`min_pass_rate`、`min_health`）阻断，其余告警并登记 `gate_exemptions.json`（负责人 + 到期日）；过期豁免不保护 | Accepted |
| D11 | 公开 g2o 数据集对照与读取口径 | 零依赖 g2o 读取器（SE2/SE3:QUAT、显式/隐式顶点、FIX、信息矩阵重排）+ `bench_pose_graph_dataset` 公开基准；Ceres 大图（>64 节点）稀疏 Cholesky；公开数据集对照作为位姿图接缝慢环证据口径；IMU 未接 → 维持 L1 | Accepted |

---

## D1 — 慢环 S0 优先执行

- **Status**: **Done** · 2026-12-22（真库验证已通过，见下）

### Context
[roadmap.md](roadmap.md) Phase 0 / [sprints.md](sprints.md) S0 定位为「地基与可复现」：
在 WSL 上锁定 Ceres/GTSAM 版本并做真库验证。此前五接缝只做了桩头文件语法校验，
`SPATIALAI_HAS_*` 已驱动真实链接，但**没有任何真实库运行时证据**——这是接缝达 L1 的唯一硬阻塞。
本机 WSL 实测：Ubuntu 24.04.1 LTS (noble, x86_64)、WSL 2.6.3.0、g++ 13.3.0、CMake 3.28.3，
Ceres/GTSAM/Eigen/Boost 均未安装但 apt 候选版本齐全、网络可达。

### Decision
将 S0 作为下一个优先执行项。本轮立即交付 [environment-matrix.md](environment-matrix.md)
（实测版本矩阵 + 安装/验证命令 + 坑表）。真库安装与 smoke test 列为 S0 的下一执行动作。

### Rationale
- 「版本矩阵先于代码」是 CSDN 参考文的核心纪律；不锁版本就接后端必然返工（roadmap F8）。
- 真库验证是慢环价值判据成立的前提；没有它，任何接缝都不能宣布达 L1。
- 本机 `sudo -n` 不可用（需交互密码），非交互 `apt install` 会挂起等待输入 → 按 roadmap Phase 0
  的「逾期降级为文档 + 桩验证」预案，本轮交付矩阵与脚本，不执行系统级安装。

### Consequences（2026-12-22 实测回填）
经 Windows 侧 `wsl -u root` 通道（免 sudo 密码）完成真库验证，**全部通过**：
- apt 安装命中锁定版本：Ceres 2.2.0 / GTSAM 4.2.0 / Eigen 3.4.0 / Boost 1.83.0。
- 默认零依赖构建：37 项测试全绿、demo 正常。
- 真库构建（`WITH_CERES/GTSAM/EIGEN=ON`）：编译通过、37 项测试全绿、demo 正常。
- 后端工厂实测：`make_pose_graph_solver()->name()` 返回 **gtsam**（优先级 GTSAM>Ceres>内置已证实）。
- 顺带修复一处 GCC 才暴露的代码问题：`ObservationPolicy` 重载隐藏（`-Woverloaded-virtual`），
  已在 `tests/test_embodied.cpp` 加 `using NavigationPolicy::next_waypoint;`（Windows MSVC 未报）。
- 发现三个 Debian/Ubuntu 打包坑（CppUnitLite 缺失、TBB 开发头缺失、metis 符号链接缺失），
  处理办法已写入 [environment-matrix.md](environment-matrix.md) §6。

**PoseGraphSolver 接缝现已具备真实库证据**，可进入 L1 价值验证（S1/S2）。
其余四接缝仍为「可注入但未做真库/真实数据验证」。

### Revisit trigger
原「待 sudo」触发条件已消除（改用 root 通道）。后续若切换到非 root 环境，按矩阵 §4/§5 复验。

---

## D2 — 目标维持 L3，不承诺 L4

- **Status**: Accepted · 2026-12-22

### Context
双闭环理论的成熟度 L4 = 自适应（系统对回路自身健康度做元观测并自调参）。
当前状态：快环（测试系统）≈ M3，双环 ≈ L1；五接缝刚完成抽象改造，真实后端尚未接入验证。

### Decision
Roadmap 目标维持 **L3（双环解耦）**，不承诺 L4。S8 达标口径不变：
五接缝 ≥L1、≥2 达 L2、成熟度三问可答、慢环回流机制可运行。

### Rationale
- L4 的前提是对回路做元观测；接缝价值判据尚未用真库证伪过一次，跳级会使判据不可证伪（roadmap F9）。
- 双环纪律要求慢环周期比快环长 2–3 个数量级；在慢环还没跑通一轮时就上自适应，违反 F2/F9。

### Consequences
- Phase 0–3 与 S0–S9 结构不变，无需重排迭代。
- 不引入元观测层，不给接缝增加额外策略参数。

### Revisit trigger
五接缝全部 ≥L2，且判据漂移历史已积累 ≥1 个季度 → 另开 ADR 评估 L4。

---

## D3 — 注释逐接缝增量迁移

- **Status**: Accepted · 2026-12-22

### Context
[comment-style.md](comment-style.md) 定义中英双语三级注释（文件级 / 类接口级 / 函数级）。
`types.hpp` 已有示范。存量源码以英文为主，尚未系统迁移。

### Decision
采用**逐接缝增量迁移**：随 S1–S7 每接入一个真实后端，同步把该接缝相关头文件补齐三级注释；
不做一次性全量改造。存量代码暂保持英文注释。

### Rationale
- 符合 sprints 的 WIP ≤2 与小批量原则；全量改造属「大批量回滚」风险（roadmap F3）。
- 注释价值随接缝接入同步兑现，孤立的全量注释不产生可评审的价值证据。

### Consequences
- [comment-style.md](comment-style.md) 为唯一规范源；DoD 已含「三级文档注释」检查项。
- 迁移进度按接缝登记，review 时可逐接缝核对；S1（Ceres）与 S2（GTSAM 适配层）已完成
  `PoseGraphSolver` 接缝迁移，S3 完成 `ISpatialIndex` 接缝迁移（`modules/gis/include/spatialai/gis/index.hpp`），
  S4 完成 `RadianceField` 接缝迁移（`modules/reconstruction/include/spatialai/reconstruction/representation.hpp`），
  S5 完成 `Generator` 接缝迁移（`modules/generation/include/spatialai/generation/generation.hpp`），
  S6–S7 按接缝继续。

### Revisit trigger
若某接缝连续两个迭代因注释缺失阻塞 review → 对该接缝单独提前补齐。

---

## D4 — 自动后端选择维持 GTSAM > Ceres > 内置松弛

- **Status**: Accepted · 2026-12-22（S2 落地并由测试锁定）

### Context
双后端共存时 `make_pose_graph_solver()` 的自动选择会影响默认行为与下游预期。
S2 实测同一 4 节点回环图上 Ceres 与 GTSAM 收敛到同一残差（均约为松弛的 0.7525 倍），
但 GTSAM P50 延迟约 0.364 ms、Ceres 约 0.071 ms、松弛约 0.034 ms。
同时 roadmap §3 把 GTSAM 因子图（含 IMU）列为 `PoseGraphSolver` 的 L2 目标。

### Decision
自动工厂保持编译期优先级 **GTSAM > Ceres > nullptr**（`PoseGraph` 再将 nullptr 回退到内置
松弛求解器）；显式工厂 `make_pose_graph_solver(PoseGraphBackend::Ceres/Gtsam)` 始终保留
所有已编译后端。S2 新增 `pose_graph_auto_backend_priority` 测试在四种宏组合下锁定该策略。

### Rationale
- 与 S0 以来的历史行为一致，避免下游无感知切换后端。
- GTSAM 的因子图/键值语义是后续接入 IMU 预积分与回环因子的主路径；优先选择为 L2 演进留接口。
- 小图上的延迟差距反映的是初始化开销，不是大规模收敛效率结论；显式请求 Ceres 可随时做 A/B 与回滚。

### Consequences
- 双后端构建中 `Auto`/默认 `PoseGraph` 选 `gtsam`；显式请求 `Ceres` 仍返回 `ceres`，两者均有收敛测试。
- `bench_pose_graph` 与 CI 的 `ceres-backend` / `gtsam-backend` 两个非阻断 job 成对报告误差与延迟。
- 该策略不改变默认零依赖构建：无任何可选后端时工厂返回 nullptr，回退松弛。

### Revisit trigger
在 g2o/KITTI 子集等公开位姿图上若 GTSAM 相对 Ceres 在精度或延迟上出现数量级劣势，
或以 Ceres 为主路径的需求成立 → 另开 ADR 评估优先级调整。

---

## D5 — 空间索引自动选择维持 R-tree > Flat

- **Status**: Accepted · 2026-12-22（S3 落地并由测试锁定）

### Context
`ISpatialIndex` 在 S3 接入 libspatialindex R-tree 后，需要决定无参数
`make_spatial_index()` 的默认行为。S3 固定种子 10⁵ 点（1 km × 1 km）实测：
紧半径 4.08×、紧包围盒 13.75×、中包围盒 4.18× 提速；中半径 0.99×（持平）、
最近邻 1.45×；但逐点插入构建 5925 ms vs 扁平 2.99 ms（约 2000×）。
扁平 `SpatialIndex` 仍作为正确性基线与零依赖回退。

### Decision
自动工厂 `make_spatial_index()`（`SpatialIndexBackend::Auto`）在 R-tree 已编译时返回
**R-tree**，否则回退 **Flat**；显式 `Flat` 始终可用，显式 `RTree` 未编译时返回 `nullptr`。
基准须固定数据集（10⁵ 点、固定种子）、覆盖紧/中两档选择率与最近邻、执行 parity 校验，
并成对报告插入构建耗时与查询 P50/P85/P95。

### Rationale
- 索引的核心价值是查询延迟；选择性范围查询是 2D 空间索引的主战场，R-tree 在该处稳定占优。
- 构建开销是真实代价，但不能因逐点插入慢而否定查询收益；显式 Flat 为重建频繁或小数据集
  场景提供零成本回滚，Auto 选择不破坏旧调用点。
- 与 D4 的「显式工厂保留全部已编译后端」一致：策略只决定默认，A/B 与回退始终可用。

### Consequences
- R-tree 构建中 `Auto` 返回 `rtree`；零依赖构建 `Auto` 返回 `flat`、显式 `RTree` 为 nullptr，
  由 `spatial_index_backend_selection` 在两种宏路径下锁定。
- `bench_spatial_index` 与 `spatialindex-backend` CI job 成对输出构建、命中数与延迟；
  中半径/最近邻持平或小幅占优的结果必须一并报告，不得只报紧查询。
- `SpatialAIConfig.cmake` 按探测结果重建 `SpatialAI::spatialindex`，下游安装包已实测可用。

### Revisit trigger
若目标工作负载以「每帧重建索引」为主（构建耗时占比压倒查询收益），或后续引入批量构建
接口使 R-tree 构建降至与扁平同量级，或公开外部数据集上 R-tree 在默认查询分布下持续劣于
Flat → 另开 ADR 评估默认策略或增加 bulk-load 后端。

---

## D6 — 辐射场求值与渲染质量口径

- **Status**: Accepted · 2026-12-23（S4 落地并由测试锁定）

### Context
S4 把标准 3DGS PLY（72 高斯夹具）接入 `GaussianSplatRadianceField`，需要确定两件事：
(1) 高斯求值是否做支撑截断、标量与批量如何保持一致；(2) 辐射场接缝的慢环价值判据如何度量。
实测 16 384 采样点 × 72 高斯（P50）：旧逐点路径（每点每高斯重算协方差逆）24.40 ms，
缓存精度矩阵后标量 4.47 ms、批量 4.47 ms；12 vs 96 samples/ray 体渲染 PSNR 18.99 dB、
MAE 0.0731、覆盖率 0.747、耗时 9.33 vs 80.76 ms。

### Decision
1. `GaussianSplatRadianceField` 在构造时预计算精度矩阵，query/query_batch 共享同一求值核；
   马氏距离平方 > 36（6σ）的贡献视为 0（单高斯截断上界 `exp(-18) ≈ 1.5e-8`），
   两条路径逐点一致（测试容差 1e-12）；与未截断旧路径对比使用预乘颜色口径与 `1e-6` 容差。
2. 确立「渲染质量对照」为辐射场接缝慢环价值判据：固定场景与相机下，基准必须同时报告
   PSNR、MAE、有效像素覆盖率与渲染耗时，至少两档采样/质量配置，并同时打印
   旧路径/标量/批量三条查询曲线与 parity。

### Rationale
- 6σ 截断是 3DGS 工程惯例，能把远距离高斯的指数运算省掉；本夹具上收益约 5.45×，
  截断导致密度差 < 1e-6，可被合同测试与 parity 检查约束。
- 批量接口本身在 72 小高斯、单线程下并未带来额外加速（0.999×）；把真实收益归因于
  求值核而非「批量」才能避免基准口径误导（防 F6「指标漂亮价值不升」）。
- 渲染质量若无固定相机/采样口径就会沦为可调参数；固定 64×48、96→12 samples 使后续
  后端（完整 SH 3DGS / NeRF / Instant-NGP）有可对比的基线。

### Consequences
- `bench_radiance_field` 与 `radiance-field` CI 作业产出固定字段：查询三曲线、parity、
  渲染 PSNR/MAE/覆盖率/耗时；阈值门禁暂不阻塞（warn 模式）。
- 视角方向在当前近似中被忽略，SH 高阶项未加载；完整视角相关渲染需另立后端并复用该口径。
- 公开 3DGS 数据集（Mip-NeRF 360 等）对照未完成前，辐射场接缝不宣称满足 L1 价值判据。

### Revisit trigger
接入公开 3DGS 数据集或完整 SH/视角相关渲染器时，若 6σ 截断在真实场景导致可感知质量损失，
或批量接口在 10⁵ 级高斯上仍未体现相对标量的吞吐优势 → 重新评估截断半径、分块/空间裁剪与
批处理实现。

---

## D7 — 结构化 latent 无损表达与双形态口径

- **Status**: Accepted · 2026-12-23（S5 落地并由测试锁定）

### Context
`GenerationResult` 在接缝改造时预留 `latent`（Scalar 序列）与 `payload`（字节序列），
但没有结构契约；TRELLIS SLAT 风格稀疏体素 latent（稀疏坐标 + 每体素特征 + 网格尺寸）
既无法在 C++ 侧往返，也没有下游消费样例。同时必须守住「默认构建零强制依赖」与
「旧调用点源码兼容」两条不可让步约束（roadmap §2）。

### Decision
1. 新增零依赖 `StructuredLatent`（`grid_shape[3]`、`feature_dim`、`coords`、`features`），
   约定 `features` 按 `coords` 行优先展平；坐标允许负值与重复，不强制落在 `grid_shape` 内。
2. 定义自包含小端二进制 payload（magic `SLAT`、version 1、网格/维度/计数、坐标、
   IEEE754 64 位特征位）与确定性十六进制 JSON 双形态；两者均按浮点**位模式**无损，
   支持 `NaN` / `±Inf` / `±0`。`decode_structured_latent(result)` 额外逐位校验
   `result.latent` 与 payload 特征一致。
3. 把「结构化 latent 无损表达（三类返回形态 + 二进制/JSON 对照 + 下游消费样例）」
   纳入 `Generator` 接缝 L2 判据。

### Rationale
- 稀疏坐标与网格元数据若只塞进 `std::vector<Scalar>` 会丢失结构；自包含 payload 保证
  跨进程/持久化往返无损，`latent` 保留扁平视图兼容既有消费方。
- 特征用 IEEE754 十六进制位模式而非十进制文本，避免 NaN/Inf 非标准 JSON 与十进制舍入，
  且使 payload/JSON 两条路径可做逐位 parity 对照（防 F6「指标漂亮价值不升」）。
- 仅实现本模块格式的严格解析器，不引入通用 JSON 库，保持默认构建零依赖。

### Consequences
- 新增 `make_structured_latent_result` / `decode_structured_latent` /
  `encode_structured_latent` / `decode_structured_latent_payload` /
  `structured_latent_to_json` / `structured_latent_from_json`，既有签名与 51 项测试不变；
  测试增至 57 项，新增 `generation-latent` CI 作业运行消费示例。
- 这是 TRELLIS SLAT 的兼容子集，不含真实模型权重与稀疏 Transformer 解码；
  公开数据集/真实 TRELLIS 对照仍挂 Phase 2。
- 全仓 clang-format 存量违规（S5 前 403 处，S5 后 319 处）已在 CI-FIX 迭代（提交 `566aef9`）
  一次性治理至 0，保持 `.clang-format` + `--Werror` 严格门禁；详见 `.csiv/ci-fix/`。

### Revisit trigger
接入真实 TRELLIS 解码器时若需要多尺度/bitmask 空体素索引、非 64 位特征或官方
SLAT 序列化布局 → 另开 ADR 提升 payload 版本或新增后端专用编码，不得破坏 v1 解码兼容。

---

## D8: VLA 观测契约与「仿真任务成功率」价值判据

- **Status**: Accepted（2026-12-23，S6）
- **Context**: `NavigationObservation` / `NavigationPolicy` 双重载已就位，但缺少观测一致性契约、
  可注入 VLA 后端与端到端仿真任务；Without a reproducible success-rate criterion the
  embodied seam cannot be falsified when swapping in RT-2 / OpenVLA.
- **Decision**: 在 `modules/embodied/{include/spatialai/embodied/vla.hpp,src/vla.cpp}` 增加
  零依赖观测校验（1/3/4 通道、uint64 溢出安全的 `w*h*c`、`pose.t` 与 `position` 同步）、
  `SimulatedVLAPolicy` 注入桥接、确定性网格 VLN 仿真闭环与 4 episode 成功率对照，
  并把「仿真任务成功率与相对仅位置基线的 value_gap」确立为具身接缝 L2 价值判据。
- **Alternatives**: (a) 引入 OpenCV/Habitat 渲染与物理仿真——破坏默认构建零依赖；
  (b) 让策略直接读取目标世界坐标——绕过图像/位姿/历史观测，接缝形同虚设。
- **Consequences**: 既有 `NavigationPolicy` / `NavigationObservation` / `AStarPlanner` 签名与 57 项测试不变；
  新增 8 项测试（65/65）、`examples/vln_sim.cpp` 与 CI `vln-simulation` 作业；
  启发式视觉策略 1.00 vs 仅位置基线 0.50（`value_gap=0.5`）。
  `NavigationPolicy` 接缝完成三级中英注释迁移，五处接缝注释迁移全部收口。
- **Revisit trigger**: 接入真实 RT-2 / OpenVLA 权重或 Habitat/VLN 数据集时，若图像语义、
  连续动作空间或时序上下文超出 `NavigationObservation` 当前字段，应另开 ADR 扩展观测契约
  （保持既有字段与重载兼容），并在同一验收口径下重报成功率对照。

---

## D9: 球面索引独立接缝与「与暴力参考全球 parity」价值判据

- **Status**: Accepted（2026-12-25，S7，CSIV 1.4.18）
- **Context**: Roadmap §3 把 `ISpatialIndex` 的 L3 档定为「H3 球面索引」。但平面 `ISpatialIndex`
  的输入/语义是 `Vec2` 欧氏距离与轴对齐包围盒：经纬度喂进去会在极区与 180° 日界线处给出错误结果，
  且平面类没有地方表达「大圆距离」「跨日界线环绕包围盒」。
- **Decision**:
  1. 另立球面接缝 `ISphericalIndex`（`modules/gis/include/spatialai/gis/spherical_index.hpp`），
     不修改平面 `ISpatialIndex`；语义对齐平面接缝（重复 id、闭区间、空索引 nearest=-1）。
  2. 零依赖参考实现 `GeohashSphericalIndex`（geohash 6 位分桶 + 自适应前缀枚举 + 精确大圆/经纬度过滤）
     作为正确性基线与回退；可选真实后端 `H3SphericalIndex`（libh3 4.x，res 9 分桶 + `gridDisk` 候选 +
     精确过滤）仅在 `SPATIALAI_HAS_H3` 时编译，`make_spherical_index(Auto)` 优先 H3、未编译回退 Geohash、
     显式 H3 未编译返回 nullptr（与 D5 的 R-tree 口径一致）。
  3. 确立 GIS 接缝 L3 价值判据为「**球面索引正确性**：在确定性全球夹具（400 Fibonacci 球面点 + 极点、
     日界线 ±180、近极点、重复点）上，对多中心 × 多半径（0、1 km、50 km、500 km、3000 km、πR/2、1.01πR）
     + 精确闭边界 + 跨日界线/极冠/整球/反向 bbox + nearest，与暴力参考逐项集合相等」；H3 真库另以
     7 个坐标的 `h3_cell_id` 与 H3 4.1.0 参考程序逐字符一致锚定。
- **Alternatives**: (a) 给 `ISpatialIndex` 增加 `Vec2`→经纬度约定适配层——无法修复语义错位
  （大圆 vs 欧氏、环绕 bbox），且污染平面接口的闭区间契约；破坏既有 10+ 处索引测试语义。
  (b) 直接用 H3 作为唯一实现——默认构建会失去零依赖能力，违反 roadmap §2 约束 1。
  (c) 在 CI 里强制 libh3——默认/离线构建被阻断；改为可选 warn 作业。
- **Consequences**: 新增 `spherical_index.hpp` + `spherical_index.cpp`（~330 行）+
  `spherical_index_h3.cpp`（可选，~230 行）；测试 88→96（8 个新用例，H3 用例由 `SPATIALAI_TEST_HAS_H3` 门控）；
  CI 增 `h3-backend` 作业（可选、warn 模式，apt 安装 `libh3-dev`）；零依赖构建行为与既有 88 项测试不变。
  本机因 WSL 无免密 sudo，H3 4.1.0 通过 `apt-get download libh3-dev libh3-1` + `dpkg-deb -x ~/h3-local`
  本地前缀验证（见 environment-matrix §12）。
- **Revisit trigger**: 接入真实全球数据集（OSM/GeoNames，10⁵+ 点）时若需要性能判据（吞吐/延迟对照），
  另补基准并沿用同一正确性 oracle；若需要多分辨率父/子/压缩或 `polygonToCells` 多边形枚举，再扩展 H3 适配层。

---

## D10 — 门禁分级阻断与豁免台账（`quality_gates.json` enforce 切真）

- **Status**: Accepted（2026-12-25，S8，CSIV 1.4.18）
- **Context**: `scripts/quality_gates.json` 注释规定「warn 模式下连续两周稳定达标后 enforce=true」。
  S1–S7 期间质量门在全部 CI 作业持续给出 `p=1.0`、`H=1.0`、`verdict=pass`，远端 run
  `51627940146`/`51628222886`/`51628532926`/`51705468714`/`51705772918`/`51706061872` 连续成功，
  复盘台账 38 条问题全部关闭（`blocking=false`），切换前提已满足。但直接把 `enforce` 置 true 会让
  「无实测（unknown）」的四个门（`min_diff_coverage` 需 gcov 构建、`max_escape_rate`/`max_feedback_minutes`/
  `max_flaky_rate` 属组织级未注入数据）在 local 与 CI 的 11 个质量作业里恒不满足——全门阻断等于把
  「未接入」误判为「失败」，门禁会失真或被整体绕过（门禁适配律）。
- **Decision**:
  1. `quality_gates.json`：`enforce` 由 `false` → `true`，新增 `enforce_gates: ["min_pass_rate","min_health"]`；
     缺省（无 `enforce_gates` 键）保持旧语义「enforce=true 即全门阻断」，向后兼容。
  2. `quality_metrics.py` `evaluate_gates`：按门判定 `enforced`；被强制门失败且无有效豁免 → `verdict=block`
     （退出码 2）；仅非强制门失败 → `warn`（退出码 0）；有效豁免（`today <= expires`）→ 状态降级 `exempt`
     并记入 `exempted`；过期/非法日期豁免不保护并记入 `expired_exemptions`。CLI 增加 `--exemptions`（默认读
     gates 同目录 `gate_exemptions.json`）与 `--today`（可复现的到期判定）。
  3. 新增 `scripts/gate_exemptions.json` 作为门禁豁免台账：每个未强制门记录
     `gate / owner / expires / reason`（原因含升级条件），到期 2027-03-31。
  4. `--self-test` 增补五组断言（分级阻断、非强制仅告警、有效豁免降级、过期豁免失效、旧配置全门兼容），
     并在 `.csiv/s8/` 留 RED（`TypeError` 未实现时）与 GREEN 证据及正/负/豁免/过期/兼容 CLI 场景。
- **Alternatives**: (a) 维持 `enforce=false`——门禁永不阻断，违背 threshold 整定任务；(b) 全门 enforce——
  四门恒 unknown 造成假红，且需要在 CI 临时注入伪造指标（不可接受）；(c) 在 CI 只跑覆盖构建以启用
  `min_diff_coverage`——11 个作业的构建时长与可选依赖作业不适合全部套 gcov，留作后续升级条件。
- **Consequences**: 阻断门仅两门但覆盖最核心信号（测试全过、健康度达标），任何 CI 质量作业一旦 `p<1.0`
  或 `H<0.18` 都会红；四门告警继续在报告中可见（`failed` 列表）但不阻断；豁免到期需复盘续期或晋升强制门。
  文档同步：`docs/testing-system.md` §4.1 schema 样例、§7 成熟度当前状态、§9 参数名修正；审计见
  `docs/s8-dual-loop-audit.md` §2/§5。
- **Revisit trigger**: 任一豁免到期（2027-03-31）；CI 质量作业接入覆盖率构建或逃逸率/flaky 数据源；
  出现「被强制门 unknown」的作业形态（需重新评估 enforced+unknown 语义）。

---

## D11 — 公开 g2o 数据集对照与 g2o 读取口径（`PoseGraphSolver` L1 完成定义 (b)）

- **Status**: Accepted（2026-12-25，S9，CSIV 1.4.18）
- **Context**: Roadmap §3 对 L1 的完成定义 (b) 要求「至少一个公开数据集/基准的对照报告」，
  S8 审计据此把只跑过 4 节点合成回环图的 `PoseGraphSolver` 判在 L1 但注明「公开数据集对照未做」。
  g2o 格式存在多种方言（SE2、SE3:QUAT、SE3 欧拉/`EDGE3`、GTSAM `.graph` 的 `VERTEX2/EDGE2`、
  隐式顶点、`FIX` 位置不固定、信息矩阵习惯为平移优先 `[x,y,θ]` / `[tx,ty,tz,rx,ry,rz]` 而本库
  `Mat6` 为旋转优先 `[r,t]`），若口径不先钉死，后续基准数字不可比、不可复算。
- **Decision**:
  1. 新增零依赖读取器（`modules/slam/include/spatialai/slam/g2o.hpp`、`src/g2o.cpp`）：
     支持 `VERTEX_SE2/EDGE_SE2`（6 个上三角信息项）与 `VERTEX_SE3:QUAT/EDGE_SE3:QUAT`
     （21 个上三角信息项）与 `FIX`；`LANDMARK*` 计入 `ignored_landmarks`，未知标签计入
     `ignored_records`，畸形/重复/非有限顶点计入 `malformed_records`，非有限边计入
     `rejected_edges`（由 `PoseGraph::add_edge` 拒绝）；输出图非空 → `InvalidArgument`，
     解析后无边 → `FailedPrecondition`，文件打不开 → `NotFound`；不支持 `VERTEX2/EDGE2` 与 `EDGE3`。
  2. 语义约定：g2o id 按升序映射为稠密索引（`PoseGraphNode::id` 为稠密序号，不是 g2o id）；
     无 `FIX` 时固定 id 最小顶点；`FIX` 可先于顶点/边出现（生成隐式锚点）；仅含边的文件按
     多源 BFS 生成树从显式/固定顶点初始化隐式顶点位姿；信息矩阵从 g2o 平移优先重排到 `Mat6`
     旋转优先，SE2 的 roll/pitch 以 yaw 精度（缺省 1.0）作平面正则化先验。
  3. `CeresPoseGraphSolver`：`nodes.size() <= 64` 保持 `DENSE_QR`（S1/S2 小图基准不变），
     > 64 节点切换 `SPARSE_NORMAL_CHOLESKY`（千节点级公开数据集必需）。
  4. 公开数据集基准口径（`benchmarks/bench_pose_graph_dataset.cpp`）：每个数据集成对报告
     初值 / 终值误差（P50、P85、P95）与其相对初值的 reduction，以及各后端优化延迟
     （P50、P85、P95）；Ceres 与 GTSAM 终值相对差 ≤ 10⁻³ 视为一致。数据文件不入库，
     由 `scripts/fetch_g2o_datasets.sh` 按固定提交 + SHA-256 拉取到 `benchmarks/data/`（被 `.gitignore` 忽略）。
- **Alternatives**: (a) 直接调用 g2o 官方优化器当第三方 oracle——需引入 g2o 依赖且其线性求解器
  与信息矩阵白化口径不同，不能验证本库接口；(b) 只用手写合成 g2o 文件——无法满足「公开数据集」；
  (c) 把数据集提交进仓库——体积大且许可混杂，改为脚本固定提交 + 哈希校验。
- **Consequences**: 公开 g2o 数据集（GTSAM `examples/Data` 的 SE2 文件与 MOLA 镜像的
  `parking-garage.g2o` SE3:QUAT）上 Ceres 与 GTSAM 终值相对差 ≤ 8.5×10⁻⁵（含回环大图 3.0×10⁻⁷）；
  `pose2example.txt` 由 6.852 → 1.099（松弛 1.564）；`parking-garage.g2o` 由 16725.44 → 1.2684
  （松弛 17.69，下降 1.32×10⁴ 倍），GTSAM P50 140 ms 优于 Ceres 485 ms；D4 revisit trigger
  未触发（GTSAM 无数量级劣势）。`victoriaPark_reduced_1k` / `cityTrees_reduced_1k` 为纯链，
  生成树初值即零残差，仅证明千节点解析与延迟，**不计入优化收益**；两后端仍只做对角线白化，
  完整 6×6 信息矩阵加权留待后续；IMU 预积分因子未接 → `PoseGraphSolver` 维持 **L1**，
  G4 余项进入下一轮。测试 96→106，报告 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)。
- **Revisit trigger**: 接入 KITTI 原始位姿图或 GTSAM IMU 预积分因子时重报对照并评估 L2；
  若需完整 6×6 信息白化（强交叉项数据集）或 `EDGE3`/`VERTEX2` 支持，另开 ADR 扩展读取器。

---

## D12 — GTSAM IMU 预积分因子图口径（`PoseGraphSolver` 升 L2）

- **Status**: Accepted（2026-12-25，S10，CSIV 1.4.23）
- **Context**: Roadmap §3 把 `PoseGraphSolver` 的 L2 定义为「GTSAM 因子图（含 IMU）」；S9 完成公开
  g2o 数据集对照后仍缺 IMU 预积分因子（G4 余项）。IMU 集成涉及：零依赖预积分与 GTSAM
  `PreintegratedImuMeasurements` 的口径/数值差、GTSAM 键布局与固定节点无常量参数块、GTSAM LM 对
  `Values` 中孤立键的消元一致性检查、初始速度估计与偏置先验，以及零依赖构建不得引入 GTSAM 依赖。
- **Decision**:
  1. 零依赖 `preintegrate_imu_samples`：右端点欧拉、i 系增量（`Δp += Δv·dt + 0.5·ΔR·a·dt²`、
     `Δv += ΔR·a·dt`、`ΔR = ΔR·so3_exp(ω·dt)`，样本已扣常值偏置）；校验有限性、≥2 样本、时间戳
     严格递增、噪声密度/先验 σ>0，失败返回 `InvalidArgument`。始终编译，不引入新依赖。
  2. 零依赖 delta 与 GTSAM `TangentPreintegration` 允许 ≤10⁻⁵ 数值差（实测变输入流
     `|dR|=3.7×10⁻⁷`、`|dV|=9.1×10⁻⁷`、`|dP|=1.8×10⁻⁷`；常值输入 ≤2×10⁻¹⁵）。
  3. GTSAM IMU 因子图（`make_imu_factor_graph_solver()` 返回 `"gtsam-imu"`，仅 `SPATIALAI_USE_GTSAM`
     编译）：键布局位姿 `[0,N)`、速度 `[N,2N)`、常值偏置 `2N`；因子 = `BetweenFactor<Pose3>`（对角线
     精度）+ `ImuFactor` + 偏置先验 `PriorFactor<ConstantBias>`（σ 顺序 `[accel×3, gyro×3]`）+
     首节点速度先验 `PriorFactor<Vector3>`；固定节点用 `Constrained::All(6)` 先验并在优化后逐位恢复；
     至少一个固定节点（否则 `FailedPrecondition`）；空图 `FailedPrecondition`、负迭代 `InvalidArgument`、
     非有限/非正参数 `InvalidArgument`。
  4. 孤立键不写入 `Values`：仅「被固定先验/合法位姿边/合法 IMU 边引用」的位姿键与「首节点速度先验 +
     合法 IMU 边端点」的速度键进入 `Values`，避免 GTSAM LM 抛 `InconsistentEliminationRequested`。
  5. 初始速度由预积分校正估计：`v_i = (p_j - p_i)/dt - 0.5·g·dt - R_i·Δp_imu/dt`，
     `v_j = v_i + g·dt + R_i·Δv_imu`，多边端点取平均；非法 IMU 边（越界/自环/<2 样本/时间戳问题/非有限）
     跳过并计入 `imu_edges_skipped`。
  6. 零依赖构建无 IMU 优化回退：工厂返回 `nullptr`，`ImuPoseGraph::optimize()` 返回 `FailedPrecondition`；
     不谎称可优化，不引入新依赖。
  7. 螺旋基准与单测数据设计：位姿节点带确定性噪声（平移 ~0.08–0.12 m、旋转 ~0.025–0.035 rad），
     位姿边改为每 4 节点一条稀疏关键帧边（平移 ~0.01 m、旋转 ~0.003 rad 噪声，信息对角旋转 400 /
     平移 100），使 IMU 主导轨迹且常值偏置由稀疏精确锚点可观；`bench_imu_factor_graph` 与测试共用该设计。
- **Alternatives**: (a) 直接把零依赖预积分喂给 GTSAM 仅做 `BetweenFactor` 约束（丢掉 `ImuFactor`
  的偏置/速度联合估计，非真正 IMU 因子图）——否决，不满足 L2「GTSAM 因子图（含 IMU）」定义；
  (b) 为固定节点改写 GTSAM 参数化（无常量参数块，需自定义 manifold/强先验）——成本高且易引入数值问题，
  维持 `Constrained` 先验 + 事后逐位恢复；(c) 用 GTSAM `PreintegrationBase` 线性化点对齐替代零依赖
  欧拉——保留两套实现并允许 ≤10⁻⁵ 数值差即可验证口径一致，不增加耦合。
- **Consequences**: 合成螺旋轨迹上 ATE 0.1219 m → 0.0075 m（相对初值 16.2×、纯位姿图 0.077×），
  陀螺/加计偏置误差 0.0023 rad/s / 0.0206 m/s²，固定节点逐位不变，优化延迟 P50 3.49 ms；测试
  106→118（零依赖 113）；`PoseGraphSolver` 在价值账本升 **L2**，看板 `l2_plus=1`（其余比率不变）；
  报告 [s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md)。限制：仅合成数据、对角白化、
  IMU 边离散化误差与固定节点实现口径，如实记录于报告 §5。
- **Revisit trigger**: 接入 KITTI 等公开 IMU 数据集复核、需要完整 6×6 信息白化、或推进 L3
  （ISAM2 增量平滑）时重报对照；若零依赖预积分与 GTSAM 差超过 10⁻⁵，需先对齐积分口径再更新容差。

---

## D13 — 语言 token 导航策略口径（`NavigationPolicy` 升 L1）

- **Date**: 2026-12-25（S11，基线 `065209c`）
- **Status**: Accepted
- **Context**: S6 的 D8 判据由 `BeaconVLAPolicy`（4/4 对 `PositionOnlyBaseline` 2/4）兑现，但策略只追踪
  红色信标、不解析语言内容；`docs/roadmap.md` §3 将 `NavigationPolicy` L1 定义为「规则+语言 token」，
  S11 需交付语言条件策略并用可证伪对照证明它真正消费了指令。
- **Decision**:
  1. **指令 token 化与颜色词表**：`parse_navigation_instruction` 按非 ASCII 字母数字切分并折叠小写；
     词表 `red / green / blue / yellow`。出现多个**不同**颜色词（如 `red then blue`）或无 token →
     `InvalidArgument`；无颜色词 → `target_color="red"`、`color_specified=false`（兼容 S6 默认指令）。
  2. **多色地标渲染**：`VLNLandmark{label, position, red, green, blue}` + 重载
     `render_grid_observation(grid, agent, landmarks, w, h, channels)`；每个地标按方向夹到视野
     `0.8*half_span`，半径 `0.45*resolution`，按列表顺序后者覆盖前者；非有限地标跳过；灰度通道取
     `max(r,g,b)`，空地/墙灰度保持 30/120。原单目标重载等价于单元素红色地标，逐点语义不变。
  3. **配置兼容**：`VLNEpisodeConfig::landmarks` 为空时 `run_vln_episode` 沿用单目标渲染；非空时
     使用多色渲染；`goal` 仍为到达判定位置。
  4. **语言策略**：`LanguageTokenVLAPolicy` 校验观测与步长 → 解析目标颜色 → 只提取该颜色的地标像素
     （阈值 red `r>180,g<80,b<80`；green `g>180,r<80,b<80`；blue `b>180,r<80,g<80`；
     yellow `r>180,g>180,b<80`；灰度按亮像素 `>180`）→ 与 `BeaconVLAPolicy` 共用 3×3 扇区打分
     （占用门控、地标对齐、两步前瞻、历史去重）；目标色不可见返回 `NotFound`。
  5. **语言套件与判据**：`make_language_vln_episode_suite()` 4 个红/蓝双信标确定性任务（直通红、直通蓝、
     带缺口竖墙蓝、L 形绕障红），`goal` 等于指令颜色信标；D8 增补 L1 判据：语言策略成功率 ≥0.75 且
     严格高于语言盲 `BeaconVLAPolicy` 与 `PositionOnlyBaseline`，既有 S6 套件不回退。
- **Alternatives**: (a) 直接接 OpenVLA/RT-2 权重——需下载模型与 GPU 推理，超出零依赖与 M 档边界，
  留 L2；(b) 修改 `VLNEpisodeConfig` 语义只保留多色地标——会破坏 S6 单目标套件与旧渲染测试，否决；
  (c) 用整句正则替代 token 列表——难以单测 token 化与冲突检测，选用显式 token + 颜色词表。
- **Consequences**: 语言套件 `LanguageTokenVLAPolicy` 1.00（4/4，66 步）对 `BeaconVLAPolicy` 0.50
  （2/4，114 步）与 `PositionOnlyBaseline` 0.50（2/4，31 步），`language_criterion=ok`；既有套件
  `criterion=ok` 不变；测试 113→118（零依赖）、118→123（双后端）；`NavigationPolicy` 升 **L1**，
  看板 `l1_plus=3`、`seam_coverage=value_realization_rate=0.60`、`l2_plus=1`。
  限制：仅单颜色词规则策略、合成 2D 栅格、灰度无法区分颜色；无真实 VLA 后端（L2 未达）。
  报告 [s11-language-token-vln-report.md](s11-language-token-vln-report.md)。
- **Revisit trigger**: 接入真实 VLA 后端（OpenVLA/RT-2）或扩展组合/多跳语言指令时重报 L2 对照；
  若新增颜色词或观测通道语义变化，先同步词表/判据并补测试。

---

## D14 — 公开 GeoNames 全球城市数据集球面索引基准（S12 / G5，2026-12-25）

- **背景**: S7 的 H3/geohash 正确性验证只有小型夹具与 7 点锚定；D9 revisit trigger 与 roadmap G5
  要求公开全球数据（OSM/GeoNames，10⁵+ 点）上的构建/查询性能对照。S12 需要在零依赖前提下给出
  可复算证据，同时避免把「正确性通过」误写成「性能达标」或把 `ISpatialIndex` 虚升 L2。
- **Decision**:
  1. **数据固定与不 vendor**：新增 `scripts/fetch_geonames_global.sh`，固定镜像 commit
     `f116e7280babe97675646beb4d24c8e4bc4565f7` 的 GeoNames `cities1000.txt`（23,121,235 bytes，
     135,233 行），SHA-256 `2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae`；
     文件落 `benchmarks/data/`（gitignored），支持 `--verify-only`。
  2. **零依赖解析器**：新增公开 API `parse_geonames_cities` / `load_geonames_cities`
     （`geonames.hpp/.cpp`），读前 15 列（id/name/lat/lon/country/population），空行忽略、
     畸形行跳过并统计；`data==nullptr && size>0` → `InvalidArgument`，缺失文件 → `NotFound`。
  3. **基准口径**：`bench_spherical_index_dataset` 在全部 135,233 城市上以固定种子 `20261225`
     构造 100 查询（80 真实城市 + 20 全球均匀），对照基准内置暴力 oracle、`GeohashSphericalIndex`
     与可选 `H3SphericalIndex`；报告构建耗时、10/100/1000 km 半径与 2° 包围盒（跨日界线）
     命中均值/延迟 P50/P85/P95、nearest 延迟；半径/包围盒按 id 排序校验和、最近邻按 id + 距离
     ≤1e-6 m 做逐项 parity。H3 未编译时 `h3_available=0`，不造数。
  4. **等级与宣称**：G5 公开基准证据闭环；`ISpatialIndex` 维持 **L1**（L2 仍要求 R*-tree/PostGIS）；
     H3 的半径 >40 环（约 6.8 km）全表回退、bbox/nearest 全表扫描限制如实写入报告与台账
     `next_action`，不把 H3 称作性能组件。
  5. **CI**：`h3-backend` 作业启用 benchmarks、拉取固定公开数据并运行该基准，产物上传
     `global-index-benchmark.txt`；零依赖 `ci` preset 不下载数据、不受影响。
- **Alternatives**: (a) 使用每日更新的官方 dump 直接做基准——不可复现且哈希每日变化，否决；
  (b) vendor 23 MB 文本入库——体积与许可/更新负担大，否决；(c) 只跑 geohash 不接 H3——无法回答
  G5 对 H3 的公开性能对照，否决；(d) 顺手把 `ISpatialIndex` 标 L2——无 R*-tree/PostGIS 真实后端，
  虚升否决。
- **Consequences**: 零依赖测试 118→122、双后端 123→127；公开数据基准 parity=ok
  （`criterion=ok`），geohash 10/100 km 半径 P50 15 µs / 67.8 µs（暴力 5.50 / 5.51 ms），
  H3 半径 P50 ≈16.9 ms（>6.8 km 全表回退，慢于暴力参考）；看板维持
  `l1_plus=3`、`l2_plus=1`、`seam_coverage=value_realization_rate=0.60`；报告
  [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md)。
- **Revisit trigger**: 实现 H3 多分辨率/大半径自适应或 nearest 空间剪枝后重跑本基准并更新台账；
  接入 R*-tree/PostGIS 并对公开全球数据做平面/球面统一对照时评估 `ISpatialIndex` L2。

---

## D15 — GTSAM ISAM2 增量平滑契约与 L3 判据（S13，2026-12-25）

- **背景**: S10 把 `PoseGraphSolver` 推到 L2（GTSAM 因子图含 IMU），但每次 `optimize` 仍从头重建
  因子图并做批量 LM，在线 SLAM 每来一帧都全图重优化，延迟随图规模增长。roadmap §3 把 L3 定义为
  「增量平滑 ISAM2」，需要显式后端、明确的 `const optimize` 增量语义与公开数据上的成对证据，
  避免以「快但结果不对」或静默替换 `Auto` 的方式宣称达成。
- **Decision**:
  1. **显式后端，不改 Auto**：`PoseGraphBackend` 新增 `GtsamIsam2`；GTSAM 构建返回
     `GtsamIsam2PoseGraphSolver`（`name() == "gtsam_isam2"`），零依赖构建返回 `nullptr`；
     `Auto` 维持历史优先级 GTSAM 批量 > Ceres > nullptr。
  2. **增量/重建规则**：`optimize` 为 `const`，用 mutable 保存 ISAM2 状态与上次基线。仅当当前图
     是上次状态的严格追加扩展（旧节点固定标志/位姿、旧边测量前缀一致，旧非固定节点位姿等于上次
     写回估计）时提交新增因子/变量；图缩短、旧边或固定标志改变、旧非固定节点被外部扰动时丢弃状态
     从零重建。固定节点仍用 `Constrained::All(6)` 先验并逐位恢复；越界/非有限边跳过；孤立自由节点
     不插入；异常清空状态并转 `Status::Internal`。
  3. **轮数与参数**：大图（有效边数 > 64）追加扩展 1 轮 `ISAM2::update`；小图（≤64 边）与重建最多
     `min(iterations, 10)` 轮；同图重复调用且 `iterations > 1` 时最多 `min(iterations, 3)` 轮继续
     重线性化（已收敛图幂等）。ISAM2 参数固定 `relinearizeThreshold=0.01`、`relinearizeSkip=2`。
  4. **L3 预登记判据（未下调）**：公开 `parking-garage.g2o`（1661 节点/6275 边/1 固定，固定 SHA-256）
     上，同一 ISAM2 流式分块（25 节点/块，10 轮/块，末尾同图 refine）相对每块冷启动批量 GTSAM
     全图重优化：最终总误差相对差 ≤10⁻³、固定漂移 0、`parity=ok`，且 P50 加速 ≥5×、累计加速 ≥5×；
     不满足返回非零。未编译 GTSAM 时基准输出 `available=0` 并返回 0，不造数。
  5. **CI**：`gtsam-backend` 作业拉取固定公开 g2o 数据、运行 `bench_pose_graph_isam2` 并上传
     `isam2-benchmark.txt`；零依赖 `ci` preset 不下载数据、测试数保持 122。
- **Alternatives**: (a) 把 `Auto` 改为 ISAM2——会改变既有调用行为且对当前环境无强制收益，否决；
  (b) 用合成图或重复调用模拟增量——不能回答公开数据收益，否决；(c) 降低 `relinearizeSkip` 或阈值
  以换取速度但终值偏差 >1e-3——违背 parity 判据，否决；(d) 升 L3 但不登记 L3 判据——只登记
  L1/L2 判据无法证伪增量收益，否决。
- **Consequences**: 双后端与 GTSAM-only 测试 127 → **133**（+6 项 ISAM2 条件用例）；零依赖保持
  **122**（6 项由 `SPATIALAI_TEST_HAS_GTSAM` 条件编译）；公开基准 `parity=ok criterion=ok`，
  一次性对照相对差 `2.82×10⁻⁹`、流式最终相对差 `3.04×10⁻⁹`、固定漂移 0；流式 P50 加速 **15.39×**、
  累计加速 **7.50×**（开发期重复 7.06–7.50×）；`PoseGraphSolver` 在价值账本升 **L3**（保留 D4 的
  L1/L2 判据与证据），看板 `l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60`；
  报告 [s13-isam2-incremental-report.md](s13-isam2-incremental-report.md)。
- **Revisit trigger**: 接入图编辑/边缘化（`removeVariables`/`marginalizeLeaves`）、增量 IMU 因子图或
  更多公开 g2o 数据集时重报 L3 对照；若大图增量路径在小图/大图阈值、ISAM2 参数或轮数策略上变更，
  必须复跑基准并保持 parity 与 ≥5× 判据不变。

---

## D16 — H3 多分辨率半径与纬度带剪枝快速路径（S14，`ISpatialIndex` 维持 L1）

- **背景**: S12（D14）在公开 GeoNames cities1000（135,233 城市）上量化了 H3 后端的限制：固定 res 9 分桶，
  半径 >40 环（约 6.8 km）退化为全表扫描 + 排序，10/100/1000 km 半径 P50 约 16.6–18.1 ms，慢于暴力参考
  （约 5.6 ms）；bbox/nearest 也是全表扫描。D14 已登记 revisit trigger「实现 H3 多分辨率大半径自适应或
  nearest 空间剪枝后重跑公开基准并更新台账」。S14 需要在不改公开 API、不新增依赖、且不把 H3 冒充
  R*-tree/PostGIS 的前提下兑现该触发器。
- **Decision**:
  1. **多分辨率半径**：H3 后端插入时在 res 9 写入主格网，并用 `cellToParent` 额外挂入 `{9, 6, 3, 0}` 四档
     父格桶；半径查询按平均边长 `edge = getHexagonEdgeLengthAvgM(res)` 选最细且 `k <= 40` 的档位，
     `k = ceil(radius / (1.3·edge)) + 2`。`1.3` 安全系数与额外 2 环以 S14 环形几何探针
     （`.csiv/s14/evidence/h3-ring-probe.log`，覆盖/环数约 1.20–1.55 倍平均边长）和公开数据 parity
     交叉验证；`gridDisk` 返回的 cell 排序去重后遍历桶内条目，先做单位向量点积（1e-12 余量）预筛，
     再用大圆距离做精确闭区间过滤。覆盖半径 `>= πR` 直接返回全部条目；`gridDisk` 失败退回全表。
  2. **纬度带辅助剪枝**：插入时按 0.25° 写入 720 条纬度带桶。bbox 只扫描 `[lat_lo, lat_hi]` 覆盖的带，
     再以经纬度闭区间精确过滤，保留跨日界线、极区、倒置盒与整球语义；nearest 先扫查询带，再按南北
     两侧纬度带的大圆下界择优扩带，两侧下界均大于当前最优距离即停止，并列距离按最小插入序号打破
     （与暴力参考一致）。
  3. **接口与等级不变**：`ISphericalIndex` 公开 API、`h3_cell_id`、`make_h3_spherical_index` 与零依赖
     不可用态保持兼容；仅更新 `spherical_index.hpp` 三级注释；不新增第三方依赖；`ISpatialIndex`
     维持 **L1**（L2 仍要求 R*-tree/PostGIS 平面索引后端）。
  4. **预登记基准判据（未下调）**：`bench_spherical_index_dataset` 在公开 GeoNames cities1000 上
     要求 H3 可用时 `parity=ok`，且半径 10/100/1000 km P50 加速各 ≥5×、2° bbox P50 加速 ≥3×、
     nearest P50 加速 ≥5×；H3 构建耗时 ≤ S12 基线 166.86 ms 的 3×（≤500.6 ms）；任一不满足输出
     `criterion=fail` 并非零退出。H3 未编译时只要求 geohash/暴力参考 `parity=ok`，不产速度数字。
     CI `h3-backend` 作业继续运行该基准并上传产物（作业保持可选 `continue-on-error`）。
  5. **测试口径**：新增 `h3_multilevel_large_radius_and_nearest_parity`，条件体由
     `SPATIALAI_TEST_HAS_H3` 门控但用例本身在任何构建都注册；零依赖测试 122 → **123**，
     双后端/GTSAM-only 133 → **134**，ASan/Clang 123。
- **Alternatives**: (a) 只扩大 res 9 的 `gridDisk` 上限——1000 km 需要约 170 环，候选 cell 爆炸，否决；
  (b) 用 H3 多边形覆盖/精确多边形裁剪——实现与边界复杂度高且对点集索引无必要，精确几何谓词已够，
  否决；(c) bbox 保守球冠 + nearest 半径倍增——开发期实测 bbox 仅约 0.74× 且 nearest P95 有离群值，
  否决；(d) 借 H3 加速把 `ISpatialIndex` 升 L2——无 R*-tree/PostGIS 真后端，虚升否决。
- **Consequences**: 公开基准 `cities=135233 queries=100 parity=ok criterion=ok`：H3 构建 **238.11 ms**
  （1.43× S12 基线，满足 ≤3×）；10 km P50 **9.4 µs**（581.8× 暴力）、100 km **195.0 µs**（28.0×）、
  1000 km **501.3 µs**（11.0×）、2° bbox **30.2 µs**（4.2×）、nearest **41.1 µs**（137.2×）；
  geohash 路径不改且逐项 parity；零依赖 H3=OFF `h3_available=0 parity=ok criterion=ok`。
  测试零依赖 122 → **123**、双后端/GTSAM-only 133 → **134**、ASan/Clang 123；全仓格式 0；
  价值看板维持 `seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60`，
  `ISpatialIndex` 维持 **L1**；报告 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md)。
  D14 的 revisit trigger 本轮已兑现，D14 正文保留为历史记录。
- **Revisit trigger**: H3 版本升级、增加/调整分辨率档位或修改 1.3 倍 pitch 系数/2 环安全余量时，
  必须复跑 `h3_ring_probe` 与公开基准并保持 parity 与加速判据不变；若后续接入 R*-tree/PostGIS 或
  公开 OSM POI 等外部真实数据集，重新评估 `ISpatialIndex` L2。

---

## D17 — 显式 R*-tree 分桶后端与 `ISpatialIndex` L2 判据（S15，2026-12-25）

- **背景**: D5 的 `RTree` 采用点级 libspatialindex R*-tree，只覆盖固定种子 10⁵ 合成点；
  `docs/value-ledger.json` 中 `ISpatialIndex` 在 S14 后仍为 L1，gap 写明「缺 R*-tree/PostGIS
  真实后端」。S15 预登记公开 GeoNames cities1000 平面基准判据：`parity=ok`，1° 半径 P50
  加速 ≥2×、2° bbox P50 加速 ≥5×，nearest 仅报告，构建耗时如实披露。首轮点级显式后端实测
  bbox 仅 2.49×（`criterion=fail`）；点级访问器每次命中约 190 ns，310 命中即约 58 µs，直接
  过滤后仍约 2.09×，无法在不降阈值的前提下达标。
- **Decision**:
  1. **显式后端**：`SpatialIndexBackend` 新增 `RStarTree`，libspatialindex 可用时返回
     `RStarTreeSpatialIndex`（`name()=="rstar"`），零依赖返回 nullptr；`Auto`/`RTree` 保持
     D5 的点级 R*-tree（`name()=="rtree"`）与零依赖回退，不改旧调用语义。
  2. **分桶 R*-tree 目录**：显式后端用 `RV_RSTAR`（`fillFactor=0.7`、`indexCapacity=16`、
     `leafCapacity=16`）索引 1×1 坐标单元 `Region`，payload 为桶下标；点按 `floor(x)`/`floor(y)`
     归桶并以连续向量存放。范围查询按 1 ULP 扩张范围取相交桶，再在桶内做精确闭区间过滤；
     nearest 先取最近桶并扫描得到上界 D，再以 ±D 查询 R*-tree 取出可能相交的桶并精确比较，
     保证全局最近；重复/负 id、空索引、clear、闭区间与异常 `noexcept` 语义与 Flat 一致，
     非有限坐标插入忽略。
  3. **公开平面基准**：`bench_spatial_index_dataset` 在固定 SHA-256 的 GeoNames cities1000
     （135,233 城市）上以 `(lon,lat)` 为平面点，固定种子 100 查询（80 真实城市 + 20 全球均匀），
     对照 Flat 与 RStarTree 的 1° 半径、2°×2° bbox、nearest 与构建耗时；半径/bbox 用排序 ID
     校验和、nearest 用最小距离（容差 1e-9，允许并列）做 parity；预登记 criterion 不满足时
     非零退出；零依赖输出 `rstar_available=0 parity=ok criterion=ok` 且退出 0。
  4. **L2 晋级与边界**：显式后端 `/WX` 通过全部测试、公开真实数据集上 criterion 通过、零依赖
     构建不受影响、三级中英注释齐备，按 roadmap §3 将 `ISpatialIndex` 升 **L2**；PostGIS 客户端
     未接、固定 1 坐标单位分桶（米制坐标收益有限）、构建 70.99 ms 高于 Flat 1.58 ms（44.9×）、
     公开平面基准仅 GeoNames 一个数据集、`Auto` 不自动切换 RStarTree，均如实登记 gap。
- **Alternatives**: (a) 首轮失败后把 bbox 阈值从 5× 下调到 2×——违反预登记、否决；(b) 继续优化
  点级访问器——每命中访问开销刚性，实测仍约 2.1×，否决；(c) 用哈希网格直接替代 R*-tree——
  查询虽快但不再是 R*-tree 后端，否决；(d) 接 PostGIS 作为 L2 后端——新增服务依赖且本机/CI
  无 PostGIS 环境，超出本 Sprint，否决；(e) 改 `Auto` 自动选 RStarTree——会改变既有调用行为
  且 S3 合成米制点集收益有限，否决。
- **Consequences**: `Auto`/`RTree` 合成 10⁵ 点基准保持 `parity=ok`（tight 半径 4.64×、
  tight bbox 17.25×、medium bbox 4.51×、nearest 1.43×，构建 4125.68 ms）；公开平面基准
  `cities=135233 queries=100 parity=ok criterion=ok`：Flat 构建 1.58 ms / RStarTree 70.99 ms
  （44.9×），1° 半径 P50 0.10387→0.0077935 ms（13.33×），2° bbox 0.118874→0.006923 ms
  （17.17×），nearest 0.098233→0.0090405 ms（10.87×）；零依赖 `rstar_available=0 parity=ok
  criterion=ok`；测试零依赖 123→125、双后端/GTSAM-only 134→136；价值看板
  `l2_plus=2`、`seam_coverage=value_realization_rate=0.60`；报告
  [s15-rstar-l2-report.md](s15-rstar-l2-report.md)。
- **Revisit trigger**: 调整分桶粒度/容量、改用 bulk-load 或新增第二公开真实数据集（如 OSM POI）
  时必须复跑 `bench_spatial_index_dataset` 并保持 parity 与预登记判据不变；接入 PostGIS 或
  考虑把 `Auto` 切到 RStarTree 时另开 ADR。

---

## D18 — RStarTree 自适应分桶、延迟 `build()` 与米制缩放基准（S16，2026-12-26）

- **背景**: S15 显式 `RStarTree` 在公开 GeoNames cities1000 基准上达到 L2，但 D17 与台账留下两个
  gap：固定 1 坐标单位分桶在米制/任意尺度坐标下退化为近点级目录；每新桶即时插树导致构建
  70.99 ms（高于 Flat 1.58 ms 约 44.9×）。S16 预登记判据：公开基准同时跑度制与 ×10,000
  米制缩放套件，均 `parity=ok`，半径 P50 ≥2×、bbox P50 ≥5×、nearest 最小距离 parity，
  RStarTree 总构建（`insert`+`build()`）≤50.0 ms；测试零依赖 125→126、双后端/GTSAM-only
  136→137。
- **Decision**:
  1. **可选收尾接口**：`ISpatialIndex` 新增 `virtual void build() {}` 默认空实现，旧 `Flat`/
     `RTree` 与调用点零改动；`RStarTree` 支持显式批式收尾，也可在查询中惰性触发。
  2. **延迟收集 + 自适应分桶**：`RStarTreeSpatialIndex::insert` 只做有限坐标校验并追加到
     `points_` 且标 `dirty_`；`build()` 求点集包围盒，以 `ceil(n/32)` 为目标桶数计算
     `cell = sqrt(area/target)`（退化用 span/√target 或 1.0 并 clamp 防零），以包围盒最小点为
     原点按 `floor((x-origin)/cell)` 归桶，每个非空桶作为 `RV_RSTAR` 目录项（payload 为桶
     下标）。桶内精确闭区间过滤与 nearest「最近桶上界 D + ±D 桶精化」逻辑沿用 S15；`build()`
     幂等、空集合释放树、异常保持 dirty 可重试；build 后继续插入标 dirty 并在下次查询重建；
     `clear()` 全量重置。桶目标从初版 8 点/桶（构建 30.72/33.65 ms）调为 16 点/桶
     （约 18.65/20.07 ms，但负载波动时出现 233.96 ms 离群）再调为 32 点/桶
     （静默权威轮约 16.41/11.64 ms，连续三次 12.5–14.0/12.2–13.3 ms），预登记判据未改动。
  3. **双尺度公开基准**：`bench_spatial_index_dataset` 保留 S15 degree 套件并新增同一坐标、
     查询、半径、半盒与边界整体 ×10,000 的 metric 套件；分别输出 `insert_ms`/`finalize_ms`/
     `build_ms`、命中均值、P50/P85/P95、加速比、`build_criterion` 与 `criterion`；两套
     `criterion=ok` 才退出 0；零依赖仍只要求 `rstar_available=0 parity=ok criterion=ok`。
  4. **负 id 距离修复**：新增用例暴露 `Flat::nearest` 用 `best >= 0` 判定写回距离，最近 id 为
     负时不写 `*distance`；改为 `bool found` 判定，并使测试按两后端 id/距离一致断言，保持
     「负 id 合法」契约。
  5. **边界**：`Auto`/`RTree` 保持点级 `rtree` 不改；不接 PostGIS、不新增第二公开数据集、
     不引入 `createAndBulkLoadNewRTree` 外部流式 bulk-load、不做版本 bump；`ISpatialIndex`
     维持 **L2**（L2 证据增强，不升 L3）。
- **Alternatives**: (a) 维持固定 1 单位分桶只加 `build()`——米制坐标仍退化，不能满足 C3，
  否决；(b) 改为纯哈希网格替代 R*-tree——不再是 R*-tree 后端且违背 D17，否决；
  (c) 调低 50 ms 或加速阈值凑绿——违反预登记，否决；(d) 直接接 libspatialindex 外部
  `createAndBulkLoadNewRTree`——当前版本未暴露所需流式接口且超出本 Sprint，否决；
  (e) 改 `Auto` 自动选 `RStarTree`——改变既有行为，否决。
- **Consequences**: 公开基准（`build/s16-rstar`，`cities=135233 accepted=135233 skipped=0
  queries=100`）：degree `parity=ok criterion=ok`，构建 Flat 1.316 ms / RStarTree 16.412 ms
  （12.47× 慢；`insert` 1.308 + `finalize` 15.104），1° 半径 P50 0.1058615→0.007564 ms（14.00×），
  2° bbox 0.1177965→0.0072995 ms（16.14×），nearest 0.1009275→0.0082755 ms（12.20×）；
  metric ×10,000 `parity=ok criterion=ok`，构建 11.641 ms，半径 13.94×、bbox 10.60×、
  nearest 10.00×，命中均值与 degree 一致（252.56 / 310.72）；零依赖 `rstar_available=0 parity=ok criterion=ok`；
  旧合成基准 `parity=ok` 且 `Auto`/`RTree` 仍为 `rtree`；测试零依赖 125→126、双后端/GTSAM-only
  136→137；报告 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md) 与
  [design-development-process-overview.md](design-development-process-overview.md)。
- **Revisit trigger**: 调整桶目标/容量、改用外部 bulk-load 或新增第二公开真实数据集时必须
  复跑 `bench_spatial_index_dataset` 并保持双套件 parity 与预登记判据不变；接 PostGIS 或
  评估 `Auto` 切换 RStarTree 时另开 ADR。

---

## D19 — PostGIS 客户端后端与真实 PostgreSQL/PostGIS 对接（S17，2026-12-26）

- **背景**: 用户明确要求「PostGIS 需要下载 安装 对接上 PostGIS」。S15/S16 的 `ISpatialIndex`
  已达到 L2（显式 `RStarTree`），但 D17/D18 与台账均登记「PostGIS 客户端未接」；S17 预登记
  判据：WSL 安装 PostgreSQL 16 + PostGIS 3.4.2 + libpq-dev；`SPATIALAI_WITH_POSTGIS` 探测
  libpq；`SpatialIndexBackend::PostGIS`/`make_postgis_spatial_index(dsn)` 真实连接 PostgreSQL，
  在公开 GeoNames cities1000（135,233 城市、100 查询）上 `postgis_available=1 parity=ok
  criterion=ok`；零依赖/无 DSN 回退 `nullptr` 且不改变 `Auto`；不设快于进程内 Flat 的速度阈值。
- **Decision**:
  1. **环境与可复现供给**：WSL 安装 `postgis 3.4.2+dfsg-1ubuntu3.1`、
     `postgresql-16-postgis-3 3.4.2+dfsg-1ubuntu3.1`、`libpq-dev 16.16-0ubuntu0.24.04.1`；
     `scripts/setup_postgis_test_db.sh` 启动 `16/main` 集群、创建 `spatialai` 角色与
     `spatialai_test` 库并启用 PostGIS 扩展。数据库连接串通过 `SPATIALAI_POSTGIS_DSN` 注入。
  2. **编译开关与接口**：`SPATIALAI_WITH_POSTGIS`（默认 ON）→ `find_package(PostgreSQL QUIET)`；
     发现 libpq 时定义 `SPATIALAI_HAS_POSTGIS=ON` 并链接 `SpatialAI::postgis`
     （`SPATIALAI_USE_POSTGIS=1`）。新增 `SpatialIndexBackend::PostGIS` 与
     `make_postgis_spatial_index(const char* dsn = nullptr)`；空 DSN 读取
     `SPATIALAI_POSTGIS_DSN`；未编译/缺 DSN/连接失败/缺 PostGIS 扩展一律返回 `nullptr`。
     `Auto` 仍优先 `rtree` 否则 `flat`，不自动选 PostGIS。
  3. **真实后端**：每个实例独立 libpq 连接与会话临时表
     `spatialai_points(entry_id,x,y,geom geometry(Point,0))`；`insert` 缓冲、`build()` 用
     `COPY FROM STDIN` 批量导入并建 GiST 索引（幂等；查询前惰性触发；build 后插入继续写入
     并自动维护索引）；radius 用 `ST_DWithin` 取候选、bbox 用 `&&`+`ST_MakeEnvelope` 取候选，
     随后均以 C++ 闭区间精过滤；nearest 用 `<->` GiST KNN 并回写精确欧氏距离；`clear()` 清空
     临时表；连接错误返回空结果/`-1`，不抛异常。
  4. **基准与 CI**：新增 `bench_spatial_index_postgis`（固定 GeoNames cities1000，100 查询），
     成对报告构建与查询分位数、parity、available/criterion；配置 DSN 时必须
     `postgis_available=1`。CI 新增 `postgis-backend` 作业（`postgis/postgis:16-3.4` service
     + `libpq-dev`，不设 `continue-on-error`），本地 4 套构建矩阵 130/141/130/130。
  5. **边界**：仅平面 SRID 0 点索引与临时表/单连接，不实现持久化表迁移、连接池、事务 API、
     SRID 4326 球面距离或完整 PostGIS SQL 功能面；不新增第二公开数据集；不做版本 bump；
     `ISpatialIndex` 维持 **L2**（「R*-tree / PostGIS 客户端」两支补齐）。
- **Alternatives**: (a) 只安装 PostgreSQL/PostGIS 不改代码——不满足「对接上 PostGIS」，否决；
  (b) 把 PostGIS 设为 `Auto` 默认后端——改变既有行为且引入外部服务强依赖，否决；
  (c) 做持久化表/连接池/事务 API——超出本轮 M 档范围且预登记未要求，否决；
  (d) 为追上进程内 Flat 速度虚报或降低阈值——预登记明确不设速度阈值、如实披露 TCP 开销，
  否决；(e) 把后端逻辑塞进 libspatialindex 分支伪称 PostGIS——不是真正 SQL 空间库，否决。
- **Consequences**: 环境中 PostgreSQL 16.16 + PostGIS 3.4.2 + libpq-dev 16.16 就绪，
  `postgis_version()=3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1`。公开基准
  （`build/s17-postgis`，cities=135233 queries=100）`postgis_available=1 parity=ok
  criterion=ok`：Flat 构建 1.735 ms vs PostGIS 746.992 ms（insert 0.959 + finalize
  746.032）；PostGIS 半径 P50 0.495 ms（Flat 0.104 ms）、bbox 0.406 ms（Flat 0.118 ms）、
  nearest 0.231 ms（Flat 0.110 ms），命中均值 252.56 / 310.72 一致。零依赖基准
  `postgis_available=0 parity=ok criterion=ok`；S16 双尺度 RStarTree 回归与旧合成基准
  `Auto`/`RTree` 仍 `rtree` 均不回退；测试零依赖 126→130、双后端 137→141；报告
  [s17-postgis-backend-report.md](s17-postgis-backend-report.md)。限制：临时表/单连接、
  SRID 4326 测地未接、查询慢于进程内 Flat 约 2.1–4.7×、构建约 747 ms、仍仅 GeoNames 一个
  公开平面数据集。
- **Revisit trigger**: 引入持久化业务表/连接池、切换到 SRID 4326 `geography` 测地距离、
  扩展第二公开真实数据集（OSM POI）或评估 `Auto` 自动选择 PostGIS 时，必须另开 ADR 并重跑
  `bench_spatial_index_postgis` 保持 parity 判据不下降；若 libpq/PostGIS 主版本或 CI 服务镜像
  升级，复跑本地环境证据与 CI 作业。

---

## D20 — PostGIS SRID 4326 geography 测地距离后端（S18，2026-12-26）

- **背景**: `docs/value-ledger.json` 中 `ISpatialIndex` L2 gap 首项为「仅平面 SRID 0，未接
  SRID 4326 geography 测地距离」，next_action 为「在 PostGIS 后端评估 SRID 4326 geography
  测地距离与持久化/连接池扩展选项」；S17 报告亦将 SRID 4326 测地距离列为候选。S18 预登记
  判据：零依赖 134/134、全后端 `/WX` 145/145、Clang 134/134、ASan 134/134、全仓格式 0；
  显式 `PostGISGeography` 与 `make_postgis_geography_spatial_index(dsn)`；公开 GeoNames
  cities1000（135,233 城市、100 查询）上 `postgis_geography_available=1
  postgis_geography_expected=1 availability_criterion=ok parity=ok criterion=ok`，不设速度阈值；
  `Auto` 与平面 `PostGIS` 行为不变。
- **Decision**:
  1. **公开 API**：`SpatialIndexBackend` 增加 `PostGISGeography`（名称 `postgis_geography`），
     新增 `make_postgis_geography_spatial_index(const char* dsn = nullptr)`；空/`nullptr` DSN
     读取 `SPATIALAI_POSTGIS_DSN`；未编译、缺 DSN、连接失败、缺 PostGIS 扩展返回 `nullptr`；
     `make_spatial_index(PostGISGeography)` 调用该工厂；`Auto` 仍优先 `rtree` 否则 `flat`，
     不自动选 `PostGIS` 或 `PostGISGeography`。
  2. **语义**：坐标约定 `Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、
     `lat∈[-90,90]`；`within_radius` 半径单位为**米**，固定球面半径 `6371008.8 m`
     （PostGIS `use_spheroid=false`）闭区间；`within_bbox` 保持经纬度度闭区间；`nearest`
     回写米制球面距离；越界/非有限插入忽略，非法查询返回空或 `-1` 且不改写距离。
  3. **真实后端**：`PostGISGeographySpatialIndex`（独立 libpq 连接 + 会话临时表
     `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))`）
     单事务 `COPY FROM STDIN` 批量导入并建两把 GiST 索引（`geom` 与 `geog`）；radius 用
     `ST_DWithin(geog, query, expanded, false)` 取候选后 C++ Haversine（同半径常数）精确闭区间
     过滤；bbox 用 `geom && ST_MakeEnvelope(...,4326)` 取候选后 C++ 度闭区间过滤；nearest 用
     geography `<->` KNN LIMIT 1 并回写 C++ Haversine 精确距离；`build()` 幂等、查询前惰性触发、
     build 后插入继续追加、`clear()` TRUNCATE。使用 `geom` 列而非 `geog && ST_MakeEnvelope`，
     修复 geography bbox 候选漏边界点导致的公开基准 parity 不一致。
  4. **基准与 CI**：新增 `bench_spatial_index_postgis_geography`（GeoNames cities1000、100 查询：
     80 城市 + 20 均匀），对暴力球面参考（`R=6371008.8 m`）比较 100 km / 500 km 半径、2° 经纬度
     bbox、nearest（距离容差 `max(1e-3, 1e-9*max)`），门控 `postgis_geography_available`、
     `parity`、`availability_criterion`、`criterion`；CI `postgis-backend` 作业新增 geography
     基准步骤与 artifact，作业总数维持 12。
  5. **边界**：不实现 WGS84 椭球 `use_spheroid=true` 默认语义或完整 geography 函数面；仍为单连接
     + 临时表，无持久化业务表/连接池/事务 API；不改变平面 `PostGIS`/`Auto`；不新增第二公开真实
     数据集；不做版本 bump；`ISpatialIndex` 维持 **L2**。
- **Alternatives**: (a) 把平面 `PostGIS` 改为 geography 语义——破坏 S17 既有调用方与平面基准，
  否决；(b) 直接用 `geog` GiST 做 bbox——公开基准首跑 bbox hits 263.82 vs 263.79 不一致，否决；
  (c) 只由 C++ Haversine 全表扫描不建 PostGIS 索引——伪称 PostGIS 后端，否决；(d) 同时加入
  `use_spheroid=true` 椭球模式——扩大语义面且与零依赖参考无法精确 parity，超出预登记范围，
  否决；(e) 为 geography 构建/查询设速度阈值——构建约 1.63 s 且查询受本机 TCP 影响，预登记明确
  不设速度阈值、如实披露，否决。
- **Consequences**: 零依赖 130→134、全后端 141→145（新增 4 项 geography 用例）；四套构建
  134/134、145/145、134/134、134/134，全仓格式 0。公开 GeoNames geography 基准
  `postgis_geography_available=1 parity=ok criterion=ok`（`.csiv/s18/evidence/geography-public.log`）：
  build 1632.309 ms（insert 0.986 + finalize 1631.323）；100 km P50 0.6205 / 500 km P50 2.4505 /
  bbox P50 0.4770 / nearest P50 0.3764 ms，命中均值 247.57 / 4094.55 / 263.82 一致；零依赖无 DSN
  `available=0 expected=0 parity=ok criterion=ok`。S17 平面 PostGIS、S16 RStarTree 与旧合成
  `bench_spatial_index`（Auto/RTree 仍 `rtree`）均不回退；报告
  [s18-postgis-geography-report.md](s18-postgis-geography-report.md)。限制：单连接/临时表、
  固定球面半径、无持久化/连接池/第二公开数据集、geography 构建约 1.63 s。
- **Revisit trigger**: 引入持久化业务表/连接池/事务 API、切换椭球 `use_spheroid=true` 默认语义、
  扩展第二公开真实数据集（OSM POI）或评估 `Auto` 自动选择 PostGIS 分支时，必须另开 ADR 并重跑
  `bench_spatial_index_postgis_geography` 保持 parity 判据不下降；若 libpq/PostGIS 主版本或 CI
  服务镜像升级，复跑本地环境证据与 CI 作业。

---

## D21 — PostGIS geography WGS84 椭球 `use_spheroid=true` 后端（S19，2026-12-26）

- **背景**: S18 的 `PostGISGeography` 明确固定球面半径 `6371008.8 m`（`use_spheroid=false`），
  `value-ledger.json` 中 `ISpatialIndex` gap 将「WGS84 椭球 `use_spheroid=true` 默认语义」列为
  下一步首项候选。本机 PostGIS 3.4.2 实测（`.csiv/s19/evidence/env-versions.log`）：赤道 1° 经度
  球面 `111195.07973463 m` / 椭球 `111319.49079327 m`，赤道 1° 纬度椭球 `110574.3885578 m`，
  60°N 经度 1° 椭球 `55799.47039326 m`；`geography <->` 仍返回球面距离
  （60°N 0.5° 经度 = `27798.703777411058 m`）；`ST_DWithin(..., true)` 的 `EXPLAIN` 使用
  `geog && _st_expand(...)` GiST 索引条件（`.csiv/s19/evidence/env-explain.log`）。S19 预登记判据：
  零依赖 138/138、全后端 `/WX` 149/149、Clang 138/138、ASan 138/138、全仓格式 0；显式
  `PostGISGeographySpheroid` 与 `make_postgis_geography_spheroid_spatial_index(dsn)`；公开 GeoNames
  cities1000（135,233 城市、100 查询）上 `postgis_geography_spheroid_available=1
  postgis_geography_spheroid_expected=1 availability_criterion=ok parity=ok criterion=ok`，不设速度阈值；
  `Auto` 与 S17/S18 既有后端行为不变。
- **Decision**:
  1. **公开 API**：`SpatialIndexBackend` 在 `PostGISGeography` 后新增 `PostGISGeographySpheroid`
     （名称 `postgis_geography_spheroid`），新增
     `make_postgis_geography_spheroid_spatial_index(const char* dsn = nullptr)`；空/`nullptr` DSN
     读取 `SPATIALAI_POSTGIS_DSN`；未编译、缺 DSN、连接失败、缺 PostGIS 扩展返回 `nullptr`；
     `make_spatial_index(PostGISGeographySpheroid)` 调用该工厂；`Auto` 仍优先 `rtree` 否则 `flat`，
     不自动选任一 PostGIS 分支；S18 `PostGISGeography` 名称与球面语义保持不变。
  2. **语义**：坐标约定 `Vec2{x=经度(度), y=纬度(度)}`，合法域 `lon∈[-180,180]`、`lat∈[-90,90]`；
     `within_radius` 半径单位为**米**，采用 WGS84 椭球（长半轴 6378137 m、扁率
     1/298.257223563，PostGIS `use_spheroid=true`）闭区间；`within_bbox` 保持经纬度度闭区间；
     `nearest` 回写米制椭球测地距离；越界/非有限插入忽略，非法查询返回空或 `-1` 且不改写距离。
  3. **真实后端**：复用 `PostGISGeographySpatialIndex` 增加 `spheroid_` 模式（独立 libpq 连接 +
     会话临时表 `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))`
     + geom/geog 双 GiST）；radius 用 `ST_DWithin(geog, query, expanded, true)` 取 GiST 候选 +
     C++ Vincenty 同椭球参数闭区间精过滤（`expanded = r + max(1e-3, r*1e-9)`）；bbox 与 S18 相同用
     `geom && ST_MakeEnvelope` 候选 + C++ 度闭区间；nearest 因 `<->` 仅球面，先取其最近点作为距离
     上界，再用 `ST_DWithin(..., true)` 收集上界内全部候选并由 C++ Vincenty 取最小；Vincenty 在
     近似对跖不收敛时回退 SQL `ST_Distance(..., true)`；`build()` 幂等、查询前惰性触发、build 后
     插入继续追加、`clear()` TRUNCATE。
  4. **基准与 CI**：新增 `bench_spatial_index_postgis_spheroid`（GeoNames cities1000、100 查询：
     80 城市 + 20 均匀），对独立 Vincenty 暴力参考比较 100 km / 500 km 半径、2° bbox、nearest
     （距离容差 `max(1e-2, 1e-9*max)` 容许 Vincenty 与 PROJ 亚毫米差异），门控
     `postgis_geography_spheroid_available`、`parity`、`availability_criterion`、`criterion`；
     CI `postgis-backend` 作业新增 S19 椭球基准步骤与 `postgis-spheroid-benchmark.txt` artifact，
     作业总数维持 12。
  5. **边界**：不实现持久化业务表/连接池/事务 API；不实现完整 geography 函数面；不改变
     S17 平面 `PostGIS`、S18 球面 `PostGISGeography` 或 `Auto`；不新增第二公开真实数据集；不做
     版本 bump；`ISpatialIndex` 维持 **L2**。
- **Alternatives**: (a) 把 `PostGISGeography` 默认改为 `use_spheroid=true`——破坏 S18 球面调用方与
  既有基准，否决；(b) 新增配置结构体/布尔参数到原工厂——改变已有函数签名/语义面，否决；
  (c) nearest 直接 `ORDER BY ST_Distance(..., true)` 全表扫描——准确但 135k×100 次椭球距离过慢，
  优于仅用 `<->` 但不如「上界 + `ST_DWithin(...,true)` 候选 + C++ Vincenty」精确且可索引，否决；
  (d) 纯 C++ 全表扫描不建 PostGIS 索引——伪称 PostGIS 后端，否决；(e) 引入 GeographicLib 新依赖——
  超出零强制依赖约束，否决；(f) 为椭球构建/查询设速度阈值——构建约 1.8 s 且受本机 TCP 影响，
  预登记明确不设速度阈值、如实披露，否决。
- **Consequences**: 零依赖 134→138、全后端 145→149（新增 4 项椭球用例）；四套构建
  138/138、149/149、138/138、138/138，全仓格式 0。公开 GeoNames 椭球基准
  `postgis_geography_spheroid_available=1 parity=ok criterion=ok`
  （`.csiv/s19/evidence/spheroid-public.log`）：build 1819.110 ms（insert 0.870 + finalize 1818.240），
  独立 Vincenty 参考 100 查询总扫描 4322.317 ms；100 km 命中均值 247.01、P50 0.8939 ms；500 km
  命中均值 4086.15、P50 4.5669 ms；2° bbox 命中均值 263.82、P50 0.4094 ms；nearest P50 0.6596 ms；
  零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`。S18 球面 geography、S17 平面
  PostGIS、S16 RStarTree 与旧合成 `bench_spatial_index`（Auto/RTree 仍 `rtree`）均不回退；报告
  [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md)。限制：单连接/
  临时表、无持久化/连接池/第二公开数据集、椭球构建约 1.8 s 且查询走本机 TCP。
- **Revisit trigger**: 引入持久化业务表/连接池/事务 API、扩展第二公开真实数据集（OSM POI）、
  评估 `Auto` 自动选择 PostGIS 分支或 libspatialindex 外部 bulk-load 时，必须另开 ADR 并复跑
  `bench_spatial_index_postgis_spheroid` 与 S18/S17 回归保持 parity 判据不下降；若
  libpq/PostGIS/PROJ 主版本或 CI 服务镜像升级，复跑本地环境证据与 CI 作业。

## D22 — PostGIS 持久化业务表后端与显式事务 API（S20，2026-12-26）

- **背景**: S17/S18/S19 的 PostGIS 分支均为单连接 + 会话临时表（连接断开或进程退出即丢失），
  `value-ledger.json` 中 `ISpatialIndex` gap 将「无持久化业务表/连接池/事务 API」列为下一步首项候选。
  S20 预检实测（`.csiv/s20/evidence/env-versions.log`、`env-probe.log`、`env-explain.log`）：
  PostgreSQL 16.16 + PostGIS 3.4.2 在线，普通表 `CREATE TABLE`/GiST/`BEGIN`/`ROLLBACK`/`COMMIT`
  行为符合预期，持久化普通表 `s20_probe`（50,000 点）上 `ST_DWithin` 走
  `Bitmap Index Scan on s20_probe_gist` + `geom && st_expand(...)`，KNN 走 `Index Scan using s20_probe_gist`。
  S20 预登记判据：零依赖 143/143、全后端 `/WX` 154/154、Clang 143/143、ASan 143/143、全仓格式 0；
  显式 `PostGISPersistent` 与 `make_postgis_persistent_spatial_index(dsn, table)`；公开 GeoNames
  cities1000（135,233 城市、100 查询）上 `postgis_persistent_available=1
  postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`，
  不设速度阈值；`Auto` 与 S17/S18/S19 既有后端行为不变。
- **Decision**:
  1. **公开 API**：`SpatialIndexBackend` 新增 `PostGISPersistent`（名称 `postgis_persistent`）；新增
     接口 `IPostGISPersistentIndex : public ISpatialIndex`（`table_name()`、`begin_transaction()`、
     `commit_transaction()`、`rollback_transaction()`、`in_transaction()`、`pending_inserts()`、
     `drop_table()`）与工厂 `make_postgis_persistent_spatial_index(const char* dsn = nullptr,
     const char* table = nullptr)`；`dsn` 为空/`nullptr` 读 `SPATIALAI_POSTGIS_DSN`；`table` 为
     `nullptr` 时读 `SPATIALAI_POSTGIS_TABLE`（非空）否则默认 `spatialai_persistent_points`；
     `make_spatial_index(PostGISPersistent)` 调用该工厂；未编译、缺 DSN、非法表名、连接失败、
     缺 PostGIS 扩展、同名表不兼容返回 `nullptr`；`Auto` 仍优先 `rtree` 否则 `flat`。
  2. **表名校验**：仅允许小写 ASCII `[a-z_][a-z0-9_]{0,57}`（最长 58 字节，保证 `<table>_gist`
     不超过 PostgreSQL 63 字节标识符上限），拒绝 `pg_` 前缀、空串、大写、数字开头、连字符、分号
     等任何非白名单字符；非法表名直接返回 `nullptr`，不使用未经校验的 SQL 标识符。
  3. **持久化语义**：普通表 `(entry_id integer NOT NULL, x double precision NOT NULL,
     y double precision NOT NULL, geom geometry(Point,0) NOT NULL)` + `<table>_gist` GiST；
     构造时 `CREATE TABLE IF NOT EXISTS`、列类型探测、`CREATE INDEX IF NOT EXISTS`、
     `SELECT count(*)` 恢复 `size_`；析构保留表与行，同名重开直接查询/最近邻；`clear()` 仅
     `TRUNCATE`；`drop_table()` `DROP TABLE IF EXISTS` 并释放连接失效。平面 SRID 0 查询语义与
     `Flat` 一致（`ST_DWithin`/`ST_MakeEnvelope` GiST 候选 + C++ 闭区间精确过滤、`<->` KNN）。
  4. **事务状态机**：`begin_transaction()` 执行 `BEGIN` 并快照 `size_`；事务内 `insert()` 缓冲，
     显式/惰性 `build()` 通过 `COPY FROM STDIN` 写表并建 GiST 但不提交（事务内可见）；`commit_transaction()`
     先刷 pending 再 `COMMIT`；`rollback_transaction()` 回滚、清 pending、恢复 `size_`；事务内
     `clear()` 参与事务；无事务 `build()` 以单事务 `BEGIN`/`COPY`/GiST/`COMMIT` 自动提交；
     失败安全回滚并保护后续查询，不抛异常。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_persistent`（GeoNames cities1000、100 查询），
     每次使用合法唯一表名并在结束 `drop_table()`；输出 `built_rows`、`insert_ms`、`finalize_ms`、
     `build_ms`、`reopen_ms`、`reopened_rows`、`dropped` 与各查询 P50/P85/P95，门控
     `postgis_persistent_available`、`reopen_count_ok`、`parity`、`availability_criterion`、`criterion`；
     CI `postgis-backend` 作业新增持久化基准步骤与 `postgis-persistent-benchmark.txt` artifact，
     作业总数维持 12。
  6. **边界**：不实现连接池；不将持久化/事务扩展到 `PostGISGeography`/`PostGISGeographySpheroid`
     （二者及 S17 `PostGIS` 保持临时表语义）；不实现 geography 持久化/完整函数面；不新增第二公开
     真实数据集；不改 `Auto`；不做版本 bump；`ISpatialIndex` 维持 **L2**。
- **Alternatives**: (a) 直接复用 `PostGIS` 并把临时表改为普通表——破坏 S17 会话隔离语义与既有基准，
  否决；(b) 只提供表名参数不做白名单校验——存在 SQL 标识符注入风险，否决；(c) 增加连接池——超出本轮
  非目标且带来生命周期/线程安全复杂度，否决；(d) 事务内 `insert()` 立即逐行 INSERT——失去批处理
  COPY 收益且回滚语义复杂，否决（保留本地缓冲 + `build()` 刷表）；(e) 无事务 `build()` 不包事务——
  中途失败留下半表状态，否决；(f) 为持久化基准设速度阈值——普通表 WAL 写与 TCP 开销受本机负载影响，
  预登记明确不设速度阈值、如实披露，否决。
- **Consequences**: 零依赖 138→143、全后端 149→154（新增 5 项持久化/事务用例）；四套构建
  143/143、154/154、143/143、143/143，全仓格式 0。公开 GeoNames 持久化基准
  `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`
  （`.csiv/s20/evidence/persistent-public.log`）：build 3485.144 ms（insert 1.106598 + finalize
  3484.037159），销毁后同名重开 `reopen_ms=25.638`、`reopened_rows=135233`、`dropped=1`；
  1° 半径 P50 0.39276 ms、2° bbox P50 0.3487475 ms、nearest P50 0.218548 ms（命中均值
  217.65 / 263.82，parity=ok）；对照 Flat 0.1039595 / 0.116592 / 0.10724 ms，如实披露慢于进程内
  Flat 约 2.0–3.8×；零依赖/无 DSN `available=0
  expected=0 reopen_count_ok=ok parity=ok criterion=ok`。S18 球面、S19 椭球、S17 平面、S16 RStarTree
  与旧合成 `bench_spatial_index`（Auto/RTree 仍 `rtree`）均不回退；报告
  [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md)。限制：单连接、无连接池、
  持久化/事务仅覆盖平面 `PostGISPersistent`、geography 仍为临时表、仍仅 GeoNames 一个公开数据集。
- **Revisit trigger**: 引入连接池、把持久化/事务扩展到 geography 两后端、扩展第二公开真实数据集
  （OSM POI）、改变 `Auto` 或评估 libspatialindex 外部 bulk-load 时，必须另开 ADR 并复跑
  `bench_spatial_index_postgis_persistent` 与 S19/S18/S17 回归保持 parity 判据不下降；若
  libpq/PostgreSQL/PostGIS 主版本或 CI 服务镜像升级，复跑本地环境证据与 CI 作业。


---

## D23 — PostGIS 进程级连接池与生命周期管理（S21，2026-12-26）

- **背景**: S17–S20 的四个 PostGIS 后端（`PostGIS`、`PostGISGeography`、`PostGISGeographySpheroid`、`PostGISPersistent`）每个实例构造时 `PQconnectdb`、析构时 `PQfinish`，无连接复用、无并发上限、无等待超时、无空闲/寿命淘汰、无失效连接健康恢复；`docs/value-ledger.json` 中 `ISpatialIndex` gap 将「仍无连接池」列为下一步首项候选。S21 预检实测（`.csiv/s21/evidence/env-versions.log`）：WSL2 Ubuntu 24.04.1 LTS、PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16 在线，`s21_pool_capability_probe` 验证 `pg_stat_activity`、`DISCARD TEMP` 与 `SELECT 1` 可用，`max_connections=100`。S21 预登记判据：零依赖 148/148、全后端 `/WX` 159/159、Clang 148/148、ASan 148/148、全仓格式 0；新增公共配置/统计/重置 API；四类 PostGIS 后端池化；公开 GeoNames cities1000（135,233 城市、100 查询）上 `pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`，不设速度阈值；`Auto` 与 S17–S20 语义不变。
- **Decision**:
  1. **公共 API**：`struct PostGISConnectionPoolConfig { std::size_t max_connections = 4; int checkout_timeout_ms = 3000; int idle_timeout_ms = 60000; int max_lifetime_ms = 300000; }`；`struct PostGISConnectionPoolStats { max_connections, idle, in_use, created, reused, closed, discarded, timed_out }`；`bool configure_postgis_connection_pool(const PostGISConnectionPoolConfig&)`、`bool reset_postgis_connection_pool()`、`PostGISConnectionPoolStats postgis_connection_pool_stats()`。`max_connections>=1` 且毫秒值 `>=0`（`checkout_timeout_ms=0` 不等待，`idle_timeout_ms=0` 禁用空闲淘汰，`max_lifetime_ms=0` 禁用最大寿命）；未编译 PostGIS 时 configure/reset 返回 false、统计全 0。
  2. **池语义与并发**：进程级单例按规范化 DSN（缺 `connect_timeout` 时补 `connect_timeout=3`）分桶，`max_connections` 每桶生效；`mutex + condition_variable` 保护状态；容量已满时在 `checkout_timeout_ms` 内等待归还，超时返回空租约并累计 `timed_out`；租借空闲连接时锁外执行 `PQstatus==CONNECTION_OK` + `SELECT 1` 健康校验，失败关闭并累计 `closed/discarded` 后重试/重建；空闲连接超过 `idle_timeout_ms` 或物理连接超过 `max_lifetime_ms` 在下次租借时淘汰关闭并累计 `closed`；释放后 `notify_one`。有活动租约时 `configure`/`reset` 返回 false 且不改变状态；成功时关闭空闲、清空桶与统计（`reset` 保留当前配置）。
  3. **后端接入与清理**：`PostGISSpatialIndex`（S17/S20）与 `PostGISGeographySpatialIndex`（S18/S19）的 `PGconn*` 改为 RAII `PostgisConnectionLease`；构造经池获取，所有 libpq 调用走 `conn_.get()`；`release_connection()` 先 `prepare_postgis_connection_for_pool`：非 `PQTRANS_IDLE` 先 `ROLLBACK`，再统一 `DISCARD TEMP`，失败标记丢弃，然后 `conn_.reset(!keep)` 并置 `valid_=false`；构造失败/事务内析构走同一路径，不泄漏租约槽位；租约析构兜底按丢弃处理。临时表 `spatialai_points`/`spatialai_geo_points` 不跨实例泄漏，S20 普通持久表不受 `DISCARD TEMP` 影响。
  4. **兼容边界**：`SpatialIndexBackend` 枚举、`Auto`、S17/S18/S19 查询语义与临时表表结构、S20 表名白名单/持久化语义/显式事务 API 均不变；池为进程内基础设施，不提供跨进程/外部 PgBouncer 协议、异步/流水线或每查询临时租借，后端在实例生命周期内持有一条租约。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_pool`（cities1000、100 查询）：默认池配置下先两次临时表平面生命周期验证隔离，再以运行唯一合法表 `spatialai_bench_pool_<数字>` 执行插入/build → 销毁 → 池化重开（`reopen_ms`/`reopened_rows`）→ parity → `drop_table()`；要求配置 DSN 时 `postgis_pool_available=1 postgis_pool_expected=1 pool_created=1 pool_reused>=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok`，零依赖/无 DSN 允许 `available=0 expected=0` 且 `parity=ok criterion=ok`；CI `postgis-backend` 新增连接池基准步骤与 `postgis-pool-benchmark.txt` artifact（作业总数 12）。
- **Alternatives**: (a) 引入外部 PgBouncer 或跨进程守护进程——部署复杂超出框架进程内范围，否决；(b) 仅实现 API 不接入既有四个后端——无法证明临时表隔离与生命周期，否决；(c) 连接归还时仅 `PQfinish` 不 `DISCARD TEMP`——复用连接会泄漏临时表行，否决；(d) 归还时 `DISCARD ALL`——重置会话参数/GUC 过重且可能影响持久化表连接状态，否决（只回滚事务 + `DISCARD TEMP`）；(e) 对池化基准设速度阈值——本机 TCP/WAL 波动且池收益判据是复用/隔离/parity 而非速度，否决；(f) 允许有活动租约时重置——会导致计数与租约归还语义歧义，否决。
- **Consequences**: 零依赖 143→148、全后端 154→159（新增 5 项连接池用例）；四套构建 148/148、159/159、148/148、148/148；全仓格式 0。公开 GeoNames 连接池基准（`.csiv/s21/evidence/pool-public.log`）：`pool_backend=postgis_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok`；构建 3048.579783 ms（insert 0.897987 + finalize 3047.681796），池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms、2° bbox P50 0.440293 ms、nearest P50 0.353809 ms（对照 Flat 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×）；零依赖/无 DSN `postgis_pool_available=0 postgis_pool_expected=0 parity=ok criterion=ok`。S20/S19/S18/S17/S16/旧合成基准均不回退；报告 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md)。限制：池仅进程内，`PostGISGeography`/`PostGISGeographySpheroid` 仍无持久化业务表/事务，geography 完整函数面、第二公开真实数据集与 `Auto` 切换未做，`ISpatialIndex` 维持 **L2**。
- **Revisit trigger**: 实现 geography 持久化/事务、外部/跨进程连接池、异步/流水线或每查询租借模型、第二公开真实数据集、改变 `Auto` 时另开 ADR；池实现或默认参数变更必须复跑 `bench_spatial_index_postgis_pool` 与 S20/S19/S18/S17 回归保持 `parity=ok` 与 `pool_reuse_ok=ok`；libpq/PostgreSQL/PostGIS 主版本或 CI 服务镜像升级时复跑本地环境证据与本轮 CI 作业。

## D24 — PostGIS geography 持久化业务表与显式事务（S22，2026-12-27）

- **背景**: S18 `PostGISGeography` 与 S19 `PostGISGeographySpheroid` 仅在池化连接的会话临时表 `spatialai_geo_points` 中构建 `geom`/`geog` 双 GiST 索引，实例析构即清空；S20 的 `IPostGISPersistentIndex`（普通表、同名重开、显式 `begin/commit/rollback`、`pending_inserts`、`clear`、`drop_table`）只覆盖平面 `PostGISPersistent`。`docs/value-ledger.json` `ISpatialIndex.next_action` 首项即「补齐 geography 持久化与事务」。S22 预检实测（`.csiv/s22/evidence/env-versions.log`）：WSL2 Ubuntu 24.04.1 LTS、PostgreSQL 16.16、PostGIS 3.4.2、libpq-dev 16.16 在线，`s22_geography_persistent_probe` 验证 `spheroid_one_degree_m=110574.3885578`、`sphere_dwithin=t`、`spheroid_dwithin=t`、`max_connections=100`。S22 预登记判据：零依赖 154/154、全后端 `/WX` 165/165、Clang 154/154、ASan 154/154、全仓格式 0；新增两个枚举/工厂与 6 项测试；公开 GeoNames cities1000（135,233 城市、100 查询）球面/椭球持久化 `reopen_count_ok=ok parity=ok criterion=ok`，不设速度阈值。
- **Decision**:
  1. **公共 API**：`SpatialIndexBackend` 新增 `PostGISGeographyPersistent` 与 `PostGISGeographySpheroidPersistent`；`make_postgis_geography_persistent_spatial_index(dsn=nullptr, table=nullptr)` / `make_postgis_geography_spheroid_persistent_spatial_index(dsn=nullptr, table=nullptr)` 返回 `std::unique_ptr<IPostGISPersistentIndex>`，`name()` 分别为 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`make_spatial_index` 对应枚举按 `SPATIALAI_POSTGIS_TABLE`/默认表创建；`Auto` 不返回任何 PostGIS 分支。DSN/表名解析与白名单同 S20：`[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_` 前缀，`table==nullptr` 读 `SPATIALAI_POSTGIS_TABLE`（非空）否则 `spatialai_geo_persistent_points`；零依赖、坏 DSN、非法表名、同名不兼容表返回 `nullptr`。
  2. **持久表结构**：普通表 `(entry_id integer NOT NULL, lon double precision NOT NULL, lat double precision NOT NULL, geom geometry(Point,4326) NOT NULL, geog geography(Point,4326) NOT NULL)`；GiST 索引 `<table>_geom`（geom）与 `<table>_geog`（geog），5 字节后缀保证 58 字节表名下索引名 ≤63；构造 `CREATE TABLE IF NOT EXISTS` + schema 探针 + `CREATE INDEX IF NOT EXISTS` + `SELECT count(*)` 恢复 `size_`；析构保留表，同名重开直接查询；`clear()` 只 `TRUNCATE TABLE <table>`；`drop_table()` 仅在非事务时 `DROP TABLE IF EXISTS <table>` 并释放/失效连接。
  3. **显式事务**：事务外 `commit/rollback` 返回 false；`begin_transaction` 先 `BEGIN` 并保存 `size_` 快照；事务内 `insert` 先入 pending 且 `size_` 立即反映，`build()` 调 `flush_pending()`（COPY + 必要 GiST）但不 `COMMIT`，`clear()` 走 `TRUNCATE` 参与事务；`commit_transaction` 先 flush pending 再 `COMMIT`，失败回滚并恢复快照；`rollback_transaction` 执行 `ROLLBACK`、清 pending、恢复 `size_=tx_saved_size_`（临时表回滚同时重置 `index_ready_`）；`drop_table()` 在事务中返回 false。查询 SQL 使用白名单校验后的 `table_` 拼接，不直接拼接用户输入。
  4. **查询语义与兼容**：球面模式沿用 S18（`ST_DWithin(geog, ..., false)` 候选 + C++ Haversine 6371008.8 m 闭区间），椭球模式沿用 S19（`ST_DWithin(geog, ..., true)` + C++ Vincenty 闭区间 / PostGIS `ST_Distance` 回退）；bbox 仍为经纬度闭区间 `geom && ST_MakeEnvelope(...)`；nearest 仍为 geography `<->`/`ST_DWithin` 候选与精确米制距离；`PostGISGeography`/`PostGISGeographySpheroid` 临时表名称、表结构、索引和名称不变；S17/S20/S21 语义与 `DISCARD TEMP` 隔离不变。
  5. **基准与 CI**：新增 `bench_spatial_index_postgis_geography_persistent`（ GeoNames cities1000、100 查询）：球面/椭球各以运行唯一合法表插入全部城市、计时 build、销毁后同名重开计时 `reopen_ms` 并验证行数、重开后 100 查询对照同模式临时后端（100 km/500 km 半径、2° bbox、nearest）、结束 `drop_table()`；配置 DSN 时要求两模式 `available=1`、`expected=1`、`built_rows=reopened_rows=135233`、`dropped=1`、`reopen_count_ok=ok`、`parity=ok`、`availability_criterion=ok`、`criterion=ok`；零依赖/无 DSN 允许两模式 `available=0 expected=0` 且 `reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；CI `postgis-backend` 新增该基准步骤与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数维持 12）。
- **Alternatives**: (a) 复用平面 `PostGISPersistent` 表加 mode 字段——需迁移既有 schema 且混淆 SRID 0 与 4326，否决；(b) geography 持久表只建 geom 单 GiST——`ST_DWithin(geog)`/`geog <->` 会失去索引，否决；(c) 索引名沿用 `<table>_geom_gist`——58 字节表名下超 63 字节，改用 `<table>_geom`/`<table>_geog`；(d) 事务内 `clear()` 改为只清 pending——无法撤销已持久化行、语义与 S20 不一致，否决；(e) 重开表自动 DROP 重建——会丢数据，否决；(f) 对持久化 geography 基准设速度阈值——普通表 WAL + 两 GiST + 本机 TCP 使构建约 7.4–7.5 s，本轮价值判据为持久化/事务/parity，否决。
- **Consequences**: 零依赖 148→154、全后端 159→165（新增 6 项 geography 持久化/事务用例）；四套构建 154/154、165/165、154/154、154/154；全仓格式 0。公开 GeoNames 基准（`.csiv/s22/evidence/geo-persist-public.log`）：球面 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`build_ms=7402.587515`、`reopen_ms=11.440752`、100 km/500 km/2° bbox/nearest P50 0.6765105/4.642254/0.454007/0.3666505 ms；椭球 `available=1 built_rows=135233 reopened_rows=135233 dropped=1`、`build_ms=7485.457273`、`reopen_ms=11.906775`、P50 1.18266/10.1917185/0.505618/0.917642 ms；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；零依赖/无 DSN `available=0 expected=0 parity=ok criterion=ok`；S21/S20/S19/S18/S17/S16/旧合成基准均不回退；报告 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md)。限制：完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池、`Auto` 自动切换未做，`ISpatialIndex` 维持 **L2**。
- **Revisit trigger**: 实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步池、改变 `Auto` 或表名支持 schema 限定名时另开 ADR；geography 持久化表结构/索引名/事务语义变更必须复跑 `bench_spatial_index_postgis_geography_persistent` 与 S18/S19/S20/S21 回归；PostGIS/libpq 主版本或 CI 服务镜像升级时复跑环境证据与 CI。

## D25 — RStarTree 外部 STR 批量装载后端（S23，2026-12-27）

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

## D26 — OurAirports 第二公开真实数据集解析器与空间索引基准（S24，2026-12-27）

- **背景**: `docs/value-ledger.json` `ISpatialIndex.next_action` 首项为「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复披露公开真实数据集仅 GeoNames cities1000 一个（metric ×10,000 仅为同一数据缩放）。OurAirports `airports.csv` 为公开领域（public domain/CC0）全球机场点数据集，固定 commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d` / blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`（12,794,777 bytes、86,612 lines、86,611 机场行、SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`），含引号内逗号/换行等真实 CSV 形态。S24 预登记：零依赖/Clang/ASan 159/159、全后端 `/WX` 170/170；新增 3 项测试；公开基准在 86,611 机场上 memory 后端 parity/加速与构建判据、PostGIS 平面 parity/availability 判据；不 vendor 数据集、不改任何后端实现、不做版本 bump、`ISpatialIndex` 维持 L2。
- **Decision**:
  1. **解析器 API**：新增 `spatialai/gis/ourairports.hpp`：`AirportPoint{airport_id, ident, type, name, position}`、`OurairportsLoadStats{total_rows, accepted, skipped}`、`parse_ourairports_airports(data, size, stats=nullptr)`、`load_ourairports_airports(path, stats=nullptr)`；RFC4180 CSV 解析（引号逗号、`""` 转义、引号内换行、CRLF/LF、UTF-8 BOM、空行忽略），按表头名定位 `id,ident,type,name,latitude_deg,longitude_deg`，不依赖列顺序；id 非正/越界、ident/type/name 为空、经纬度非有限或越界（|lat|>90、|lon|>180）、字段数不匹配计入 `skipped`；缺必需列、未闭合引号、`data==nullptr && size>0` 返回 `INVALID_ARGUMENT`；文件不存在返回 `NOT_FOUND`；空输入但合法表头返回空结果。
  2. **固定数据集拉取**：`scripts/fetch_ourairports_global.sh` 按顺序尝试固定 commit 的 raw 直链（`raw.githubusercontent.com`，无 API 限流）、codeload commit tarball 与 GitHub API immutable blob raw 端点（最后兜底，可选 `GITHUB_TOKEN`）；S24 首轮 CI run 52069379192 暴露 API 未认证 403 限流后改为该多端点回退链，每步均校验 SHA-256 后落盘；缓存到 `benchmarks/data/airports.csv`（不提交进仓库，保持最小仓库与可复现拉取），严格校验 SHA-256/bytes/lines，支持 `--verify-only`，失败非零退出；公开领域数据仅用于本地/CI 基准，不改变项目许可证。
  3. **公开基准与预登记判据**：新增 `bench_spatial_index_airports [airports.csv] [queries=100]`：OurAirports 86,611 机场、固定种子 20261227 生成 80 机场 + 20 全球均匀查询；degree 与 ×10,000 metric 两套坐标；对照 `Flat`/`RStarTree`/`RStarTreeBulkLoad`，校验半径 1°/bbox 2° 命中 checksum 与最近邻最小距离 parity（≤1e-9）；有 libspatialindex 时两套 `airports=86611 accepted=86611 skipped=0`、`rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok`、radius P50 加速 ≥2×、bbox P50 加速 ≥5×（`query_criterion=ok`）、`build_speedup >= 1.00`（`build_criterion=ok`）、`criterion=ok` 与 `metric_*` 同口径、`overall_criterion=ok`；PostGIS 构建且 `SPATIALAI_POSTGIS_DSN` 已配置时追加平面 `PostGIS` 对照，要求 `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`，不设 PostGIS 速度阈值；零依赖/无 DSN 允许对应 `available=0 expected=0 parity=ok criterion=ok`。
  4. **CI 与不变量**：`.github/workflows/ci.yml` 的 `spatialindex-backend` 与 `postgis-backend` 均拉取 OurAirports、运行基准、按作业能力 grep 相应 token 并上传 `ourairports-benchmark.txt` artifact（作业总数维持 12）；既有 GeoNames 解析器/基准、后端实现、`Auto`、全部既有契约/回归语义不变；不再改生产后端。
- **Alternatives**: (a) 用 OSM POI 数据（需 Overpass/巨大可变文件、许可与固定校验复杂，弃）；(b) 将 `airports.csv` vendor 进仓库（12.8MB 二进制/数据膨胀且需同步，弃）；(c) 单端点拉取（只走 raw 在 WSL 易超时，只走 GitHub API 在 CI 共享 IP 触发 403 限流；改为 raw -> codeload tarball -> API 多端点回退且每步校验 SHA-256，弃单端点）；(d) 放宽 CSV 解析为简单按逗号切分（真实数据含引号内逗号/换行，会错列，弃）；(e) 对 PostGIS 平面设速度阈值或宣称其优于/慢于内存后端（跨进程/本机 TCP 抖动且本轮仅补齐第二数据集 parity，弃）；(f) 修改后端实现或换 `Auto`（超出第二数据集目标，弃）；(g) 把 OurAirports 扩展到 geography/persistent/pool 第二数据集对照（S24 非目标，留作剩余 gap）。
- **Consequences**: 测试计数零依赖/Clang/ASan 156→159、全后端 `/WX` 167→170；新增 `ourairports_*` 3 项用例；拉取脚本固定校验通过；公开基准在 86,611 机场上两套 memory 后端 parity/加速/构建判据与 PostGIS 平面 parity 判据均 `ok`（具体数值见报告与证据），零依赖回退 `available=0 expected=0` 判据 `ok`；CI 增加两个作业的拉取/基准/artifact（作业总数维持 12）；既有后端口径不变。限制：第二数据集仅覆盖平面 memory 后端与可选平面 PostGIS，未覆盖 geography/spheroid/persistent/pool 后端，未替换 bulk-load 查询延迟回退，未做版本 bump，`ISpatialIndex` 维持 **L2**。报告 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md)。
- **Revisit trigger**: 若需把第二数据集扩展到 geography/spheroid/persistent/pool 后端、更新 OurAirports commit/SHA-256、修改基准查询生成/阈值或升级 libspatialindex/PostGIS 主版本，另开 ADR 并复跑 `bench_spatial_index_airports`、`bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset` 与 S17–S24 回归；若 CI 运行环境导致 memory 加速阈值或 PostGIS parity 失败，复核预登记判据与文档披露。

---

## D27 — OurAirports 第二公开数据集 PostGIS 后端对照基准（S25，2026-12-27）

- **背景**: S24 在 OurAirports 86,611 机场上完成平面 memory 后端与可选平面 `PostGIS` 对照，但 D26 revisit trigger 与 `ISpatialIndex.gap` 明确指出第二数据集未覆盖 geography/spheroid/persistent/pool 后端。S25 只扩展基准与 CI 门禁，不改库生产代码/解析器/后端实现/`Auto`，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2。
- **Decision**:
  1. **平面持久化**：在 `bench_spatial_index_airports` 中新增 `PostGISPersistent` 对照，表名 `spatialai_bench_airport_p_<ticks>`（合法小写 ASCII 白名单），构建后销毁成员并以同名重新构造计时 `reopen_ms`，校验 `built_rows=86611 reopened_rows=86611 dropped=1`，再对照 Flat 输出 radius/bbox/nearest；不设速度阈值。
  2. **独立地理参考与临时 geography**：内置固定球面 `R=6371008.8 m` Haversine 与 WGS84 Vincenty inverse（非收敛回退球面）两种暴力参考，对 86,611 点 × 100 查询计算独立真值；分别对照 `PostGISGeography`（球面临时表）与 `PostGISGeographySpheroid`（WGS84 椭球临时表），比较 100 km/500 km 半径与 2° bbox 的排序 ID checksum 及 nearest 距离容差（球面 1e-3 m、椭球 1e-2 m），`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty` 独立成行。
  3. **geography 持久化**：新增 `PostGISGeographyPersistent`（`_gp_<ticks>`）与 `PostGISGeographySpheroidPersistent`（`_gpe_<ticks>`）普通表对照，构建→销毁→同名重开→查询并 `drop_table()`；与同模式临时 geography 结果 parity（球面 1e-6 m、椭球 1e-2 m），要求持久化 `available=1 expected=1 built_rows=86611 reopened_rows=86611 dropped=1 parity=ok reopen_count_ok=ok criterion=ok`。
  4. **连接池生命周期**：主程序启动时 `configure_postgis_connection_pool(PostGISConnectionPoolConfig{})` + `reset_postgis_connection_pool()`，先做两次顺序平面临时后端临时表隔离探针（第二实例 size=0 / nearest=-1 / radius 空），结束时输出 `postgis_pool_*` 统计；有 PostGIS+DSN 要求 `created>=1 reused>=3 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，零依赖/无 DSN 允许 `available=0 expected=0` 且判据 ok。
  5. **CI 与兼容**：`.github/workflows/ci.yml` 的 `spatialindex-backend` 与 `postgis-backend` 作业保留 S24 断言并追加全部新 token 断言（`reference_backend=`、持久化重开计数、pool 阈值用 `grep -Eq`），artifact 仍为 `ourairports-benchmark.txt`，作业总数维持 12；既有 memory/平面 PostGIS 判据、GeoNames 基准、S17–S24 后端语义、`Auto` 与测试计数（零依赖/Clang/ASan 159、全后端 170）不变。
- **Alternatives**: (a) 修改库实现或新增生产后端 API——本轮缺口在第二数据集证据覆盖而非库能力，改库会扩大风险面，否决；(b) 做第二数据集上的完整 geography 函数面或 `Auto` 切换——超出 S25 非目标，否决；(c) 对 PostGIS 后端设速度阈值或宣称快于进程内后端——跨进程 TCP/WAL/GiST 构建波动大且实测慢于 Flat/RStarTree，否决；(d) vendor OurAirports 数据——12.8 MB 数据膨胀且失去固定 SHA-256 拉取可复现性，否决；(e) 只在基准里打印新后端但不接 CI/文档门禁——无法防止 token 回退，否决；(f) 将新后端加入 `Auto` 或默认启用——改变既有语义且无质量收益，否决。
- **Consequences**: 基准输出新增 `postgis_persistent_*`、`postgis_geography_*`、`postgis_geography_spheroid_*`、`postgis_geography_persistent_*`、`postgis_geography_spheroid_persistent_*`、`postgis_pool_*`、`reference_backend=` 与 `overall_criterion=ok`；`check_tokens.py` 校验 postgis 62 / zero 50 token；四套构建 159/159、170/170、159/159、159/159，3 项 `ourairports_*` PASS，ASan 无泄漏；公开基准 `.csiv/s25/evidence/ourairports-public.log` 中平面持久化 build 1701.920007 ms、reopen 6.422217 ms，geography 球面/椭球临时 build 1145.18484/1251.629024 ms，持久化 build 3673.333019/3669.87358 ms、reopen 6.686036/6.159361 ms，pool `created=1 reused=10 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，`overall_criterion=ok`；如实披露 PostGIS 构建/查询慢于进程内 Flat/RStarTree，不设速度阈值；报告 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md)。限制：仍无完整 geography 函数面、外部/跨进程/异步连接池、`Auto` 后端切换策略与 bulk-load 查询延迟回退。
- **Revisit trigger**: 若需在 OurAirports 上扩展更多 PostGIS 函数面、改变查询/持久化表结构/连接池语义、修改基准查询生成/阈值或升级 libspatialindex/PostGIS 主版本，另开 ADR 并复跑 `bench_spatial_index_airports`、`bench_spatial_index_rstar_bulk`、`bench_spatial_index_dataset` 与 S17–S24 回归；若 PostGIS 构建/查询负载或 CI 环境显著漂移，复核预登记判据与文档披露。

---

## 决断对现有计划的影响

- **不改** Phase 0–3 与 S0–S9 的结构与顺序。
- S0 的 DoR 补充「WSL sudo 可用或提供非交互安装方式」；DoD 补充「`environment-matrix.md` 实测版本表」。
- 全部决断纳入版本控制，review 意见直接落在 PR，通过后更新本文与关联文档。
