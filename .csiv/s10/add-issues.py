# -*- coding: utf-8 -*-
"""S10: record process/implementation issues found during GREEN/VERIFY."""
import json
from pathlib import Path

root = Path(r"D:\forWorkbuddy\spatial-ai")
issues = root / ".csiv" / "issues.jsonl"
entries = [
    {
        "severity": "minor",
        "stage": "GREEN",
        "summary": "GTSAM LM 报 InconsistentEliminationRequested：Values 含因子图未引用的孤立位姿/速度键",
        "detail": (
            "双后端测试多例报 'GTSAM IMU factor graph failed: An inference algorithm was called with inconsistent arguments'（gtsam::InconsistentEliminationRequested）。"
            "根因：优化前把所有位姿/速度节点都插入 gtsam::Values，但未连接任何因子（或被跳过的 IMU 边另一端）的节点没有出现在因子图中。"
            "处置：计算 pose_key_used（fixed ∪ 合法位姿边端点 ∪ 合法 IMU 边端点）与 velocity_key_used（节点 0 速度先验 ∪ 合法 IMU 边端点），只插入被引用的键，其余节点保留原位姿/初始速度；imu_solver_skips_invalid_imu_edges 与 pose-only 用例转绿。"
        ),
        "target": "project",
        "fix_hint": "GTSAM LM 前确保 Values 中每个键都至少被一个因子引用，孤立节点不要写入 Values。",
        "at": "2026-12-25T09:20:00Z",
    },
    {
        "severity": "major",
        "stage": "GREEN",
        "summary": "IMU 初始速度公式漏掉预积分比力项 R*delta_p/dt，z 向初速偏差约 1.23 m/s 致 LM 早停、ATE 0.125~0.129",
        "detail": (
            "初版 v_from = delta_t/dt - gravity*(0.5*dt) 漏掉 R_from*delta_p/dt；probe 证实初值代价约 5.4e6，LM 4 次迭代即停，ATE 0.125~0.129。"
            "处置：改用一次预积分的 PreparedImuEdge{duration,pim}，v_from=(p_to-p_from)/dt-0.5*g*dt-R_from*delta_p/dt，"
            "v_to=v_from+g*dt+R_from*delta_v，多边端点取平均；修复后基准 ATE 0.00753 m、陀螺/加计偏置误差 0.0023/0.0206，单测 imu_pose_graph_recovers_helix_pose_and_bias 与 imu_factor_graph_beats_pose_only_and_anchors 通过。"
        ),
        "target": "project",
        "fix_hint": "IMU 预积分因子图的初始速度要用预积分 delta_p/delta_v 与重力联合校正，而非只扣重力项。",
        "at": "2026-12-25T09:45:00Z",
    },
    {
        "severity": "minor",
        "stage": "GREEN",
        "summary": "零依赖预积分与 GTSAM PIM 一致性测试容差 1e-9 过严（实测差 1.8e-7~9.1e-7）",
        "detail": (
            "imu_preintegration_matches_gtsam 在 /WX 双后端构建下失败。probe 实测同一变输入流（100 步）最大绝对差 |dR|=3.7e-7、|dV|=9.1e-7、|dP|=1.8e-7（GTSAM TangentPreintegration 内部偏置切空间级数）；"
            "常值输入流差 <=2e-15。处置：容差放宽为 1e-5 并在用例注释与报告中记录实测值；用例通过。"
        ),
        "target": "project",
        "fix_hint": "跨实现数值一致性容差须先测实数再定；报告中必须写实测最大误差。",
        "at": "2026-12-25T10:00:00Z",
    },
    {
        "severity": "minor",
        "stage": "GREEN",
        "summary": "螺旋测试/基准的位姿边噪声与 IMU 权重同量级，导致真值附近优化仍被位姿噪声拉偏且偏置 z 不可观",
        "detail": (
            "probe5 显示真值初始化下 truth+edges 优化后 err=0.091、ATE≈0.034，陀螺偏置 z 估计 0.0095 vs 真值 0.03；IMU-only 时偏置不可观。"
            "处置：位姿边改为每 4 节点一条稀疏关键帧边，噪声平移 ~0.01 m、旋转 ~0.003 rad，信息对角旋转 400/平移 100；tests/test_imu.cpp 与 benchmarks/bench_imu_factor_graph.cpp 同步修改。"
            "结果 ATE 0.00753 m、陀螺偏置误差 0.0023、加计偏置误差 0.0206，所有断言通过。"
        ),
        "target": "project",
        "fix_hint": "IMU 因子图合成验证需让关键帧位姿锚点精度远高于 IMU 噪声，且 IMU 主导轨迹以便常值偏置可观测。",
        "at": "2026-12-25T10:20:00Z",
    },
    {
        "severity": "nit",
        "stage": "VERIFY",
        "summary": "新增 4 个 C++ 文件未按仓库 .clang-format 排版（145 行违规）",
        "detail": "首次全仓 clang-format --dry-run --Werror 报 imu.hpp/imu.cpp/test_imu.cpp/bench_imu_factor_graph.cpp 145 行违规；clang-format -i 后重跑 format-check.sh 得 format_rc=0、0 行输出。",
        "target": "project",
        "fix_hint": "写新 C++ 文件后先 clang-format -i 再进构建，避免 verify 阶段返工。",
        "at": "2026-12-25T10:40:00Z",
    },
]
with issues.open("a", encoding="utf-8", newline="\n") as f:
    for entry in entries:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended", len(entries), "issues, total lines:", sum(1 for _ in issues.open(encoding="utf-8")))