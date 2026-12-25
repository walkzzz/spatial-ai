# -*- coding: utf-8 -*-
"""Close the S10 issues via the private CSIV 1.4.23 关闭问题.py."""
import subprocess
import sys
from pathlib import Path

SKILL = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\tools\@user_c9c99682\controlled-sdd-tdd-cybernetics-engineering")
PROJECT = Path(r"D:\forWorkbuddy\spatial-ai")
CLOSE = SKILL / "scripts" / "关闭问题.py"
ITEMS = [
    (
        "ISS-issuesjsonl-4d2da124",
        "改用一次预积分的 PreparedImuEdge 校正初始速度（v_i=(p_j-p_i)/dt-0.5*g*dt-R_i*delta_p/dt，v_j=v_i+g*dt+R_i*delta_v，多边取平均）；基准 ATE 0.00753 m，imu_pose_graph_recovers_helix_pose_and_bias 与 imu_factor_graph_beats_pose_only_and_anchors 锁定",
    ),
    (
        "ISS-issuesjsonl-d8592d22",
        "以 skillhub install --dir 安装私有 1.4.23 副本到 .csiv/tools/ 并 doctor PASS；.csiv/tools/ 已入 .gitignore，复盘/关闭/自我迭代全部改用私有副本",
    ),
    (
        "ISS-issuesjsonl-b40b50eb",
        "仅把被固定先验/合法位姿边/合法 IMU 边引用的位姿键与（首节点速度先验∪合法 IMU 边端点）速度键写入 Values，孤立节点保留原状态；imu_solver_skips_invalid_imu_edges 与 IMU 螺旋用例通过（118/118）",
    ),
    (
        "ISS-issuesjsonl-49d5b2da",
        "probe 实测差 |dR|=3.7e-7/|dV|=9.1e-7/|dP|=1.8e-7 后把容差定为 1e-5 并在用例注释与报告记录；imu_preintegration_matches_gtsam 通过",
    ),
    (
        "ISS-issuesjsonl-e4487283",
        "位姿边改每 4 节点稀疏关键帧边（平移 ~0.01 m、旋转 ~0.003 rad，信息对角旋转 400/平移 100），test_imu.cpp 与 bench_imu_factor_graph.cpp 同步；ATE 0.00753 m、偏置误差 0.0023/0.0206，全部断言通过",
    ),
    (
        "ISS-issuesjsonl-a91ca742",
        "4 个新 C++ 文件 clang-format -i 后重跑 .csiv/s10/format-check.sh：format_rc=0、全仓 0 违规",
    ),
]
rc_all = 0
for issue_id, resolution in ITEMS:
    cmd = [sys.executable, str(CLOSE), str(PROJECT), issue_id, "--resolution", resolution]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(issue_id, proc.returncode, (proc.stdout or "").strip()[:160])
    if proc.returncode not in (0, 3):
        print("stderr:", (proc.stderr or "")[:300])
        rc_all = 1
sys.exit(rc_all)