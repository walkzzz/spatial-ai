# -*- coding: utf-8 -*-
"""Write .csiv/state.json for S17-POSTGIS-BACKEND. Usage: update-state.py <head> <remote_ci>"""
import json
import pathlib
import sys

head = sys.argv[1] if len(sys.argv) > 1 else "pending"
remote_ci = sys.argv[2] if len(sys.argv) > 2 else "pending"

p = pathlib.Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/state.json")
old = json.loads(p.read_text(encoding="utf-8"))
history = [h for h in old.get("history", []) if h.get("task_id") != "S17-POSTGIS-BACKEND"]
history.insert(0, {
    "task_id": "S17-POSTGIS-BACKEND",
    "commit": head[:7],
    "report": ".csiv/s17/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 4, "nit": 0},
})

state = {
    "task_id": "S17-POSTGIS-BACKEND",
    "tier": "M",
    "stage": "DONE",
    "goal": "按用户要求安装 PostgreSQL 16 + PostGIS 3.4 + libpq-dev 并真实对接：新增可选 SPATIALAI_WITH_POSTGIS 与显式 SpatialIndexBackend::PostGIS/make_postgis_spatial_index（libpq + 会话临时表 + COPY + GiST，radius/bbox 候选精确闭区间过滤，nearest <-> KNN）；公开 GeoNames 基准 postgis_available=1 parity=ok criterion=ok；零依赖/无 DSN 返回 nullptr 且 Auto 不变；新增 4 项测试与 CI postgis-backend 作业；ISpatialIndex 维持 L2（PostGIS 客户端分支补齐）",
    "spec": ".csiv/s17/规格卡.md",
    "task_card": ".csiv/s17/任务卡.md",
    "verification_matrix": ".csiv/s17/验证矩阵.md",
    "base_commit": "8f49032",
    "head": head[:7],
    "status": "done",
    "skill_version": "1.36.0 (private copy auto-synced via sync_publish --mode auto from 1.34.0; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": "130/130 zero-dependency ci (PostGIS=OFF); 141/141 PostGIS+Ceres+GTSAM+libspatialindex /WX (DSN set); 130/130 zero-dependency+bench; 130/130 Clang 18+PostGIS; 130/130 Debug ASan/UBSan+PostGIS",
        "asan": "130/130 clean (PostGIS ON)",
        "quality_verdict": "pass",
        "gate_mode": "enforce",
        "enforce_gates": ["min_health", "min_pass_rate"],
        "health": 1.0,
        "completeness": 0.15,
        "format_violations": 0,
        "self_test": "ok",
        "environment": {
            "os": "Ubuntu 24.04.1 LTS (WSL)",
            "postgresql": "16.16-0ubuntu0.24.04.1",
            "postgis": "3.4.2+dfsg-1ubuntu3.1",
            "libpq_dev": "16.16-0ubuntu0.24.04.1",
            "pkg_config_libpq": "16.16",
            "postgis_version": "3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1",
            "dsn_env": "SPATIALAI_POSTGIS_DSN",
            "setup_script": "scripts/setup_postgis_test_db.sh",
        },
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
            "postgis_dsn": "configured",
            "postgis_available": True,
            "postgis_expected": True,
            "parity": "ok",
            "availability_criterion": "ok",
            "criterion": "ok",
            "build_ms": {
                "flat": 1.735277,
                "postgis": 746.991788,
                "postgis_insert": 0.95933,
                "postgis_finalize": 746.032458,
            },
            "radius1deg_ms": {
                "flat": {"p50": 0.104451, "p85": 0.124419, "p95": 0.1399801},
                "postgis": {"p50": 0.495086, "p85": 1.1074592, "p95": 1.4799668},
                "hits_avg": 252.56,
            },
            "bbox2deg_ms": {
                "flat": {"p50": 0.1184255, "p85": 0.16764365, "p95": 0.20529585},
                "postgis": {"p50": 0.406184, "p85": 0.76770075, "p95": 0.95090355},
                "hits_avg": 310.72,
            },
            "nearest_ms": {
                "flat": {"p50": 0.110231, "p85": 0.13777655, "p95": 0.19605245},
                "postgis": {"p50": 0.23071, "p85": 0.2708496, "p95": 0.33244945},
            },
            "honest_note": "PostGIS over local TCP is ~2.1-4.7x slower than in-process Flat for queries and ~747 ms to build; no speed criterion was pre-registered and no speed advantage is claimed.",
            "verify_rerun": {
                "logs": [".csiv/s17/evidence/verify-postgis-public.log", ".csiv/s17/evidence/verify-zero-postgis-public.log", ".csiv/s17/evidence/verify-rstar-public-postgis.log"],
                "postgis": {"parity": "ok", "criterion": "ok", "exit_code": 0},
                "zero_dependency": {"postgis_available": False, "postgis_expected": False, "parity": "ok", "criterion": "ok", "exit_code": 0},
                "s16_regression": {
                    "degree_build_ms": 12.896,
                    "radius1deg_speedup": 12.99910137,
                    "bbox2deg_speedup": 15.26277691,
                    "nearest_speedup": 10.8698966,
                    "metric_build_ms": 11.728677,
                    "metric_radius1deg_speedup": 19.48737163,
                    "metric_bbox2deg_speedup": 19.93855024,
                    "metric_nearest_speedup": 13.90020327,
                    "criterion": "ok",
                    "metric_criterion": "ok",
                },
            },
            "zero_dep": {"postgis_available": False, "postgis_expected": False, "parity": "ok", "criterion": "ok", "exit_code": 0},
            "logs": [
                ".csiv/s17/evidence/postgis-public.log",
                ".csiv/s17/evidence/zero-postgis-public.log",
                ".csiv/s17/evidence/rstar-public-postgis.log",
                ".csiv/s17/evidence/rstar-public-regression.log",
                ".csiv/s17/evidence/legacy-bench.log",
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
            "loop_value_rate": 0.3488,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s17/evidence/verify-summary.txt",
        "report": ".csiv/s17/执行报告.md",
        "clang": "130/130 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 86,
        "issues_open": 0,
        "issues_closed": 86,
        "counts": {"blocker": 0, "major": 23, "minor": 49, "nit": 14},
        "round_new": {"blocker": 0, "major": 0, "minor": 4, "nit": 0},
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