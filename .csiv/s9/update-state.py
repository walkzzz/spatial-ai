# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S9-POSE-G2O-BENCH."""
import json
import pathlib

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S9-POSE-G2O-BENCH"]
history.insert(0, {
    "task_id": "S9-POSE-G2O-BENCH",
    "commit": "18686f5",
    "report": ".csiv/s9/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 6, "nit": 2},
})

state = {
    "task_id": "S9-POSE-G2O-BENCH",
    "tier": "M",
    "stage": "DONE",
    "goal": "Phase 4 backlog G4 前半：零依赖 g2o 读取器（SE2/SE3:QUAT、显式/隐式顶点、FIX、信息矩阵重排）与公开数据集基准，成对报告 Relaxation/Ceres/GTSAM 终值残差与延迟，回答 D4 revisit trigger",
    "spec": ".csiv/s9/规格卡.md",
    "task_card": ".csiv/s9/任务卡.md",
    "verification_matrix": ".csiv/s9/验证矩阵.md",
    "base_commit": "503cb0d",
    "head": "18686f5",
    "status": "done",
    "skill_version": "1.4.18 (start) -> 1.4.21 (mid-closeout resync, doctor PASS)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "106/106 (ci, asan, dual-backend Ceres+GTSAM; 96 + 10 g2o cases)",
        "asan": "106/106 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "vln_value_gap": 0.5,
        "self_test": "ok",
        "dataset_sha256": "4/4 ok (pose2example, victoriaPark_reduced_1k, cityTrees_reduced_1k, parking-garage)",
        "benchmarks": {
            "pose2example": {
                "initial_error": 6.8523916,
                "relaxation": 1.564418363,
                "ceres": 1.098933779,
                "gtsam": 1.099027292,
                "ceres_gtsam_rel_diff": "8.5e-5",
            },
            "parking-garage": {
                "initial_error": 16725.43829,
                "relaxation": 17.69276955,
                "ceres": 1.268388564,
                "gtsam": 1.268388183,
                "ceres_gtsam_rel_diff": "3.0e-7",
                "latency_p50_ms": {"relaxation": 38.95, "ceres": 485.24, "gtsam": 140.16},
            },
            "victoriaPark_reduced_1k": "implicit 1000-vertex pure chain, zero initial residual (scale/latency evidence only)",
            "cityTrees_reduced_1k": "implicit 1000-vertex pure chain, zero initial residual (scale/latency evidence only)",
            "small_graph_ratios": {"ceres": 0.752523, "gtsam": 0.752524},
        },
        "value_dashboard": {
            "seams": 5,
            "l1_plus": 2,
            "l2_plus": 0,
            "seam_coverage": 0.4,
            "value_realization_rate": 0.4,
            "criterion_registration_rate": 1.0,
        },
        "summary": ".csiv/s9/evidence/verify-summary.txt",
        "report": ".csiv/s9/执行报告.md",
    },
    "remote_ci": "pending first push",
    "retro": {
        "issues_total": 51,
        "issues_open": 0,
        "issues_closed": 51,
        "counts": {"blocker": 0, "major": 16, "minor": 24, "nit": 11},
        "round_new": {"blocker": 0, "major": 0, "minor": 6, "nit": 2},
        "blocking": False,
        "iterations_proposals": 21,
        "applied": 0,
    },
    "history": history,
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 0, "minor": 0, "nit": 0},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("state.json written for", state["task_id"])