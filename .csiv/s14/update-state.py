# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S14-H3-SPHERICAL-FASTPATH. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S14-H3-SPHERICAL-FASTPATH"]
history.insert(0, {
    "task_id": "S14-H3-SPHERICAL-FASTPATH",
    "commit": head[:7],
    "report": ".csiv/s14/执行报告.md",
    "counts": {"blocker": 0, "major": 2, "minor": 5, "nit": 0},
})

state = {
    "task_id": "S14-H3-SPHERICAL-FASTPATH",
    "tier": "M",
    "stage": "DONE",
    "goal": "优化 H3 球面索引大半径查询、bbox 与最近邻：{9,6,3,0} 四档多分辨率 + 0.25° 纬度带剪枝；公开 GeoNames cities1000 基准证明 10/100/1000 km P50 加速 ≥5×、2° bbox ≥3×、nearest ≥5×、构建 ≤3× S12 基线且 parity=ok；ISpatialIndex 维持 L1",
    "spec": ".csiv/s14/规格卡.md",
    "task_card": ".csiv/s14/任务卡.md",
    "verification_matrix": ".csiv/s14/验证矩阵.md",
    "base_commit": "4c448c4",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.26.1 (private copy auto-synced via sync_publish --mode auto; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "123/123 zero-dependency ci -j; 134/134 Ceres+GTSAM+H3 /WX; 134/134 GTSAM-only /WX; 123/123 zero-dependency+bench; 123/123 clang 18; 123/123 ASan",
        "asan": "123/123 clean",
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
            "h3_available": True,
            "parity": "ok",
            "criterion": "ok",
            "build_ms": {"brute": 1.057441, "geohash": 47.029486, "h3": 238.110367},
            "h3_build_ratio_vs_s12": 1.43,
            "radius_10km_ms": {
                "brute": {"p50": 5.4791765, "p85": 5.9863735, "p95": 6.4760745},
                "geohash": {"p50": 0.013619, "p85": 0.0195561, "p95": 0.0251425},
                "h3": {"p50": 0.009417, "p85": 0.0123729, "p95": 0.01635675},
                "speedup": 581.8388553,
            },
            "radius_100km_ms": {
                "brute": {"p50": 5.4690575, "p85": 5.97609005, "p95": 6.2668258},
                "geohash": {"p50": 0.0597445, "p85": 0.15781495, "p95": 0.1986231},
                "h3": {"p50": 0.1949835, "p85": 0.28095525, "p95": 0.3665711},
                "speedup": 28.04882208,
            },
            "radius_1000km_ms": {
                "brute": {"p50": 5.536811, "p85": 6.05045435, "p95": 6.37513275},
                "geohash": {"p50": 0.922653, "p85": 4.923875, "p95": 6.3726149},
                "h3": {"p50": 0.50127, "p85": 1.7125264, "p95": 2.05037895},
                "speedup": 11.04556626,
            },
            "bbox2deg_ms": {
                "brute": {"p50": 0.127533, "p85": 0.1799266, "p95": 0.19765885},
                "geohash": {"p50": 0.0530295, "p85": 0.13931385, "p95": 0.18244245},
                "h3": {"p50": 0.0301825, "p85": 0.0614026, "p95": 0.081789},
                "speedup": 4.225395511,
            },
            "nearest_ms": {
                "brute": {"p50": 5.6393045, "p85": 6.1707381, "p95": 6.7486213},
                "geohash": {"p50": 4.583498, "p85": 5.2053426, "p95": 5.44823295},
                "h3": {"p50": 0.0411165, "p85": 0.0935319, "p95": 0.17456655},
                "speedup": 137.1542933,
            },
            "repeat_speedup_range": {"1000km": [11.0, 13.1], "bbox2deg": [4.2, 6.0], "h3_build_ms": [215, 270]},
            "zero_dep": {"h3_available": False, "parity": "ok", "criterion": "ok", "exit_code": 0},
            "logs": [".csiv/s14/evidence/dual-global-index.log", ".csiv/s14/evidence/zero-bench-global-index.log"],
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
            "loop_value_rate": 0.2727,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s14/evidence/verify-summary.txt",
        "report": ".csiv/s14/执行报告.md",
        "clang": "123/123 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 77,
        "issues_open": 0,
        "issues_closed": 77,
        "counts": {"blocker": 0, "major": 22, "minor": 41, "nit": 14},
        "round_new": {"blocker": 0, "major": 2, "minor": 5, "nit": 0},
        "blocking": False,
        "iterations_proposals": 28,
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