# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S15-RSTAR-L2-PUBLIC. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S15-RSTAR-L2-PUBLIC"]
history.insert(0, {
    "task_id": "S15-RSTAR-L2-PUBLIC",
    "commit": head[:7],
    "report": ".csiv/s15/执行报告.md",
    "counts": {"blocker": 0, "major": 1, "minor": 2, "nit": 0},
})

state = {
    "task_id": "S15-RSTAR-L2-PUBLIC",
    "tier": "M",
    "stage": "DONE",
    "goal": "新增显式 SpatialIndexBackend::RStarTree 分桶 R*-tree 后端与公开 GeoNames cities1000 平面索引基准，公开基准 parity=ok 且 1° 半径 P50 加速 >=2x、2° bbox >=5x，ISpatialIndex 由 L1 升 L2；旧 Auto/RTree 与零依赖回退保持不变",
    "spec": ".csiv/s15/规格卡.md",
    "task_card": ".csiv/s15/任务卡.md",
    "verification_matrix": ".csiv/s15/验证矩阵.md",
    "base_commit": "8daf2e3",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.27.0 (private copy auto-synced via sync_publish --mode auto; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "125/125 zero-dependency ci -j; 136/136 Ceres+GTSAM+libspatialindex /WX; 136/136 GTSAM-only /WX; 125/125 zero-dependency+bench; 125/125 clang 18; 125/125 ASan/UBSan",
        "asan": "125/125 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "self_test": "ok",
        "benchmark": {
            "dataset": "benchmarks/data/cities1000.txt (GeoNames cities1000, commit f116e7280babe97675646beb4d24c8e4bc4565f7)",
            "sha256": "2da58594ccb70088a3ecefa18acf50ee129b5e05c3db207e668bfffb27bdf6ae",
            "bytes": 23121235,
            "cities": 135233,
            "accepted": 135233,
            "skipped": 0,
            "queries": 100,
            "city_queries": 80,
            "uniform_queries": 20,
            "rstar_available": True,
            "parity": "ok",
            "criterion": "ok",
            "build_ms": {"flat": 1.580137, "rstar": 70.988445, "slowdown": 44.92550013},
            "radius1deg_ms": {
                "flat": {"p50": 0.1038695, "p85": 0.12239375, "p95": 0.1789229},
                "rstar": {"p50": 0.0077935, "p85": 0.0115389, "p95": 0.0157692},
                "hits_avg": 252.56,
                "speedup": 13.32770899,
            },
            "bbox2deg_ms": {
                "flat": {"p50": 0.118874, "p85": 0.15186035, "p95": 0.16633735},
                "rstar": {"p50": 0.006923, "p85": 0.0111137, "p95": 0.01316925},
                "hits_avg": 310.72,
                "speedup": 17.17087968,
            },
            "nearest_ms": {
                "flat": {"p50": 0.098233, "p85": 0.1106495, "p95": 0.12745615},
                "rstar": {"p50": 0.0090405, "p85": 0.0133952, "p95": 0.02121155},
                "speedup": 10.86588131,
            },
            "repeat_speedup_range": {
                "radius1deg": [6.35, 13.33],
                "bbox2deg": [7.01, 17.17],
                "nearest": [6.59, 10.87],
                "rstar_build_ms": [70.99, 154.46],
            },
            "verify_rerun": {
                "log": ".csiv/s15/evidence/verify-rstar-public.log",
                "parity": "ok",
                "criterion": "ok",
                "radius1deg_speedup": 6.347486817,
                "bbox2deg_speedup": 7.404007297,
                "nearest_speedup": 6.588143999,
                "build_slowdown": 81.58760394,
            },
            "zero_dep": {"rstar_available": False, "parity": "ok", "criterion": "ok", "exit_code": 0},
            "logs": [
                ".csiv/s15/evidence/rstar-public.log",
                ".csiv/s15/evidence/zero-rstar-public.log",
                ".csiv/s15/evidence/legacy-bench.log",
            ],
        },
        "value_dashboard": {
            "seams": 5,
            "l1_plus": 3,
            "l2_plus": 2,
            "seam_coverage": 0.6,
            "value_realization_rate": 0.6,
            "criterion_registration_rate": 1.0,
        },
        "metrics": {
            "status": "insufficient-data",
            "p": 1.0,
            "h": None,
            "missing": ["c", "d", "e", "tau", "tfb", "f"],
            "loop_value_rate": 0.3,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s15/evidence/verify-summary.txt",
        "report": ".csiv/s15/执行报告.md",
        "clang": "125/125 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 80,
        "issues_open": 0,
        "issues_closed": 80,
        "counts": {"blocker": 0, "major": 23, "minor": 43, "nit": 14},
        "round_new": {"blocker": 0, "major": 1, "minor": 2, "nit": 0},
        "blocking": False,
        "iterations_proposals": 29,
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