# S8 双环闭环审计与 L3 达标评估（`S8-DUAL-LOOP-AUDIT`）

> 审计日期：2026-12-25｜依据：CSIV 1.4.18（档位 M）｜基线 `54c5ebb`（S7 收口，96/96，远端 CI 11/11 连续三绿）。
> 本文是 `docs/sprints.md` S8 的交付物，同时回答 `docs/roadmap.md` §8 的成熟度三问并核对 Phase 3 退出条件。
> 规则：**结论只认证据**；判据不满足就判不满足，缺口转 backlog 而不是把等级写高。

## 1. 审计范围与证据源

| 对象 | 证据 |
|---|---|
| 快环度量与门禁 | `scripts/quality_metrics.py`（`--self-test` 及本轮新增分级策略断言）、`scripts/quality_gates.json`、`scripts/gate_exemptions.json` |
| 价值兑现与接缝等级 | `docs/value-ledger.json` → `docs/value_dashboard.py` 生成 `docs/value-dashboard.md`；`docs/sprints.md` S0–S7；`docs/s4/s5/s6` 专项报告；`docs/decisions.md` D4–D10 |
| 远端 CI 时序 | `gh run list -R walkzzz/spatial-ai --workflow ci.yml --limit 20`（原始数据 `.csiv/s8/evidence/ci-runs.tsv`） |
| 复盘与问题闭环 | `.csiv/issues.jsonl`（38 条已全部经 `关闭问题.py` 关闭，`open=0`、`blocking=false`）、`.csiv/复盘报告.md` |
| 代码与测试规模 | 96 项 C++ 测试（本轮零改动）、`modules/` 9 模块 + `apps/` + `examples/` + `benchmarks/` 共约 1.0 万行 C++17 |

## 2. 成熟度三问（`roadmap.md` §8）

### Q1：上一次回流具体改变了哪个策略参数？

**2026-12-25，S8，CSIV 1.4.18：`scripts/quality_gates.json` 的 `enforce` 由 `false` 切为 `true`，并新增
`enforce_gates: ["min_pass_rate", "min_health"]` 分级阻断策略与 `scripts/gate_exemptions.json` 豁免台账
（决策 [D10](decisions.md)）。**

- 依据（回流输入）：`quality_gates.json` 注释写明「连续两周稳定达标后 enforce=true」；S1–S7 期间
  质量门在 CI 全部作业中持续产出 `p=1.0`、`H=1.0`、`verdict=pass`，远端 run `51627940146`、
  `51628222886`、`51628532926`、`51705468714`、`51705772918`、`51706061872` 连续成功
  （10/10 或 11/11 作业）；同时复盘台账 38 条问题全部修复关闭（`blocking=false`）。
- 为什么不是简单 `enforce=true` 全门阻断：`min_diff_coverage` 需要 gcov 构建、`max_escape_rate` /
  `max_feedback_minutes` / `max_flaky_rate` 属组织级尚未接入的数据；在 local 与 CI 的 11 个质量作业中
  它们恒为 `unknown`，全门阻断会把「无实测」误判为「失败」造成假红。故把「哪些门阻断」显式化为策略参数，
  其余四门写进豁免台账（负责人 `repo-maintainer`、到期 `2027-03-31`、原因与升级条件逐条写明）。
- 验证生效（不是纸面修改）：
  - `quality_metrics.py --self-test` 新增五组断言（分级阻断、非强制门仅告警、有效豁免降级、过期豁免失效、
    旧配置全门兼容），RED 记录为 `TypeError`，GREEN 后 rc=0；
  - CLI 场景（`.csiv/s8/evidence/`）：强制门失败（`--pass-rate 0.9`）→ rc=2 `block`；仅非强制门失败
    （`--diff-coverage 0.5`）→ rc=0 `warn` `blocking=[]`；有效豁免 → 降级 `exempt` 不阻断；
    `--today 2027-02-01` 过期豁免 → rc=2 且列入 `expired_exemptions`；去掉 `enforce_gates` 的旧配置 →
    rc=2 保持全门语义。
- 历史回流（登记在案，非本轮）：S1 把「至少一个对照基准」写入后端 DoD；S2 登记 Auto 优先级 D4；
  S3 登记索引基准口径 D5；S4 登记渲染质量判据 D6；S5 登记结构化 latent 判据 D7；S6 登记仿真成功率判据 D8；
  S7 登记球面 parity 判据 D9。更早的 S0–S7 逐条修订见 `docs/sprints.md` 各节「Θ 修订」。

### Q2：最近一次门禁豁免记录在哪？

**`scripts/gate_exemptions.json`（机器可读台账，`quality_metrics.py` 自动加载同目录台账文件）与本文 §5。**

- 每条豁免含 `gate / owner / expires / reason` 四字段；`expires` 为 `YYYY-MM-DD`，当天仍有效，次日起失效，
  解析失败按过期处理（fail-safe）。过期豁免不再保护被强制门，且会在报告 `gates.expired_exemptions` 中列出。
- 当前 4 条（均为「未纳入 `enforce_gates` 的告警门」，到期 2027-03-31）：`min_diff_coverage`、`max_escape_rate`、
  `max_feedback_minutes`、`max_flaky_rate`。升级条件写在 `reason` 中（例如 `min_diff_coverage` 在 CI 质量作业
  改为带 `--coverage` 的 gcov 构建后即可晋升为强制门）。
- 本轮之前 `roadmap.md` §8 Q2 的答案是「`enforce=false` 是策略，非豁免；需补豁免台账」——本轮补齐。

### Q3：慢环/快环滞后量级？

**快环实测 P50 = 75 s / P85 = 89 s / P95 = 93 s（最近 15 次成功 CI run）；慢环名义 sprint 2 周（1.21×10⁶ s），
滞后比约 1.6×10⁴；即使用压缩后的实际节律（S0–S7 共 8 个 sprint / 4 天 ≈ 0.5 天/sprint ≈ 4.32×10⁴ s），
比值仍约 5.8×10²。两者跨 ≥2 个数量级，满足「内环周期显著短于外环」的稳定条件。**

- 数据来源：`gh run list --workflow ci.yml --limit 20` 的 `createdAt → updatedAt` 差值，原始表
  `.csiv/s8/evidence/ci-runs.tsv`。
- 全部 20 次：`[58, 67, 68, 69, 70, 72, 75, 75, 79, 87, 87, 89, 89, 91, 93, 359, 634, 903, 904, 904]` 秒；
  4 次失败 run（`51008976733`、`51028864258`、`51317587896`、`51338338236`）中有 3 次是 15 分钟超时取消类
  （904 s ≈ GitHub 作业超时/挂起），发生在 CI-FIX 之前；最近 15 次成功 run（S5 之后，含格式清零、S6、S6-HARDEN、
  HARDEN-GP、HARDEN-GSS、S7 及 S8 前序）P50 75 s、P85 89 s、P95 93 s。
- 慢环节律：`docs/sprints.md` §1 名义 sprint 长度 2 周；实际 S0→S7 在 2026-12-22→2026-12-25 完成 8 个 sprint
  （git 日志 2026-12-22 起 34 个提交），属压缩执行；无论按名义还是压缩口径，快环均比慢环短 2 个数量级以上。
- 滞后意义：快环分钟级可发现构建/测试/门禁回归；慢环（价值判据是否兑现）需真实后端/公开数据集，周期以
  周计——这正是本轮把「接缝等级」从严判定的原因：快环 H=1.0 不能替代慢环价值兑现。

## 3. 双环成熟度等级核对（`roadmap.md` §8 升级判据）

| 升级步 | 判据（roadmap §8） | 本仓库证据 | 判定 |
|---|---|---|---|
| L1 → L2 | 补价值判据登记 + 下传/上传耦合格式 | 价值判据 D4–D9 逐接缝登记（`value-ledger.json` 判据登记率 5/5=100%）；下传格式：`ctest-junit.xml`、`quality-report.json`（含 `gates` 判定）、`docs/value-dashboard.md`；上传格式：结构 latent 自包含二进制 payload + 确定性 JSON 双形态（S5，D7）、复现证据目录 `.csiv/*/evidence/` | 达成 |
| L2 → L3 | 开关解耦 + 契约测试 + WIP 限制 | 开关解耦：8 个 `SPATIALAI_WITH_*` 编译开关（CERES/GTSAM/SPATIALINDEX/H3/OPENCV/OPEN3D/EIGEN/PYBIND11）+ `Auto` 工厂与显式回退（D4/D5/D9），默认零依赖构建永远可用；契约测试：`pose_graph_solver_contract_all_backends`、`spatial_index_contract_all_backends`、`spherical_index_contract_all_backends`、`gaussian_splat_field_boundary_contract`、`navigation_observation_contract_validation` 等逐接缝锁定；WIP 限制：`sprints.md` §1 WIP≤2、批量≤1 个真实后端，本轮串行 WIP=1（`任务卡.md`） | 达成 |
| 不贪 L4 | 需元观测 | 未承诺、未声称 | — |

**结论：双环成熟度判 L3（双环解耦）。** 该结论仅指「快慢环耦合机制」（判据登记、耦合格式、开关、契约测试、
WIP 限制）达标，**不等于** Phase 3 的接缝能力目标达成——见 §4。

## 4. 五接缝能力等级记分卡与 Phase 3 退出条件核查（从严口径）

等级定义（`roadmap.md` §3 完成定义）：达 L1 须同时满足 (a) 真实后端通过 `/WX` 构建与全部测试；
(b) 至少一个公开数据集或基准对照报告；(c) 默认零依赖构建不受影响；(d) 双语三级注释齐备。
L2 = 生产级真实后端（表中：GTSAM 因子图含 IMU 等）；L3 = 前沿（H3 球面索引等）。
机器可读账本：`docs/value-ledger.json`；自动生成看板：`docs/value-dashboard.md`。

| 接缝 | 当前等级 | 依据（严格） | 价值判据 | 兑现 | 实测 |
|---|---|---|---|---|---|
| `PoseGraphSolver` | **L1** | Ceres 2.2.0 与 GTSAM 4.2.0 真库均 /WX + 全测试通过；`bench_pose_graph` 对照报告；零依赖不受影响；三级注释齐备。IMU 因子未接、无公开数据集对照 → 不称 L2 | D4 对照基准（误差+延迟成对，parity） | 是 | P50 残差 Ceres 0.00465 / GTSAM 0.00465 vs 松弛 0.00617（0.75×）；延迟 0.104 ms / 0.364 ms vs 0.072 ms |
| `ISpatialIndex` | **L1** | libspatialindex 1.9.3 R-tree 真库 /WX 通过、10⁵ 点两档选择率+NN+构建耗时对照、与 flat parity、零依赖不受影响 | D5 索引基准口径 | 是 | 紧半径 4.08×、紧包围盒 13.75×、中包围盒 4.18×、中半径 0.99×、NN 1.45×；构建 5925 ms vs 2.99 ms |
| `RadianceField` | **L0**（工程样例） | 零依赖 3DGS PLY 加载 + 渲染质量基线 + 缓存/6σ 基准，但后端仍是高斯泼溅参考算法；无真实神经后端、无公开 3DGS 数据集（D6 明示不宣称 L1） | D6 渲染质量对照 | 否 | 12 vs 96 spl：覆盖率 0.747、PSNR 18.99 dB、MAE 0.0731、9.33 ms vs 80.76 ms；相对旧路径约 5.45×（`query_batch` 相对标量 0.999×持平） |
| `Generator` | **L0**（判据已立） | SLAT 兼容 latent 双形态编解码 + 下游消费样例就绪（D7），但真实生成后端（LRM/TRELLIS）未接 | D7 结构化 latent 无损表达 | 否 | 3 体素×2 维：payload 112 B vs JSON 232 B，逐位一致（含 NaN/±Inf/±0/int32 极值） |
| `NavigationPolicy` | **L0**（判据已立） | VLA 观测契约 + 可注入适配器 + 确定性 VLN 仿真成功率对照；策略为按占用格+信标的规则策略，未消费语言 token，无真实 VLA 后端 | D8 仿真成功率 + value_gap | 否 | Beacon 1.00（4/4，66 步）vs PositionOnly 0.50（2/4，31 步），`value_gap=0.5` |

**看板指标（`value_dashboard.py` 实测输出）**：
`seams=5 l1_plus=2 l2_plus=0 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00`。

**Phase 3 退出条件核对（`roadmap.md` §4）**：「五接缝全部 ≥L1，≥2 个达 L2；双环成熟度自评 L3」。

| 条件 | 目标 | 实测 | 判定 |
|---|---|---|---|
| 五接缝 ≥L1 | 5/5 | 2/5（`PoseGraphSolver`、`ISpatialIndex`） | **未达成** |
| ≥2 个达 L2 | ≥2 | 0/5 | **未达成** |
| 双环成熟度 L3 | L3 | L3（§3） | 达成 |

**Phase 3 结论：不退出。** 双环机制已 L3，但接缝能力目标未达成，按 roadmap §5「阶段冻结/变更有判据」
不外推为达标；Phase 3 保留在册并转 Phase 4 的能力补齐 backlog（缺口编号 G1–G5）：

| 缺口 | 接缝 | 缺什么 | 优先级 | 关闭判据 |
|---|---|---|---|---|
| G1 | `RadianceField` | 真实神经辐射场后端（小型 NeRF/Instant-NGP 桥接） | P1 | /WX + 全测试 + 公开 3DGS 数据集场景对照（D6 口径） |
| G2 | `Generator` | 真实生成后端（点扩散/LRM/TRELLIS）消费结构化 latent | P1 | 三类返回形态 + 二进制/JSON 逐位 + 公开基准对照（D7） |
| G3 | `NavigationPolicy` | 语言 token 条件化策略或真实 VLA 注入（RT-2/OpenVLA） | P1 | 同一 episode 集报告成功率与 `value_gap`（D8），不回退 |
| G4 | `PoseGraphSolver` | GTSAM IMU 预积分因子 + 公开数据集（g2o/KITTI 子集）对照 | P2 | 双向基准报告 + parity，评估 L2 |
| G5 | `ISpatialIndex` / 球面接缝 | 公开全球数据集（OSM/GeoNames 10⁵+ 点）性能对照（D9 revisit trigger） | P2 | 吞吐/延迟 P50/P85/P95 对照，不牺牲正确性 oracle |

> 说明：G1–G3 关闭后，五接缝才能全部 ≥L1、其中至少 2 个达 L2（G1/G2 或 G4）；因此 Phase 3 退出评审
> 应以 G1–G4 关闭为前提重新召开。

## 5. 门禁豁免台账摘要（与 `scripts/gate_exemptions.json` 同步）

| 门 | 当前状态 | 负责人 | 到期 | 原因与升级条件 |
|---|---|---|---|---|
| `min_pass_rate`（阈值 1.0） | **强制（enforce）** | — | — | 所有构建/CI 作业均有实测，本轮起失败即阻断（退出码 2） |
| `min_health`（阈值 0.18） | **强制（enforce）** | — | — | 同上；`H` 由 `ctest-junit.xml` 计算，恒可测 |
| `min_diff_coverage`（0.80） | 告警（豁免） | `repo-maintainer` | 2027-03-31 | 需 gcov 构建（`--gcov-dir`）；CI 质量作业未带 `--coverage`。升级条件：质量作业改覆盖率构建 |
| `max_escape_rate`（0.08） | 告警（豁免） | `repo-maintainer` | 2027-03-31 | 组织级逃逸数据未注入。升级条件：接入 `QUALITY_ESCAPED` 数据源 |
| `max_feedback_minutes`（10） | 告警（豁免） | `repo-maintainer` | 2027-03-31 | 未在门禁作业自动注入；本审计以 CI 实测 P50 75 s 单独核对 |
| `max_flaky_rate`（0.02） | 告警（豁免） | `repo-maintainer` | 2027-03-31 | 需同 commit 重跑数据。升级条件：CI 增加重跑采样 |

- 行为变更文件：`scripts/quality_metrics.py`（`evaluate_gates` 分级策略 + 豁免解析 + `--exemptions/--today`）、
  `scripts/quality_gates.json`（`enforce: true`、`enforce_gates: ["min_pass_rate","min_health"]`）、
  `scripts/gate_exemptions.json`（新增台账）。旧配置（无 `enforce_gates`）保持全门阻断语义（后向兼容自检锁定）。
- 被强制门若为 `unknown` 不直接阻断但列入 `unknown`；当前两门在所有作业都有实测值。

## 6. roadmap 淘汰/归档评审（F1 风险对策）

评审对象：`docs/roadmap.md` §3 能力地图、§4 Phase 0–3 条目、§6 风险台账。评审结果写入
[roadmap.md](roadmap.md) §10「淘汰/归档记录」，摘要：

| 条目 | 处置 | 理由 / 证据 |
|---|---|---|
| macOS 恢复进主 `ci.yml` | **归档** | 托管 macOS runner 排队取消导致整条流水线红灯；已由 `.github/workflows/macos.yml`（手动 + 周调度）替代（`.csiv/ci-fix/`，提交 `8b4cc53`） |
| 「`query_batch` 批量即加速」的原始假设 | **归档** | S4 实测 `query_batch` 相对标量 `query` 为 0.999×（持平），收益来自缓存+6σ 求值核（5.45×）；假设被证伪 |
| 注释一次性全量迁移 | **归档** | D3 改为逐接缝增量迁移，S1–S7 已随各接缝完成 |
| 全局 `enforce=true` 一次性全门阻断 | **归档** | 本审计 §5：不可测门会造成假红，改为分级 `enforce_gates` + 豁免台账（D10） |
| 动态 4DGS、可编辑 3D 生成 | **推迟（Phase 5+）** | 超出 12 个月 L3 目标，D2 不承诺 L4 |
| H3 多分辨率 / `polygonToCells` | **推迟（Phase 4）** | S7 规格卡明确非目标，D9 revisit trigger |
| G1–G5 能力补齐（见 §4） | **保留活跃（Phase 4）** | Phase 3 未退出条件，优先级 P1/P2 见缺口表 |

## 7. 本轮遗留与已知限制

- `enforce` 仅覆盖两门；其余四门为告警 + 豁免台账，到期 2027-03-31 前必须复盘续期或升级。
- 豁免台账的 `owner` 为仓库维护者角色（单人仓库无多人分工），不代表多人审批；如实记录。
- Phase 3 退出条件未满足（§4），Phase 3 保留在册；G1–G5 进入 Phase 4 backlog。
- 快慢环滞后量级用 CI run 时长与 sprint 日历做代理量测，不是控制论意义上的精确时滞估计（与 roadmap §9 边界声明一致）。
- 本审计未修改任何 C++ 代码与测试（96 项测试零改动通过，作为「治理类冲刺零回归」的对照组）。