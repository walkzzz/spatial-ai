# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S12-G5-GLOBAL-INDEX-BENCH. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S12-G5-GLOBAL-INDEX-BENCH"]
history.insert(0, {
    "task_id": "S12-G5-GLOBAL-INDEX-BENCH",
    "commit": head[:7],
    "report": ".csiv/s12/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
})

state = {
    "task_id": "S12-G5-GLOBAL-INDEX-BENCH",
    "tier": "M",
    "stage": "DONE",
    "goal": "Phase 4 backlog G5：公开 GeoNames cities1000（135,233 城市）球面索引基准——零依赖解析器 + 固定 commit/SHA-256 数据脚本 + geohash/H3/暴力参考构建/查询延迟与 parity 对照",
    "spec": ".csiv/s12/规格卡.md",
    "task_card": ".csiv/s12/任务卡.md",
    "verification_matrix": ".csiv/s12/验证矩阵.md",
    "base_commit": "a81a294",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.8.0 (private copy auto-synced via sync_publish --mode auto; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "122/122 zero-dependency ci; 127/127 dual-backend Ceres+GTSAM+H3 /WX (122 + 5 GTSAM IMU guards); 127/127 GTSAM-only /WX; 122/122 clang 18 (Clang 18.1.3)",
        "asan": "122/122 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "self_test": "ok",
        "benchmark": {
            "dataset": "GeoNames cities1000 (commit f116e7280babe97675646beb4d24c8e4bc4565f7)",
            "sha256": "2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae",
            "bytes": 23121235,
            "cities": 135233,
            "accepted": 135233,
            "skipped": 0,
            "queries": 100,
            "city_queries": 80,
            "uniform_queries": 20,
            "h3_available": True,
            "parity": "ok",
            "criterion": "ok",
            "build_ms": {"brute_force": 0.785655, "geohash": 47.898913, "h3": 151.282705},
            "radius_10km_ms_p50": {"brute_force": 5.500655, "geohash": 0.015011, "h3": 16.90588},
            "radius_100km_ms_p50": {"brute_force": 5.5125695, "geohash": 0.067848, "h3": 16.8688275},
            "radius_1000km_ms_p50": {"brute_force": 5.8971925, "geohash": 0.94024, "h3": 16.936902},
            "bbox2deg_ms_p50": {"brute_force": 0.1342715, "geohash": 0.055488, "h3": 0.135348},
            "nearest_ms_p50": {"brute_force": 5.608083, "geohash": 4.56905, "h3": 5.9054455},
            "hits_avg": {"radius_10km": 6.54, "radius_100km": 264.52, "radius_1000km": 11053.18, "bbox2deg": 305.47},
            "zero_dep": {"h3_available": False, "parity": "ok", "criterion": "ok"},
            "logs": [".csiv/s12/evidence/global-index-bench-h3.log", ".csiv/s12/evidence/global-index-bench.log"],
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
        "summary": ".csiv/s12/evidence/verify-summary.txt",
        "report": ".csiv/s12/执行报告.md",
        "clang": "122/122 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 65,
        "issues_open": 0,
        "issues_closed": 65,
        "counts": {"blocker": 0, "major": 17, "minor": 34, "nit": 14},
        "round_new": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
        "blocking": False,
        "iterations_proposals": 23,
        "applied": 0,
    },
    "history": history,
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
    },
}
p.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", state["task_id"], state["head"])