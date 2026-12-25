# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S13-POSE-ISAM2-L3. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S13-POSE-ISAM2-L3"]
history.insert(0, {
    "task_id": "S13-POSE-ISAM2-L3",
    "commit": head[:7],
    "report": ".csiv/s13/执行报告.md",
    "counts": {"blocker": 0, "major": 2, "minor": 2, "nit": 0},
})

state = {
    "task_id": "S13-POSE-ISAM2-L3",
    "tier": "M",
    "stage": "DONE",
    "goal": "Phase 4 PoseGraphSolver L3：GTSAM ISAM2 增量平滑后端（显式 GtsamIsam2 / const optimize 增量状态 / 追加扩展与重建规则）+ 公开 parking-garage.g2o 流式基准（终值相对差、固定零漂移、P50 与累计加速 ≥5×）",
    "spec": ".csiv/s13/规格卡.md",
    "task_card": ".csiv/s13/任务卡.md",
    "verification_matrix": ".csiv/s13/验证矩阵.md",
    "base_commit": "69e82d8",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.15.0 (private copy auto-synced via sync_publish --mode auto; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "122/122 zero-dependency ci; 133/133 dual-backend Ceres+GTSAM+H3 /WX (122 + 5 GTSAM IMU guards + 6 GTSAM ISAM2 conditional tests); 133/133 GTSAM-only /WX; 122/122 clang 18 (Clang 18.1.3)",
        "asan": "122/122 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "self_test": "ok",
        "benchmark": {
            "dataset": "benchmarks/data/parking-garage.g2o (MOLAorg/mola_test_datasets commit 514c3cc59944225b24ebf883e29851a7a752eb58)",
            "sha256": "3ac0a31bfb601d7455d451e2546655cb5dececf51a7823f57c8a7e0fe1ca6527",
            "vertices": 1661,
            "explicit_vertices": 1661,
            "edges": 6275,
            "fixed": 1,
            "chunk_nodes": 25,
            "chunks": 67,
            "iterations": 10,
            "available": True,
            "parity": "ok",
            "criterion": "ok",
            "oneshot_batch_error": 1.268388183,
            "oneshot_batch_ms": 134.579372,
            "oneshot_isam2_error": 1.26838818,
            "oneshot_isam2_ms": 92.162865,
            "oneshot_rel_diff": 2.818587369e-09,
            "oneshot_fixed_drift": 0,
            "stream_final_error": 1.268388179,
            "stream_batch_final_error": 1.268388183,
            "stream_rel_diff": 3.035467134e-09,
            "stream_fixed_drift": 0,
            "incremental_ms": {
                "p50": 4.5857655,
                "p85": 16.714428,
                "p95": 21.94143855,
                "total": 520.648337,
                "refine": 46.468946,
            },
            "batch_cold_ms": {
                "p50": 70.588846,
                "p85": 116.0613499,
                "p95": 133.3979567,
                "total": 3904.65078,
            },
            "speedup_p50": 15.39303438,
            "speedup_cumulative": 7.4995933,
            "repeat_cumulative_range": [7.06, 7.50],
            "zero_dep": {"available": False, "exit_code": 0},
            "logs": [".csiv/s13/evidence/isam2-bench.log", ".csiv/s13/evidence/zero-bench.log"],
        },
        "value_dashboard": {
            "seams": 5,
            "l1_plus": 3,
            "l2_plus": 1,
            "seam_coverage": 0.6,
            "value_realization_rate": 0.6,
            "criterion_registration_rate": 1.0,
        },
        "metrics": {
            "status": "insufficient-data",
            "p": 1.0,
            "h": None,
            "missing": ["c", "d", "e", "tau", "tfb", "f"],
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s13/evidence/verify-summary.txt",
        "report": ".csiv/s13/执行报告.md",
        "clang": "122/122 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 69,
        "issues_open": 0,
        "issues_closed": 69,
        "counts": {"blocker": 0, "major": 19, "minor": 36, "nit": 14},
        "round_new": {"blocker": 0, "major": 2, "minor": 2, "nit": 0},
        "blocking": False,
        "iterations_proposals": 25,
        "applied": 0,
    },
    "history": history,
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 0, "minor": 0, "nit": 0},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", state["task_id"], state["head"])