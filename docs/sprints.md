# SpatialAI Sprints — 可执行迭代计划

> 配套 [roadmap.md](roadmap.md)（方向）与 [testing-system.md](testing-system.md)（快环质量）。
> 本文把 roadmap 的慢环目标拆成快环可执行的迭代，并定义节奏、角色与门禁。
> 原则：**小批量、WIP 上限、DoR/DoD 明确、每次复盘必须指名改变一个 Θ（策略参数）**。

## 1. 迭代参数（Defaults）

| 参数 | 默认值 | 依据 |
|---|---|---|
| Sprint 长度 | 2 周 | 快环周期，与慢环季度差 2–3 个数量级 |
| WIP 上限 | 每人 ≤2 项进行中 | W=L/λ，限 L 控循环时间 |
| 批量上限 | 每 sprint 接入 ≤1 个真实后端 | 降增益，避免 F3 大批量回滚 |
| DoR（进入判据） | 任务有可测验收标准（Given/When/Then 可执行）+ 依赖已就绪 | 理论 §5.2 可测性判据 |
| DoD（完成判据） | 代码 + 测试 + 三级文档注释 + CI 绿 + 基准对照（若涉及后端） | 快环 DoD + 慢环价值判据 |
| 回流要求 | 每个 sprint 结束指名改变一个 Θ 或阈值（无变化即判伪闭环） | A3 闭合性 |

## 2. 三节奏表（理论 §11.2 本地化）

| 节奏 | 归属 | 动作 |
|---|---|---|
| 周 | 快环 | WIP/批量检查；阻塞与依赖清单更新；门禁豁免记录复盘；缺陷按接缝归因；health 看板更新（H、p、cΔ）；待澄清项清零 |
| 迭代（2 周） | 交界 | 验收判据可执行性抽查；价值判据登记完整性检查；小信号试验（基准对照）结论入库并写明改变了哪个 Θ；接缝清单瘦身；下传/上传耦合对账 |
| 季度 | 慢环 | 设定点重标定（Phase 目标回顾、判据达标强制判定）；阈值整定（quality_gates.json）；口径版本发布；滞后分布测绘；成熟度三问自评 |

## 3. 角色职责（框架项目精简版）

- **慢环主导（架构/技术负责人）**：为每个接缝登记可证伪价值判据与验证期限；保护阶段冻结窗口；
  消费基准对照结果产出重排决策并说明改变了哪个 Θ；执行沉没成本反问。
- **快环主导（开发/维护者）**：以可测性为接入判据；维护小批量与 WIP；提供上行原始信号
  （构建耗时、失败率、基准数据，不修饰）；保证可选依赖可回滚；缺陷按接缝归因。
- **接口角色（PMO/文档维护）**：维护版本矩阵与口径词典；主持澄清、管理待澄清项；记录门禁豁免；
  组织复盘并跟踪 Θ 修订落地（最常见缺失点）。

## 4. Sprint 清单

> 说明：S0 是快速通道（2 周），S1–S8 对应 roadmap Phase 1–3，S9 起进入 Phase 4 backlog 缺口补齐（G4）。每个 sprint 列出
> 目标 / DoR / 任务 / DoD / 退出时的 Θ 修订。任务粒度以「可在一个迭代内完成」为准。

### S0 — 环境与复现地基（2 周，Phase 0）
- **目标**：把「本机跑通」变成「任何人按矩阵可复现」。
- **DoR**：WSL 可用；有可安装的 Ceres/GTSAM 版本候选；**WSL sudo 可用或提供非交互安装方式**
  （见 [decisions.md](decisions.md) D1：本机 `sudo -n` 不可用，需交互密码）。
- **任务**（状态更新 2026-12-22，S0 已全部完成）
  1. ✅ 编写 `docs/environment-matrix.md`：OS/编译器/依赖版本锁定表、安装命令、验证命令、坑表
     —— 已按本机实测（Ubuntu 24.04 / Ceres 2.2.0 / GTSAM 4.2.0 / Eigen 3.4.0 / Boost 1.83.0）完成。
  2. ✅ WSL Ubuntu 上装 Ceres/GTSAM（经 root 通道免 sudo 密码），37 项测试在真库下全绿；
     另发现并解决三个 Debian 打包坑（CppUnitLite / TBB 开发头 / metis 符号链接，见矩阵 §6）。
  3. ✅ 真实库下编译 `pose_graph_backends.cpp`，实测 `make_pose_graph_solver()->name()` 返回
     **gtsam**，证实后端优先级（不再只用桩头文件）。
  4. ✅ 默认零依赖构建回归验证（37 测试 + /WX + demo）。
- **DoD**：矩阵文档可复现 ✅；真实库 smoke test 通过 ✅；默认构建不受影响 ✅。**S0 退出**。
- **Θ 修订执行记录**：修复了 GCC `-Woverloaded-virtual` 告警（`tests/test_embodied.cpp` 加 `using`），
  确立「适配层派生类必须用 `using` 暴露基类重载」为 VLA 后端实现的编码约定。
- **Θ 修订**：确立「依赖版本锁定」为强制 DoR 项（新依赖接入必须先写版本矩阵）。

### S1 — Ceres 后端可复现接入（2 周，Phase 1）
- **目标**：让 `SPATIALAI_WITH_CERES=ON` 在真实 Ceres 下可选启用并通过测试。
- **DoR**：S0 完成 ✅；Ceres 版本锁定 2.2.0 ✅（见 [environment-matrix.md](environment-matrix.md) §2）。
- **任务**（状态更新 2026-12-22，S1 已全部完成）
  1. ✅ 新增 `PoseGraphBackend` 显式请求与 `make_pose_graph_solver(Ceres)` 工厂；
     `pose_graph_backends.cpp` 适配 Ceres 2.x `QuaternionManifold`（兼容 1.x Parameterization），
     修复 Hamilton 四元数旋转实现的索引错误；显式后端未编译返回 nullptr。
  2. ✅ Ceres 小位姿图收敛测试（`tests/test_slam.cpp`）：4 节点带旋转链，残差降至 <25%，
     末端平移误差 <0.05；默认零依赖构建把该后端报告为 unavailable 而非失败。
  3. ✅ 新增 `bench_pose_graph` 对照基准（P50/P85/P95 误差与延迟）；CI 增加非阻断
     `ceres-backend` job，跑真库测试、health gates 与基准并上传证据。
  4. ✅ 更新 `docs/build.md` Ceres 章节、`CMakePresets.json` 的 `ceres` preset、
     `docs/environment-matrix.md` 坑表与 S1 实测数据；补 `PoseGraphSolver` 接缝三级中英注释。
- **DoD**：真实 Ceres 39 项测试全绿 ✅；`quality_metrics.py --gates` verdict=pass ✅；
  默认零依赖构建 39 项测试 + demo 全绿 ✅；双后端共存构建全绿 ✅；文档齐备 ✅。**S1 退出**。
- **Θ 修订执行记录**：S1 把「至少一个对照基准」纳入后端接入 DoD，并新增
  `benchmarks/bench_pose_graph.cpp`；实测 Ceres P50 残差 0.00465 vs 松弛 0.00617
  （比值 0.75，误差下降约 25%），但延迟 P50 0.104 ms vs 0.072 ms（约 1.43×）。
  该数据证明「精度收益有代价」，不得只报误差不报延迟。
- **Θ 修订**：后端接入的 DoD 增加「至少一个对照基准」条目（生效）。

### S2 — GTSAM 后端与双后端选择（2 周，Phase 1）
- **目标**：GTSAM 因子图后端可选启用；GTSAM/Ceres 共存时选择策略可测。
- **DoR**：S1 完成 ✅；GTSAM 版本锁定 4.2.0 ✅（见 [environment-matrix.md](environment-matrix.md) §2）。
- **任务**（状态更新 2026-12-22，S2 已全部完成）
  1. ✅ 新增 `gtsam` preset 并以 `-DSPATIALAI_WARNINGS_AS_ERRORS=ON` 独立构建 GTSAM-only，
     暴露并修复 `-Werror=unused-function`（`array_from_quat` 仅 Ceres 使用）。
  2. ✅ 修正 GTSAM 适配层两处契约偏差：因子图键统一为**向量索引**（与 `edge.from/to` 一致，
     `PoseGraphNode::id` 仅作元数据），固定节点用 `Constrained` 先验锚定后**按原值恢复**
     （`Constrained` 是 `mu=1000` 的强先验而非硬约束，单独使用会让固定节点漂移）。
  3. ✅ 新增测试（39 → 42）：`gtsam_pose_graph_converges_on_small_chain`、
     `pose_graph_auto_backend_priority`（单 Ceres / 单 GTSAM / 双后端 / 零依赖四种宏路径）、
     `pose_graph_solver_contract_all_backends`（空图、负迭代、越界边、固定节点、非连续 id）。
  4. ✅ `bench_pose_graph` 纳入 `gtsam` 对照并输出独立误差比；CI 增加非阻断
     `gtsam-backend` job（含 Debian 包 workaround）；坑表与实测写入
     [environment-matrix.md](environment-matrix.md) §9。
- **DoD**：GTSAM-only 42 项测试 + `/WX` 通过 ✅；双后端共存 42 项测试通过 ✅；
  Auto 优先级有测试锁定 ✅；默认零依赖 42 项测试 + demo 全绿 ✅；文档齐备 ✅。**S2 退出**。
- **Θ 修订执行记录**：S2 实测双后端共存时 `Auto` 选 `gtsam`、显式请求 `Ceres` 仍可用；
  同一 4 节点回环图上三者 P50 残差：松弛 `0.00617329`、Ceres `0.00464554`、GTSAM `0.00464555`
  （两真后端比值均约 `0.7525`，最优解一致），但 P50 延迟 GTSAM `0.364 ms` ≫ Ceres `0.071 ms`
  ＞松弛 `0.034 ms`。因此「GTSAM 优先」是面向因子图扩展的**默认策略**，不是延迟优势结论；
  基准仍须同时报告误差与延迟，公开数据集对照（g2o/KITTI 子集）继续挂在 Phase 1。
- **Θ 修订**：确立「自动工厂 `GTSAM > Ceres > nullptr`（回退松弛）」为默认策略参数
  （见 [decisions.md](decisions.md) D4）；显式工厂保留全部已编译后端用于 A/B 与回滚。

### S3 — ISpatialIndex R-tree 实现（2 周，Phase 1）
- **目标**：`ISpatialIndex` 有一个真实 R-tree 后端（可选），10⁵ 点查询快于暴力遍历。
- **DoR**：S2 完成 ✅；选定 R-tree 依赖 `libspatialindex-dev 1.9.3-3build1` 并锁版本
  （见 [environment-matrix.md](environment-matrix.md) §2）。
- **任务**（状态更新 2026-12-22，S3 已全部完成）
  1. ✅ 新增 `SpatialIndexBackend`（Auto/Flat/RTree）与 `make_spatial_index()` 工厂；
     `spatial_index_backends.cpp` 以 libspatialindex 内存存储管理器实现 R-tree 适配，
     调用方 id/坐标放 payload（支持重复/负/非连续 id），范围查询先按 ULP 扩框取候选再精确过滤，
     保证与扁平实现的闭区间语义一致；负半径与倒置包围盒契约同步修正。
  2. ✅ 新增 `spatialindex` preset 与非阻断 CI job（含真库测试、health gates、基准证据上传）；
     默认零依赖构建仍为 flat/C++17 单工具链。
  3. ✅ 测试 42 → 45：`spatial_index_backend_selection`（Auto/显式后端与不可用回退）、
     `spatial_index_contract_all_backends`（空/负半径/倒置盒/重复 id/负 id/清空复用）、
     `spatial_index_backends_match_reference`（约 200+ 点两档半径/包围盒/最近邻与 flat 全量对比）。
  4. ✅ 新增 `bench_spatial_index`：固定种子 10⁵ 点 + 200 查询，两档选择率 + 最近邻；
     先校验两后端结果 parity，再成对报告插入耗时与 P50/P85/P95 查询延迟。
- **DoD**：对照数据入库 ✅；mock 注入测试与跨后端契约测试通过 ✅；默认零依赖构建 45 项全绿 ✅；
  真库构建 45 项 + `/WX` 通过 ✅；文档与三级注释齐备 ✅。**S3 退出**。
- **Θ 修订执行记录**：S3 实测 10⁵ 均匀点（1 km × 1 km）上 R-tree 对选择率敏感：
  紧半径（均 7.7 命中）P50 0.0218 ms vs 扁平 0.0890 ms（**4.08×**）；
  紧包围盒（9.7 命中）0.0252 vs 0.3459 ms（**13.75×**）；
  中包围盒（239.6 命中）0.0944 vs 0.3949 ms（**4.18×**）；
  中半径（188.9 命中）0.0930 vs 0.0922 ms（**0.99×，持平**）；
  最近邻 0.0633 vs 0.0917 ms（**1.45×**）。代价是逐点插入构建 **5925 ms vs 2.99 ms**
  （约 2000×，59 µs/点）。结论：R-tree 的收益集中在**高选择性范围查询**，
  宽半径/最近邻在此规模与均匀分布下仅持平或小幅占优，且必须与构建开销成对报告。
- **Θ 修订**：把「索引基准数据集」纳入接缝 L1 判据——固定 10⁵ 点固定种子、
  至少两档选择率（紧/中）+ 最近邻 + 插入构建耗时，且必须 parity 校验；只报有利选择率视为伪闭环。

### S4 — 3DGS/NeRF 桥接与批量查询（2–3 周，Phase 2）
- **目标**：`RadianceField` 有真实后端样例；`query_batch` 有性能基准。
- **DoR**：S3 完成 ✅；选定小型 NeRF 或 3DGS 数据源与基准场景——采用标准 INRIA 3DGS
  `point_cloud.ply` 布局的确定性 72 高斯小场景（`tests/data/mini_scene_3dgs.ply`，
  由 `scripts/make_3dgs_fixture.py` 生成），无需新增第三方依赖 ✅。
- **任务**（状态更新 2026-12-23，S4 已全部完成）
  1. ✅ `GaussianSplatRadianceField` 真实数据加载：新增零依赖 PLY 读取器
     `load_gaussian_splat_ply` / `parse_gaussian_splat_ply`（binary little-endian + ascii，
     按属性名解析、跳过未知 float 属性，按 3DGS 约定反演 SH/opacity/scale/quaternion→协方差）；
     错误码区分 NOT_FOUND / INVALID_ARGUMENT / UNIMPLEMENTED / OUT_OF_RANGE。
  2. ✅ `query_batch` 基准：新增 `bench_radiance_field`，固定 16 384 采样点 × 72 高斯、7 轮交错计时，
     对照「旧逐点重算协方差逆 / 标量 query / 批量 query_batch」，输出 P50/P85/P95 与 parity。
  3. ✅ 小场景查询/渲染对照：64×48 针孔体渲染，96 samples/ray 参考图 vs 12 samples/ray 快速图，
     输出覆盖率、平均亮度、PSNR/MAE 与耗时，作为辐射场接缝的渲染质量基线。
  4. ✅ 四级路径测试（45 → 51）：新增 `tests/test_radiance.cpp` 6 个用例（正常加载/精确转换、
     批量-标量-基类三方一致、空/null/零不透明度/奇异协方差/6σ 边界、畸形 PLY 异常、性能守卫）；
     补齐 `RadianceField` 接缝中英三级注释；CI 新增 `radiance-field` 作业。
- **DoD**：真实 PLY 数据查询跑通（72 高斯加载 + 查询 + 渲染）✅；基准报告入库
  [s4-radiance-field-report.md](s4-radiance-field-report.md) ✅；四级路径测试齐备 ✅；
  默认零依赖构建 51 项测试全绿 + `/WX` + `H=1.0 verdict=pass` ✅。
- **Θ 修订执行记录**：S4 实测 16 384 点 × 72 高斯（P50）：旧逐点路径 `24.40 ms`、
  标量 API `4.47 ms`、批量 API `4.47 ms`；即「缓存精度矩阵 + 6σ 截断」相对旧路径约 **5.45×**，
  而 `query_batch` 相对标量 `query` 为 **0.999×（持平）**——收益来自求值核而非批量接口本身，
  因此基准必须三条曲线同时报告，不得把 5.45× 写成「批量加速」。渲染对照：12 vs 96 samples/ray
  覆盖率同为 0.747，PSNR `18.99 dB`、MAE `0.0731`，耗时 `9.33 ms vs 80.76 ms`（约 8.65×）。
- **Θ 修订**：把「渲染质量对照（固定场景/相机，同时报告 PSNR、MAE、覆盖率、耗时，至少两档
  采样配置）」确立为辐射场接缝的慢环价值判据；基准必须同时报告旧路径/标量/批量与 parity
  （见 [decisions.md](decisions.md) D6）。**未满足项**：公开 3DGS 数据集对照，Phase 2 继续跟踪。

### S5 — GenerationResult 结构化 latent（2 周，Phase 2）
- **目标**：TRELLIS 风格结构化 latent 能被 `GenerationResult` 表达并有可消费样例。
- **DoR**：S4 完成 ✅；确认序列化格式与下游消费方式——以 [decisions.md](decisions.md) D7
  锁定 SLAT 兼容子集（自包含小端二进制 payload + 确定性十六进制 JSON 双形态）✅。
- **任务**（状态更新 2026-12-23，S5 已全部完成）
  1. ✅ 新增 `StructuredLatent` 与零依赖编解码（`modules/generation/src/structured_latent.cpp`）：
     二进制 v1（显式小端、IEEE754 位精确）与确定性紧凑 JSON（16 位十六进制位模式），
     校验 magic/version/维度/长度/尾随字节，区分 INVALID_ARGUMENT / OUT_OF_RANGE。
  2. ✅ `make_structured_latent_result` / `decode_structured_latent` 把结构化 latent 接入
     `GenerationResult`：`latent` 为扁平特征、`payload` 为自包含二进制，解码逐位校验一致性。
  3. ✅ 新增下游消费示例 `examples/structured_latent.cpp`：自定义 `Generator` 注入 →
     二进制与 JSON 双路径消费对照（`parity=ok`）。
  4. ✅ 测试 51 → 57（`tests/test_generation.cpp` 新增 6 个四级路径用例，覆盖三类返回形态、
     位精确往返、JSON/payload parity、异常输入、空与极值边界、接缝注入）；
     `Generator` 接缝三级中英注释迁移；CI 新增 `generation-latent` 作业。
- **DoD**：三类返回形态（点云/latent/payload）均有测试 ✅；下游消费示例与 JSON/payload 对照通过 ✅；
  默认零依赖构建 57/57 + `/WX` + `H=1.0 verdict=pass` ✅；文档与 D7 齐备 ✅。**S5 退出**。
- **Θ 修订执行记录**：S5 实测示例 3 体素 × 2 维特征，payload 112 B vs JSON 232 B，
  双路径逐位一致；含 `NaN`/`±Inf`/`±0` 与 int32 极值的确定性夹具通过二进制与 JSON 往返。
  过程中发现解码游标在长度校验后被提前推进导致特征读取失败（已修复并由 6 项测试锁定），
  以及全仓 clang-format 存量违规（S5 前 403 处，格式化 5 个触及文件后降至 319 处；
  非 S5 引入，随后在 CI-FIX 迭代中一次性格式化 36 个 C++ 文件清零，见 `.csiv/ci-fix/`）。
- **Θ 修订**：把「结构化 latent 无损表达（三类返回形态 + 二进制/JSON 逐位对照 + 下游消费样例）」
  纳入生成接缝 L2 判据（[decisions.md](decisions.md) D7）。

### S6 — NavigationObservation VLA 对接（2–3 周，Phase 3）✅ 退出
- **目标**：VLA 风格策略可消费图像+位姿+历史观测。
- **DoR**：S5 完成；主 CI 连续两次全绿（`51355532122`、`51356023862`）；选定确定性网格 VLN 任务与 packed RGB/RGBA 观测格式。
- **任务**：观测契约与重载测试；图像缓冲/位姿一致性测试；确定性仿真策略样例；CI `vln-simulation` 与 ADR D8。
- **DoD**：观测重载可注入 ✅；仿真任务可执行 ✅；默认构建 65/65、`/WX`、`H=1.0`、全仓格式 0 违规 ✅；文档齐备 ✅。
- **Θ 修订执行记录**：4 个确定性 episode（直通/带缺口竖墙/L 形障碍/窄门）上 `BeaconVLAPolicy` 成功率
  **1.00（4/4）**，`PositionOnlyBaseline` **0.50（2/4）**，`value_gap=0.5`；每步观测通过契约校验、
  `pose.t` 与 `position` 一致、历史逐步累积；重复运行逐字段一致（详见 `docs/s6-vla-navigation-report.md`）。
  过程中首版策略仅按信标方向直行导致绕障失败（2/4），改为局部 5×5 占用格 + 2 步前瞻 + 历史去震荡后达标。
- **Θ 修订**：确立「仿真任务成功率及相对仅位置基线的 value_gap」为具身接缝 L2 价值判据（[decisions.md](decisions.md) D8）。
- **加固轮（S6-HARDEN-20261224，CSIV 1.4.5）**：收口工作树半成品并修复 embodied 输入校验/溢出/UB
  缺口（构造器非法几何归一化为空栅格、world_to_cell 钳制、mark_occupied 有界盖章与负半径语义修正、
  A* int64 守卫与右值构造删除、render 非有限拒绝、asan 门禁补 float-cast-overflow）；
  78/78、H=1.0、价值判据不回退（1.00 vs 0.50）。Θ 修订：几何容器非法参数构造期归一化为不可用态；
  float→int 先钳制；循环工作量以数据规模为界；持引用成员类删除右值构造；GCC sanitizer 显式含
  float-cast-overflow（见 `.csiv/s6-harden/` 与 [s6 报告 §5](s6-vla-navigation-report.md)）。
- **加固轮（HARDEN-GP-20261224，CSIV 1.4.10）**：把 S6-HARDEN 的 Θ 约定推广到 geometry/perception——
  `PinholeCamera::project` 非法内参/非有限点返回哨兵、`unproject` 拒绝 NaN/Inf 深度与像素（禁止 OK+NaN）、
  `depth_to_pointcloud` 内参 valid() + uint64 尺寸积比较、`voxel_grid_downsample` 非正/非有限 voxel 返回副本
  且逐点 floor 商 finite+long long 范围守卫（消除 UB cast）；`CHECK_NEAR` 宏改为 `!(diff<=eps)` 使 NaN 必失败；
  se3 数学原语保留 IEEE NaN 传播并补双语 @note/@pre（不改行为）。83/83、H=1.0、格式 0、价值判据不回退
  （1.00 vs 0.50，value_gap=0.5）。Θ 推广：StatusOr 数值入参一律 finite+range；投影/反投影入口对称校验；
  体素/索引键 float→int 前 finite+range 守卫；近值断言禁止 NaN 通过（见 `.csiv/harden-gp/`）。
- **加固轮（HARDEN-GSS-20261225，CSIV 1.4.14）**：把 Θ 约定推广到 gis/reconstruction/slam——
  `geohash_encode` 非有限坐标返回空串（有限越界显式钳制后逐位等价原行为）、`ecef_to_latlon` 对极轴/地心
  特判（p≤ε：极点 lat=±90、lon=0、h=|z|−b；地心 lat=0、lon=0、h=−a），消除 0/0=NaN；
  `triangulate_point` 入口校验 pose/K/uv 全有限（否则 InvalidArgument），中点为非有限时 OutOfRange
  （禁止 OK+NaN；`reprojection_error` 保留 IEEE NaN 传播并补 @note）；`ConstantVelocityOdometry`
  忽略非有限时间戳/位姿（构造时间归一化为 0，predict 要求有限正 dt），单次坏样本不再毒化状态；
  `PoseGraph::add_edge` 两个重载拒绝非有限 relative/information，松弛求解跳过非有限边与权重。
  三份头文件（geo.hpp/triangulation.hpp/slam.hpp）补双语 @note/@pre。88/88、H=1.0、格式 0、
  价值判据不回退（1.00 vs 0.50，value_gap=0.5）。Θ 推广：不可用态 + 状态不中毒；非有限数据不得以 OK 载荷
  或合法输出泄漏（见 `.csiv/harden-gss/`）。

### S7 — H3 球面索引与全球尺度验证（2 周，Phase 3）✅ 退出
- **目标**：经纬度空间索引接缝 + H3 后端可选接入（以独立球面接缝 `ISphericalIndex` 落地，[decisions.md](decisions.md) D9）。
- **DoR**：S6 完成；复用 `geo.hpp` 的 Geohash/ECEF 能力；主 CI 连续全绿（`51627940146`、`51628222886`、`51628532926`）。
- **任务**：`ISphericalIndex` 契约与零依赖 geohash 格网参考实现；H3 4.x 可选后端（`SPATIALAI_WITH_H3`）；
  全球尺度正确性测试（与暴力参考逐项 parity）；CI `h3-backend`（warn 模式）；D9。
- **DoD**：正确性测试通过 ✅（96/96 零依赖与 H3 真库两套构建）；默认构建不受影响 ✅（H3=OFF 时 10/10
  rc=0、`H=1.0`、格式 0）；H3 真库 7 点格网锚定一致 ✅；文档齐备 ✅。
- **Θ 修订执行记录**：新增 `great_circle_distance`（haversine，R=6371008.8 m，对跖点 asin 钳制）、
  `GeohashSphericalIndex`（6 位 geohash 分桶 + 自适应前缀枚举 + 精确大圆/经纬度过滤）、
  `H3SphericalIndex`（res 9 分桶 + `gridDisk` 候选 + 精确过滤，k>40 退化全表扫描）、工厂与
  `h3_cell_id` 诊断。全球夹具（400 Fibonacci 球面点 + 极点/日界线/近极/重复点）上 7 中心 × 7 半径
  （含 0、πR/2、1.01πR）× 精确闭边界 + 7 包围盒（含跨日界线环绕/极冠/整球/反向 lat）+ nearest 与暴力参考
  **0 差异**；H3 真库（libh3 4.1.0）7 个坐标格网 id 与参考程序逐字符一致（`8928308280fffff` 等）。
  零依赖 96/96（88→96）、H3 构建 96/96、`H=1.0 verdict=pass`、全仓格式 0、VLN 价值判据 1.00 vs 0.50 不回退。
- **Θ 修订**：确立「球面索引正确性 = 与暴力参考在全球夹具（极区/日界线/对跖点/全半径域）上逐项 parity」
  为 GIS 接缝 L3 判据（D9）；新增 Θ 条目：平面接缝不能表达球面语义时另立接缝而非塞入平面接口；
  非有限坐标不入库、越界钳制；`min.lon > max.lon` 解释为跨日界线环绕；可选后端必须可未编译回退且 Auto 优先真实后端。

### S8 — 双环闭环审计与 L3 达标（2 周，Phase 3 收尾）✅ 退出（审计）
- **目标**：五接缝 ≥L1、≥2 个达 L2；成熟度三问可答；慢环回流机制可运行。
- **DoR**：S1–S7 完成 ✅；基线 `54c5ebb`（96/96，CI 11/11 连续三绿）。
- **任务**：成熟度三问自评文档 ✅（[s8-dual-loop-audit.md](s8-dual-loop-audit.md)）；
  价值兑现率看板 ✅（`docs/value-ledger.json` + `scripts/value_dashboard.py` → [value-dashboard.md](value-dashboard.md)）；
  门禁豁免台账 ✅（`scripts/gate_exemptions.json`，`owner/expires/reason`，到期 2027-03-31）；
  threshold 整定 ✅（`quality_gates.json` `enforce: false→true`，新增 `enforce_gates` 仅 p/H 两门阻断，
  `quality_metrics.py` 支持分级阻断 + 豁免解析 + `--exemptions/--today`，`--self-test` 增 5 组断言）；
  roadmap 淘汰/归档评审 ✅（[roadmap.md](roadmap.md) §10，归档 4 项 / 推迟 2 项 / 保留 backlog 1 组）。
- **DoD**：三问有具体答案 ✅（Q1 门禁分级 Θ；Q2 `gate_exemptions.json`；Q3 快环 P50 75 s/P85 89 s/P95 93 s
  vs 慢环 2 周，滞后 ≥2 个数量级）；≥1 个 Θ 因复盘被真实修改并验证生效 ✅（D10，RED `TypeError` →
  自检 rc=0 + 5 条 CLI 正负/豁免/过期/兼容场景退出码符合预期）；双环成熟度 **L3 达标** ✅。
  **同时从严核对 Phase 3 退出条件**：接缝能力 2/5 ≥L1、0/5 达 L2，价值兑现率 40% → 未满足，
  **Phase 3 不退出**；缺口 G1–G5 转 Phase 4 backlog（审计 §4/§6）。C++ 代码与 96 项测试零改动。
- **Θ 修订**：`quality_gates.json` 的 `enforce` 由 `false→true` 并新增分级 `enforce_gates` 白名单
  与豁免台账（[decisions.md](decisions.md) D10）；确立「门禁按可测性分档阻断，不可测门必须带负责人与
  到期日进入豁免台账，过期不保护」；确立「接缝等级按 roadmap §3 完成定义从严判定，快环 H=1.0 不能
  替代慢环价值兑现，Phase 退出条件未满足即不退出」。

### S9 — 公开 g2o 数据集位姿图对照（2 周，Phase 4 backlog G4 前半）✅ 收口
- **目标**：兑现 roadmap §3 `PoseGraphSolver` L1 完成定义 (b) 的「公开数据集/基准对照」；
  在公开 g2o 位姿图上成对报告 Ceres / GTSAM / 内置松弛的终值残差与延迟，回答 D4 revisit trigger。
- **DoR**：S8 收口（基线 `503cb0d`，96/96，CI 11/11 连续三绿）；WSL 双后端前缀可用
  （Ceres 2.2.0 / GTSAM 4.2.0）；公开数据集可由固定提交 + SHA-256 复现拉取。
- **任务**：零依赖 g2o 读取器（`VERTEX_SE2/EDGE_SE2`、`VERTEX_SE3:QUAT/EDGE_SE3:QUAT`、`FIX`、
  隐式顶点多源 BFS 生成树初始化、平移优先信息矩阵→`Mat6` 旋转优先、SE2 平面正则化先验）✅；
  `bench_pose_graph_dataset` 成对基准 ✅；Ceres 大图（>64 节点）`SPARSE_NORMAL_CHOLESKY` ✅；
  `scripts/fetch_g2o_datasets.sh`（固定提交 + SHA-256，`--verify-only`）✅；
  10 项新测试（96→106）✅；报告 [s9-pose-g2o-report.md](s9-pose-g2o-report.md) + D11 ✅。
- **DoD**：零依赖 ci 构建 106/106 ✅、双后端构建 106/106 ✅、ASan 106/106 ✅、`/WX` 零告警 ✅；
  4 个公开数据集基准落盘（`.csiv/s9/evidence/dataset-bench.log`）✅；`bench_pose_graph` 小图回归
  Ceres/GTSAM 误差比 0.752523/0.752524 与 S1/S2 一致 ✅；`H=1.0 verdict=pass`、格式 0、价值看板复算 ✅；
  `PoseGraphSolver` 如实维持 **L1**（IMU 未接）。G4 余项（GTSAM IMU 预积分因子）留给下一轮。
- **结果摘要**：`pose2example.txt`（11 顶点/12 边）：初值 6.852 → Ceres 1.09893 / GTSAM 1.09903
  （相对差 8.5×10⁻⁵）/ 松弛 1.5644；`parking-garage.g2o`（SE3:QUAT，1661 顶点/6275 边）：初值
  16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69（下降 1.32×10⁴ 倍），
  P50 延迟 GTSAM 140 ms < Ceres 485 ms；`victoriaPark_reduced_1k` / `cityTrees_reduced_1k`
  为隐式顶点纯链（生成树初值即零残差，仅证千节点解析与延迟，不作为优化收益证据）。
- **Θ 修订**：确立公开 g2o 数据集对照为位姿图接缝慢环证据口径（初值/终值 P50/P85/P95、reduction、
  延迟 P50/P85/P95、Ceres 与 GTSAM 终值相对差 ≤10⁻³ 视为一致）与 g2o 读取约定（[decisions.md](decisions.md) D11）；
  新增「大图（>64 节点）换稀疏正规方程 Cholesky、小图维持 DENSE_QR」的求解器选择规则；
  明确「生成树初值恰好零残差的纯链数据集不计入优化收益」的诚实口径。

### S10 — GTSAM IMU 预积分因子图（2 周，Phase 4 backlog G4 余项）✅ 收口
- **目标**：补齐 G4 余项——接入 GTSAM IMU 预积分因子（`ImuFactor` + 常值偏置 + 速度先验 + LM），
  在合成解析螺旋轨迹上验证 ATE、偏置估计与固定节点锚定，评估 `PoseGraphSolver` 是否达 L2。
- **DoR**：S9 收口（基线 `3ac4a64`，106/106，CI 连续三绿）；WSL 双后端前缀可用（Ceres 2.2.0 /
  GTSAM 4.2.0）；CSIV 私有 1.4.23 副本 doctor PASS。
- **任务**：零依赖 IMU 预积分（`imu.hpp`/`imu.cpp`：右端点欧拉、偏置扣除、有限/递增/噪声 σ 校验）✅；
  `ImuFactorGraphSolver` 接缝 + GTSAM 后端（`make_imu_factor_graph_solver()`，键布局位姿/速度/偏置，
  固定节点 `Constrained::All(6)` + 事后逐位恢复，孤立键不写入 `Values`）✅；
  `ImuPoseGraph` 容器（校验索引/有限性/自环）✅；`bench_imu_factor_graph` 螺旋基准 ✅；
  12 项新测试（106→118；零依赖 113：7 项零依赖 + 5 项 GTSAM 守卫）✅；
  报告 [s10-imu-factor-graph-report.md](s10-imu-factor-graph-report.md) + D12 ✅。
- **DoD**：零依赖 ci 构建 113/113 ✅、ASan 113/113 ✅、双后端构建 118/118 ✅、Clang 18 113/113 ✅、
  `/WX` 零告警 ✅；基准落盘（`.csiv/s10/evidence/bench-imu.log`）✅；`H=1.0 verdict=pass`、格式 0、
  价值看板复算 `l2_plus=1` ✅；`PoseGraphSolver` 升 **L2**（保留原 D4 L1 判据 + L2 附加判据）✅。
- **结果摘要**：17 节点 / 16 段 IMU / 4 条稀疏关键帧位姿边螺旋轨迹上，平移 ATE 初值 0.1219 m、
  纯位姿图 0.0977 m、IMU 因子图 **0.0075 m**（相对初值 16.2×、相对纯位姿图 0.077×）；旋转 ATE
  0.0360 → 0.0053 rad；陀螺偏置误差 0.0023 rad/s、加计偏置误差 0.0206 m/s²；固定节点逐位不变；
  优化延迟 P50 3.49 / P85 5.35 / P95 6.75 ms（纯位姿图 P50 0.36 ms）。
- **Θ 修订**：确立 IMU 预积分口径（右端点欧拉、i 系增量、零依赖与 GTSAM PIM 差 ≤10⁻⁵）、GTSAM IMU
  因子图键布局与「孤立键不写入 `Values`」、初始速度由预积分校正估计、零依赖构建不提供 IMU 优化回退
  （[decisions.md](decisions.md) D12）。

### S11 — 语言 token 导航策略与多色信标 VLN（Phase 4 backlog G3 前半）✅ 收口
- **目标**：兑现 `NavigationPolicy` L1「规则+语言 token」——交付指令 token 化/颜色词解析、多色地标
  渲染、`LanguageTokenVLAPolicy` 与红/蓝双信标语言 VLN 套件，用「语言盲策略失败而语言策略成功」的
  对照证据升级 D8。
- **DoR**：S10 收口（基线 `065209c`，零依赖 113/113、双后端 118/118，CI 连续三绿）；CSIV 私有 1.4.23
  副本 doctor PASS。
- **任务**：RED（追加 5 项测试，零依赖编译失败）✅；`parse_navigation_instruction`（ASCII 小写 token、
  red/green/blue/yellow 颜色词、默认红、冲突色/空指令 `InvalidArgument`）✅；`VLNLandmark` + 多色
  `render_grid_observation` 重载 + `VLNEpisodeConfig::landmarks` 兼容接线 ✅；`LanguageTokenVLAPolicy`
  颜色掩码分析 + 共用 3×3 扇区打分 + 不可见 `NotFound` ✅；`make_language_vln_episode_suite()`
  （4 任务红/蓝双信标）✅；`example_vln_sim` 追加语言对照与判据退出码 ✅；报告
  [s11-language-token-vln-report.md](s11-language-token-vln-report.md) + D13 ✅。
- **DoD**：零依赖 118/118 ✅、双后端 123/123 ✅、ASan 118/118 ✅、Clang 18 118/118 ✅、`/WX` 零告警 ✅；
  既有 S6 套件 Beacon 1.00 vs PositionOnly 0.50 不回退 ✅；语言套件 Language 1.00 对 Beacon 0.50 /
  PositionOnly 0.50 ✅；`H=1.0 verdict=pass`、格式 0、价值看板 `l1_plus=3`、`value_realization_rate=0.60` ✅；
  `NavigationPolicy` 升 **L1**（保留原 D8 判据 + L1 语言条件判据）✅。
- **结果摘要**：语言套件 4 任务：`LanguageTokenVLAPolicy` 4/4（66 步）、语言盲 `BeaconVLAPolicy` 2/4
  （114 步，蓝色任务 `step_limit`）、`PositionOnlyBaseline` 2/4（31 步，带缺口墙/L 墙 `collision`）；
  `language_value_gap=0.5`、`language_position_gap=0.5`、`language_criterion=ok`；旧套件 `value_gap=0.5`、
  `criterion=ok` 不变。
- **Θ 修订**：确立 NavigationPolicy L1 的语言 token 口径（颜色词词表 + 默认红兼容 + 冲突色拒绝）、
  多色地标渲染的向后兼容约束（空 `landmarks` 走旧单目标路径逐点一致）与语言套件判据
  （[decisions.md](decisions.md) D13）。

### S12 — 公开 GeoNames 全球城市数据集球面索引基准（Phase 4 backlog G5）✅ 收口
- **目标**：补齐 G5 / D9 revisit trigger——在公开 10⁵+ GeoNames 全球城市数据上给出
  geohash/H3/暴力参考的构建与查询延迟、命中对照和逐项 parity，同时如实记录 H3 的性能限制。
- **DoR**：S11 收口（基线 `a81a294`，零依赖 118/118、双后端 123/123，CI 连续三绿）；CSIV 1.8.0
  私有副本重读 + doctor PASS + 成熟度检查（M1，gate_fit 有效）。
- **任务**：RED（追加 4 项测试，零依赖编译失败）✅；零依赖 GeoNames 解析器
  （`parse_geonames_cities` / `load_geonames_cities`，前 15 列、畸形行跳过计数、缺失文件 `NotFound`）✅；
  `scripts/fetch_geonames_global.sh`（固定 commit + SHA-256 + `--verify-only`）✅；
  `bench_spherical_index_dataset`（135,233 城市、100 查询、暴力 oracle/geohash/H3、半径
  10/100/1000 km + 2° 跨日界线 bbox + nearest、P50/P85/P95、parity）✅；CI h3-backend 启用
  benchmarks + 拉取公开数据 + 运行基准 ✅；报告
  [s12-global-index-benchmark-report.md](s12-global-index-benchmark-report.md) + D14 ✅。
- **DoD**：零依赖 122/122 ✅、双后端 127/127（含 H3）✅、GTSAM-only 127/127 ✅、ASan 122/122 ✅、
  Clang 18 122/122 ✅、`/WX` 零告警 ✅；公开数据校验 SHA-256 一致 ✅；基准
  `cities=135233 skipped=0 h3_available=1 parity=ok criterion=ok` ✅；零依赖基准
  `h3_available=0 parity=ok` ✅；`H=1.0 verdict=pass`、格式 0、价值看板
  `l1_plus=3`、`value_realization_rate=0.60` 维持 ✅。
- **结果摘要**：geohash 构建 47.90 ms、H3 151.28 ms；10 km 半径 geohash P50 15 µs
  （暴力 5.50 ms、H3 16.91 ms），100 km 67.8 µs（暴力 5.51 ms、H3 16.87 ms），1000 km
  geohash P50 0.94 ms / P85 4.70 ms；2° bbox geohash 55.5 µs（暴力 134 µs、H3 135 µs）；
  nearest geohash 4.57 ms、H3 5.91 ms（均线性扫描）；三后端命中均值一致
  （6.54 / 264.52 / 11053.18，bbox 305.47），parity 逐项通过。
- **Θ 修订**：确定 G5 数据固定/校验/不 vendor 口径、零依赖解析器公开 API 契约与基准 parity/
  限制披露要求；`ISpatialIndex` 维持 L1，不因正确性验证或公开基准而虚升（[decisions.md](decisions.md) D14）。

### S13 — GTSAM ISAM2 增量平滑后端（`PoseGraphSolver` L3）✅ 收口
- **目标**：把 `PoseGraphSolver` 从 L2 推进到 L3「增量平滑 ISAM2」——新增显式 `GtsamIsam2`
  后端与 `const optimize` 增量/重建语义，在公开 `parking-garage.g2o` 上量化流式增量相对批量
  冷启动全图重优化的误差 parity 与延迟/累计加速，并保持零依赖构建不受影响。
- **DoR**：S12 收口（基线 `69e82d8`，零依赖 122/122、双后端 127/127，CI 连续三绿）；CSIV 1.15.0
  私有副本重读 + doctor PASS + 成熟度检查（M1，gate_fit 有效）；GTSAM 4.2.0 ISAM2 可行性探针确认。
- **任务**：RED（追加 6 项 ISAM2 条件测试，零依赖/双后端因缺 `GtsamIsam2` 编译失败，日志
  `evidence/red-compile.log`）✅；`slam.hpp` 新增 `GtsamIsam2` 枚举 + `pose_graph_backends.cpp`
  新增 `GtsamIsam2PoseGraphSolver`（固定 `Constrained::All(6)` + 逐位恢复、越界/非有限边跳过、
  孤立节点保持、异常转 `Status::Internal`；大图追加 1 轮/小图与重建最多 10 轮/同图 refine 最多 3 轮，
  `relinearizeThreshold=0.01`、`relinearizeSkip=2`）✅；`bench_pose_graph_isam2`（公开 g2o 流式对照，
  L3 预登记判据）✅；CI `gtsam-backend` 拉取固定 g2o 数据并运行基准 ✅；报告
  [s13-isam2-incremental-report.md](s13-isam2-incremental-report.md) + D15 ✅。
- **DoD**：零依赖 122/122 ✅、双后端 133/133（+6）✅、GTSAM-only 133/133 ✅、ASan 122/122 ✅、
  Clang 18 122/122 ✅、`/WX` 零告警 ✅；基准 `parity=ok criterion=ok`（最终相对差 `3.04×10⁻⁹`、
  固定漂移 0、P50 加速 15.39×、累计加速 7.50×）✅；零依赖基准 `available=0` ✅；
  `H=1.0 verdict=pass`、格式 0、价值看板 `PoseGraphSolver=L3`、`l1_plus=3`、`l2_plus=1`、
  `value_realization_rate=0.60` ✅。
- **结果摘要**：`parking-garage.g2o`（1661 节点/6275 边/1 固定，25 节点/块 ×67 块，10 轮/块）：
  一次性批量 GTSAM 1.268388183 / 全新 ISAM2 1.268388180（相对差 2.82×10⁻⁹，134.58 / 92.16 ms）；
  流式 ISAM2 终值 1.268388179 对批量冷启动终值 1.268388183（相对差 3.04×10⁻⁹），流式 P50 4.59 ms、
  累计 520.65 ms（含末尾 refine 46.47 ms） vs 批量 P50 70.59 ms、累计 3904.65 ms。
- **Θ 修订**：确立 ISAM2 增量/重建边界、轮数与 ISAM2 参数口径、L3 预登记判据（终值相对差 ≤10⁻³、
  固定零漂移、P50 与累计加速均 ≥5×）及 `Auto` 不静默切换约束（[decisions.md](decisions.md) D15）。

### S14 — H3 球面索引多分辨率快速路径与公开全球基准升级（`ISpatialIndex` 维持 L1）✅ 收口
- **目标**：兑现 D9/D14 revisit trigger——优化 H3 后端大半径查询/bbox/最近邻，并在公开 GeoNames
  cities1000 上以预登记加速判据证明收益；不改公开 API、不新增依赖、不虚升 `ISpatialIndex` L2。
- **DoR**：S13 收口（基线 `4c448c4`，零依赖 122/122、双后端 133/133、CI 连续全绿）；CSIV 1.26.1
  私有副本同步（`status=upgraded`）+ doctor PASS + 成熟度 M1/gate_fit=有效；H3 4.1.0 本地前缀
  `/home/dev/h3-local/usr` 与公开数据 SHA-256 校验通过。
- **任务**：T1 RED（扩展基准判据，`.csiv/s14/red.sh` 恢复 HEAD 旧 H3 源码重跑：旧加速比 0.337/0.335/0.335、
  bbox 0.944、nearest 1.022，`criterion=fail` 退出 1）✅；H3 实现多分辨率 `{9,6,3,0}` 半径 +
  `gridDisk` 候选排序去重 + 向量点积预筛 + 大圆精确过滤，k=`ceil(radius/(1.3·edge))+2`（环形几何探针
  验证安全余量）✅；bbox/nearest 0.25°（720 带）纬度带剪枝 + 精确谓词/大圆下界与最小 id tie-break ✅；
  新增 `h3_multilevel_large_radius_and_nearest_parity`（1200 Fibonacci 全球点 + 12 边界点，10/100/1000/3000 km
  与跨日界线/极区/并列）✅；`bench_spherical_index_dataset` 输出五个 H3 加速比与预登记 criterion ✅；
  报告 [s14-h3-fastpath-report.md](s14-h3-fastpath-report.md) + D16 ✅。
- **DoD**：零依赖 123/123 ✅、双后端 + H3 134/134 ✅、GTSAM-only 134/134 ✅、ASan 123/123 ✅、
  Clang 18 123/123 ✅、`/WX` 零告警 ✅；公开基准 `cities=135233 queries=100 parity=ok criterion=ok`：
  H3 构建 238.11 ms（≤500.6 ms）、10/100/1000 km P50 9.42/194.98/501.27 µs（加速 581.8×/28.0×/11.0×）、
  2° bbox 30.18 µs（4.2×）、nearest 41.12 µs（137.2×）✅；零依赖 H3=OFF `h3_available=0 parity=ok criterion=ok` ✅；
  全仓格式 0、`H=1.0 verdict=pass`、价值看板 `ISpatialIndex=L1`、`l1_plus=3 l2_plus=1`、
  `value_realization_rate=0.60` ✅。
- **结果摘要**：公开 GeoNames cities1000 100 查询下 H3 半径 10/100/1000 km P50 从 S12 的约 16.6–18.1 ms
  降至 9.42 µs / 194.98 µs / 501.27 µs；bbox 从 163 µs 降至 30.18 µs；nearest 从 5.85 ms 降至 41.12 µs；
  geohash 路径不改且逐项 parity；H3 构建 238.11 ms（S12 基线 166.86 ms 的 1.43×）。
- **Θ 修订**：确立 H3 四档多分辨率 + 0.25° 纬度带剪枝、1.3× pitch +2 环安全口径、预登记加速判据与
  `ISpatialIndex` 维持 L1 约束（[decisions.md](decisions.md) D16）；记录 7 项过程问题（2 major + 5 minor）
  并全部关闭。

### S15（2026-12-25，S15-RSTAR-L2-PUBLIC）
- **上游信号**：value-ledger `ISpatialIndex` L1 gap「平面接缝未达 L2（缺 R*-tree/PostGIS 真实后端）」；
  next_action「评估 `ISpatialIndex` L2（R*-tree/PostGIS 平面索引后端）；扩展公开真实数据集对照」。
- **Delivery**：`SpatialIndexBackend::RStarTree`（名称 `rstar`，独立 `RStarTreeSpatialIndex`：libspatialindex
  `RV_RSTAR` 目录索引 1 坐标单位桶 + 桶内精确闭区间过滤 + nearest 桶概览/±D 精化）✅；`Auto`/`RTree`
  点级兼容路径与零依赖回退不变 ✅；`bench_spatial_index_dataset`（固定 SHA-256 GeoNames cities1000
  135,233 城市、100 查询、parity 与预登记判据）✅；CI `spatialindex-backend` 作业升级为 R*-tree 作业并
  同时跑点级与公开数据集基准 ✅；报告 [s15-rstar-l2-report.md](s15-rstar-l2-report.md) + D17 ✅。
- **首轮失败与纠偏**：点级显式后端首跑 bbox 仅 2.49×（`criterion=fail`，记 major 问题）；访问器内直接
  过滤后仍约 2.09×，未下调预登记阈值；改为 1 坐标单位桶的 R*-tree 目录后公开基准半径 13.33×、
  bbox 17.17×、nearest 10.87×、`criterion=ok`；同时修复 S14 遗留的价值台账 sprint 字段与看板标题
  （minor 问题）。
- **DoD**：零依赖 125/125 ✅、双后端 `/WX` + libspatialindex 136/136 ✅、GTSAM-only 136/136 ✅、
  Clang 18 125/125 ✅、ASan/UBSan 125/125 ✅；公开基准 `cities=135233 accepted=135233 skipped=0
  queries=100 parity=ok criterion=ok`：Flat 构建 1.58 ms / RStarTree 70.99 ms（44.9×），1° 半径
  P50 0.10387→0.0077935 ms（13.33×），2° bbox 0.118874→0.006923 ms（17.17×），nearest
  0.098233→0.0090405 ms（10.87×），命中均值半径 252.56 / bbox 310.72 ✅；零依赖
  `rstar_available=0 parity=ok criterion=ok` ✅；旧合成 `bench_spatial_index` `parity=ok` ✅；
  全仓格式 0、价值看板 `ISpatialIndex=L2`、`l1_plus=3 l2_plus=2 seam_coverage=0.60
  value_realization_rate=0.60 criterion_registration_rate=1.00` ✅。
- **结果摘要**：`ISpatialIndex` 由 L1 升 **L2**；公开真实城市数据上平面查询 P50 达到 10.9–17.2× 加速，
  但构建耗时高于 Flat（70.99 ms vs 1.58 ms）且 PostGIS 客户端、第二公开数据集尚未覆盖，均登记为 gap。
- **Θ 修订**：确立显式 R*-tree 分桶目录、预登记阈值不因首轮失败下调、零依赖回退与 `Auto` 兼容契约
  （[decisions.md](decisions.md) D17）；记录 3 项过程问题（1 major + 2 minor）并全部关闭。

### S16（2026-12-26，S16-RSTAR-ADAPTIVE-BUILD）
- **上游信号**：value-ledger `ISpatialIndex` S15 gap「RStarTree 固定 1 坐标单位分桶（米制坐标退化）」「构建 70.99 ms 高于 flat 1.58 ms」；next_action「用 bulk-load/自适应分桶降低 RStarTree 构建耗时；复跑 `bench_spatial_index_dataset`（D17 revisit trigger）」。
- **Delivery**：`ISpatialIndex` 新增可选 `virtual void build() {}`（旧后端源码兼容）✅；`RStarTreeSpatialIndex` 改为延迟收集 `points_` + 自适应分桶（包围盒 + 目标桶数 `ceil(n/32)` 计算 cell，origin 归桶，每非空桶为 `RV_RSTAR` 目录项）✅；`build()` 幂等、空集合释放、异常可重试、build 后插入标 dirty、clear 重置、查询惰性 `ensure_built()` ✅；`bench_spatial_index_dataset` 增加 metric ×10,000 套件、`insert_ms`/`finalize_ms`/`build_ms`、`rstar_build_ms`、`build_criterion` 与两套合取 `criterion` ✅；新增 `rstar_adaptive_metric_parity` 与契约 `build()` 调用 ✅；修复 `Flat::nearest` 负 id 不写距离并把测试断言改为两后端 id/距离一致 ✅；报告 [s16-rstar-adaptive-report.md](s16-rstar-adaptive-report.md) + D18 + [design-development-process-overview.md](design-development-process-overview.md) ✅。
- **DoD**：零依赖 126/126 ✅、双后端 `/WX` + libspatialindex 137/137 ✅、GTSAM-only 137/137 ✅、Clang 18 126/126 ✅、ASan/UBSan 126/126 ✅；公开基准 degree `parity=ok criterion=ok`：构建 Flat 1.316 ms / RStarTree 16.412 ms（`insert` 1.308 + `finalize` 15.104，12.47× 慢），1° 半径 P50 0.1058615→0.007564 ms（14.00×），2° bbox 0.1177965→0.0072995 ms（16.14×），nearest 0.1009275→0.0082755 ms（12.20×）；metric ×10,000 `metric_parity=ok metric_criterion=ok`：构建 11.641 ms，半径 13.94×、bbox 10.60×、nearest 10.00×，命中均值与 degree 一致（252.56 / 310.72）✅；零依赖 `rstar_available=0 parity=ok criterion=ok` ✅；旧合成基准 `parity=ok` 且 `Auto`/`RTree` 仍为 `rtree` ✅；全仓格式 0、价值看板 `ISpatialIndex=L2` 与五项指标不变 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**（证据补强）；RStarTree 总构建从 S15 的 70.99 ms 降至约 11.64–16.41 ms，经纬度与米制 ×10,000 双套件均通过预登记判据；负 id 距离缺陷被新测试暴露并修复；PostGIS、第二公开真实数据集、外部 bulk-load 与 `Auto` 切换仍登记为 gap。
- **Θ 修订**：确立可选 `build()` 延迟批式收尾 + 自适应分桶 + 双尺度公开基准判据（[decisions.md](decisions.md) D18）；记录 S16 过程问题（测试断言与负 id 契约冲突、Flat 距离写回缺陷）并全部关闭。

### S17（2026-12-26，S17-POSTGIS-BACKEND）
- **上游信号**：用户明确要求「PostGIS 需要下载 安装 对接上 PostGIS」；value-ledger `ISpatialIndex` L2 gap「PostGIS 客户端未接」，next_action「Phase 4：接 PostGIS 客户端或扩展第二公开真实数据集」。
- **Delivery**：WSL 安装 `postgis 3.4.2+dfsg-1ubuntu3.1`、`postgresql-16-postgis-3 3.4.2+dfsg-1ubuntu3.1`、`libpq-dev 16.16-0ubuntu0.24.04.1`，启动 PostgreSQL 16.16 集群并创建 `spatialai/spatialai_test` + PostGIS 扩展，落 `scripts/setup_postgis_test_db.sh` ✅；新增 `SPATIALAI_WITH_POSTGIS`（`find_package(PostgreSQL QUIET)`、`SpatialAI::postgis`、`SPATIALAI_USE_POSTGIS=1`）与摘要 `PostGIS=` ✅；`SpatialIndexBackend::PostGIS` + `make_postgis_spatial_index(const char* dsn=nullptr)`（`SPATIALAI_POSTGIS_DSN`，失败返回 `nullptr`）✅；`PostGISSpatialIndex`（独立 libpq 连接 + 会话临时表 `spatialai_points` + `COPY FROM STDIN` 批量导入 + GiST 索引；radius 用 `ST_DWithin`、bbox 用 `&&`+`ST_MakeEnvelope` 取候选后 C++ 闭区间精确过滤；nearest 用 `<->` KNN 回写精确距离；`clear()` 清表）✅；新增 4 项测试 `postgis_backend_selection` / `postgis_matches_reference` / `postgis_metric_parity` / `postgis_invalid_dsn_returns_null`，并把 PostGIS 纳入全后端契约循环 ✅；新增 `bench_spatial_index_postgis`（GeoNames 135,233 城市、100 查询，`postgis_available/parity/criterion` 门控）✅；CI 新增不设 `continue-on-error` 的 `postgis-backend` 真实服务作业 ✅；报告 [s17-postgis-backend-report.md](s17-postgis-backend-report.md) + D19 + environment-matrix §21 + build 指南 PostGIS 段 ✅。
- **DoD**：零依赖（PostGIS=OFF）**130/130** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **141/141** ✅、Clang 18 + PostGIS **130/130** ✅、ASan/UBSan + PostGIS **130/130** ✅；全仓格式 0 ✅；公开基准 `cities=135233 accepted=135233 skipped=0 queries=100 postgis_dsn=configured`，`postgis_available=1 postgis_expected=1 parity=ok criterion=ok`：构建 Flat 1.735 ms / PostGIS 746.992 ms（insert 0.959 + finalize 746.032），1° 半径 P50 0.104451→0.495086 ms（命中均值 252.56），2° bbox 0.1184255→0.406184 ms（310.72），nearest 0.110231→0.23071 ms（如实披露慢于进程内 Flat 2.1–4.7×）✅；零依赖/无 DSN `postgis_available=0 postgis_expected=0 parity=ok criterion=ok` ✅；S16 公开基准（degree/metric）与旧合成 `bench_spatial_index` `Auto`/`RTree=rtree` 不回退 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2** 并补齐 PostGIS 客户端分支；真实 PostgreSQL 16.16 + PostGIS 3.4.2 对接完成，公开 GeoNames 上逐项 parity 通过；剩余 gap 为临时表/单连接、未接 SRID 4326 测地距离/连接池持久化、第二公开数据集、外部 bulk-load 与 `Auto` 切换。
- **Θ 修订**：确立「PostGIS 可选后端 + DSN 缺省/失败回退 nullptr + `Auto` 不自动切换 + 公开基准 available/parity 门控 + 不设进程内速度阈值」口径（[decisions.md](decisions.md) D19）；记录本轮过程问题并全部关闭。

### S18（2026-12-26，S18-POSTGIS-GEOGRAPHY）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 gap「仅平面 SRID 0，未接 SRID 4326 geography 测地距离」；next_action「在 PostGIS 后端评估 SRID 4326 geography 测地距离与持久化/连接池扩展选项」。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISGeography`（名称 `postgis_geography`）与 `make_postgis_geography_spatial_index(const char* dsn = nullptr)`（空 DSN 读 `SPATIALAI_POSTGIS_DSN`，失败/零依赖返回 `nullptr`；`Auto` 仍不自动选 PostGIS）✅；`PostGISGeographySpatialIndex`（独立 libpq 连接 + 会话临时表 `spatialai_geo_points(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` + `COPY FROM STDIN` + geom/geog 双 GiST 索引；radius 用 `ST_DWithin(geog, query, expanded, false)` 候选 + C++ Haversine 同半径常数 `6371008.8 m` 精确闭区间，bbox 用 `geom && ST_MakeEnvelope` 候选 + C++ 度闭区间，nearest 用 geography `<->` KNN + C++ Haversine 距离；build 幂等/后插入/clear）✅；新增 4 项测试 `postgis_geography_backend_selection` / `postgis_geography_matches_reference` / `postgis_geography_metric_semantics` / `postgis_geography_invalid_inputs` ✅；新增 `bench_spatial_index_postgis_geography`（GeoNames 135,233 城市、100 查询，对暴力球面参考比较 100/500 km 半径、2° bbox、nearest）✅；CI `postgis-backend` 作业新增 geography 基准步骤与 artifact（作业总数维持 12）✅；报告 [s18-postgis-geography-report.md](s18-postgis-geography-report.md) + D20 + environment-matrix §22 + build/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**134/134** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **145/145** ✅、Clang 18 + PostGIS **134/134** ✅、ASan/UBSan + PostGIS **134/134** ✅；全仓格式 0 ✅；公开 geography 基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`postgis_geography_available=1 postgis_geography_expected=1 parity=ok availability_criterion=ok criterion=ok`：构建 1632.309 ms（insert 0.986 + finalize 1631.323），100 km 半径 P50 0.6204975 ms（命中 247.57）、500 km 半径 P50 2.4505455 ms（4094.55）、2° bbox P50 0.4770275 ms（263.82）、nearest P50 0.3763775 ms，不设速度阈值、如实披露 ✅；零依赖/无 DSN `postgis_geography_available=0 postgis_geography_expected=0 parity=ok availability_criterion=ok criterion=ok` ✅；S17 平面 PostGIS 基准 `postgis_available=1 parity=ok criterion=ok`、S16 RStarTree 公开基准 `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 `Auto`/`RTree` 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2** 并关闭「未接 SRID 4326 geography 测地距离」gap；公开 GeoNames 上 radius/bbox/nearest 与暴力球面参考逐项 parity；过程中修复米制语义用例误用纬差与 bbox 候选漏边界点两项问题并沉淀回归测试与门禁检查器；剩余 gap 为单连接/临时表、固定球面半径（无椭球模式）、无持久化/连接池、第二公开真实数据集与 `Auto` 切换。
- **Θ 修订**：确立「显式 `PostGISGeography` 分支 + 固定球面半径 `R=6371008.8 m`（`use_spheroid=false`）语义 + geom/geog 双 GiST 分工（bbox 用 geom、radius/nearest 用 geog）+ 公开测地基准 parity/available 门控 + 不设速度阈值」口径（[decisions.md](decisions.md) D20）；记录 2 项过程问题（2 minor）并全部关闭。

### S19（2026-12-26，S19-POSTGIS-GEOGRAPHY-SPHEROID）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「在 PostGIS/PostGISGeography 后端评估…WGS84 椭球 `use_spheroid=true` 距离口径」；S18 报告把「椭球距离口径评估」列为下一步候选，且当前 `PostGISGeography` 固定球面 `R=6371008.8 m`（`use_spheroid=false`）。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISGeographySpheroid`（名称 `postgis_geography_spheroid`）与 `make_postgis_geography_spheroid_spatial_index(const char* dsn = nullptr)`（空 DSN 读 `SPATIALAI_POSTGIS_DSN`，失败/零依赖返回 `nullptr`；`Auto` 仍不自动选任一 PostGIS 分支）✅；`PostGISGeographySpatialIndex` 增加 `spheroid_` 模式：radius 用 `ST_DWithin(geog, query, expanded, true)` 候选 + C++ Vincenty（WGS84 长半轴 6378137 m、扁率 1/298.257223563）闭区间精过滤，bbox 沿用 `geom && ST_MakeEnvelope` + C++ 度闭区间，nearest 以 `<->` 球面上界 + `ST_DWithin(..., true)` 收集候选 + C++ Vincenty 取最小，近似对跖不收敛回退 PostGIS `ST_Distance(..., true)`；build 幂等/后插入/clear ✅；新增 4 项测试 `postgis_geography_spheroid_backend_selection` / `postgis_geography_spheroid_matches_reference` / `postgis_geography_spheroid_metric_semantics` / `postgis_geography_spheroid_invalid_inputs` 及独立 Vincenty 参考 helper ✅；新增 `bench_spatial_index_postgis_spheroid`（GeoNames 135,233 城市、100 查询，对照暴力 WGS84 Vincenty 参考比较 100/500 km 半径、2° bbox、nearest）✅；CI `postgis-backend` 作业新增 S19 椭球基准步骤与 `postgis-spheroid-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s19-postgis-geography-spheroid-report.md](s19-postgis-geography-spheroid-report.md) + D21 + environment-matrix §23 + build/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**138/138** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **149/149** ✅、Clang 18 + PostGIS **138/138** ✅、ASan/UBSan + PostGIS **138/138** ✅；全仓格式 0 ✅；公开椭球基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`postgis_geography_spheroid_available=1 postgis_geography_spheroid_expected=1 parity=ok availability_criterion=ok criterion=ok`：构建 1819.110 ms（insert 0.870 + finalize 1818.240），100 km 半径 P50 0.8939335 ms（命中 247.01）、500 km 半径 P50 4.5668565 ms（4086.15）、2° bbox P50 0.4094255 ms（263.82）、nearest P50 0.6595785 ms，独立 Vincenty 参考总扫描 4322.317 ms，不设速度阈值、如实披露 ✅；零依赖/无 DSN `postgis_geography_spheroid_available=0 postgis_geography_spheroid_expected=0 parity=ok availability_criterion=ok criterion=ok` ✅；S18 球面 geography 基准 `postgis_geography_available=1 parity=ok criterion=ok`、S17 平面 PostGIS 基准 `postgis_available=1 parity=ok criterion=ok`、S16 RStarTree 公开基准 `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 `Auto`/`RTree` 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2** 并补齐「WGS84 椭球 `use_spheroid=true` 距离口径」gap；公开 GeoNames 上 radius/bbox/nearest 与独立 Vincenty 参考逐项 parity；与 S18 球面后端并存，零依赖/无 DSN 回退严格；剩余 gap 为单连接/临时表、无持久化业务表/连接池/事务 API、完整 geography 函数面、第二公开真实数据集与 `Auto` 切换。
- **Θ 修订**：确立「显式 `PostGISGeographySpheroid` 分支 + WGS84 椭球 `use_spheroid=true` 语义 + radius 用 `ST_DWithin(...,true)` 候选与 C++ Vincenty 闭区间 + nearest 用 `<->` 球面上界/`ST_DWithin(...,true)` 候选/C++ Vincenty 精排 + 独立 Vincenty 公开基准 parity/available 门控 + 不设速度阈值」口径（[decisions.md](decisions.md) D21）；记录过程问题并全部关闭。


### S20（2026-12-26，S20-POSTGIS-PERSISTENT-TXN）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「在 PostGIS/PostGISGeography 后端评估持久化业务表/连接池/事务 API」；S19 报告把「持久化业务表/连接池/事务 API」列为下一步候选，且 `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 仍仅会话临时表 + 单连接。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISPersistent`（名称 `postgis_persistent`）；新接口 `IPostGISPersistentIndex : public ISpatialIndex`（`table_name()` / `begin_transaction()` / `commit_transaction()` / `rollback_transaction()` / `in_transaction()` / `pending_inserts()` / `drop_table()`）；新工厂 `make_postgis_persistent_spatial_index(const char* dsn = nullptr, const char* table = nullptr)`（`dsn` 空读 `SPATIALAI_POSTGIS_DSN`；`table` 空读 `SPATIALAI_POSTGIS_TABLE` 否则默认 `spatialai_persistent_points`；表名白名单 `[a-z_][a-z0-9_]{0,57}` 且拒绝 `pg_` 前缀；失败/零依赖返回 `nullptr`；`Auto` 仍不自动选任一 PostGIS 分支）✅；`PostGISSpatialIndex` 参数化支持普通持久表（`entry_id, x, y, geom geometry(Point,0)` + `<table>_gist`），构造时建表/校验/建索引并 `SELECT count(*)` 恢复 `size_`，析构保留表、同名重开直接查询，`clear()` TRUNCATE、`drop_table()` DROP 并失效 ✅；显式事务状态机 `BEGIN`/`COMMIT`/`ROLLBACK` 快照恢复、事务内 `insert()` 缓冲、`build()` COPY+GiST 不提交、事务内 `clear()` 参与事务、无事务 `build()` 单事务提交、失败安全回滚且不抛异常 ✅；新增 5 项测试 `postgis_persistent_backend_selection` / `postgis_persistent_matches_reference` / `postgis_persistent_survives_reopen` / `postgis_persistent_transactions` / `postgis_persistent_invalid_inputs` ✅；新增 `bench_spatial_index_postgis_persistent`（GeoNames 135,233 城市、100 查询，测 insert/build、销毁重开 `reopen_ms`、校验 `reopened_rows`、1° 半径 / 2° bbox / nearest 对照 Flat，结束 `drop_table()`）✅；CI `postgis-backend` 作业新增持久化基准步骤与 `postgis-persistent-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s20-postgis-persistent-txn-report.md](s20-postgis-persistent-txn-report.md) + D22 + environment-matrix §24 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**143/143** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **154/154** ✅、Clang 18 + PostGIS **143/143** ✅、ASan/UBSan + PostGIS **143/143** ✅；全仓格式 0 ✅；公开持久化基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`postgis_persistent_available=1 postgis_persistent_expected=1 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`：构建 3485.144 ms（insert 1.106598 + finalize 3484.037159），销毁后同名重开 `reopen_ms=25.638`、`reopened_rows=135233`、`dropped=1`；1° 半径 P50 0.39276 ms（命中 217.65）、2° bbox P50 0.3487475 ms（命中 263.82）、nearest P50 0.218548 ms；Flat 对照 0.1039595 / 0.116592 / 0.10724 ms，如实披露慢于进程内 Flat 约 2.0–3.8×，不设速度阈值 ✅；零依赖/无 DSN `postgis_persistent_available=0 postgis_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S18 球面 geography `postgis_geography_available=1 parity=ok criterion=ok`、S19 椭球 `postgis_geography_spheroid_available=1 parity=ok criterion=ok`、S17 平面 `postgis_available=1 parity=ok criterion=ok`、S16 RStarTree `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 `Auto`/`RTree` 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐平面 PostGIS 的持久化业务表 + 显式事务/批处理 API 与重开持久化语义；不实现连接池，不改变 `PostGIS`/`PostGISGeography`/`PostGISGeographySpheroid` 临时表语义，不实现 geography 持久化/完整函数面、第二公开真实数据集与 `Auto` 切换；剩余 gap 为连接池/geography 持久化与事务、完整 geography 函数面、第二公开数据集、`Auto` 切换。
- **Θ 修订**：确立「显式 `PostGISPersistent` 分支 + 表名 ASCII 白名单 + 普通表 + GiST + 析构保留/同名重开 + 显式事务快照恢复 + 持久化基准 reopen/parity 门控 + 不设速度阈值」口径（[decisions.md](decisions.md) D22）；过程问题记录并关闭。


### S21（2026-12-26，S21-POSTGIS-CONNECTION-POOL）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「实现连接池与生命周期管理」；S20 报告将「连接池」列为下一轮首项候选，S17–S20 四类 PostGIS 后端每个实例独占一条 libpq 连接，析构即 `PQfinish`，无复用、无上限、无等待超时/空闲寿命/健康恢复。
- **Delivery**：新增公共 API `PostGISConnectionPoolConfig{max_connections=4, checkout_timeout_ms=3000, idle_timeout_ms=60000, max_lifetime_ms=300000}`、`PostGISConnectionPoolStats{max_connections,idle,in_use,created,reused,closed,discarded,timed_out}`、`configure_postgis_connection_pool`、`reset_postgis_connection_pool`、`postgis_connection_pool_stats`（非法配置/未编译返回 false；有活动租约时 configure/reset 返回 false 且状态不变；未编译全零统计）✅；实现进程级 `PostgisPoolState`（mutex + condvar，按规范化 DSN 分桶，缺 `connect_timeout` 补 3），容量上限 + `wait_until` 超时 + `timed_out`、空闲/最大寿命淘汰、锁外 `PQstatus==OK` + `SELECT 1` 健康校验、失效连接关闭累计 `closed/discarded` 并自动新建；`configure/reset` 关闭空闲并清零统计 ✅；`PostGISSpatialIndex` 与 `PostGISGeographySpatialIndex` 的裸 `PGconn*` 换为 RAII `PostgisConnectionLease`，`release_connection()` 归还前检测事务状态并发 `ROLLBACK`，随后统一 `DISCARD TEMP`，构造失败走同一释放路径不泄漏 `in_use` ✅；S17/S18/S19/S20 临时表隔离与持久表重开语义、`Auto`、`SpatialIndexBackend` 枚举均不变 ✅；新增 5 项测试 `postgis_connection_pool_config_validation` / `postgis_connection_pool_reuses_and_isolates_temp_tables` / `postgis_connection_pool_limit_and_timeout` / `postgis_connection_pool_idle_and_lifetime_eviction` / `postgis_connection_pool_recovers_stale_connection`（tests/CMakeLists PostGIS 分支为 T5 直连 libpq 链接 `SpatialAI::postgis`）✅；新增 `bench_spatial_index_postgis_pool`（GeoNames 135,233 城市、100 查询；临时表顺序隔离 + 持久表插入/build/销毁/同名重开/查询 parity/drop_table）✅；CI `postgis-backend` 作业新增连接池基准步骤与 `postgis-pool-benchmark.txt` artifact（12 jobs 维持）✅；报告 [s21-postgis-connection-pool-report.md](s21-postgis-connection-pool-report.md) + D23 + environment-matrix §25 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**148/148** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **159/159** ✅、Clang 18 + PostGIS **148/148** ✅、ASan/UBSan + PostGIS **148/148** ✅；全仓格式 0 ✅；公开连接池基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`，`pool_backend=postgis_persistent`、`available=1`、`built_rows=135233 reopened_rows=135233 dropped=1`、`pool_config_max=4 pool_checkout_timeout_ms=3000 pool_idle_timeout_ms=60000 pool_max_lifetime_ms=300000`、`pool_created=1 pool_reused=3 pool_closed=0 pool_discarded=0 pool_timed_out=0 pool_in_use=0 pool_idle=1`、`temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok postgis_pool_available=1 postgis_pool_expected=1 parity=ok availability_criterion=ok criterion=ok`；构建 3048.579783 ms（insert 0.897987 + finalize 3047.681796）、池化重开 8.634986 ms；1° 半径 P50 0.4091115 ms（P85 1.0222883 / P95 1.22529105，命中 217.65）、2° bbox P50 0.440293 ms（P85 0.8472961 / P95 1.32804265，命中 263.82）、nearest P50 0.353809 ms（P85 0.47580055 / P95 0.5818545）；Flat 对照 0.1204505 / 0.133559 / 0.1179895 ms，如实披露慢于进程内 Flat 约 3.0–3.4×，不设速度阈值 ✅；零依赖/无 DSN `postgis_dsn=none postgis_pool_available=0 postgis_pool_expected=0 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S20 持久化 `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S19 椭球 `parity=ok criterion=ok`、S18 球面 `parity=ok criterion=ok`、S17 平面 `parity=ok criterion=ok`、S16 RStarTree `parity=ok criterion=ok metric_parity=ok metric_criterion=ok`、旧合成 `bench_spatial_index` `backend=flat/backend=rtree parity=ok` 且 Auto/RTree 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐进程级 PostGIS 连接池与生命周期管理（配置/统计/重置、复用、容量超时、空闲/寿命淘汰、健康恢复、临时表 `DISCARD TEMP` 隔离、未决事务回滚）；不实现 geography 持久化/事务、不实现外部 PgBouncer 协议/跨进程池/异步流水线、不改变 `Auto` 与 S17–S20 语义；剩余 gap 为 geography 持久化与事务、完整 geography 函数面、第二公开真实数据集、`Auto` 切换与外部/异步池。
- **Θ 修订**：确立「进程级按规范化 DSN 分桶连接池 + 有活动租约拒改配置/重置 + 默认 max 4/3000/60000/300000 + 归还会话 `ROLLBACK` + `DISCARD TEMP` + 租借空闲连接 `SELECT 1` 健康校验 + 池化生命周期公开基准（created=1/reused>=3/temp_isolation/reopen/parity） + 不设速度阈值」口径（[decisions.md](decisions.md) D23）；过程问题记录并关闭。

### S22（2026-12-27，S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 首项「补齐 geography 持久化与事务（将持久化业务表/事务 API 扩展到 PostGISGeography/PostGISGeographySpheroid）」；S21 收口报告将「geography 持久化与事务」列为下一轮首项候选，S18/S19 的 `PostGISGeography`/`PostGISGeographySpheroid` 仍仅持有会话临时表 `spatialai_geo_points`，无持久化普通表、无 `IPostGISPersistentIndex` 事务 API。
- **Delivery**：`SpatialIndexBackend` 新增 `PostGISGeographyPersistent` / `PostGISGeographySpheroidPersistent`；新工厂 `make_postgis_geography_persistent_spatial_index(dsn=nullptr, table=nullptr)`、`make_postgis_geography_spheroid_persistent_spatial_index(dsn=nullptr, table=nullptr)` 返回 `std::unique_ptr<IPostGISPersistentIndex>`（名称 `postgis_geography_persistent` / `postgis_geography_spheroid_persistent`；`dsn` 空读 `SPATIALAI_POSTGIS_DSN`；`table` 空读 `SPATIALAI_POSTGIS_TABLE` 否则默认 `spatialai_geo_persistent_points`；表名白名单 `[a-z_][a-z0-9_]{0,57}` 拒绝 `pg_`；坏 DSN/非法表名/同名不兼容表/零依赖返回 `nullptr`）✅；`PostGISGeographySpatialIndex` 改继承 `IPostGISPersistentIndex` 并参数化持久化模式：普通表 `(entry_id, lon, lat, geom geometry(Point,4326), geog geography(Point,4326))` + GiST `<table>_geom`/`<table>_geog`，兼容性探针、`SELECT count(*)` 恢复 `size_`，析构保留表/同名重开直接查询、`clear()` TRUNCATE、`drop_table()` DROP 并失效 ✅；显式事务状态机 `begin/commit/rollback`（事务内 `build()` 只 flush 不提交、`clear()` 可回滚、回滚恢复 size 快照并清 pending、事务中 `drop_table()` false）✅；查询 SQL 使用白名单校验后的动态表名，球面 S18 与 WGS84 椭球 S19 语义/闭区间/米制不变；S21 连接池租约与 `DISCARD TEMP` 隔离持久普通表不受影响 ✅；新增 6 项测试 `postgis_geography_persistent_backend_selection` / `postgis_geography_persistent_matches_reference` / `postgis_geography_persistent_survives_reopen` / `postgis_geography_persistent_transactions` / `postgis_geography_spheroid_persistent_roundtrip` / `postgis_geography_persistent_invalid_inputs` ✅；新增 `bench_spatial_index_postgis_geography_persistent`（GeoNames 135,233 城市、100 查询；球面/椭球两模式各自插入/build → 销毁 → 同名重开 → 与同模式临时后端 parity → `drop_table()`）✅；CI `postgis-backend` 新增 geography 持久化基准步骤与 `postgis-geography-persistent-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s22-postgis-geography-persistent-txn-report.md](s22-postgis-geography-persistent-txn-report.md) + D24 + environment-matrix §26 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（PostGIS=OFF）**154/154** ✅、PostGIS + Ceres + GTSAM + libspatialindex `/WX` **165/165** ✅、Clang 18 + PostGIS **154/154** ✅、ASan/UBSan + PostGIS **154/154** ✅；全仓格式 0 ✅；公开持久化 geography 基准 `cities=135233 accepted=135233 skipped=0 queries=100 city_queries=80 uniform_queries=20 postgis_dsn=configured`：球面 `geography_persistent_backend=postgis_geography_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`，`insert_ms=1.019232 finalize_ms=7401.568283 build_ms=7402.587515 reopen_ms=11.440752`，100 km 命中均值 335.99/P50 0.6765105 ms（P85 1.61870775 / P95 2.3681911）、500 km 命中均值 4783.81/P50 4.642254 ms（P85 17.20224025 / P95 23.24816625）、2° bbox 命中均值 378.85/P50 0.454007 ms（P85 0.94003765 / P95 1.18880635）、nearest P50 0.3666505 ms（P85 0.4842955 / P95 0.61709595）；椭球 `geography_spheroid_persistent_backend=postgis_geography_spheroid_persistent available=1 built_rows=135233 reopened_rows=135233 dropped=1`，`insert_ms=1.043395 finalize_ms=7484.413878 build_ms=7485.457273 reopen_ms=11.906775`，100 km 命中均值 335.7/P50 1.18266 ms（P85 3.7112639 / P95 5.52441485）、500 km 命中均值 4774.34/P50 10.1917185 ms（P85 47.4423689 / P95 64.9809125）、2° bbox P50 0.505618 ms（P85 0.99622955 / P95 1.3225547）、nearest P50 0.917642 ms（P85 1.39626935 / P95 1.75741125）；`sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok`；不设速度阈值、如实披露构建约 7.4–7.5 s ✅；零依赖/无 DSN `postgis_dsn=none geography_persistent_available=0 geography_spheroid_persistent_available=0 geography_persistent_expected=0 geography_spheroid_persistent_expected=0 reopen_count_ok=ok parity=ok availability_criterion=ok criterion=ok` ✅；S21 连接池 `parity=ok criterion=ok`、S20 持久化 `parity=ok criterion=ok`、S19 椭球 `parity=ok criterion=ok`、S18 球面 `parity=ok criterion=ok`、S17 平面 `parity=ok criterion=ok`、S16 RStarTree `criterion=ok`/`metric_criterion=ok`、旧合成 `bench_spatial_index` `parity=ok` 且 Auto/RTree 仍 `rtree` ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，补齐 geography 持久化业务表与显式事务（球面 + WGS84 椭球），S18/S19 临时表查询语义与 S20/S21 后端全部保持；不实现完整 geography 函数面、第二公开真实数据集、外部/跨进程/异步连接池或 `Auto` 自动切换；剩余 gap 为完整 geography 函数面、第二公开真实数据集、外部/异步池与 `Auto` 策略。
- **Θ 修订**：确立「geometry/geography 共用普通表 + 双 GiST（`_geom`/`_geog`）+ 同一表名白名单 + 同名不兼容表探针拒绝 + 显式事务快照恢复 + 重开行数/查询 parity 公开基准 + 不设速度阈值」口径（[decisions.md](decisions.md) D24）；过程问题记录并关闭。

### S23（2026-12-27，S23-RSTAR-BULK-LOAD）
- **上游信号**：`docs/value-ledger.json` 中 `ISpatialIndex` L2 `next_action` 的「评估 libspatialindex 外部 bulk-load 接口」；S16 起 `RStarTree` 的自适应分桶仍逐桶 `insertData`，未使用 libspatialindex `RTree::createAndBulkLoadNewRTree(..., BLM_STR, ...)`。
- **Delivery**：`SpatialIndexBackend` 在 `RStarTree` 后新增 `RStarTreeBulkLoad`（名称 `rstar_bulk`）及三级中英注释；`make_spatial_index(RStarTreeBulkLoad)` 在 libspatialindex 可用时返回 `new RStarTreeSpatialIndex(true)`，零依赖返回 `nullptr`，`Auto` 仍 `rtree`/`flat` 不选新后端 ✅；`RStarTreeSpatialIndex` 构造增加 `bulk_load=false` 参数，`build()` 复用 S16 自适应分桶（目标每桶 32 点、包围盒归一、退化 `expanded_high`），通过 `BucketBulkStream : public sidx::IDataStream` 调用 `RTree::createAndBulkLoadNewRTree(BLM_STR, stream, storage, 0.7, 16, 16, 2, RV_RSTAR, root_id)` 批量装载桶目录；返回空指针时释放并保持 dirty；普通 `RStarTree` 逐桶 `insertData` 不变 ✅；`read_payload`/`read_cell_payload` 对 `getData` 调用方拥有拷贝执行 `delete[]`，`BucketBulkStream` 以 `unique_ptr<uint8_t[]>` 持有同步 bulk load 载荷（修复 S15 泄漏与流载荷所有权）✅；新增 2 项测试 `rstar_bulk_load_backend_selection`、`rstar_bulk_load_parity_and_lifecycle` ✅；新增 `bench_spatial_index_rstar_bulk`（GeoNames 135,233 城市、100 查询；degree 与 ×10,000 metric 两套；Flat/RStarTree/RStarTreeBulkLoad 三后端 checksum/最近邻距离 parity，输出 `build_speedup`/`criterion`/`overall_criterion`）✅；CI `spatialindex-backend` 新增 bulk-load 基准步骤与 `rstar-bulk-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s23-rstar-bulk-load-report.md](s23-rstar-bulk-load-report.md) + D25 + environment-matrix §27 + build/modules/过程概要文档 ✅。
- **DoD**：零依赖（SpatialIndex=OFF）**156/156** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX` **167/167** ✅、Clang 18+PostGIS **156/156** ✅、ASan/UBSan + libspatialindex **156/156** 无泄漏 ✅；全仓格式 0 ✅；公开 bulk-load 基准 degree `backend=flat build_ms=1.945446`、`rstar insert_ms=1.337263 finalize_ms=11.541619 build_ms=12.878882`、`rstar_bulk insert_ms=1.229866 finalize_ms=3.090558 build_ms=4.320424`、`build_speedup=2.980930112`，P50（radius1deg/bbox2deg/nearest）RStarTree 0.0069405/0.007085/0.0078555 ms、Bulk 0.0097375/0.012367/0.018577 ms；metric `metric_rstar_build_ms=12.599262`、`metric_rstar_bulk_build_ms=4.49027`、`metric_build_speedup=2.805902986`，P50 RStarTree 0.007138/0.007615/0.0080645 ms、Bulk 0.0136405/0.012438/0.011361 ms；两套 `parity=ok`、`metric_parity=ok`、`availability_criterion=ok`、`metric_availability_criterion=ok`、`criterion=ok`、`overall_criterion=ok`；如实披露 bulk 查询 P50 慢于既有 RStarTree、不宣称查询加速 ✅；零依赖/无库 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok availability_criterion=ok criterion=ok`（metric 同）✅；S16 `bench_spatial_index_dataset` 与 S22 geography 持久化回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，新增显式外部 STR bulk-load 后端并保持既有 `Auto`/`RStarTree`/`RTree`/`Flat`/PostGIS 后端全部语义；bulk 构建快约 2.8–3.0×，但查询 P50 略慢于 `RStarTree`（如实披露）；不替换现有后端、不接入外部文件流式索引或磁盘存储、不引入第二数据集，剩余 gap 为第二公开数据集、完整 geography 函数面、外部/跨进程连接池与 `Auto` 切换。
- **Θ 修订**：确立「显式新增 `RStarTreeBulkLoad` 不替换 `RStarTree`/`Auto` + 复用同一自适应桶/过滤语义 + `BLM_STR` 外部流式装载 + 预登记 parity 与 build 不劣化 + 如实披露查询延迟 + ASan 泄漏门禁覆盖 libspatialindex 路径」口径（[decisions.md](decisions.md) D25）；过程问题记录并关闭。

### S24（2026-12-27，S24-OURAIRPORTS-SECOND-DATASET）
- **上游信号**：`docs/value-ledger.json` `ISpatialIndex.next_action` 首项「扩展第二公开真实数据集（如 OSM POI）对照」；S15–S23 报告反复披露公开真实数据集仍仅 GeoNames cities1000 一个。
- **Delivery**：`modules/gis/include/spatialai/gis/ourairports.hpp` 与 `modules/gis/src/ourairports.cpp` 新增零依赖 RFC4180 CSV 解析器 `parse_ourairports_airports` / `load_ourairports_airports`（`AirportPoint`、`OurairportsLoadStats`；按表头名映射 `id,ident,type,name,latitude_deg,longitude_deg`，支持引号逗号/双引号转义/引号内换行、CRLF/LF、UTF-8 BOM、空行；非法 id/空 ident/type/name/非有限或越界坐标/列数不符计入 skipped；缺必需列、未闭合引号、null 非零 size 返回 INVALID_ARGUMENT，文件缺失 NOT_FOUND），完整 OurAirports `airports.csv` 解析 86,611 accepted/0 skipped ✅；`scripts/fetch_ourairports_global.sh` 固定 OurAirports 仓库 `davidmegginson/ourairports-data` commit `6dfdbfb11daf271248891a6f43faa57bbe4d512d`、GitHub API blob `91e2e52af01ed13da78b56d0bc13031e5ce194e6`，校验 12,794,777 bytes、86,612 lines、SHA-256 `ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a`，支持 `--verify-only`/缓存，不 vendor 数据 ✅；新增 `tests/data/tiny_ourairports.csv` 夹具与 3 项测试 `ourairports_parser_reads_quoted_rows`、`ourairports_parser_skips_malformed_rows_and_rejects_bad_schema`、`ourairports_loader_reads_fixture_and_reports_missing`（零依赖/Clang/ASan **159/159**，全后端 `/WX` **170/170**）✅；新增 `benchmarks/bench_spatial_index_airports.cpp` 与 CMake 目标（OurAirports 86,611 机场、固定种子 100 查询 = 80 机场 + 20 全球均匀，degree 与 ×10,000 metric 两套对照 `Flat`/`RStarTree`/`RStarTreeBulkLoad`，校验半径/bbox checksum 与最近邻距离 parity；radius P50 加速 ≥2×、bbox P50 加速 ≥5×、`build_speedup >= 1.00`；PostGIS 构建且 DSN 已配置时追加平面 `PostGIS` 对照，仅 parity/availability 判据、不设速度阈值；零依赖/无 DSN 允许 available=0 expected=0 且判据 ok）✅；CI `spatialindex-backend` 与 `postgis-backend` 两个作业均新增 OurAirports 拉取、基准步骤、token 校验与 `ourairports-benchmark.txt` artifact（作业总数维持 12）✅；报告 [s24-ourairports-second-dataset-report.md](s24-ourairports-second-dataset-report.md) + D26 + environment-matrix §28 + build/modules/testing-system/README/README.zh/CHANGELOG/过程概要更新 ✅。
- **DoD**：零依赖 + bench（`PostGIS=OFF`、`SpatialIndex=OFF`，`/WX`）**159/159** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**170/170** ✅、Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**159/159** ✅、Debug ASan/UBSan + libspatialindex（PostGIS=OFF）**159/159** 无泄漏 ✅；3 项 `ourairports_*` 用例全 `[PASS]`；全仓格式 0 ✅；拉取脚本 `--verify-only` rc=0 ✅；公开基准：`airports=86611 accepted=86611 skipped=0`、两套 `parity=ok`/`metric_parity=ok`、`criterion=ok`/`metric_criterion=ok`、`overall_criterion=ok`；PostGIS 构建+DSN `postgis_dsn=configured postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 postgis_dsn=none postgis_available=0 postgis_expected=0 parity=ok metric_parity=ok postgis_parity=ok overall_criterion=ok`；S23 bulk-load、S16 dataset、S22 geography 持久化回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，第二公开真实数据集 OurAirports 解析器/拉取脚本/基准落地并接入 CI；不改任何后端实现与 `Auto`；不做版本 bump；剩余 gap 为完整 geography 函数面、外部/跨进程连接池、`Auto` 后端切换策略、第二数据集上的 geography/persistent/pool 对照与 bulk-load 查询延迟回退。
- **Θ 修订**：确立「固定 commit/blob/SHA-256/bytes/lines 拉取真实第二公开数据集 + 零依赖 RFC4180 解析器严格错误映射 + 预登记 memory parity/加速/构建判据 + PostGIS 仅 parity/availability 不设速度阈值 + 数据缓存不 vendor + 既有后端零修改」口径（[decisions.md](decisions.md) D26）；过程问题记录并关闭。

### S25（2026-12-27，S25-OURAIRPORTS-POSTGIS-BACKENDS）
- **上游信号**：`docs/value-ledger.json` 的 `ISpatialIndex.gap` 与 D26 revisit trigger「第二数据集（OurAirports）未覆盖 geography/spheroid/persistent/pool 后端」；S24 报告 §5 将同一项列为剩余 gap。
- **Delivery**：仅扩展 `benchmarks/bench_spatial_index_airports.cpp`、CI 与文档/CSIV，不改库生产代码/解析器/后端实现/`Auto`、不 vendor 数据、不做版本 bump ✅；在 86,611 机场、100 查询（80 机场+20 全球均匀）上新增：① 平面 `PostGISPersistent` 对照（表 `spatialai_bench_airport_p_<ticks>`，构建→销毁→同名重开→查询→`drop_table()`，`built_rows=86611 reopened_rows=86611 dropped=1 reopen_ms`）；② 独立球面 Haversine 与 WGS84 Vincenty 暴力参考（`reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty`，nearest 容差球面 1e-3 m / 椭球 1e-2 m）；③ `PostGISGeography` 球面与 `PostGISGeographySpheroid` 椭球临时表对照（radius 100/500 km、bbox 2° checksum、nearest 容差）；④ `PostGISGeographyPersistent`（`_gp_<ticks>`）与 `PostGISGeographySpheroidPersistent`（`_gpe_<ticks>`）持久化表对照（重开行数一致、与同模式临时表 parity，球面 1e-6 m / 椭球 1e-2 m、`dropped=1`）；⑤ 进程级连接池默认配置、重置与临时表隔离探针（两次顺序 `PostGIS` 实例第二实例 `size=0/nearest=-1/radius` 为空）及 `postgis_pool_*` 统计；⑥ 总判据串联既有 memory/平面 PostGIS 与全部新后端，末行 `overall_criterion=ok` ✅；CI 两个后端作业保留 S24 断言并追加新 PostGIS/零依赖 token 断言（`postgis_pool_created`、`postgis_pool_reused` 用 `grep -Eq`），artifact 仍 `ourairports-benchmark.txt`，作业总数 12 ✅；报告 [s25-ourairports-postgis-backends-report.md](s25-ourairports-postgis-backends-report.md) + D27 + environment-matrix §29 + build/modules/testing-system/README/README.zh/CHANGELOG/过程概要更新 ✅。
- **DoD**：零依赖+bench（`PostGIS=OFF`、`SpatialIndex=OFF`，`/WX`）**159/159** ✅、PostGIS+Ceres+GTSAM+libspatialindex `/WX`+bench（DSN 已设）**170/170** ✅、Clang 18+PostGIS `/WX`（SpatialIndex=OFF）**159/159** ✅、Debug ASan/UBSan + libspatialindex（PostGIS=OFF）**159/159** 无泄漏 ✅；3 项 `ourairports_*` 用例全 `[PASS]`；全仓格式 0 ✅；`check_tokens.py` postgis 62 / zero 50 token 全过 ✅；公开基准 memory 判据保持 `ok`，PostGIS 平面临时/持久化、geography 球面/椭球临时/持久化 `available=1 expected=1 parity=ok reopen_count_ok=ok dropped=1 criterion=ok`，连接池 `created=1 reused=10 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok`，`overall_criterion=ok` ✅；零依赖/无 PostGIS 允许 `available=0 expected=0 parity=ok criterion=ok` 且 `overall_criterion=ok` ✅；S23/S16/S22 回归 rc=0 ✅；价值看板 `ISpatialIndex=L2` 与五项指标不变、`--check` rc=0 ✅。
- **结果摘要**：`ISpatialIndex` 维持 **L2**，OurAirports 第二数据集基准扩展到平面持久化、geography 球面/椭球临时与持久化、独立地理参考与连接池生命周期；不改库实现/`Auto`，不设速度阈值，如实披露 PostGIS 构建与查询慢于进程内 Flat/RStarTree；剩余 gap 为完整 geography 函数面、外部/跨进程/异步连接池、`Auto` 后端切换策略与 bulk-load 查询延迟回退。
- **Θ 修订**：确立「第二数据集 PostGIS 扩展只改基准与门禁、不改库实现；独立球面/Vincenty 暴力参考作为 geography 真值；持久化以销毁后同名重开行数/查询 parity 验证；连接池探针验证临时表隔离与复用且在末行汇总；零依赖允许 available=0 expected=0 但总判据仍须 ok」口径（[decisions.md](decisions.md) D27）；过程问题记录并关闭。

### S26（2026-12-27，S26-AGENT-INTELLIGENCE-DELIVERY）
- **上游信号**：用户要求「我的项目需要交付 agent 智能体（mcp, skills, rag, rules, 知识库）」；仓库此前无根级 `AGENTS.md`、项目 Skills、MCP 入口、离线 RAG 与结构化知识库。
- **Delivery**：新增 `agent/` 交付包：零第三方 Python 依赖的 stdio JSON-RPC 2.0 MCP 服务（8 tools：`search_knowledge`/`get_document`/`list_modules`/`get_project_status`/`list_skills`/`get_skill`/`git_status`/`run_project_check`；resources `spatialai://knowledge|skill`；prompts `project-onboarding`/`gis-change-checklist`；路径白名单与越权拒绝）✅；离线 BM25 RAG（`agent/rag/rag.py` + `config.json` + 预构建 `index.json`，`query`/`build`/`stats` CLI 与 API，语料覆盖知识库/Skills/Rules/docs/根文档）✅；3 个 Skills（`spatial-ai`/`spatial-ai-gis`/`spatial-ai-release`）✅；R1–R12 Rules（根 `AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/rules/README.md` + `rules.json`）✅；6 篇结构化知识库 + `manifest.json` + `agent/manifest.json` + `agent/README.md` ✅；交付测试 6 项 + RAG 测试 9 项在 Windows/WSL 通过 ✅；CI `format` 作业追加 Agent delivery/RAG 步骤（11 个 job 定义、`build-and-test` matrix 展开 12 个运行 job 不变）✅；不改 C++ 源码/测试/基准，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2 ✅；报告 [s26-agent-intelligence-delivery-report.md](s26-agent-intelligence-delivery-report.md) + 执行报告 + README/README.zh/CHANGELOG/roadmap/过程概要更新 ✅。
- **DoD**：交付测试 6/6（Windows/WSL）✅、RAG 9/9（Windows/WSL）✅、RAG 索引与实时语料一致（`sources=49`，统计见 `rag-stats.log`）✅、`S26 DOC AUDIT OK` ✅、CI 配置 11 定义/12 运行 job 且 format 作业含 Agent 步骤 ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、远程 CI 连续两绿 run `52090022373` / `52090526766` 均 12/12 jobs success（format 作业 Agent delivery 步骤通过）✅、设计过程 30 条（S26 6 条）check/render rc=0 ✅、4 项 minor 问题 strict 关闭（累计 116/116，blocking=false）✅、度量 `insufficient-data` 不填 0、自我迭代仅提案 ✅。
- **结果摘要**：SpatialAI 具备可交付给外部 Agent/IDE 的 MCP + Skills + RAG + Rules + 知识库资产包；默认离线、零第三方 Python 依赖；生成式回答由 MCP 客户端侧模型完成，RAG 为确定性 BM25 而非向量检索（限制已披露）。
- **Θ 修订**：确立「Agent 交付包零第三方 Python 依赖 + MCP 只读/白名单执行 + RAG 索引由构建脚本生成且 CI 校验新鲜度 + Rules 根入口/完整目录/Cursor/JSON 四处一致 + 知识库引用模块头文件必须与 `modules/*/include` 实际目录核对」口径；过程问题记录并关闭。

### S27（2026-12-27，S27-AGENT-TOOLS-AND-NEGATIVE-GATES）
- **上游信号**：S26 后续候选明确列出「MCP 增加只读 `doc_audit` 工具与更多 Resources」与「增加 Skills/Rules 负向测试」；用户要求继续按 CSIV 推进下一 Sprint。
- **Delivery**：`agent/mcp/server.py` 升级至 1.1.0，新增 `get_value_ledger(seam?)`（读 `docs/value-ledger.json`，按接缝精确过滤，未知接缝 `isError`）与 `run_doc_audit()`（固定执行 `.csiv/s27/doc_audit.py`，返回 rc/passed/output_tail）✅；Resources 新增 `spatialai://knowledge/manifest.json`、`spatialai://rules/README.md`、`spatialai://rules/rules.json`、`spatialai://ledger/value-ledger.json`（按后缀返回 JSON/Markdown，未知资源 `-32602`）✅；`agent/tests/test_agent_delivery.py` 扩展为 11 项（4 项临时副本负向突变：缺 front matter、缺 R12、知识库清单缺文件、manifest 缺入口）✅；`agent/manifest.json` 同步 10 tools/结构化资源/version 1.1.0 ✅；`.csiv/s27/doc_audit.py` 与 CI `format` 作业接入 ✅；不改 C++ 源码/测试/基准，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2，CI 保持 11 个 job 定义/12 个运行 job ✅。
- **DoD**：交付测试 11/11（Windows/WSL）✅、RAG 9/9（Windows/WSL）✅、RAG 索引与实时语料一致（`sources=50 chunks=1030 vocabulary=23004`）✅、`S27 DOC AUDIT OK` ✅、负向证明 4/4 突变点名失败 `NEGATIVE_PROOF_OVERALL=0` ✅、CI 配置 11 定义/12 运行 job 且 format 作业含 S27 doc audit ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、设计过程 36 条（S27 6 条）check/render rc=0 ✅、3 项 minor 问题 strict 关闭（累计 119/119，blocking=false）✅、度量 `insufficient-data` 不填 0、自我迭代 34 条提案未应用 ✅、远程 CI 连续两绿 run `52092962400`（attempt 2）/ `52095044198`（attempt 1）均 12/12 jobs success ✅。
- **结果摘要**：Agent 交付包从「可读可查」增强到「可查价值台账 + 可跑文档门禁 + 负向资产有测试钉住」；MCP 仍只读/固定白名单执行，RAG 仍为离线 BM25，不新增第三方依赖。
- **Θ 修订**：确立「MCP 新增工具必须固定路径/固定脚本且不接受用户命令、未知 key 返回 isError、未知资源返回 -32602；Agent 资产负向测试只在临时副本突变且校验器必须点名失败项；Agent manifest 与 MCP 实现/测试/文档四处同步」口径。

### S28（2026-12-27，S28-AGENT-CI-AND-RAG-HARDENING）
- **上游信号**：S27 后续候选明确列出「Agent 检查扩展到独立 CI job」「负向测试扩展到 RAG/资源/MCP 参数错误」「更多结构化资源」；用户要求继续按 CSIV 无阻塞推进下一 Sprint。
- **Delivery**：`.github/workflows/ci.yml` 新增独立 `agent-delivery` 作业（checkout + setup-python 3.12：RAG `build --out /tmp/rag-index.json`、RAG `check`、交付测试 14 项、RAG 测试 11 项、`S28 DOC AUDIT OK`），`format` 作业仅保留 clang-format（12 个 job 定义 / matrix 展开 13 个运行 job）✅；`agent/rag/rag.py` 新增 `compare_payloads`/`check_saved_index`/`check` 子命令（一致退 0 `RAG INDEX CHECK OK`、陈旧退 1 点名差异字段、缺失/损坏退 2）✅；`agent/mcp/server.py` 升级 1.2.0，新增只读 `check_rag_index` 工具、`spatialai://agent/manifest.json`/`agent/README.md`/`rag/config.json` Resources，非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602` ✅；交付测试 14 项、RAG 11 项、负向证明 6 类 ✅；`agent/manifest.json` 同步 S28/1.2.0/11 tools/9 资源模式；更新 Agent README/KB 03/05/06/Skills/AGENTS/Cursor 与报告/overview/roadmap/README/README.zh/CHANGELOG；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 11/11（Windows/WSL）✅、交付 14/14（Windows/WSL）✅、负向证明 6 类点名失败 `NEGATIVE_PROOF_OVERALL=0` ✅、`RAG INDEX CHECK OK` ✅、`S28 DOC AUDIT OK` ✅、CI 配置 12 定义/13 运行 job 且 `agent-delivery` 含 build/check/tests/audit、`format` 仅 clang-format ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、设计过程 42 条（S28 6 条）check/render rc=0、问题 strict 关闭、度量 `insufficient-data` 不填 0、自我迭代仅提案；远程 CI 两绿回填 ✅。
- **结果摘要**：Agent 交付检查与 C++ 格式检查在 CI 中独立归因；RAG 索引新鲜度具备可独立复跑的 CLI 与 MCP 只读工具；MCP 参数边界显式返回 `-32602`，负向测试覆盖 RAG 索引陈旧/缺失、MCP 非法参数与越权资源。
- **Θ 修订**：确立「Agent 检查使用独立 `agent-delivery` CI 作业，不混入 clang-format；RAG 索引检查函数在 `rag.py` 单一持有，CLI/MCP/交付测试共用；MCP 协议入参类型错误返回 `-32602`、工具级非法参数返回 `isError`；负向测试只操作临时副本/内存夹具并必须点名坏项」口径。

### S32（2026-12-28，S32-MCP-SCHEMA-CONSTRAINT-EXTENSION）
- **上游信号**：S31 收口候选「MCP 校验关键字扩展（`pattern`/`minLength` 等）」；字符串参数约束仍散落在处理器内，schema 未声明合法形状且错误前缀不统一。
- **Delivery**：MCP 1.6.0：`_validate_tool_arguments` 对字符串新增 `minLength`/`maxLength`/`pattern`（`re.search`）校验，错误统一为 `<key> must be at least N characters`/`must be at most N characters`/`must match pattern: <pattern>` 并包在 `invalid arguments for <tool>:` 返回 `isError=true`；6 个字符串入参显式声明约束并移除处理器重复检查（保留路径/后缀/`..`/仓库内/`build*` 语义检查）；`agent/manifest.json` 同步 S32/1.6.0/`.csiv/s32/doc_audit.py`；交付测试 17→18 项（新增 `test_mcp_schema_constraint_extension`），RAG 20 项、benchmark 5 项保持，负向证明 15→18 类（新增 minLength/maxLength/pattern 三类 `mcp_schema_*`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent-delivery` CI 切 `.csiv/s32/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；新增 [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md) 与 overview §4.34，roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 20/20、交付测试 18/18、benchmark 测试 5/5、`RAG INDEX CHECK OK`、`S32 DOC AUDIT OK`、18 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S32 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S32_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿见 `.csiv/s32/evidence/ci-two-green.json`（`two_green=true`，均 13/13 jobs success）。
- **结果摘要**：MCP 字符串参数约束收口到 `inputSchema` 单一事实源，客户端可从 `tools/list` 获知长度与字符集约束，工具层统一 `isError` 文案；默认检索行为、工具/资源数量与 C++ 基线不变。
- **Θ 修订**：确立「字符串 schema 约束以 `minLength`/`maxLength`/`pattern` 声明并在 `_validate_tool_arguments` 统一执行，处理器只保留语义/文件系统安全检查；负向证明每个新增校验关键字必须有独立突变类并点名失败」口径。

### S33（2026-12-28，S33-MCP-SCHEMA-COMBINATOR-VALIDATION）
- **上游信号**：S32 收口后续候选「MCP 校验关键字扩展（`allOf`/`anyOf`/`$ref`，先明确适用范围与契约测试）」；同时发现 `run_doc_audit` 描述仍写 `.csiv/s31/doc_audit.py` 而处理器已指向 S32 的文案漂移。
- **Delivery**：MCP 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 内本地 `$ref`（`#`、`#/$defs`、`#/definitions`、`~0`/`~1`、数组下标）、`allOf`（全部子 schema，返回首错）与 `anyOf`（至少一个分支），拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式、数值范围在子 schema 未写 `type` 时按值类型生效；`run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`；`agent/manifest.json` 同步 S33/1.7.0；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持，负向证明 18→21 类（新增 `mcp_schema_allof`/`mcp_schema_anyof`/`mcp_schema_ref`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent-delivery` CI 切 `.csiv/s33/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；新增 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md) 与 overview §4.35，roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 20/20、交付测试 19/19、benchmark 测试 5/5、`RAG INDEX CHECK OK`、`S33 DOC AUDIT OK`、21 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S33 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S33_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿见 `.csiv/s33/evidence/ci-two-green.json`（`two_green=true`，均 13/13 jobs success）。
- **结果摘要**：MCP 工具 schema 校验器具备本地引用复用、`allOf`/`anyOf` 组合与安全引用边界，外部/缺失/循环引用明确失败；`run_doc_audit` 描述与真实路径一致；现有 12 工具合法调用、默认检索与 C++ 基线不变。
- **Θ 修订**：确立「schema 组合关键字仅支持同一 `inputSchema` 本地 `$ref`、`allOf`、`anyOf`；引用先校验目标再校验同级关键字；错误文案必须点名关键字/字段并拒绝外部、缺失、循环引用；测试通过直接导入 server 模块对校验器做契约断言，不改现有 12 工具 schema 形状」口径。

### S34（2026-12-28，S34-RAG-RETRIEVAL-EVAL-GATE）
- **上游信号**：S33 收口候选「RAG 检索质量与索引格式演进（需 ADR 与基准判据）」；同时 S30–S33 后检索质量缺少机器可裁判据，无法在演进中拦截排序退化。
- **Delivery**：新增 ADR-0001 与固定评测集 `agent/rag/eval_queries.json`（12 条、k=5、单权威来源，阈值 recall=0.90/MRR=0.55/nDCG=0.65）；`rag.py` 增加 `EVAL_VERSION=1`、`load_eval_dataset`（严格结构/阈值/来源路径校验）、`evaluate_retrieval`（Recall@5/MRR@5/nDCG@5）与 `eval` CLI（`RAG EVAL OK` rc0 / `RAG EVAL FAIL` rc1 / `RAG ERROR` rc2），不改变 BM25/索引格式 2/默认嵌入 none；RAG 测试 20→23 项，交付测试 19 项、benchmark 5 项保持；负向证明 21→24 类（新增 `rag_eval_missing_source`/`rag_eval_threshold_breach`/`rag_eval_malformed_dataset`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`，MCP `server_version` 保持 1.7.0、仅切 `run_doc_audit` 到 `.csiv/s34/doc_audit.py`；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；新增 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md) 与 overview §4.36，roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 23/23、交付测试 19/19、benchmark 测试 5/5、`RAG EVAL OK`、`RAG INDEX CHECK OK`、`S34 DOC AUDIT OK`、24 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `rag.py eval`/S34 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S34_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿见 `.csiv/s34/evidence/ci-two-green.json`（`two_green=true`，均 13/13 jobs success）。
- **结果摘要**：离线 RAG 具备固定评测集、可手算指标、阈值判定与 CI 门禁；默认 BM25 检索行为、索引格式、MCP 工具面与 C++ 基线不变。
- **Θ 修订**：确立「检索质量以单权威来源二值相关性、k=5、chunk rank 定位、Recall@k/MRR@k/nDCG@k 三指标与阈值门禁为口径；评测集结构错误必须点名并 rc2；任何检索/文档有意变更需重跑 eval，不得直接放宽阈值掩盖退化」口径。

## 5. 回溯案例对照（来自理论第 12 章）

- **季度振荡**：本计划用「阶段冻结 + 缓存期 + 阶段强制淘汰」预防（§roadmap 5）。
- **快环全绿价值不升**：本计划用「价值兑现率与 H 成对显示」预防（roadmap 7）。
- **接口扯皮**：本仓库已用五接缝抽象 + 契约测试解耦；S2/S6 的坐标/观测格式需重点做接口冻结。

## 6. 不适用声明

本计划不承诺 L4 自适应（需对回路健康度设元观测）；不把理论当打分工具；
所有「增益/滞后」为机制类比。真实依赖的版本号以 `docs/environment-matrix.md`
（S0 产出，已创建并持续维护）为准，本文不硬编码具体版本。

### S29（2026-12-27，S29-AGENT-BENCHMARK-SUMMARY）
- **上游信号**：S28 收口候选首项「MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）」；S14/S15/S25 公开基准数字散落在证据日志/报告，Agent 缺少可校验的机器可读权威汇总。
- **Delivery**：新增 `agent/benchmark_summary.py` 与 `agent/benchmark-summary.json`（纯标准库，复用 `rag.compare_payloads`；`build_summary` 解析 S14 GeoNames H3、S15 GeoNames flat/R*Tree、S25 OurAirports R*Tree/Bulk、S25 OurAirports PostGIS 四份已提交证据为 4 suites/4 sources 并记录来源 SHA-256；CLI `build`/`check`：一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名 `suites[i].field`，缺失/损坏/非对象退 2）✅；`agent/mcp/server.py` 升至 1.3.0，新增只读 `get_benchmark_summary`（可选 `suite` 精确过滤，未知 suite `isError` `suite not found`）、Resource `spatialai://benchmarks/summary.json`，`run_doc_audit` 指向 `.csiv/s29/doc_audit.py` ✅；`agent/manifest.json` 同步 S29/1.3.0/12 tools/10 resource patterns/`benchmark_summary_check` ✅；`agent/tests/test_benchmark_summary.py` 5 项、`test_agent_delivery.py` 15 项（新增 MCP benchmark 工具/资源用例并更新 12 tools/10 资源模式/S29 审计）✅；`.csiv/s29/negative_proof.py` 7 类（含 benchmark `suites[0].dataset.records` 陈旧与缺失路径）全点名 `NEGATIVE_PROOF_OVERALL=0` ✅；CI `agent-delivery` 追加 `python agent/benchmark_summary.py check` 与 benchmark 单测并切 S29 审计（12 job 定义/13 运行 job 不变，`format` 仍仅 clang-format）✅；报告/overview §4.31/roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新并重建 RAG 索引 ✅；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：benchmark 测试 5/5（Windows/WSL）✅、交付测试 15/15（Windows/WSL）✅、RAG 11/11（Windows/WSL）✅、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4` ✅、`RAG INDEX CHECK OK` ✅、`S29 DOC AUDIT OK` ✅、负向证明 7 类 `NEGATIVE_PROOF_OVERALL=0` ✅、CI 配置 12 定义/13 运行 job 且 `agent-delivery` 含 benchmark check/tests/S29 audit ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿 run `52111107129`（head `2c8daf5`，attempt 1）与 `52111728418`（head `40fadd5`，attempt 1）均 13/13 jobs success（`agent-delivery` 日志含 `S29 DOC AUDIT OK` 等 token，`format` 仅 clang-format）。
- **结果摘要**：Agent 交付包新增可校验的公开基准权威汇总与只读 MCP 入口；所有数字均从既有证据日志提取，不重跑基准、不设新速度阈值、不改变任何价值等级或 C++ 行为。
- **Θ 修订**：确立「机器可读汇总只能从已提交证据确定性提取并记录来源 SHA-256；新鲜度检查复用 `rag.compare_payloads`、缺失/损坏/陈旧退出码区分并点名字段；MCP 只读工具过滤未知 suite 返回 `isError`；Agent manifest/测试/CI/文档四处同步」口径。

### S30（2026-12-27，S30-AGENT-RAG-EMBEDDING-PLUGIN）
- **上游信号**：S29 收口候选首项「RAG 增加可选 embedding 后端插件（默认仍离线零依赖）」；Agent 交付包需要在不改变默认纯 BM25 排序语义与离线零依赖前提下提供可扩展嵌入接缝。
- **Delivery**：新增 `agent/rag/embeddings/{__init__.py,none.py,hashed_ngram.py}` 插件接缝（白名单插件名、未知 backend 抛 `unknown embedding backend: <name>`；`hashed_ngram` 用 `hashlib.blake2b` 确定性哈希 ASCII 字符 n-gram + CJK bigram/trigram 生成稀疏 L2 归一化向量，明确是词面子特征嵌入非学习型语义模型）✅；`agent/rag/config.json` 增加 `embedding` 块（默认 `enabled=false/backend=none/weight=0.5/min_similarity=0.15/dimensions=256/ngram_min=3/ngram_max=4/include_tokens=true`），`rag.py` `INDEX_VERSION=2`，新增 `build_embedding_runtime`/`embedding_info`、配置字段校验、混合打分 `BM25 + weight * cosine * 10 * chunk.weight` 与 `embedding_score`，默认关闭保持 BM25 排序/分数零回归 ✅；新增 `embedding-info [--json]` CLI、配置错误 stdout `RAG ERROR` 退 2、`check` 返回 `invalid RAG config` 并点名 `config.embedding.*` 漂移 ✅；`agent/mcp/server.py` 升 1.4.0（`search_knowledge` 说明/`embedding_score`、S30 审计路径），`agent/manifest.json` 同步 S30/1.4.0/`offline-bm25+optional-hybrid-embedding`/embedding 元数据与 2 个嵌入入口（12 tools/10 资源模式/17 资源条目不变）✅；RAG 测试 11→18 项（7 新增：注册表/未知后端、确定性/归一化/相似度、拼写容错召回、默认零回归、weight/min_similarity、配置校验与 CLI、配置漂移），交付测试 15→16 项（新增默认关闭与 manifest 断言、更新 1.4.0/S30 审计与 config 资源断言）✅；`.csiv/s30/negative_proof.py` 9 类（原 7 类 + 未知 embedding backend 点名 + embedding 配置漂移点名字段）全点名 `NEGATIVE_PROOF_OVERALL=0` ✅；CI `agent-delivery` 追加 `python agent/rag/rag.py embedding-info` 并切 S30 审计（12 job 定义/13 运行 job 不变，`format` 仍仅 clang-format）✅；新增 S30 报告/overview §4.32/roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新并重建 RAG 索引 ✅；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 18/18、交付测试 16/16、benchmark 测试 5/5、`RAG INDEX CHECK OK`（sources=53）、`embedding-info` 默认 disabled/none、负向证明 9 类 `NEGATIVE_PROOF_OVERALL=0`、`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`、`python agent/benchmark_summary.py check`、CI 配置 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S30 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S30_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿 run `52125388552`（`caa91ea`）与 `52125983838`（`1619c38`）均 13/13 success，最终 HEAD run 见 `.csiv/s30/执行报告.md` §6。
- **结果摘要**：RAG 在默认纯 BM25 零回归的前提下获得可配置嵌入插件接缝与可复现的拼写容错召回；配置漂移和未知后端都会显式点名失败，未引入模型/网络/第三方包。
- **Θ 修订**：确立「嵌入插件默认关闭且不改变默认排序；确定性特征哈希不冒充学习型语义模型；索引版本 2 记录 `config.embedding` 以便 `check` 点名漂移；未知/非法 backend 与配置值错误必须点名字段并退 2；负向证明覆盖配置与漂移」口径。

### S31（2026-12-27，S31-AGENT-BOUNDARY-HARDENING）
- **上游信号**：S30 收口候选「负向测试扩展到 RAG 配置/资源/提示词更多边界」；工具 schema 与处理器校验不一致、提示词/资源 URI 边界宽松、RAG 非法配置与损坏索引载荷会静默或 traceback。
- **Delivery**：MCP 1.5.0：`call_tool` 入口按 `TOOLS[*].inputSchema` 校验必填/未知/type/enum/min/max（bool 不算 integer/number），违约 `isError=true` 点名工具与字段；`prompts/get` 按声明拒绝未知参数、要求 `goal` 为字符串（`-32602` 点名）；`resources/read` 拒绝 query/fragment/`;` 路径参数/百分号转义/双斜杠/尾斜杠/无前导斜杠/反斜杠/控制字符；RAG `validate_rag_config` 校验 `chunk_chars/chunk_overlap/bm25/sources`，`validate_index_payload` 校验顶层对象/chunks 列表/字段集与类型/行号关系/weight 并点名 `chunks[i].field`，CLI 退 2 `RAG ERROR` 无 traceback；RAG 测试 18→20 项、交付测试 16→17 项、负向证明 9→15 类（`NEGATIVE_PROOF_OVERALL=0`）；`agent/manifest.json` 同步 S31/1.5.0，CI `agent-delivery` 切 `.csiv/s31/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；文档新增 [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md) 与 overview §4.33、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步、RAG 索引重建；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 20/20、交付测试 17/17、benchmark 测试 5/5、`RAG INDEX CHECK OK`、`S31 DOC AUDIT OK`、15 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S31 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S31_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿 run `52134108856`（`f6c4244`）与 `52135069460`（`1f17735`）均 13/13 jobs success，最终 HEAD run 见 `.csiv/s31/执行报告.md` §6（汇总 `ci-two-green.json`）。
- **结果摘要**：Agent 交付包获得工具 schema、提示词参数、资源 URI 与 RAG 配置/索引载荷的显式边界校验和 15 类可证伪负向证明，默认检索行为与工具/资源数量保持不变。
- **Θ 修订**：确立「工具契约以 `inputSchema` 为单一事实源，协议层 `-32602` 与工具级 `isError` 分层；RAG 配置与索引载荷错误必须点名字段且 CLI 退 2 无 traceback；负向证明每类突变必须点名坏项并汇总 `NEGATIVE_PROOF_OVERALL=0`」口径。

### S35（2026-12-28，S35-RAG-EVAL-SUMMARY-MCP）
- **上游信号**：S34 规格卡非目标明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格；S34 评测结果仅有 CLI 输出，缺可提交机器可读摘要与只读入口；S29 `benchmark_summary.py` + `get_benchmark_summary` + `spatialai://benchmarks/summary.json` 提供同类模式。
- **Delivery**：新增 `docs/adr-0002-rag-eval-summary-mcp.md`、`agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（`schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`generated_by=agent/rag/eval_summary.py`；`dataset.path/agent/rag/eval_queries.json`+SHA-256+eval_version、实时 `index.sources/chunks/vocabulary`、完整 `evaluation`）✅；`build_summary`/`write_summary`/`check_saved_summary` 复用 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`，`build` 输出 `RAG EVAL SUMMARY BUILT ...`，`check` 一致且实时 `passed=true` rc0 `RAG EVAL SUMMARY CHECK OK ...`、陈旧/漂移/评测不通过 rc1 点名 `evaluation.metrics.*`/`evaluation.queries[*].*`、缺失/非法 JSON/非对象 rc2 无 traceback、构建数据集错误 `RAG ERROR` rc2 ✅；`agent/mcp/server.py` 升 1.8.0，新增第 13 个只读工具 `get_rag_eval_summary`（`query_id` 1..128、pattern `^[a-z0-9][a-z0-9_-]*$`、未知 query `isError` 含 `query not found`）与资源 `spatialai://rag/eval-summary.json`（rag 白名单 config/eval-summary；资源条目 18、资源模式 11、提示词 2），`run_doc_audit` 切 `.csiv/s35/doc_audit.py` ✅；`agent/manifest.json` 升 1.9.0/S35 并登记 `rag.eval.summary`/`rag_eval_summary_build`/`rag_eval_summary_check`/`rag_eval_summary_cli`/`rag_eval_summary_json`/`rag_eval_summary_adr` ✅；RAG 测试 23→26 项（`TestRagEvalSummary` 3 项）、交付测试 19→20 项（MCP 摘要工具/资源）、benchmark 测试保持 5 项；`.csiv/s35/negative_proof.py` 24→28 类（新增 `rag_eval_summary_stale_metrics`/`rag_eval_summary_missing`/`rag_eval_summary_corrupt`/`mcp_eval_summary_unknown_query`）`NEGATIVE_PROOF_OVERALL=0` ✅；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切 S35 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）✅；新增 S35 报告、overview §4.37、roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新并重建 RAG 索引，最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237` ✅；不改 C++ 源码/评测集/阈值/BM25/索引格式/默认嵌入/项目版本号，不引入第三方依赖/网络/模型，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 26/26、交付测试 20/20、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK`、28 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S35 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S35 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S35_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿与最终 HEAD 证据见 `.csiv/s35/evidence/ci-two-green.json` 与 `.csiv/s35/执行报告.md` §6。
- **结果摘要**：S34 固定评测结果获得可提交、可字段级核对新鲜度的机器可读摘要与 MCP 只读入口，CI 与本地门禁都能在索引/语料/评测集/阈值漂移时点名坏项；默认 BM25 检索行为、评测集与阈值不变，仅因 S35 文档进入语料使 MRR/nDCG 基线从 S34 的 0.6208/0.7143 变为 0.6319/0.7237，如实披露并重新生成摘要。
- **Θ 修订**：确立「评测摘要由实时评测函数生成并提交，不复制算法；新鲜度检查必须字段级比较且要求实时评测通过；缺失/损坏/构建数据错误 rc2 无 traceback；MCP 摘要工具只读且严格参数/资源白名单，未知 query 明确 `isError`；文档入库后必须按最终语料重建索引与摘要并回写实测数字」口径。



### S36（2026-12-28，S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION）
- **上游信号**：S35 收口候选「MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束」；S31–S33 已建立 `inputSchema` 单一事实源与本地 `$ref`/`allOf`/`anyOf`，但 `oneOf` 与数组约束仍缺失。
- **Delivery**：MCP 1.9.0：`_validate_value_against_schema` 新增 `oneOf`（非空列表、恰好 1 个子 schema 匹配；错误 `invalid schema for <label>: oneOf must be a non-empty list` / `<label> must match exactly one oneOf schema`）、数组 `items`（须 schema 对象，逐元素 `<label>[i]` 递归）、`minItems`/`maxItems`（非负整数、bool 拒绝；错误 `must have at least N items` / `must have at most N items`）与 `uniqueItems`（布尔；`true` 用 `json.dumps(sort_keys=True, separators=(",", ":"))` 判重并报 `<label> must contain unique items`，`false` 允许重复，`true`/`1` 不误判）；`run_doc_audit` 切 `.csiv/s36/doc_audit.py`；`agent/manifest.json` 升 1.10.0/S36；交付测试 20→21 项（新增 `test_mcp_schema_oneof_and_array_validation`），RAG 26 项、benchmark 5 项、32 类负向证明（新增 `mcp_schema_oneof`/`mcp_schema_array_items`/`mcp_schema_array_length`/`mcp_schema_array_unique`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S36 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s36-mcp-schema-oneof-array-report.md](s36-mcp-schema-oneof-array-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 21/21、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、32 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S36 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S36 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S36_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s36/evidence/ci-two-green.json` 与 `.csiv/s36/执行报告.md` §6。
- **结果摘要**：MCP 工具 schema 校验器补齐 `oneOf` 与数组 `items`/长度/唯一性约束，错误文案继续点名 schema/字段/索引；既有工具/资源/提示词面、默认 RAG 检索与 C++ 基线不变。
- **Θ 修订**：确立「`oneOf` 必须恰好匹配 1 个子 schema；数组约束关键字形状非法报 `invalid schema for <label>:`，值违约报 `<label>[i] ...`；`uniqueItems=true` 采用 JSON 规范序列化判重且不混淆布尔与整数；新校验关键字必须有独立负向证明类」口径。

### S37（2026-12-28，S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION）
- **Delivery**：MCP 1.10.0：`_validate_value_against_schema` 新增 `not` 否定与 `if/then/else` 条件校验（`not` 非 schema 对象报 `invalid schema for <label>: not must be a schema object`，命中报 `<label> must not match the not schema`）与 `if`/`then`/`else` 条件校验（`if`/`then`/`else` 形状错误点名，命中走 `then`、未命中走 `else`、缺失分支放行，分支错误返回子字段错误，如 `count must be >= 10`/`missing required argument: note`；无 `if` 时合法 `then`/`else` 忽略）；`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传（本地 `$ref` 安全边界保持，不吞远程 `$ref`）；`run_doc_audit` 切 `.csiv/s37/doc_audit.py`；`agent/manifest.json` 升 1.11.0/S37；交付测试 21→22 项（新增 `test_mcp_schema_not_and_conditional_validation`），RAG 26 项、benchmark 5 项、32→36 类负向证明（新增 `mcp_schema_not`/`mcp_schema_if_then`/`mcp_schema_if_else`/`mcp_schema_conditional_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S37 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 22/22、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、36 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S37 DOC AUDIT OK checks=464 jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S37 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S37_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s37/evidence/ci-two-green.json` 与 `.csiv/s37/执行报告.md` §6。

### S38（2026-12-30，S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION）
- **上游信号**：S37 收口候选「MCP 远程 `$ref`、元组 `items` 与 `patternProperties` 约束」；S31–S37 已建立 `inputSchema` 单一事实源与本地 `$ref`/`allOf`/`anyOf`/`oneOf`/`not`/`if/then/else`，但 `items` 仅单一 schema、对象仅固定 `properties`。
- **Delivery**：MCP 1.11.0：`_validate_value_against_schema` 新增数组元组 `items`（列表必须非空且每项为 schema 对象；空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `items must be a schema object`；`i < len(tuple)` 用 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束）与 `patternProperties`（必须为对象，否则 `...: patternProperties must be an object`；键须为合法正则，否则 `...: patternProperties pattern must be a valid regex`；值须为 schema 对象，否则 `...: patternProperties values must be schema objects`；属性先按 `properties[key]` 再按所有 `re.search` 匹配模式声明顺序校验，label `<key>`；匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回）；`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 1.12.0/S38；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 26 项、benchmark 5 项、36→40 类负向证明（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 23/23、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、40 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S38 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S38 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S38_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s38/evidence/ci-two-green.json` 与 `.csiv/s38/执行报告.md` §6。

### S39（2026-12-30，S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION）
- **上游信号**：S38 收口候选「`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展」；S38 已交付元组 `items` 与 `patternProperties`，但元组尾部元素只能无条件放行、对象未匹配键只能 `false` 判未知或放行。
- **Delivery**：MCP 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`true`/缺省放行、`false` 报 `<label> must not contain additional items`、schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时忽略）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验并透传子 schema 错误，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`；仅含该关键字的 schema 对对象值生效）；`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 1.13.0/S39；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 26 项、benchmark 5 项、40→44 类负向证明（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 24/24、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.6069 ndcg_at_k=0.6842`、44 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S39 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S39 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S39_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s39/evidence/ci-two-green.json` 与 `.csiv/s39/执行报告.md` §6。

### S40（2026-12-30，S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION）
- **上游信号**：S39 收口候选「`dependentRequired`/`propertyNames`/`contains`/远程 `$ref`」；S39 已交付 `additionalItems` 与 `additionalProperties` schema 对象，但对象属性依赖、键名约束与数组“至少一项匹配”仍缺失。
- **Delivery**：MCP 1.13.0：`_validate_value_against_schema` 补齐对象 `dependentRequired`（必须为对象、值为字符串列表；触发键存在时按排序顺序检查依赖，缺失报 `missing dependent required argument: <dep>`，畸形报 `dependentRequired must be an object`/`dependentRequired values must be lists of strings`；仅含该关键字对对象值生效）、对象 `propertyNames`（必须为 schema 对象，逐键按字符串值校验，错误标签 `property name '<key>'`，子 schema 结构/引用错误透传）与数组 `contains`（必须为 schema 对象，至少一元素匹配否则报 `<label> must contain at least one matching item`，空数组失败，子 schema 错误透传）；`run_doc_audit` 切 `.csiv/s40/doc_audit.py`；`agent/manifest.json` 升 1.14.0/S40；交付测试 24→25 项（新增 `test_mcp_schema_dependent_required_property_names_contains`），RAG 26 项、benchmark 5 项、44→50 类负向证明（新增 `mcp_schema_dependent_required`/`mcp_schema_dependent_required_guard`/`mcp_schema_property_names`/`mcp_schema_property_names_guard`/`mcp_schema_contains`/`mcp_schema_contains_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S40 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s40-mcp-schema-dependent-required-property-names-contains-report.md](s40-mcp-schema-dependent-required-property-names-contains-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 25/25、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、50 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=65 chunks=1344 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S40 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S40 audit、远程 CI `build-and-test` 复核 C++ 基线（本机 WSL 发行版不可用，本地未重跑）、本地 Git Bash `VERIFY_S40_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s40/evidence/ci-two-green.json` 与 `.csiv/s40/执行报告.md` §6。

### S41（2026-12-30，S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION）
- **上游信号**：S40 收口候选「`dependentSchemas`、`minContains`/`maxContains` 与远程 `$ref`」；S40 已交付 `dependentRequired`/`propertyNames`/`contains`，但对象条件子 schema 与数组 contains 计数上下界仍缺失。
- **Delivery**：MCP 1.14.0：`_validate_value_against_schema` 新增对象 `dependentSchemas`（必须为对象且值为 schema 对象，否则 `dependentSchemas must be an object` / `dependentSchemas values must be schema objects`；对象含触发键时按触发键排序对整个对象递归执行对应子 schema，错误标签保持原 `<label>`，首错返回，子 schema 结构/引用错误透传；仅含该关键字对对象值生效，非对象忽略）与数组 `minContains`/`maxContains`（仅在含 `contains` 时对数组值生效；非负整数且排除布尔，否则 `minContains must be a non-negative integer` / `maxContains must be a non-negative integer`；两者同时且 min>max 报 `minContains must not exceed maxContains`；默认 min=1，min==1 保持 `<label> must contain at least one matching item`，min>1 报 `<label> must contain at least {min} matching items`，超过 max 报 `<label> must contain at most {max} matching items`；`minContains=0` 允许空数组/零匹配；无 `contains` 时畸形值忽略）；不实现远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired`；`run_doc_audit` 切 `.csiv/s41/doc_audit.py`；`agent/manifest.json` 升 1.15.0/S41；交付测试 25→26 项（新增 `test_mcp_schema_dependent_schemas_min_max_contains`），RAG 26 项、benchmark 5 项、50→56 类负向证明（新增 `mcp_schema_dependent_schemas`/`mcp_schema_dependent_schemas_guard`/`mcp_schema_contains_min`/`mcp_schema_contains_min_guard`/`mcp_schema_contains_max`/`mcp_schema_contains_max_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S41 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s41-mcp-schema-dependent-schemas-min-max-contains-report.md](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 26/26、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、56 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=66 chunks=1369 vocabulary=23004`、`embedding enabled=false active=false backend=none`、`S41 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S41 audit、远程 CI `build-and-test` 复核 C++ 基线（本机 WSL 发行版不可用，本地未重跑）、本地 Git Bash `VERIFY_S41_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s41/evidence/ci-two-green.json` 与 `.csiv/s41/执行报告.md` §6。

### S42（2026-12-30，S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION）
- **上游信号**：S41 收口候选「`prefixItems`、`patternRequired` 与远程 `$ref`」；S41 已交付 `dependentSchemas` 与 `minContains`/`maxContains`，但数组前导位置约束与对象键模式覆盖仍缺失。
- **Delivery**：MCP 1.15.0：`_validate_value_against_schema` 新增数组 `prefixItems`（仅数组值生效；必须为非空 schema 对象列表，否则 `prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；按位置校验前 N 个元素为 `<label>[i]`，首错返回；与 schema 对象 `items` 组合时仅校验尾部额外元素，与元组 `items` 同时声明报 `prefixItems cannot be combined with tuple items`；无 `items` 时额外元素放行；子 schema 结构/引用错误透传）与对象 `patternRequired`（仅对象值生效；必须为非空 regex 字符串列表，否则 `patternRequired must be a non-empty list of regex strings` / `patternRequired values must be regex strings` / `patternRequired pattern must be a valid regex`；按声明顺序要求每个模式至少一个键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`；既有逐键校验优先，结构畸形先于值错误，非对象忽略）；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；`run_doc_audit` 切 `.csiv/s42/doc_audit.py`；`agent/manifest.json` 升 1.16.0/S42；交付测试 26→27 项（新增 `test_mcp_schema_prefix_items_and_pattern_required`），RAG 26 项、benchmark 5 项、56→60 类负向证明（新增 `mcp_schema_prefix_items`/`mcp_schema_prefix_items_guard`/`mcp_schema_pattern_required`/`mcp_schema_pattern_required_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S42 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s42-mcp-schema-prefix-items-pattern-required-report.md](s42-mcp-schema-prefix-items-pattern-required-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 27/27、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、60 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=67 chunks=1395 vocabulary=23096`、`embedding enabled=false active=false backend=none`、`S42 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S42 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S42_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s42/evidence/ci-two-green.json` 与 `.csiv/s42/执行报告.md` §6。

### S43（2026-12-30，S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION）
- **上游信号**：S42 收口候选「对象属性数量上下界与远程 `$ref`」；S42 已交付数组 `prefixItems` 与对象 `patternRequired`，但对象键数量上下界仍缺失，无法声明「至少/至多 N 个属性」的本地约束。
- **Delivery**：MCP 1.16.0：`_validate_value_against_schema` 新增对象 `minProperties`（仅对象值生效；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: minProperties must be a non-negative integer`；`len(value) < minProperties` 报 `<label> must have at least {minProperties} properties`，`minProperties=0` 任意对象通过）与对象 `maxProperties`（仅对象值生效；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: maxProperties must be a non-negative integer`；`len(value) > maxProperties` 报 `<label> must have at most {maxProperties} properties`，`maxProperties=0` 仅空对象通过）；两者同时声明分别做形状校验、不新增 min>max schema 错误（与 `minItems`/`maxItems` 口径一致），结构畸形先于任何值错误，值校验保持 `required` 优先且先 `minProperties` 后 `maxProperties` 返回首错；非对象忽略（含畸形值）；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；`run_doc_audit` 切 `.csiv/s43/doc_audit.py`；`agent/manifest.json` 升 1.17.0/S43；交付测试 27→28 项（新增 `test_mcp_schema_min_max_properties`），RAG 26 项、benchmark 5 项、60→64 类负向证明（新增 `mcp_schema_min_properties`/`mcp_schema_min_properties_guard`/`mcp_schema_max_properties`/`mcp_schema_max_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S43 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s43-mcp-schema-min-max-properties-report.md](s43-mcp-schema-min-max-properties-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 28/28、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、64 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=68 chunks=1419 vocabulary=23141`、`embedding enabled=false active=false backend=none`、`S43 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S43 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S43_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s43/evidence/ci-two-green.json` 与 `.csiv/s43/执行报告.md` §6。

### S44（2026-12-30，S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION）
- **上游信号**：S43 收口候选「数值约束与远程 `$ref`」；S43 已补齐对象 `minProperties`/`maxProperties`，但数值分支仅支持 `minimum`/`maximum` 且缺少 schema 形状校验，`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 会被忽略。
- **Delivery**：MCP 1.17.0：`_validate_value_against_schema` 数值分支为 `minimum`/`maximum` 增加有限数值形状校验（排除 `bool`/`NaN`/`Inf`，畸形报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number`），新增 `exclusiveMinimum`/`exclusiveMaximum`（有限数值，畸形报 `exclusiveMinimum must be a number` / `exclusiveMaximum must be a number`，`value <= exclusiveMinimum` 报 `<label> must be > X`，`value >= exclusiveMaximum` 报 `<label> must be < X`）与 `multipleOf`（有限数值、排除 `bool` 且 >0，畸形报 `multipleOf must be a positive number`，用 `quotient=value/multipleOf` 与 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` 判定，0 与负整倍数放行，超大整数除法溢出回落整数取模，违约报 `<label> must be a multiple of X`）；五个关键字仅对 JSON 数值值（`int`/`float` 且排除 `bool`）生效，非数值值忽略全部数值关键字及畸形值；数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 校验形状再做值校验并返回首错，`type` 错误先于数值关键字，不新增跨关键字 min>max schema 错误；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；`run_doc_audit` 切 `.csiv/s44/doc_audit.py`；`agent/manifest.json` 升 1.18.0/S44；交付测试 28→29 项（新增 `test_mcp_schema_numeric_constraints_validation`），RAG 26 项、benchmark 5 项、64→68 类负向证明（新增 `mcp_schema_numeric_bounds`/`mcp_schema_numeric_bounds_guard`/`mcp_schema_multiple_of`/`mcp_schema_multiple_of_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S44 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s44-mcp-schema-numeric-constraints-report.md](s44-mcp-schema-numeric-constraints-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 29/29、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、68 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=69 chunks=1449 vocabulary=23252`、`embedding enabled=false active=false backend=none`、`S44 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S44 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S44_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s44/evidence/ci-two-green.json` 与 `.csiv/s44/执行报告.md` §6。

### S45（2026-12-30，S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION）
- **上游信号**：S44 收口候选「`const`/`enum` 与远程 `$ref`」；S44 已补齐数值约束，但 `const` 仍被忽略、`enum` 仅有 `value in enum` 且没有形状校验，Python `==` 会把 `True`/`1` 与 `False`/`0` 混同。
- **Delivery**：MCP 1.18.0：`_validate_value_against_schema` 实现 `const`（合法 JSON 值形状校验，畸形报 `invalid schema for <label>: const must be a JSON value`；值按 `_json_values_equal` 比较，bool 与数值区分、`1 == 1.0`、NaN 永不相等、None/字符串/列表/对象递归相等，违约报 `<label> must equal <const>`）与 `enum`（非空列表且候选均为合法 JSON 值，畸形报 `invalid schema for <label>: enum must be a non-empty list` / `enum values must be JSON values`；值须匹配至少一候选，违约报 `<label> must be one of: <choices>`）；顺序为 `type` 先于形状，`const` 形状先于 `enum` 形状，形状先于所有值错误，对象/数组既有子校验先于 `const`/`enum` 值错误，`const` 值先于 `enum` 值且均先于数值/字符串关键字；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；`run_doc_audit` 切 `.csiv/s45/doc_audit.py`；`agent/manifest.json` 升 1.19.0/S45；交付测试 29→30 项（新增 `test_mcp_schema_const_and_enum_validation`），RAG 26 项、benchmark 5 项、68→72 类负向证明（新增 `mcp_schema_const`/`mcp_schema_const_guard`/`mcp_schema_enum`/`mcp_schema_enum_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S45 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s45-mcp-schema-const-and-enum-report.md](s45-mcp-schema-const-and-enum-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 30/30、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、72 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=70 chunks=1473 vocabulary=23372`、`embedding enabled=false active=false backend=none`、`S45 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S45 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S45_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s45/evidence/ci-two-green.json` 与 `.csiv/s45/执行报告.md` §6。

### S46（2026-12-30，S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS）
- **上游信号**：S45 收口候选「`unevaluatedProperties`/`unevaluatedItems`」；校验器仍忽略这两个关键字且未收集已求值注记，已通过 `csiv-runtime upstream report --submit` 向 `walkzzz/spatial-ai#1` 提交缺口记录。
- **Delivery**：MCP 1.19.0：`_validate_value_against_schema` 新增 `unevaluatedProperties` 与 `unevaluatedItems`（仅对象/数组值生效；必须为布尔或 schema 对象，畸形分别报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`）；新增 `_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 及 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 的已求值键与下标；leftover 键按排序处理，`false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验；leftover 下标按顺序处理，`false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验；`type` 错误先于形状错误，既有对象/数组错误先于 unevaluated 值错误，`const`/`enum` 仍在其后；不实现远程 `$ref` 与 `$dynamicRef`；`run_doc_audit` 切 `.csiv/s46/doc_audit.py`；`agent/manifest.json` 升 1.20.0/S46；交付测试 30→31 项（新增 `test_mcp_schema_unevaluated_properties_and_items_validation`），RAG 26 项、benchmark 5 项、72→76 类负向证明（新增 `mcp_schema_unevaluated_properties`/`mcp_schema_unevaluated_properties_guard`/`mcp_schema_unevaluated_items`/`mcp_schema_unevaluated_items_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S46 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s46-mcp-schema-unevaluated-properties-items-report.md](s46-mcp-schema-unevaluated-properties-items-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 31/31、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、76 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526`、`embedding enabled=false active=false backend=none`、`S46 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S46 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S46_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s46/evidence/ci-two-green.json` 与 `.csiv/s46/执行报告.md` §6。
### S47（2026-12-30，S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION）
- **上游信号**：S46 收口候选「JSON Schema `type` 联合与 `null` 类型」；`_schema_type_ok` 仅识别六种类型且未知类型静默放行，`"null"` 与未知类型字符串未被校验，`type` 数组联合未支持。
- **Delivery**：MCP 1.20.0：`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状校验（非字符串/非列表、空列表、非字符串元素、未知类型名分别报 `invalid schema for <label>: type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`），`type` 联合（`type union`，按声明顺序匹配任一类型，失败报 `<label> must be one of: ...`）；`type` 形状与值校验先于 `const`/`enum` 形状校验，对象/数组关键字按值类型分支执行；不实现远程 `$ref` 与 `$dynamicRef`；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；`agent/manifest.json` 升 1.21.0/S47；交付测试 31→32 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 26 项、benchmark 5 项、76→80 类负向证明（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S47 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 32/32、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、80 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S47 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S47 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S47_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s47/evidence/ci-two-green.json` 与 `.csiv/s47/执行报告.md` §6。

### S48（2026-12-30，S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION）
- **上游信号**：S47 收口候选「本地 `$anchor` 与 plain-name `$ref`」；`_resolve_local_ref` 仅支持 `#` 与 `#/...`，`#name` 报 unsupported，`$anchor` 无形状校验。
- **Delivery**：MCP 1.21.0：`_resolve_local_ref` 支持 `#<anchor>`（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE`/`_collect_anchor_matches` 仅遍历 schema 位置不遍历数据值，`$anchor` 形状校验报 `invalid schema for <label>: $anchor must be a valid anchor name`，未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`（schema 错误），非法片段报 `unsupported schema reference: #...`，循环报 `schema reference cycle: #<name>`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；`agent/manifest.json` 升 1.22.0/S48；交付测试 32→33 项（新增 `test_mcp_schema_anchor_and_local_ref_validation`），RAG 26 项、benchmark 5 项、80→84 类负向证明（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S48 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 33/33、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、84 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S48 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S48 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S48_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s48/evidence/ci-two-green.json` 与 `.csiv/s48/执行报告.md` §6。

### S49（2026-12-30，S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION）
- **上游信号**：S48 收口候选继续加固 MCP schema 校验器；`$defs`/`definitions` 容器与元数据关键字此前被静默忽略。
- **Delivery**：MCP 1.22.0：`_validate_value_against_schema` 在 `$anchor` 后、`allOf` 前新增 `$defs`/`definitions` 容器形状（对象且值为 schema 对象）与元数据形状（`title`/`description`/`$comment` 字符串、`deprecated`/`readOnly`/`writeOnly` 布尔、`examples` 列表 JSON 值、`default` JSON 值）；固定顺序 `$defs`→`definitions`→`title`→`description`→`$comment`→`deprecated`→`readOnly`→`writeOnly`→`examples`→`default`，schema-wide 生效，`$ref`/`$anchor` 错误先于本组；`$defs`/`definitions` 继续可作 `#/...` 与 `#name` 引用目标并参与 `_collect_evaluated`；不实现远程 `$ref`/`$dynamicRef`；`run_doc_audit` 切 `.csiv/s49/doc_audit.py`；`agent/manifest.json` 升 1.23.0/S49；交付测试 33→34 项（新增 `test_mcp_schema_defs_and_metadata_validation`），RAG 26 项、benchmark 5 项、84→88 类负向证明（新增 `mcp_schema_defs_containers`/`mcp_schema_defs_containers_guard`/`mcp_schema_metadata_annotations`/`mcp_schema_metadata_annotations_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S49 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s49-mcp-schema-defs-metadata-report.md](s49-mcp-schema-defs-metadata-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 34/34、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`、88 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S49 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S49 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S49_OVERALL=0`；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s49/evidence/ci-two-green.json` 与 `.csiv/s49/执行报告.md` §6。

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。

S50（S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION）：MCP 1.23.0 / manifest 1.24.0；字符串 `format` 形状与 10 种格式校验（`_SUPPORTED_FORMATS`：email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex），错误文案 `format must be a string`、`unknown format: <format>`、`<label> must be a valid <format>`；交付测试 35 项、负向证明 92 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s50/doc_audit.py`，报告 [s50-mcp-schema-string-format-report.md](s50-mcp-schema-string-format-report.md)，`S50 DOC AUDIT OK`。

S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）：MCP 1.24.0 / manifest 1.25.0；为字符串长度上下界与正则关键字补齐 schema-wide 形状校验（非负整数、必须为字符串且可编译正则），固定顺序位于 format 之后、allOf 之前；值校验顺序不变；交付测试 36 项、负向证明 96 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`，报告 [s51-mcp-schema-string-keyword-shape-report.md](docs/s51-mcp-schema-string-keyword-shape-report.md)，`S51 DOC AUDIT OK`。

S52（S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.25.0 / manifest 1.26.0；对象结构关键字 `properties`/`required` 的 schema-wide 形状校验位于字符串关键字形状校验之后、allOf 之前，固定顺序 `properties`→`required`（`properties` 必须对象且值为 schema 对象，`required` 必须为唯一字符串列表，空列表合法），既有对象实例校验与错误优先级不变；交付测试 37 项、负向证明 100 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s52/doc_audit.py`，报告 [s52-mcp-schema-object-structure-keyword-shape-report.md](docs/s52-mcp-schema-object-structure-keyword-shape-report.md)，`S52 DOC AUDIT OK`。

S53（S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION）：MCP 1.26.0 / manifest 1.27.0；字符串内容注解关键字 `contentEncoding`/`contentMediaType` 必须为字符串、`contentSchema` 必须为 schema 对象，schema-wide 形状校验位于对象结构关键字（`properties`/`required`）之后、`allOf` 之前，固定顺序 contentEncoding→contentMediaType→contentSchema，错误文案 `invalid schema for <label>: contentEncoding must be a string`、`contentMediaType must be a string`、`contentSchema must be a schema object`；交付测试 38 项、负向证明 104 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s53/doc_audit.py`，报告 [s53-mcp-schema-string-content-keyword-shape-report.md](docs/s53-mcp-schema-string-content-keyword-shape-report.md)，`S53 DOC AUDIT OK`。

S54（S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION）：MCP 1.27.0 / manifest 1.28.0；方言/标识关键字 `$id`/`$schema`/`$dynamicRef` 必须为字符串、`$dynamicAnchor` 必须为合法锚点名、`$vocabulary` 必须为字符串到布尔的映射对象；数组关键字 `minItems`/`maxItems` 必须为非负整数、`uniqueItems` 必须为布尔；均为 schema-wide 形状校验，`$anchor` 之后按 `$id`→`$schema`→`$dynamicRef`→`$dynamicAnchor`→`$vocabulary` 顺序、数组关键字在 `contentSchema` 之后、`allOf` 之前按 `minItems`→`maxItems`→`uniqueItems` 顺序；交付测试 39 项、负向证明 110 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s54/doc_audit.py`，报告 [s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md](docs/s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md)，`S54 DOC AUDIT OK`。

S55（S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION）：MCP 1.28.0 / manifest 1.29.0；数值关键字 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（非布尔、非 NaN/Inf）、`multipleOf` 必须为有限正数；均为 schema-wide 形状校验，位于数组关键字 `minItems`/`maxItems`/`uniqueItems` 之后、`allOf` 之前，固定顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`；错误文案 `minimum must be a number`、`maximum must be a number`、`exclusiveMinimum must be a number`、`exclusiveMaximum must be a number`、`multipleOf must be a positive number`；交付测试 40 项、负向证明 114 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s55/doc_audit.py`，报告 [s55-mcp-schema-numeric-keyword-shape-report.md](docs/s55-mcp-schema-numeric-keyword-shape-report.md)，`S55 DOC AUDIT OK`。
S56（S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.29.0 / manifest 1.30.0；数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 形状校验 schema-wide（`items` 必须 schema 对象或非空元组；`prefixItems` 必须非空 schema 对象列表且不得与元组 `items` 组合；`additionalItems`/`unevaluatedItems` 必须布尔或 schema 对象；`contains` 必须 schema 对象；`minContains`/`maxContains` 必须非负整数且 `minContains` 不得大于 `maxContains`），位于数值关键字（`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`）之后、`allOf` 之前，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`；错误文案 `items must be a schema object`、`items tuple must be a non-empty list of schema objects`、`items tuple must contain schema objects`、`prefixItems must be a non-empty list of schema objects`、`prefixItems must contain schema objects`、`prefixItems cannot be combined with tuple items`、`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`、`contains must be a schema object`、`minContains must be a non-negative integer`、`maxContains must be a non-negative integer`、`minContains must not exceed maxContains`；交付测试 41 项、负向证明 118 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s56/doc_audit.py`，报告 [s56-mcp-schema-array-structure-keyword-shape-report.md](docs/s56-mcp-schema-array-structure-keyword-shape-report.md)，`S56 DOC AUDIT OK`。
S57（S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.30.0 / manifest 1.31.0；对象结构关键字 `patternProperties`/`additionalProperties`/`unevaluatedProperties`/`dependentRequired`/`propertyNames`/`dependentSchemas`/`minProperties`/`maxProperties`/`patternRequired` 形状校验 schema-wide（`patternProperties` 必须对象且 pattern 为合法正则字符串、values 为 schema 对象；`additionalProperties`/`unevaluatedProperties` 必须布尔或 schema 对象；`dependentRequired` 必须对象且值为字符串列表；`propertyNames` 必须 schema 对象；`dependentSchemas` 必须对象且值为 schema 对象；`minProperties`/`maxProperties` 必须非负整数；`patternRequired` 必须非空正则字符串列表），位于数组结构关键字之后、`allOf` 之前，固定顺序 `patternProperties`→`additionalProperties`→`unevaluatedProperties`→`dependentRequired`→`propertyNames`→`dependentSchemas`→`minProperties`→`maxProperties`→`patternRequired`；错误文案 `patternProperties must be an object`、`patternProperties pattern must be a valid regex`、`patternProperties values must be schema objects`、`additionalProperties must be a boolean or schema object`、`unevaluatedProperties must be a boolean or schema object`、`dependentRequired must be an object`、`dependentRequired values must be lists of strings`、`propertyNames must be a schema object`、`dependentSchemas must be an object`、`dependentSchemas values must be schema objects`、`minProperties must be a non-negative integer`、`maxProperties must be a non-negative integer`、`patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`；交付测试 42 项、负向证明 122 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s57/doc_audit.py`，报告 [s57-mcp-schema-object-structure-keyword-shape-report.md](docs/s57-mcp-schema-object-structure-keyword-shape-report.md)，`S57 DOC AUDIT OK`。
S58（S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION）：MCP 1.31.0 / manifest 1.32.0；组合器关键字 `allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else` 形状校验 schema-wide（`allOf` 必须为列表（空列表合法）且元素为 schema 对象；`anyOf`/`oneOf` 必须为非空列表且元素为 schema 对象；`not`/`if`/`then`/`else` 必须为 schema 对象），位于对象结构关键字之后、`allOf` 执行之前，固定顺序 `allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；错误文案 `allOf must be a list`、`allOf values must be schema objects`、`anyOf must be a non-empty list`、`anyOf values must be schema objects`、`oneOf must be a non-empty list`、`oneOf values must be schema objects`、`not must be a schema object`、`if must be a schema object`、`then must be a schema object`、`else must be a schema object`；交付测试 43 项、负向证明 126 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s58/doc_audit.py`，报告 [s58-mcp-schema-combinator-keyword-shape-report.md](docs/s58-mcp-schema-combinator-keyword-shape-report.md)，`S58 DOC AUDIT OK`。
S59（S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION）：MCP 1.32.0 / manifest 1.33.0；为 MCP 工具 `inputSchema` 校验器补齐嵌套子 schema 全树形状校验（`_validate_schema_shape_tree` 在值校验通过后递归遍历 `$defs`/`definitions`/`properties`/`patternProperties`/`dependentSchemas`/`additionalProperties`/`unevaluatedProperties`/`propertyNames`/`items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`contentSchema`/`allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else`，未触达的隐藏坏子 schema 也能检出；`_validate_schema_keyword_shapes` 成为单一形状 owner，`_validate_schema_type_shape`/`_validate_schema_const_shape`/`_validate_schema_enum_shape`/`_validate_schema_node_shape` 复用；固定顺序 `$defs`→`definitions`→`properties`→`patternProperties`→`dependentSchemas`→`additionalProperties`→`unevaluatedProperties`→`propertyNames`→`items`→`prefixItems`→`additionalItems`→`unevaluatedItems`→`contains`→`contentSchema`→`allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；值校验错误与文案优先级不变）；错误文案 `schema must be an object`、`$ref must be a string`；交付测试 44 项、负向证明 130 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s59/doc_audit.py`，报告 [s59-mcp-schema-nested-subschema-shape-report.md](docs/s59-mcp-schema-nested-subschema-shape-report.md)，`S59 DOC AUDIT OK`。
