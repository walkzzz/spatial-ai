# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S11-LANG-TOKEN-VLN. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "f376ef1"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S11-LANG-TOKEN-VLN"]
history.insert(0, {
    "task_id": "S11-LANG-TOKEN-VLN",
    "commit": head[:7],
    "report": ".csiv/s11/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
})

state = {
    "task_id": "S11-LANG-TOKEN-VLN",
    "tier": "M",
    "stage": "DONE",
    "goal": "Phase 4 backlog G3 前半：语言 token 解析 + 多色地标渲染 + LanguageTokenVLAPolicy + 红/蓝双信标语言 VLN 套件，兑现 NavigationPolicy L1（规则+语言 token）",
    "spec": ".csiv/s11/规格卡.md",
    "task_card": ".csiv/s11/任务卡.md",
    "verification_matrix": ".csiv/s11/验证矩阵.md",
    "base_commit": "065209c",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.4.23 (private copy installed via skillhub --dir; doctor PASS)",
    "started_at": "2026-12-25",
    "finished_at": "2026-12-25",
    "verify": {
        "tests": "118/118 zero-dependency ci; 123/123 dual-backend Ceres+GTSAM /WX (118 + 5 GTSAM IMU guards); 123/123 GTSAM-only /WX; 118/118 clang 18",
        "asan": "118/118 clean",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "vln_value_gap": 0.5,
        "language_value_gap": 0.5,
        "language_position_gap": 0.5,
        "self_test": "ok",
        "vln": {
            "legacy_suite": {
                "beacon-vla": {"successes": 4, "episodes": 4, "steps": 66, "success_rate": 1.0},
                "position-only-baseline": {"successes": 2, "episodes": 4, "steps": 31,
                                           "success_rate": 0.5},
                "value_gap": 0.5,
                "criterion": "ok",
            },
            "language_suite": {
                "language-token-vla": {"successes": 4, "episodes": 4, "steps": 66,
                                       "success_rate": 1.0,
                                       "per_episode_steps": [15, 15, 12, 24]},
                "beacon-vla": {"successes": 2, "episodes": 4, "steps": 114,
                               "success_rate": 0.5,
                               "failures": ["episode=1 step_limit 30",
                                            "episode=2 step_limit 45"]},
                "position-only-baseline": {"successes": 2, "episodes": 4, "steps": 31,
                                           "success_rate": 0.5},
                "language_value_gap": 0.5,
                "language_position_gap": 0.5,
                "criterion": "ok",
            },
            "tests": {
                "language_instruction_tokenizes_and_parses_color": "pass",
                "render_multi_landmark_observation_encodes_colors": "pass",
                "language_token_policy_consumes_instruction_color": "pass",
                "language_token_policy_reports_missing_beacon": "pass",
                "language_token_policy_navigates_language_suite": "pass",
            },
        },
        "value_dashboard": {
            "seams": 5,
            "l1_plus": 3,
            "l2_plus": 1,
            "seam_coverage": 0.6,
            "value_realization_rate": 0.6,
            "criterion_registration_rate": 1.0,
        },
        "summary": ".csiv/s11/evidence/verify-summary.txt",
        "report": ".csiv/s11/执行报告.md",
        "clang": "118/118 (Clang 18.1.3, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 62,
        "issues_open": 0,
        "issues_closed": 62,
        "counts": {"blocker": 0, "major": 17, "minor": 32, "nit": 13},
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