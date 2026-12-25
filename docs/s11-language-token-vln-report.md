# S11 语言 token 导航策略与多色信标 VLN 报告（`S11-LANG-TOKEN-VLN`）

> 日期：2026-12-25｜档位：M（CSIV 1.4.23）｜基线 `065209c`（S10 收口，零依赖 113/113、双后端 118/118，CI 11/11 连续三绿）
> 对应：`docs/roadmap.md` §3 `NavigationPolicy` L1「规则+语言 token」、§10 Phase 4 backlog **G3** 前半；
> `docs/value-ledger.json` NavigationPolicy 判据 D8（L1 附加判据）
> 代码：`modules/embodied/include/spatialai/embodied/vla.hpp`、`modules/embodied/src/vla.cpp`、
> `tests/test_embodied.cpp`、`examples/vln_sim.cpp`；ADR：`docs/decisions.md` D13

## 1. 摘要

S6 的 D8 判据由 `BeaconVLAPolicy` 在 4 个任务上 4/4 对 `PositionOnlyBaseline` 2/4 兑现，但成功完全来自
红色信标 + 墙体的启发式视觉追踪，策略不消费语言内容；`NavigationPolicy` 因此在价值账本维持 **L0**。
S11 补齐 G3 前半（L1 规则+语言 token）：

1. **语言 token 化与解析**：`parse_navigation_instruction` 将指令折叠为小写 ASCII token，识别
   `red/green/blue/yellow` 颜色词；无颜色词时默认 `red`（兼容 S6），多色冲突或空指令返回
   `InvalidArgument`。
2. **多色地标渲染与兼容扩展**：`VLNLandmark` + `render_grid_observation(grid, agent, landmarks, ...)`
   重载；`VLNEpisodeConfig::landmarks` 为空时严格沿用 S6 单红色目标渲染，非空时渲染多色信标。
3. **`LanguageTokenVLAPolicy`**：解析指令目标颜色 → 只提取该颜色信标像素与质心 → 复用 3×3 扇区
   打分（占用门控、地标对齐、两步前瞻、历史去重）；目标色不可见返回 `NotFound`。
4. **语言条件 VLN 套件**：`make_language_vln_episode_suite()` 4 个红/蓝双信标任务（直通×2、带缺口
   竖墙、L 形绕障），`goal` 与指令颜色一致；语言盲 `BeaconVLAPolicy` 与仅位置基线均在该套件上
   失败于蓝色目标任务。
5. **测试 113 → 118（零依赖；+5 项语言/渲染/套件用例），双后端 118 → 123**；零依赖、双后端、ASan、
   Clang 18 全部通过，`/WX` 零告警，格式零违规。

**结论**：D8 增补 L1 语言条件判据后成立，`NavigationPolicy` 在价值账本升 **L1**；价值看板
`l1_plus: 2 → 3`、`seam_coverage`/`value_realization_rate` 0.40 → 0.60、`l2_plus=1` 不变。仍无真实
VLA 后端（L2），故不宣称 L2。

## 2. 接口与语义

| 符号 | 说明 |
|---|---|
| `ParsedNavigationInstruction{tokens, target_color, color_specified}` | 小写 token 序列、目标颜色词（默认 `red`）、是否显式给出颜色词 |
| `parse_navigation_instruction(instruction)` | ASCII 字母数字切分；单一颜色词（可重复）→ 指定色；多色冲突/无 token → `InvalidArgument` |
| `VLNLandmark{label, position, red, green, blue}` | 渲染用彩色地标（默认红色信标） |
| `render_grid_observation(grid, agent, landmarks, w, h, channels)` | 每个地标按方向夹到视野 `0.8*half_span`，半径 `0.45*resolution`，叠加顺序后者覆盖前者；非有限地标跳过；灰度取 `max(r,g,b)`；非法/溢出返回空 |
| `VLNEpisodeConfig::landmarks` | 为空 → S6 行为（`goal` 处单红信标）；非空 → 多色地标渲染 |
| `LanguageTokenVLAPolicy(name, step_length)` | 语言条件规则策略；`next_waypoint(obs, instruction)` 解析颜色、提取对应色像素质心并 3×3 打分；空指令/冲突色/非法步长 → `InvalidArgument`，目标色不可见 → `NotFound` |
| `make_language_vln_episode_suite()` | 4 个红/蓝双信标确定性任务 |

### 颜色像素判据与渲染

| 颜色 | 渲染 RGB | 像素识别（彩色通道） |
|---|---|---|
| red | `(255, 0, 0)` | `r>180 && g<80 && b<80` |
| green | `(0, 255, 0)` | `g>180 && r<80 && b<80` |
| blue | `(0, 0, 255)` | `b>180 && r<80 && g<80` |
| yellow | `(255, 255, 0)` | `r>180 && g>180 && b<80` |
| 墙 | `(120, 120, 120)` | `r∈(90,170) && |r-g|<20 && |g-b|<20` |
| 空地 | `(30, 30, 60)` | 其余 |

灰度通道无法区分颜色，语言策略按亮像素（`>180`）作为目标（限制已写入头文件）。

## 3. 实现要点

1. **向后兼容优先**：原有单目标渲染函数改为构造单元素 `VLNLandmark{"red beacon", goal, 255,0,0}`
   调用新重载；灰度空地仍为 30、墙 120、红信标 255，整数像素与原实现逐点一致（既有渲染用例全绿）。
2. **策略打分复用**：`BeaconVLAPolicy` 与 `LanguageTokenVLAPolicy` 共用 `analyse_image(...,
   TargetColor)` 与 `beacon_waypoint`；差异仅在目标像素颜色掩码与不可见时返回 `NotFound`。
3. **套件设计**：每任务布置红、蓝两枚信标且 `goal` 等于指令所指颜色；蓝色目标任务里红色诱饵偏离
   蓝色目标路径，语言盲 Beacon 只追红色，最终 `step_limit`（或沿红色路径不可能进入蓝色目标到达
   半径）；语言策略只追踪指令颜色，4/4 通过。
4. **错误路径**：冲突颜色词（如 `red then blue`）在解析期拒绝，避免策略静默选错目标；不支持的
   颜色词不参与词表（如 `green`/`yellow` 可在渲染单测中单独验证）；空/纯标点指令拒绝。
5. **历史去重惩罚**：`language_token_policy_navigates_language_suite` 断言相同输入重复运行的
   成功状态、步数、历史与终态位置逐字段一致。

## 4. 实测结果

### 4.1 语言条件套件对照（`example_vln_sim`，零依赖与双后端结果一致）

| 策略 | 直通（红） | 直通（蓝） | 带缺口竖墙（蓝） | L 形绕障（红） | 成功率 | 成功/累计步数 |
|---|---|---|---|---|---|---|
| `LanguageTokenVLAPolicy` | 1（15 步） | 1（15 步） | 1（12 步） | 1（24 步） | **1.00** | 4/4，66 |
| `BeaconVLAPolicy`（语言盲） | 1（15 步） | 0（30 步，step_limit） | 0（45 步，step_limit） | 1（24 步） | **0.50** | 2/4，114 |
| `PositionOnlyBaseline` | 1（10 步） | 1（10 步） | 0（6 步，collision） | 0（5 步，collision） | **0.50** | 2/4，31 |

`language_value_gap=0.5`、`language_position_gap=0.5`、`language_criterion=ok`。

### 4.2 既有 S6 套件不回退

| 策略 | 直通 | 带缺口竖墙 | L 形障碍 | 窄门 | 成功率 | 累计步数 |
|---|---|---|---|---|---|---|
| `BeaconVLAPolicy` | 1（15 步） | 1（12 步） | 1（27 步） | 1（12 步） | **1.00** | 66 |
| `PositionOnlyBaseline` | 1（10 步） | 0（collision） | 0（collision） | 1（10 步） | **0.50** | 31 |

`value_gap=0.5`、`criterion=ok`，与 S6 一致。

### 4.3 构建与测试矩阵（`.csiv/s11/evidence/`）

| 检查 | 实测 |
|---|---|
| RED | `tests/test_embodied.cpp` 追加 5 项测试后零依赖构建失败（缺 `parse_navigation_instruction` / `VLNLandmark` / `LanguageTokenVLAPolicy`），`evidence/red-compile.log` |
| 零依赖构建（`ci` preset） | `/WX` 通过；**118/118**（113 既有 + 5 项 S11 用例）；全仓格式 0；示例 rc=0 |
| 双后端构建（Ceres+GTSAM ON，`/WX`） | 通过；**123/123**（118 零依赖 + 5 项 GTSAM 守卫） |
| ASan（`asan` preset） | 通过；**118/118**，无 sanitizer 报错 |
| Clang 18 本地复现（零依赖 + BENCHMARKS=ON） | 通过；**118/118** |
| 质量门禁 | `H=1.0 verdict=pass`（enforce 两门 pass） |
| 价值看板 | `seams=5 l1_plus=3 l2_plus=1 seam_coverage=0.60 value_realization_rate=0.60 criterion_registration_rate=1.00`，`--check` rc=0 |

## 5. 限制与残余风险

- **L1 边界**：`LanguageTokenVLAPolicy` 是规则+单词颜色 token 的参考实现，不是学习型 VLA；
  不能处理组合/多跳语言（如「厨房左边的蓝色沙发之后的门」）、否定、空间关系或未知颜色词。
- **灰度限制**：单通道灰度观测无法区分颜色，语言策略退化为亮像素追踪；L2 真实 VLA 应在彩色
  图像（或更丰富观测契约）上工作。
- **合成 2D 栅格**：无真实图像纹理、连续动力学、动态障碍或 3D 仿真器（Habitat/Isaac）；套件为
  确定性合成基准，不是公开 VLN 数据集。
- **模板语法**：`VLNLandmark` 渲染以列表顺序覆盖重叠地标，未做遮挡/深度排序；套件中地标彼此分离。
- **未改边界**：不改既有单目标渲染像素语义、既有 4 任务结果、其他模块；未引入新依赖。

## 6. 判据与价值账本

- D8 增补 L1 判据（不替换原 S6 判据）：语言 token 颜色条件策略在多色信标套件上成功率 ≥0.75 且
  严格高于语言盲 `BeaconVLAPolicy` 与 `PositionOnlyBaseline`，既有 S6 套件不回退。
- `docs/value-ledger.json`：`NavigationPolicy` L0 → **L1**，`criterion_met=true`；
  看板 `l1_plus=3`、`l2_plus=1`、`seam_coverage=value_realization_rate=0.60`。
- 下一轮：经 `SimulatedVLAPolicy` 注入真实 VLA 后端（OpenVLA/RT-2 风格）或扩展组合语言推理，
  在真实观测与模型权重上兑现 L2。