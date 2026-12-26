import json
import sys
from pathlib import Path

commit = sys.argv[1] if len(sys.argv) > 1 else "PENDING_COMMIT"
p = Path(".csiv/state.json")
st = json.loads(p.read_text(encoding="utf-8"))

st.update({
    "task_id": "S18-POSTGIS-GEOGRAPHY",
    "tier": "M",
    "stage": "DONE",
    "goal": (
        "在 S17 真实 PostGIS 平面后端之上新增显式 SRID 4326 geography 测地距离后端 "
        "SpatialIndexBackend::PostGISGeography / make_postgis_geography_spatial_index："
        "libpq 连接 + 会话临时表 spatialai_geo_points + geom/geog 双 GiST；radius 米制球面 "
        "R=6371008.8 m（use_spheroid=false）闭区间，bbox 度闭区间，nearest 回写米制距离；"
        "公开 GeoNames 测地基准 postgis_geography_available=1 parity=ok criterion=ok；"
        "零依赖/无 DSN 返回 nullptr 且 Auto 不变；新增 4 项测试（134/145）与 CI geography 基准步骤；"
        "ISpatialIndex 维持 L2"
    ),
    "spec": ".csiv/s18/规格卡.md",
    "task_card": ".csiv/s18/任务卡.md",
    "verification_matrix": ".csiv/s18/验证矩阵.md",
    "base_commit": "4cad62a",
    "head": commit,
    "status": "done",
    "skill_version": "1.36.0 (private copy auto-synced via sync_publish --mode auto; status=up-to-date-unverified; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": (
            "134/134 zero-dependency ci (PostGIS=OFF); 145/145 PostGIS+Ceres+GTSAM+libspatialindex /WX "
            "(DSN set); 134/134 zero-dependency+bench; 134/134 Clang 18+PostGIS; "
            "134/134 Debug ASan/UBSan+PostGIS"
        ),
        "asan": "134/134 clean (PostGIS ON)",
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
            "postgis_version": "3.4 USE_GEOS=1 USE_PROJ=1 USE_STATS=1",
            "dsn_env": "SPATIALAI_POSTGIS_DSN",
            "setup_script": ".csiv/s18/setup-db.sh",
            "geodesic_probe": "ST_Distance(...,false) equator 1deg=111195.07973463 m; use_spheroid=true=111319.49079327 m; geography <-> 0.2deg=22239.015946926316 m",
        },
        "benchmark": {
            "binary": "bench_spatial_index_postgis_geography",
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
            "postgis_geography_available": True,
            "postgis_geography_expected": True,
            "parity": "ok",
            "availability_criterion": "ok",
            "criterion": "ok",
            "build_ms": {
                "reference_total": 575.737349,
                "postgis_geography_insert": 0.986131,
                "postgis_geography_finalize": 1631.323146,
                "postgis_geography_build": 1632.309277,
            },
            "hits_avg": {"radius100km": 247.57, "radius500km": 4094.55, "bbox2deg": 263.82},
            "radius100km_ms": {
                "p50": 0.6204975, "p85": 1.75504195, "p95": 2.83755795
            },
            "radius500km_ms": {
                "p50": 2.4505455, "p85": 17.4473453, "p95": 27.61608545
            },
            "bbox2deg_ms": {
                "p50": 0.4770275, "p85": 0.99064775, "p95": 1.37710585
            },
            "nearest_ms": {
                "p50": 0.3763775, "p85": 0.50117755, "p95": 0.6159763
            },
            "honest_note": (
                "No speed criterion was pre-registered and no speed advantage is claimed. Geography build is "
                "~1632 ms (two GiST indexes) and queries go over local TCP; P50 0.376-2.451 ms. The benchmark "
                "reference is a brute-force spherical scan (not in-process Flat) and is honestly reported."
            ),
            "verify_rerun": {
                "logs": [
                    ".csiv/s18/evidence/verify-geography-public.log",
                    ".csiv/s18/evidence/verify-zero-geography-public.log",
                    ".csiv/s18/evidence/verify-postgis-public.log",
                    ".csiv/s18/evidence/verify-rstar-public-postgis.log",
                    ".csiv/s18/evidence/verify-legacy-bench.log",
                ],
                "geography": {
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                    "build_ms": 1469.826923,
                    "reference_total_ms": 540.622425,
                    "radius100km_p50": 0.582403,
                    "radius500km_p50": 2.3507015,
                    "bbox2deg_p50": 0.3528825,
                    "nearest_p50": 0.3072085,
                },
                "zero_dependency": {
                    "available": False,
                    "expected": False,
                    "parity": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                },
                "s17_planar": {"parity": "ok", "criterion": "ok", "exit_code": 0},
                "s16_rstar": {
                    "parity": "ok", "criterion": "ok", "metric_parity": "ok",
                    "metric_criterion": "ok", "exit_code": 0,
                },
                "legacy": {"backend_rtree": True, "parity": "ok", "exit_code": 0},
            },
            "zero_dep": {
                "postgis_geography_available": False,
                "postgis_geography_expected": False,
                "parity": "ok",
                "availability_criterion": "ok",
                "criterion": "ok",
                "exit_code": 0,
            },
            "logs": [
                ".csiv/s18/evidence/geography-public.log",
                ".csiv/s18/evidence/zero-geography-public.log",
                ".csiv/s18/evidence/postgis-public.log",
                ".csiv/s18/evidence/zero-postgis-public.log",
                ".csiv/s18/evidence/rstar-public-postgis.log",
                ".csiv/s18/evidence/rstar-regression.log",
                ".csiv/s18/evidence/legacy-bench.log",
                ".csiv/s18/evidence/legacy-zero.log",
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
            "loop_value_rate": 0.3636,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s18/evidence/verify-summary.txt",
        "report": ".csiv/s18/执行报告.md",
        "clang": "134/134 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": "PENDING",
    "retro": {
        "issues_total": 88,
        "issues_open": 0,
        "issues_closed": 88,
        "counts": {"blocker": 0, "major": 23, "minor": 51, "nit": 14},
        "round_new": {"blocker": 0, "major": 0, "minor": 2, "nit": 0},
        "blocking": False,
        "iterations_proposals": 29,
        "applied": 0,
    },
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 0, "minor": 0, "nit": 0},
    },
})

history = st.setdefault("history", [])
entry = next((h for h in history if h.get("task_id") == "S18-POSTGIS-GEOGRAPHY"), None)
if entry is None:
    history.insert(0, {
        "task_id": "S18-POSTGIS-GEOGRAPHY",
        "commit": commit,
        "report": ".csiv/s18/执行报告.md",
        "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 0},
    })
else:
    entry["commit"] = commit

p.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", st["task_id"], "head", st["head"], "history", len(history))