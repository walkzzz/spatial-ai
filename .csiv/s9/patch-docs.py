#!/usr/bin/env python3
"""S9 doc back-fill: roadmap/sprints/decisions/testing-system/environment-matrix/
CHANGELOG/README/value-ledger. Idempotent-ish: asserts each old string exists."""
import hashlib
import pathlib

ROOT = pathlib.Path('/mnt/d/forWorkbuddy/spatial-ai')


def patch(rel, pairs):
    p = ROOT / rel
    s = p.read_text(encoding='utf-8')
    for old, new in pairs:
        if new in s and old not in s:
            print(f'[skip] {rel}: already patched: {old[:48]!r}')
            continue
        if old not in s:
            raise SystemExit(f'[MISS] {rel}: {old[:80]!r}')
        s = s.replace(old, new, 1)
    p.write_text(s, encoding='utf-8')
    print(f'[ok] {rel} ({len(s)} chars)')


# ---------------- roadmap.md ----------------
patch('docs/roadmap.md', [
    ('## 1. 现状基线（Baseline，2026-12-25 S8 复核）',
     '## 1. 现状基线（Baseline，2026-12-25 S9 复核）'),
    ('| 测试 | **96 项**用例全绿，`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s） | `tests/`，CI，`.csiv/s8/evidence/ci-runs.tsv` |',
     '| 测试 | **106 项**用例全绿（96 既有 + 10 项 g2o 读取器用例），`/WX` 通过；全仓 clang-format 零违规；主 CI 稳定全绿（S8 审计时最近 15 次成功 run P50 75 s / P85 89 s / P95 93 s；S9 收口见 `.csiv/s9/evidence/`） | `tests/`，CI，`.csiv/s9/evidence/dual-tests.log` |'),
    ('S1–S7 见 sprints 记录；H3 可选后端（`SPATIALAI_WITH_H3`）正确性锚定 | `docs/environment-matrix.md` §8–§12、`docs/sprints.md` S1–S7 |',
     'S1–S9 见 sprints 记录；H3 可选后端（`SPATIALAI_WITH_H3`）正确性锚定 | `docs/environment-matrix.md` §8–§13、`docs/sprints.md` S1–S9 |'),
    ('双环成熟度 **L3（双环解耦）**；接缝能力等级 **2/5 ≥L1、0/5 达 L2**，Phase 3 退出条件**未满足**（Phase 3 保留在册）。',
     '双环成熟度 **L3（双环解耦）**；接缝能力等级 **2/5 ≥L1、0/5 达 L2**，Phase 3 退出条件**未满足**（Phase 3 保留在册）。\nS9（2026-12-25）：`PoseGraphSolver` 完成公开 g2o 数据集对照（G4 前半，4 个数据集，含回环 1661 节点 3D 图上 Ceres/GTSAM 终值相对差 3.0×10⁻⁷），仍欠 GTSAM IMU 预积分因子；接缝等级与价值兑现率不变（见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）。'),
    ('Phase 1 的「公开 g2o/KITTI 数据集对照」与外部真实索引数据集尚未完成，Phase 1 尚未退出。',
     '**S9 补记（2026-12-25）**：「公开 g2o 数据集对照」已由 S9 在 4 个公开 g2o 数据集上完成（`pose2example.txt`、`victoriaPark_reduced_1k.g2o`、`cityTrees_reduced_1k.g2o`、`parking-garage.g2o`；见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）：含回环的 `parking-garage`（1661 节点/6275 边）上 Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）vs 松弛 17.69 vs 初值 16725.44，GTSAM P50 延迟 140 ms 优于 Ceres 485 ms；KITTI 原始子集与外部真实索引数据集仍未完成，Phase 1 尚未退出。'),
    ('转入 Phase 4 backlog，见 §10 淘汰/归档记录。',
     '转入 Phase 4 backlog，见 §10 淘汰/归档记录。\n- **S9 进度（2026-12-25，[s9-pose-g2o-report.md](s9-pose-g2o-report.md)）**：G4 前半个（公开 g2o 数据集对照）完成——新增零依赖 g2o 读取器（SE2 / SE3:QUAT、显式与隐式顶点、FIX、信息矩阵重排）与 `bench_pose_graph_dataset`，Ceres 大图（>64 节点）切换稀疏 Cholesky；`PoseGraphSolver` 仍维持 **L1**（缺 IMU 因子），G4 余项为 GTSAM IMU 预积分因子。'),
    ('G4 GTSAM IMU + 公开数据集、G5 全球索引基准 |',
     'G4 GTSAM IMU（公开数据集对照已由 S9 完成，2026-12-25）、G5 全球索引基准 |'),
])

# ---------------- sprints.md ----------------
patch('docs/sprints.md', [
    ('> 说明：S0 是快速通道（2 周），S1–S9 对应 roadmap Phase 1–3。每个 sprint 列出',
     '> 说明：S0 是快速通道（2 周），S1–S8 对应 roadmap Phase 1–3，S9 起进入 Phase 4 backlog 缺口补齐（G4）。每个 sprint 列出'),
    ('## 5. 回溯案例对照（来自理论第 12 章）',
     '''### S9 — 公开 g2o 数据集位姿图对照（2 周，Phase 4 backlog G4 前半）✅ 收口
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

## 5. 回溯案例对照（来自理论第 12 章）'''),
])

# ---------------- decisions.md ----------------
patch('docs/decisions.md', [
    ('| D10 | 门禁分级阻断与豁免台账 | `enforce=true` 后仅 `enforce_gates` 列出门（`min_pass_rate`、`min_health`）阻断，其余告警并登记 `gate_exemptions.json`（负责人 + 到期日）；过期豁免不保护 | Accepted |',
     '| D10 | 门禁分级阻断与豁免台账 | `enforce=true` 后仅 `enforce_gates` 列出门（`min_pass_rate`、`min_health`）阻断，其余告警并登记 `gate_exemptions.json`（负责人 + 到期日）；过期豁免不保护 | Accepted |\n| D11 | 公开 g2o 数据集对照与读取口径 | 零依赖 g2o 读取器（SE2/SE3:QUAT、显式/隐式顶点、FIX、信息矩阵重排）+ `bench_pose_graph_dataset` 公开基准；Ceres 大图（>64 节点）稀疏 Cholesky；公开数据集对照作为位姿图接缝慢环证据口径；IMU 未接 → 维持 L1 | Accepted |'),
    ('## 决断对现有计划的影响',
     '''## D11 — 公开 g2o 数据集对照与 g2o 读取口径（`PoseGraphSolver` L1 完成定义 (b)）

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

## 决断对现有计划的影响'''),
])

# ---------------- testing-system.md ----------------
patch('docs/testing-system.md', [
    ('`tests/test_*.cpp`（96 项）', '`tests/test_*.cpp`（106 项）'),
    ('| 2 分层经济 | 96 项单测构成塔基', '| 2 分层经济 | 106 项单测构成塔基'),
    ('| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 96 项单测塔基', '| 结构倒挂 | E2E 脆弱、单测稀少 | 维持 106 项单测塔基'),
    ('| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S8，2026-12-25）**：96 项测试、`enforce=true` 分级阻断、`gate_exemptions.json` |',
     '| M3+ | 阻断态门禁启用（p/H 两门），豁免台账可审计 | **当前位置（S9，2026-12-25）**：106 项测试（96 既有 + 10 项 g2o 读取器）、`enforce=true` 分级阻断、`gate_exemptions.json` |'),
])

# ---------------- environment-matrix.md ----------------
env_path = ROOT / 'docs/environment-matrix.md'
env = env_path.read_text(encoding='utf-8')
marker = '## 13. S9 实测结果：公开 g2o 数据集位姿图对照（2026-12-25）'
if marker not in env:
    env = env.rstrip('\n') + '''

## 13. S9 实测结果：公开 g2o 数据集位姿图对照（2026-12-25）

- 环境：WSL2 Ubuntu 24.04（g++ 13.3.0、CMake 3.28.3、Ninja）；Ceres 2.2.0、GTSAM 4.2.0、Eigen 3.4.0（与 §8–§11 同版本）。
- 构建配置：`-G Ninja -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_WITH_CERES=ON -DSPATIALAI_WITH_GTSAM=ON
  -DSPATIALAI_BUILD_BENCHMARKS=ON -DSPATIALAI_WARNINGS_AS_ERRORS=ON`（configure 摘要
  `Eigen=ON OpenCV=OFF Ceres=ON GTSAM=ON SpatialIndex=ON H3=OFF Open3D=OFF`）。
- 数据获取：`bash scripts/fetch_g2o_datasets.sh`（数据集不入库，落 `benchmarks/data/`，`.gitignore` 忽略；
  `--verify-only` 只校验 SHA-256）：

| 数据集 | 来源（固定提交） | 格式 / 顶点 / 边 | SHA-256 |
|---|---|---|---|
| `pose2example.txt` | GTSAM `examples/Data` @ `18159aaa` | SE2；11 显式 / 12 边 | `578f33a41273d7e7be0bd542e9a6bc8963bbb86c33891f4851d07b633035ec8f` |
| `victoriaPark_reduced_1k.g2o` | 同上 | SE2；1000 隐式 / 999 边（忽略 LANDMARK2 606） | `468cbee16c3d0168653af6e2e8b5d24344a6b17d74781d11e0c93e6deb6f6809` |
| `cityTrees_reduced_1k.g2o` | 同上 | SE2；1000 隐式 / 999 边（忽略 LANDMARK2 406） | `d26aa4d25e4be023aa97b2c3fe121ddd43836888b54daa3d00bbc3c31c7336c5` |
| `parking-garage.g2o` | MOLA `mola_test_datasets` @ `514c3cc5` | SE3:QUAT；1661 显式 / 6275 边 | `3ac0a31bfb601d7455d451e2546655cb5dececf51a7823f57c8a7e0fe1ca6527` |

| 检查 | 实测 |
|---|---|
| 零依赖构建（`cmake --preset ci`，全 `WITH_*=OFF`） | `/WX` 通过；**106/106**（96 既有 + 10 项 g2o 读取器用例），`H=1.0`、`verdict=pass`；全仓格式 0 |
| 双后端构建（Ceres+GTSAM ON，`/WX`） | 通过；**106/106**；`bench_pose_graph` 小图误差比不变（Ceres 0.752523 / GTSAM 0.752524） |
| `pose2example.txt`（100 iter，7 rep） | 初值 6.852 → Ceres 1.09893 / GTSAM 1.09903（相对差 8.5×10⁻⁵）/ 松弛 1.5644；P50 延迟 0.73 / 1.45 / 0.26 ms |
| `victoriaPark_reduced_1k.g2o`（50 iter，5 rep） | 隐式 1000 顶点纯链，生成树初值即零残差（reduction=n/a）；P50 延迟 Ceres 3.43 / GTSAM 64.21 / 松弛 9.27 ms |
| `cityTrees_reduced_1k.g2o`（50 iter，5 rep） | 同上（忽略 LANDMARK2 406）；P50 延迟 Ceres 2.90 / GTSAM 49.37 / 松弛 10.87 ms |
| `parking-garage.g2o`（30 iter，5 rep） | 初值 16725.44 → Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69；P50 延迟 Ceres 485.24 / GTSAM 140.16 / 松弛 38.95 ms |

**结论与边界**：在含真实回环的公开 3D 位姿图（1661 节点 / 6275 边）上 Ceres 与 GTSAM 终值残差一致到
3.0×10⁻⁷、相对初值下降 1.32×10⁴ 倍，GTSAM P50 延迟优于 Ceres；两个 1000 节点 reduced 文件为纯链，
只证隐式顶点解析与规模，不计入优化收益；两后端信息矩阵仍只用对角线白化、IMU 未接（`PoseGraphSolver` 维持 L1）；
延迟分位数为 WSL2 单机测量，Ceres P85/P95 尾延迟受虚拟机调度抖动影响（见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)）。

> 注：S9 结束后默认构建测试总数为 106 项（S7/S8 章节的 96 项为当时历史记录）。
'''
    env_path.write_text(env, encoding='utf-8')
    print('[ok] docs/environment-matrix.md §13 appended')
else:
    print('[skip] docs/environment-matrix.md §13 exists')

# ---------------- CHANGELOG.md ----------------
patch('CHANGELOG.md', [
    ('### Fixed\n- `tests/test_embodied.cpp`',
     '''- S9: public g2o pose-graph benchmark — zero-dependency g2o reader (`modules/slam/include/spatialai/slam/g2o.hpp`,
  `src/g2o.cpp`; `parse_g2o_pose_graph` / `load_g2o_pose_graph`) supporting `VERTEX_SE2`/`EDGE_SE2`,
  `VERTEX_SE3:QUAT`/`EDGE_SE3:QUAT` and `FIX`, with dense ascending g2o-id mapping, default min-id anchor,
  multi-source BFS spanning-tree initialisation for implicit vertices, g2o translation-first 6x6
  information reordered into the rotated-first `Mat6` (SE2 roll/pitch regularised by yaw precision),
  ignored-landmark / malformed / rejected-edge counters and typed error codes; `bench_pose_graph_dataset`
  reporting initial/final error and latency P50/P85/P95 per backend across four public datasets
  (GTSAM `examples/Data` @ `18159aaa` and MOLA `mola_test_datasets` @ `514c3cc5`, pinned SHA-256 via
  `scripts/fetch_g2o_datasets.sh`, data gitignored); `CeresPoseGraphSolver` switches to
  `SPARSE_NORMAL_CHOLESKY` above 64 nodes (dense `DENSE_QR` kept for small graphs, small benchmark ratios
  unchanged at 0.752523 / 0.752524); 10 new tests (106 total); on loop-closed `parking-garage.g2o`
  (1661 vertices, 6275 edges) error drops 16725.44 -> 1.2683886 (Ceres) / 1.2683882 (GTSAM, relative
  difference 3.0e-7) vs 17.69 (relaxation) and GTSAM P50 latency 140 ms beats Ceres 485 ms; the two
  1000-vertex reduced SE2 files are pure odometry chains (zero initial residual) and are reported honestly
  as scale/parsing evidence only; `PoseGraphSolver` stays at L1 (no IMU factors yet). Report
  `docs/s9-pose-g2o-report.md`, ADR D11, environment-matrix section 13; evidence in `.csiv/s9/`.

### Fixed
- `tests/test_embodied.cpp`'''),
])

# ---------------- README.md / README.zh-CN.md ----------------
patch('README.md', [
    ('- [S8 dual-loop audit](docs/s8-dual-loop-audit.md) — maturity three questions, Phase 3 exit check, gate exemptions',
     '- [S8 dual-loop audit](docs/s8-dual-loop-audit.md) — maturity three questions, Phase 3 exit check, gate exemptions\n- [S9 pose-graph g2o benchmark](docs/s9-pose-g2o-report.md) — zero-dependency g2o reader (SE2 / SE3:QUAT) and public-dataset Ceres vs GTSAM vs relaxation comparison'),
])
patch('docs/README.zh-CN.md', [
    ('[s8-dual-loop-audit.md](s8-dual-loop-audit.md)（S8 双环审计：成熟度三问 / Phase 3 退出核查 / 门禁豁免台账）。',
     '[s8-dual-loop-audit.md](s8-dual-loop-audit.md)（S8 双环审计：成熟度三问 / Phase 3 退出核查 / 门禁豁免台账）、\n[s9-pose-g2o-report.md](s9-pose-g2o-report.md)（S9：零依赖 g2o 读取器与公开数据集位姿图 Ceres/GTSAM/松弛对照）。'),
    ('| `PoseGraphSolver` | slam | Ceres / GTSAM | 抽象类 + 工厂；探测到依赖时自动链接并切换 |',
     '| `PoseGraphSolver` | slam | Ceres / GTSAM | 抽象类 + 工厂；探测到依赖时自动链接并切换；零依赖 g2o 读取器（SE2 / SE3:QUAT、隐式顶点、FIX）+ 公开数据集基准（S9，见 [s9-pose-g2o-report.md](s9-pose-g2o-report.md)） |'),
])

# ---------------- value-ledger.json ----------------
import json

led_path = ROOT / 'docs/value-ledger.json'
led = json.loads(led_path.read_text(encoding='utf-8'))
led['updated'] = '2026-12-25'
led['sprint'] = 'S9-POSE-G2O-BENCH'
for seam in led['seams']:
    if seam['seam'] == 'PoseGraphSolver':
        seam['level'] = 'L1'
        seam['level_rationale'] = (
            'Ceres 2.2.0 与 GTSAM 4.2.0 真库均通过 /WX 构建与全部测试，默认零依赖构建不受影响；'
            'S9 补齐公开 g2o 数据集对照（4 个公开数据集，含回环 1661 节点 3D 图上 Ceres/GTSAM 终值相对差 3.0×10⁻⁷）；'
            'Auto 工厂与显式回退有测试锁定；双语三级注释齐备。')
        seam['criterion'] = (
            '公开数据集对照 + 合成基准：成对报告初值/终值残差（P50/P85/P95）、reduction 与延迟 P50/P85/P95，'
            '且真后端与内置松弛 parity、Ceres 与 GTSAM 终值相对差 ≤10⁻³')
        seam['criterion_met'] = True
        seam['measured'] = (
            '合成 4 节点回环图：Ceres/GTSAM 终值误差为松弛 0.7525 倍（不变）。'
            '公开 g2o 数据集（S9）：parking-garage.g2o（SE3:QUAT，1661 顶点/6275 边）初值 16725.44 → '
            'Ceres 1.2683886 / GTSAM 1.2683882（相对差 3.0×10⁻⁷）/ 松弛 17.69，P50 延迟 485/140/39 ms；'
            'pose2example.txt（SE2，11 顶点/12 边）初值 6.852 → Ceres 1.09893 / GTSAM 1.09903 / 松弛 1.5644；'
            'victoriaPark/cityTrees reduced 1k 为隐式纯链（初值残差 0，仅证规模与延迟）')
        seam['gap'] = (
            'GTSAM IMU 预积分因子未接（G4 余项，故严格口径维持 L1）；两后端信息矩阵仅对角白化；'
            'KITTI 原始子集、EDGE3/VERTEX2 方言未覆盖')
        seam['next_action'] = 'Phase 4（G4 余项）：接入 GTSAM IMU 预积分因子后在合成/公开 IMU 数据上验证并评估 L2'
        for ev in [
            'docs/s9-pose-g2o-report.md',
            'benchmarks/bench_pose_graph_dataset.cpp',
            'scripts/fetch_g2o_datasets.sh',
            'modules/slam/include/spatialai/slam/g2o.hpp',
        ]:
            if ev not in seam['evidence']:
                seam['evidence'].append(ev)
led_path.write_text(json.dumps(led, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('[ok] docs/value-ledger.json')

# ---------------- .sha256 manifest ----------------
paths = [
    'modules/slam/include/spatialai/slam/g2o.hpp',
    'modules/slam/src/g2o.cpp',
    'modules/slam/src/pose_graph_backends.cpp',
    'modules/slam/include/spatialai/slam/pose_graph_backends.hpp',
    'benchmarks/bench_pose_graph_dataset.cpp',
    'tests/test_g2o.cpp',
    'tests/data/tiny_se2.g2o',
    'scripts/fetch_g2o_datasets.sh',
    'docs/s9-pose-g2o-report.md',
]
lines = []
for rel in paths:
    p = ROOT / rel
    if p.exists():
        lines.append(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}')
    else:
        lines.append(f'MISSING  {rel}')
out = ROOT / '.csiv/s9/sha256-manifest.txt'
out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('[ok] .csiv/s9/sha256-manifest.txt')
print('\n'.join(lines))