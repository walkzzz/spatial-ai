# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S16-RSTAR-ADAPTIVE-BUILD. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S16-RSTAR-ADAPTIVE-BUILD"]
history.insert(0, {
    "task_id": "S16-RSTAR-ADAPTIVE-BUILD",
    "commit": head[:7],
    "report": ".csiv/s16/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 0},
})

state = {
    "task_id": "S16-RSTAR-ADAPTIVE-BUILD",
    "tier": "M",
    "stage": "DONE",
    "goal": "为 ISpatialIndex 增加可选 build() 收尾，将显式 SpatialIndexBackend::RStarTree 改为延迟收集 + 自适应分桶 + 批式构建，修复米制坐标退化与 70.99 ms 构建耗时；公开 GeoNames cities1000 degree 与 ×10,000 metric 双套件 parity=ok criterion=ok、总构建 ≤50 ms、半径 ≥2×、bbox ≥5×；修复 Flat::nearest 负 id 距离写回；产出设计开发过程概要 md；ISpatialIndex 维持 L2",
    "spec": ".csiv/s16/规格卡.md",
    "task_card": ".csiv/s16/任务卡.md",
    "verification_matrix": ".csiv/s16/验证矩阵.md",
    "base_commit": "da92001",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.34.0 (private copy auto-synced via sync_publish --mode auto; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": "126/126 zero-dependency ci -j; 137/137 Ceres+GTSAM+libspatialindex /WX; 137/137 GTSAM-only /WX; 126/126 zero-dependency+bench; 126/126 clang 18; 126/126 ASan/UBSan",
        "asan": "126/126 clean",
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
            "bucket_target_points": 32,
            "degree": {
                "build_ms": {"flat": 1.316353, "rstar": 16.412272, "insert": 1.30816, "finalize": 15.104112, "slowdown": 12.46798693},
                "radius1deg_ms": {
                    "flat": {"p50": 0.1058615, "p85": 0.12643605, "p95": 0.2343993},
                    "rstar": {"p50": 0.007564, "p85": 0.0153811, "p95": 0.041311},
                    "hits_avg": 252.56,
                    "speedup": 13.99543892,
                },
                "bbox2deg_ms": {
                    "flat": {"p50": 0.1177965, "p85": 0.15712795, "p95": 0.20564775},
                    "rstar": {"p50": 0.0072995, "p85": 0.019131, "p95": 0.0270441},
                    "hits_avg": 310.72,
                    "speedup": 16.13761217,
                },
                "nearest_ms": {
                    "flat": {"p50": 0.1009275, "p85": 0.1208009, "p95": 0.1446991},
                    "rstar": {"p50": 0.0082755, "p85": 0.0122404, "p95": 0.015455},
                    "speedup": 12.19593982,
                },
            },
            "metric_scale": 10000,
            "metric": {
                "parity": "ok",
                "criterion": "ok",
                "build_ms": {"flat": 1.860871, "rstar": 11.64149, "insert": 1.278725, "finalize": 10.362765, "slowdown": 6.255936064},
                "radius1deg_ms": {
                    "flat": {"p50": 0.1041435, "p85": 0.11691645, "p95": 0.13795055},
                    "rstar": {"p50": 0.00747, "p85": 0.01509715, "p95": 0.0182881},
                    "hits_avg": 252.56,
                    "speedup": 13.94156627,
                },
                "bbox2deg_ms": {
                    "flat": {"p50": 0.1191215, "p85": 0.15688135, "p95": 0.1883096},
                    "rstar": {"p50": 0.01124, "p85": 0.0184513, "p95": 0.02681765},
                    "hits_avg": 310.72,
                    "speedup": 10.59799822,
                },
                "nearest_ms": {
                    "flat": {"p50": 0.1030245, "p85": 0.12976885, "p95": 0.1759383},
                    "rstar": {"p50": 0.0102995, "p85": 0.0143095, "p95": 0.02295215},
                    "speedup": 10.00286422,
                },
            },
            "repeat_speedup_range": {
                "radius1deg": [10.88, 21.70],
                "bbox2deg": [16.14, 19.00],
                "nearest": [10.00, 12.59],
                "rstar_build_ms": [11.64, 16.41],
            },
            "verify_rerun": {
                "log": ".csiv/s16/evidence/verify-rstar-public.log",
                "parity": "ok",
                "criterion": "ok",
                "degree_build_ms": 15.84112,
                "radius1deg_speedup": 10.87728035,
                "bbox2deg_speedup": 17.50691125,
                "nearest_speedup": 12.58987903,
                "metric_build_ms": 13.050839,
                "metric_radius1deg_speedup": 21.70353602,
                "metric_bbox2deg_speedup": 18.99986168,
                "metric_nearest_speedup": 10.8522011,
            },
            "zero_dep": {"rstar_available": False, "parity": "ok", "criterion": "ok", "exit_code": 0},
            "logs": [
                ".csiv/s16/evidence/rstar-public.log",
                ".csiv/s16/evidence/zero-rstar-public.log",
                ".csiv/s16/evidence/legacy-bench.log",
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
            "loop_value_rate": 0.3171,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s16/evidence/verify-summary.txt",
        "report": ".csiv/s16/执行报告.md",
        "clang": "126/126 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 82,
        "issues_open": 0,
        "issues_closed": 82,
        "counts": {"blocker": 0, "major": 23, "minor": 45, "nit": 14},
        "round_new": {"blocker": 0, "major": 0, "minor": 2, "nit": 0},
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