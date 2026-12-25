# -*- coding: utf-8 -*-
"""Append the S10 section to .csiv/问题处置台账.md."""
from pathlib import Path

p = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\问题处置台账.md")
text = p.read_text(encoding="utf-8")
if "## S10 增补" in text:
    print("S10 section already present")
    raise SystemExit(0)
section = """

## S10 增补 — `S10-IMU-FACTOR-GRAPH`（2026-12-25，CSIV 1.4.23 私有副本）

| 编号 | 严重度 | 问题 | 处置 | 状态 |
|---|---|---|---|---|
| ISS-issuesjsonl-4d2da124 | major | IMU 初始速度公式漏掉预积分比力项 `R*delta_p/dt`，z 向初速偏差约 1.23 m/s 致 LM 早停、ATE 0.125~0.129 | 改用一次预积分的 `PreparedImuEdge` 校正：`v_i=(p_j-p_i)/dt-0.5*g*dt-R_i*delta_p/dt`、`v_j=v_i+g*dt+R_i*delta_v`，多边取平均；基准 ATE 0.00753 m；`imu_pose_graph_recovers_helix_pose_and_bias` / `imu_factor_graph_beats_pose_only_and_anchors` 锁定 | **已修复并关闭** |
| ISS-issuesjsonl-d8592d22 | minor | 共享嵌套 CSIV 目录再次被并发升级 rmtree 清空（WinError 32），`sync_publish --mode auto` 失败 | `skillhub install --dir` 安装私有 1.4.23 副本到 `.csiv/tools/`，doctor PASS，`.csiv/tools/` 入 `.gitignore`，收口脚本改用私有副本 | **已规避并关闭** |
| ISS-issuesjsonl-b40b50eb | minor | GTSAM LM 报 `InconsistentEliminationRequested`：`Values` 含因子图未引用的孤立位姿/速度键 | 只把被固定先验/合法位姿边/合法 IMU 边引用的位姿键与（首节点速度先验 ∪ 合法 IMU 边端点）速度键写入 `Values`，孤立节点保留原状态；`imu_solver_skips_invalid_imu_edges` 与螺旋用例通过（118/118） | **已修复并关闭** |
| ISS-issuesjsonl-49d5b2da | minor | 零依赖预积分与 GTSAM PIM 一致性容差 1e-9 过严（实测差 1.8e-7~9.1e-7） | 实测后容差改 1e-5 并在用例注释/报告记录实测最大误差；`imu_preintegration_matches_gtsam` 通过 | **已修复并关闭** |
| ISS-issuesjsonl-e4487283 | minor | 螺旋测试/基准位姿边噪声与 IMU 权重同量级，真值附近仍被位姿噪声拉偏且陀螺偏置 z 不可观 | 位姿边改为每 4 节点稀疏关键帧边（平移 ~0.01 m、旋转 ~0.003 rad，信息对角旋转 400/平移 100），测试与基准同步；ATE 0.00753 m、偏置误差 0.0023/0.0206 | **已修复并关闭** |
| ISS-issuesjsonl-a91ca742 | nit | 新增 4 个 C++ 文件未按 `.clang-format` 排版（145 行违规） | `clang-format -i` 后重跑 `format-check.sh`：format_rc=0、全仓 0 违规 | **已修复并关闭** |

- 新增过程问题 6 条（major 1 / minor 4 / nit 1）；jsonl 累计 **58 条**，经 `关闭问题.py` 全部关闭（major 17 / minor 29 / nit 12），
  复跑 `事后复盘.py` 得 `issues: 0 / closed: 58 / blocking: false`（rc=0）；`自我迭代.py` 生成 23 条提案（仅提案未应用）。
  证据：`.csiv/s10/`（规格卡/任务卡/验证矩阵/evidence/retro/执行报告）。
- **Θ 修订生效（D12）**：零依赖 IMU 预积分口径（右端点欧拉、i 系增量、扣常值偏置、校验规则）；零依赖 delta 与 GTSAM PIM
  允许 ≤10⁻⁵ 数值差；GTSAM IMU 因子图键布局、固定节点 `Constrained::All(6)` + 事后逐位恢复、孤立键不写入 `Values`、
  至少一个固定节点；初始速度由预积分校正估计；零依赖构建无 IMU 优化回退（工厂 `nullptr` / `FailedPrecondition`）。
- **验证 VM-1001..1016 全过**：零依赖 ci `113/113`、ASan `113/113`、双后端 `/WX` `118/118`、Clang 18 `113/113`、格式 0；
  `H=1.0 verdict=pass`；价值看板 `l2_plus=1`（`seams=5 l1_plus=2 seam_coverage=0.40 value_realization_rate=0.40 criterion_registration_rate=1.00`）；
  合成螺旋基准 `status=ok`（ATE 0.1219 m → 0.0075 m，陀螺/加计偏置误差 0.0023/0.0206，延迟 P50 3.49 ms）。
- **结论**：G4 余项（GTSAM IMU 预积分因子）闭环，`PoseGraphSolver` 达 **L2**；限制（仅合成数据、对角白化、右端点欧拉离散、
  固定节点实现口径、零依赖无 IMU 优化）如实写入 `docs/s10-imu-factor-graph-report.md` §5。
"""
p.write_text(text + section, encoding="utf-8")
print("appended S10 ledger section")