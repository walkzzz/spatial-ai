# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S10-IMU-FACTOR-GRAPH. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "ce77b29"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S10-IMU-FACTOR-GRAPH"]
history.insert(0, {
    "task_id": "S10-IMU-FACTOR-GRAPH",
    "commit": head[:7],
    "report": ".csiv/s10/执行报告.md",
    "counts": {"blocker": 0, "major": 1, "minor": 5, "nit": 1},
})

state = {
    "task_id": "S10-IMU-FACTOR-GRAPH",
    "tier": "M",
    "stage": "DONE",
    "goal": "Phase 4 backlog G4 余项：零依赖 IMU 预积分 + GTSAM IMU 预积分因子图（ImuFactor/ConstantBias/速度先验/LM），合成解析螺旋轨迹验证 ATE/偏置/延迟，评估 PoseGraphSolver 达 L2",
    "spec": ".csiv/s10/规格卡.md",
    "task_card": ".csiv/s10/任务卡.md",
    "verification_matrix": ".csiv/s10/验证矩阵.md",
    "base_commit": "3ac4a64",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.4.23 (private copy installed via skillhub --dir; doctor PASS)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "118/118 (dual-backend Ceres+GTSAM /WX; 106 prior + 12 IMU cases); 113/113 zero-dependency ci; 113/113 clang 18",
        "asan": "113/113 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "vln_value_gap": 0.5,
        "self_test": "ok",
        "benchmarks": {
            "imu_helix": {
                "nodes": 17,
                "imu_edges": 16,
                "pose_edges": 4,
                "imu_dt": 0.01,
                "pose_dt": 0.25,
                "iterations": 40,
                "repeats": 7,
                "initial_ate_m": 0.121889,
                "pose_only_ate_m": 0.0977068,
                "imu_ate_m": 0.00753176,
                "ate_reduction_over_initial": 16.1834,
                "ate_ratio_over_pose_only": 0.0770853,
                "initial_rotation_ate_rad": 0.0360223,
                "pose_only_rotation_ate_rad": 0.0320934,
                "imu_rotation_ate_rad": 0.00532949,
                "gyro_bias_error_norm": 0.00230655,
                "accel_bias_error_norm": 0.020628,
                "imu_edges_used": 16,
                "imu_edges_skipped": 0,
                "imu_latency_ms": {"p50": 3.49171, "p85": 5.34978, "p95": 6.75371},
                "pose_only_latency_ms": {"p50": 0.355787, "p85": 0.637925, "p95": 1.0336},
            },
            "zero_dep_vs_gtsam_pim": {
                "max_abs_dR": 3.7e-7,
                "max_dV": 9.1e-7,
                "max_dP": 1.8e-7,
                "constant_input": 2e-15,
                "tolerance": 1e-5,
            },
        },
        "value_dashboard": {
            "seams": 5,
            "l1_plus": 2,
            "l2_plus": 1,
            "seam_coverage": 0.4,
            "value_realization_rate": 0.4,
            "criterion_registration_rate": 1.0,
        },
        "summary": ".csiv/s10/evidence/verify-summary.txt",
        "report": ".csiv/s10/执行报告.md",
        "clang": "113/113 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 59,
        "issues_open": 0,
        "issues_closed": 59,
        "counts": {"blocker": 0, "major": 17, "minor": 30, "nit": 12},
        "round_new": {"blocker": 0, "major": 1, "minor": 5, "nit": 1},
        "blocking": False,
        "iterations_proposals": 23,
        "applied": 0,
    },
    "history": history,
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 1, "minor": 5, "nit": 1},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", state["task_id"], state["head"])