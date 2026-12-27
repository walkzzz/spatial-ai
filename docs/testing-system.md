# 测试系统：spatial-ai 的质量控制体系

> 本文把《测试系统理论》（v1.2）落地到本仓库。理论回答「测试系统应当是什么」，
> 本文回答「在这个 C++17 + CMake 工程里，四层分别落在哪个文件、哪条命令、哪道门禁」。
> 二者配套使用：概念口径以理论为准，工程映射以本文为准。

## 0. 一句话定位

测试的目标不是「证明没有 Bug」，而是在给定成本下，把关于质量的不确定性压缩到可接受的水平。
本仓库的测试系统就是完成这一压缩的闭环装置，它由六个要素构成：

```
测试系统 TS = ⟨ O, R, M, G, F, θ ⟩
```

| 要素 | 在本仓库的落点 |
|---|---|
| **O** 被测对象与环境 | `modules/*` 九个模块 + `apps/spatialai_cli`；编译器矩阵见 `ci.yml` |
| **R** 规则集 | 本文 §1（分层规范）+ `CONTRIBUTING.md`（编码标准）+ `.clang-tidy` |
| **M** 观测与度量 | `scripts/quality_metrics.py`（状态向量 + 健康度 H）+ gcov 覆盖率 |
| **G** 决策与门禁 | `.github/workflows/ci.yml` 的 `WARNINGS_AS_ERRORS`；本文 §4 的渐进门禁 |
| **F** 反馈回路 | 缺陷 → 回归用例（`tests/`）→ 门禁规则；迭代复盘校准阈值 |
| **θ** 策略与阈值 | `scripts/quality_gates.json`（可版本化的阈值配置） |

其中 **F（反馈）是区分「测试活动」与「测试系统」的关键**。没有反馈，其余要素只是一次性工具的组合。

## 1. L1 规范层：定义「什么算过」

规范层输出可执行的「合格定义」，而不是文档里的形容词。

### 1.1 测试分层与本仓库的对应

| 层 | 内容 | 位置 | 判据 |
|---|---|---|---|
| 单元层 | 每个模块的纯逻辑与错误分支 | `tests/test_*.cpp`（170 项；零依赖构建 159 项；11 项为 GTSAM 条件用例 = 5 GTSAM IMU + 6 GTSAM ISAM2；S15 新增 2 项 RStarTree 名称/回退与 parity 用例；S16 新增 1 项自适应分桶/米制 parity 用例；S17 新增 4 项 PostGIS 用例并将 PostGIS 纳入全后端契约循环；S18 新增 4 项 PostGISGeography 测地用例；S19 新增 4 项 PostGISGeographySpheroid WGS84 椭球用例；S20 新增 5 项 PostGISPersistent 持久化/事务用例；S21 新增 5 项 PostGIS 连接池配置/复用与临时表隔离/容量超时/空闲寿命淘汰/失效恢复用例；S22 新增 6 项 PostGIS geography 持久化/事务用例；S23 新增 2 项 RStarTreeBulkLoad 选择/parity 与生命周期用例；S24 新增 3 项 OurAirports CSV 解析器/文件加载用例；S25 扩展 OurAirports PostGIS 后端基准但不新增库测试） | 全部通过，新增公开 API 必须有对应用例 |
| 接口层 | 模块间接缝与后端可替换性 | `test_slam.cpp` / `test_gis.cpp` 的 mock 后端用例 | 五处接缝的 mock 注入测试必须通过 |
| 端到端 | CLI 全链路 | `apps/spatialai_cli` 的 `demo` 子命令 | `spatialai_cli demo` 退出码 0 |
| 构建与静态 | 告警、格式、可选依赖接线 | `ci.yml` 的 `format` job + `ci` preset | `/WX`（`-Werror`）下零告警；clang-format 零差异 |

> **CI 触发面**：`ci.yml` 在 `push`/`pull_request` 上运行 Ubuntu `g++` + `clang++` 双硬门禁及可选真库/质量/格式作业；
> macOS 验证独立在 `.github/workflows/macos.yml`（手动触发 + 每周调度），避免 GitHub 托管 macOS runner
> 排队超时取消（`cancelled` 不受 `continue-on-error` 抑制）阻塞主流水线。详见 `.csiv/ci-fix/`。

### 1.2 准出判据（可机读）

一次提交允许合并，当且仅当：

1. `ctest` 全部通过，失败数 = 0（阻断级）；
2. 变更覆盖率 cΔ ≥ 阈值 θ_cΔ（告警态先观察，见 §4）；
3. 全量覆盖率不下降；
4. `-Werror` 构建通过；
5. 无未处理的阻断级缺陷。

> 结构完整性原理：任一层缺失，系统就降级。缺 L1 → 各自为政；缺 L2 → 凭感觉决策；
> 缺 L3 → 标准形同建议；缺 L4 → 重复踩坑。本仓库四层均已落地（见 §7 成熟度自评）。

## 2. L2 观测层：把运行状态变成数字

依据公理 A1「不可被观测的质量属性就无法控制」，系统用**状态向量**描述，而非「感觉还行」。

### 2.1 状态向量 S(t)

```
S(t) = ( p, cΔ, d, e, τ, t_fb, f )
```

| 分量 | 含义 | 本仓库来源 | 类型 / 健康方向 |
|---|---|---|---|
| `p` | 测试通过率 | `ctest --output-junit` 解析 | 领先 / 越高越好 |
| `cΔ` | 变更覆盖率 | `gcov` 行覆盖 ∩ `git diff` 变更行 | 领先 / 越高越好，最实用 |
| `d` | 缺陷密度（/千行） | 缺陷系统录入（脚本 `--defects` 参数） | 滞后 / 越低越好 |
| `e` | 逃逸率 | 缺陷系统「逃逸」标签（脚本 `--escaped`） | 滞后 / 越低越好，系统有效性核心 |
| `τ` | MTTR（小时） | 工单时间戳（脚本 `--mttr`） | 滞后 / 越低越好 |
| `t_fb` | 反馈时长（分钟） | CI 从 push 到结果可读的时间（脚本 `--feedback-min`） | 领先 / 越低越好 |
| `f` | Flaky 率 | 同 commit 重跑不一致（脚本 `--flaky`） | 噪声 / 越低越好 |

其中 `p / cΔ / t_fb / f` 可由 `quality_metrics.py` 从构建产物**自动采集**；
`d / e / τ` 属于组织级数据，通过命令行参数注入——理论 A1 要求它们「可被观测」，
脚本保留接口，接入缺陷系统后无需改动计算逻辑。

### 2.2 健康度 H（归一化后加权）

七个分量量纲不同，先按「可接受的最差值」归一化到 `[0,1]`，再加权：

```
p̂=p, ĉ=cΔ, d̂=min(d/10,1), ê=min(e/0.20,1), τ̂=min(τ/72,1), t̂=min(t_fb/60,1), f̂=min(f/0.05,1)

H = 0.15·p̂ + 0.25·ĉ − 0.15·d̂ − 0.25·ê − 0.10·τ̂ − 0.05·t̂ − 0.05·f̂
```

分级：`H ≥ 0.18` 健康 · `0.10 ≤ H < 0.18` 观察 · `H < 0.10` 预警。
权重取舍：`cΔ` 与 `e` 各 0.25（分别代表「预防是否到位」与「系统是否有效」）；
`t_fb` 与 `f` 权重低但不为零，防止节奏与噪声被长期忽视。

**数据完整度（completeness）**：报告同时给出被真实测量覆盖的权重比例。缺失分量的
权重会按比例重分配，使 H 始终落在同一量纲上，但完整度低于 80% 时 H 会被标记为
「provisional」——因为缺了 `cΔ` 这样的高权重项，H 不能当作最终结论。
修复观测缺口后再用它做门禁判定。

> **Goodhart 警告**：当指标变成目标，它就不再是好指标。用单一覆盖率驱动会得到大量
> 「只执行不断言」的僵尸用例。必须用逃逸率等滞后指标反向校准领先指标。脚本因此要求
> 同时报告 `cΔ` 与 `e`，不允许只看通过率。

## 3. 七条定律在仓库中的体现

| 定律 | 本仓库的机制 |
|---|---|
| 1 反馈延迟 | `ci.yml` 并行矩阵 + 分层执行；`check.sh` 本地秒级反馈，缩短内环 |
| 2 分层经济 | 170 项单测（零依赖 159）构成塔基，`demo` 只做单一端到端主链路；避免倒金字塔 |
| 3 覆盖必要不充分 | `cΔ` 是下界约束，与逃逸率 `e` 同时报告；`quality_metrics.py` 不做「覆盖率达标即放行」 |
| 4 门禁适配 | §4 的「先告警后阻断」；阈值集中在 `quality_gates.json`，可版本化、可审计 |
| 5 信噪比 | `-Werror` 消除告警噪声；Flaky 用例进隔离区（见 §5） |
| 6 逃逸守恒 | `e` 作为系统自身健康指标；逃逸缺陷必须 RCA（见 §6） |
| 7 闭环增值 | 每个缺陷强制沉淀为 `tests/` 中的回归用例 + 一条门禁规则（见 §6） |

## 4. L3 决策层：门禁与阈值

### 4.1 门禁适配律（定律 4）

门禁强度超过团队成熟度时会被绕过而失效。因此本仓库的门禁分两级：

- **告警态（`enforce=false`）**：全部门输出判定但退出码为 0，不阻断流水线；
- **阻断态（2026-12-25 起默认，D10）**：`quality_gates.json` 的 `enforce=true`，但只有 `enforce_gates`
  列出的门阻断——当前为 `min_pass_rate` 与 `min_health`（所有构建/CI 作业恒有实测值）；
  被强制门失败且无有效豁免 → 退出码 2 拦截；旧配置缺 `enforce_gates` 键时保持「全门阻断」语义。
- **豁免台账**：未强制的门（`min_diff_coverage`、`max_escape_rate`、`max_feedback_minutes`、
  `max_flaky_rate`）在 `scripts/gate_exemptions.json` 逐条登记 `gate / owner / expires / reason`；
  有效期内只保留告警，过期后不再保护（fail-safe：日期非法按过期处理），并在报告 `expired_exemptions` 列出。

阈值配置（对齐理论附录 B.1 的 B2B SaaS / 中风险档）：

```json
{
  "min_pass_rate": 1.0,
  "min_diff_coverage": 0.80,
  "max_escape_rate": 0.08,
  "max_feedback_minutes": 10,
  "max_flaky_rate": 0.02,
  "min_health": 0.18,
  "enforce": true,
  "enforce_gates": ["min_pass_rate", "min_health"]
}
```

豁免必须有负责人与到期日；无豁免审计的「临时放行」会让门禁在一次次破例中失效。
当前豁免全表与到期复盘安排见 `docs/s8-dual-loop-audit.md` §5。

### 4.2 双环耦合

```
内环（快，分钟~天）：规范 → 开发 → 观测(check.sh/ci) → 门禁 → 修正 → 回到观测
外环（慢，周~月）：双源反馈 → 分析归因 → 决策排序 → 迭代交付 → 验证沉淀 → 校准 θ
```

- 内环 → 外环：输出 `e / d / t_fb` 趋势，触发质量专项。
- 外环 → 内环：调整 `quality_gates.json` 与测试分层（提高某模块 cΔ 阈值等）。
- **稳定条件**：内环周期必须显著短于外环。若 `t_fb` 变长，质量债的累积会快于偿还。

## 5. 六类失效模式与对策

| 失效模式 | 症状 | 本仓库的对策 |
|---|---|---|
| 反馈断裂 | 做完不知道有没有用 | `--gate` 输出带 H 前后对比，迭代复盘必须回应 |
| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 170 项单测（零依赖 159）塔基，`demo` 只保留主链路 |
| 门禁虚设 | 集体绕过 CI、红灯无人管 | 告警态→阻断态渐进；豁免写进配置并留痕 |
| 指标操纵 | 覆盖达标但缺陷频发 | `cΔ` 与 `e` 同时报告，反对单一 KPI |
| 噪声淹没 | 告警疲劳 | `-Werror` 清零告警；Flaky 进隔离区，限期修复 |
| 局部最优 | 单测全绿但集成崩溃 | 五处接缝的 mock 注入测试 + `demo` 端到端 |

## 6. L4 进化层：缺陷闭环与反脆弱

**硬规则（A3 闭合性）**：每个缺陷必须走完 `缺陷 → 回归用例 → 门禁规则 → 阈值校准`，
在 `CHANGELOG.md` 的对应条目记录沉淀物。只有「修好了代码」不算闭环。

- RCA：P0/P1 缺陷必须有根因结论，结论落到「用例 / 规则 / 阈值」三者之一；
- 反脆弱：定期用故障注入（`asan` preset）在受控环境暴露弱点，把意外打击变成主动演习；
- 测试系统只对系统不对人：指标不用于个人考核，否则触发 Goodhart 效应。

## 7. 成熟度自评与跃迁

| 级别 | 特征 | 本仓库状态 |
|---|---|---|
| M1 随机型 | 无统一标准 | 已跨越 |
| M2 规范型 | 有分层与流程，数据零散 | 已跨越 |
| M3 度量型 | 覆盖率/通过率可见，CI 有基础门禁 | 已跨越（S1–S7 期） |
| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S25，2026-12-27）**：170 项测试（双后端；零依赖 159 项 = 156 既有 + 3 项 S24 OurAirports 解析器用例，GTSAM 条件用例 +11 = 5 IMU + 6 ISAM2；PostGIS+既有后端 170、Clang+PostGIS 159、ASan+libspatialindex 159）、`enforce=true` 分级阻断、`gate_exemptions.json`、公开 GeoNames PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 基准 `postgis_available=1 parity=ok criterion=ok` / `postgis_geography_available=1 parity=ok criterion=ok` / `postgis_geography_spheroid_available=1 parity=ok criterion=ok` / `postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S21 连接池生命周期基准 `postgis_pool_available=1 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok`、S22 geography 持久化基准 `geography_persistent_available=1 geography_spheroid_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok`、S23 RStarTree bulk-load 基准 `rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok availability_criterion=ok criterion=ok`、S24 OurAirports 第二数据集基准 `airports=86611 accepted=86611 skipped=0` + `parity=ok metric_parity=ok criterion=ok metric_criterion=ok overall_criterion=ok`（PostGIS 构建+DSN 另 `postgis_available=1 postgis_expected=1 postgis_parity=ok postgis_availability_criterion=ok postgis_criterion=ok`；零依赖 `available=0 expected=0`），S25 扩展 OurAirports PostGIS 后端对照 `postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_temp_isolation_ok=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`（零依赖对应 `available=0 expected=0` 且判据 ok）、CI `postgis-backend` 真实服务作业（含持久化、连接池、geography 持久化与 OurAirports 基准步骤）与 `spatialindex-backend` 真实库作业（含 bulk-load 与 OurAirports 基准步骤） |
| M4 闭环型 | 双环运转，逃逸率驱动改进 | 目标：把逃逸率/覆盖率等缺陷系统数据接入门禁作业，晋升剩余四门 |
| M5 自适应型 | 质量可预测，阈值自主优化 | 远期 |

跃迁条件：先补齐 `d/e/τ` 的自动采集与 RCA 流程，把 `e` 接入阈值动态调整，再进入 M4（S8 审计已把逃逸率数据源列为门禁豁免与 Phase 4 候选）。
**不要跨级上强度**——在 M2 上 M4 的自适应门禁只会得到被绕过的规则。

## 8. 落地清单与工具映射

| 阶段 | 动作 | 本仓库工具 |
|---|---|---|
| 立标 | 固化分层与准出判据 | 本文 §1 + `CONTRIBUTING.md` |
| 观测 | 采集 p / cΔ / t_fb / f | `scripts/quality_metrics.py` + gcov |
| 门禁 | 先告警后阻断 | `quality_gates.json` + `ci.yml` |
| 稳内环 | 分层执行，缩短反馈 | `scripts/check.sh`（本地）+ CI 矩阵 |
| 通外环 | 缺陷分级、RCA、反馈进迭代 | `CHANGELOG.md` + 迭代复盘 |
| 自适应 | 逃逸率校准阈值 | `quality_gates.json` 版本化调整 |

## 9. 使用方法

```bash
# 本地一键检查（格式 + 构建 + 测试 + 覆盖率 + 健康度报告）
./scripts/check.sh

# 单独计算健康度（无覆盖率时也可运行，cΔ 记为未知）
python3 scripts/quality_metrics.py \
  --gcov-dir build-cov \
  --output quality-report.json \
  --defects 3 --escaped 1 --mttr 9 --feedback-min 8 --flaky 0.012

# 门禁判定：默认读取 gates 同目录 gate_exemptions.json；--today 可复现到期判定
# （仅 enforce_gates 列出的门失败时退出码 2，其余告警退出码 0）
python3 scripts/quality_metrics.py --junit build/ctest-junit.xml \
  --gates scripts/quality_gates.json --today 2026-12-25

# 价值兑现率看板（校验 evidence 存在性并重生成 docs/value-dashboard.md）
python3 scripts/value_dashboard.py --check
python3 scripts/value_dashboard.py

# 输出示例：状态向量、H、分级、门禁逐项判定
# 以文档 §11.3 算例自检计算口径
python3 scripts/quality_metrics.py --self-test
```

> 实现要点：`ctest --output-junit` 的路径是相对 **test-dir** 解析的，因此脚本与
> CI 都传绝对路径，避免报告写到 `build/build/` 下。覆盖率采集对 `gcov` 使用绝对路径
> 并在临时目录中执行，且只统计 `modules/` 下的源码（排除系统头文件）。

## 10. 周报模板（附录 C 精简版）

| 字段 | 示例 |
|---|---|
| 统计周 | 2026-W52 |
| p 通过率 / cΔ 变更覆盖率 | 0.96 / 0.84 |
| d 缺陷密度 / e 逃逸率 | 3.2 / 0.06 |
| τ MTTR / t_fb 反馈时长 / f Flaky | 9.5h / 6·9min / 0.009 |
| **H 健康度** | **0.171（健康）** |
| 本周干预 | 定制分支阈值 0.80 → 0.85（依据定律 6） |

两条硬要求：**每个数字可下钻**（能定位到具体 commit/构建），**每条干预带依据**（引用定律或控制律编号）。
