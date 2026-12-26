import json
import sys
from pathlib import Path

commit = sys.argv[1] if len(sys.argv) > 1 else "PENDING_COMMIT"
p = Path(".csiv/state.json")
st = json.loads(p.read_text(encoding="utf-8"))

st.update({
    "task_id": "S19-POSTGIS-GEOGRAPHY-SPHEROID",
    "tier": "M",
    "stage": "DONE",
    "goal": (
        "在 S18 球面 PostGISGeography 之上新增显式 SRID 4326 geography WGS84 椭球 "
        "SpatialIndexBackend::PostGISGeographySpheroid / make_postgis_geography_spheroid_spatial_index："
        "复用 spatialai_geo_points 双 GiST 临时表；radius 米制椭球 ST_DWithin(...,true) 候选 + "
        "C++ Vincenty 闭区间，bbox 沿用 geom 路径，nearest 以 <-> 球面上界 + ST_DWithin(...,true) 候选 + "
        "C++ Vincenty 取最小；公开 GeoNames 椭球基准 postgis_geography_spheroid_available=1 parity=ok criterion=ok；"
        "零依赖/无 DSN 返回 nullptr 且 Auto 不变；新增 4 项测试（138/149）与 CI 椭球基准步骤；ISpatialIndex 维持 L2"
    ),
    "spec": ".csiv/s19/规格卡.md",
    "task_card": ".csiv/s19/任务卡.md",
    "verification_matrix": ".csiv/s19/验证矩阵.md",
    "base_commit": "aec665f",
    "head": commit,
    "status": "done",
    "skill_version": "1.36.0 (private copy auto-synced via sync_publish --mode auto; status=up-to-date-unverified; doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)",
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": (
            "138/138 zero-dependency ci (PostGIS=OFF); 149/149 PostGIS+Ceres+GTSAM+libspatialindex /WX "
            "(DSN set); 138/138 zero-dependency+bench; 138/138 Clang 18+PostGIS; "
            "138/138 Debug ASan/UBSan+PostGIS"
        ),
        "asan": "138/138 clean (PostGIS ON)",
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
            "geodesic_probe": (
                "ST_Distance(...,false) equator 1deg=111195.07973463 m; "
                "use_spheroid=true=111319.49079327 m; equator 1deg latitude=110574.3885578 m; "
                "60N 1deg longitude=55799.47039326 m; geography <-> 0.2deg=27798.703777411058 m"
            ),
        },
        "benchmark": {
            "binary": "bench_spatial_index_postgis_spheroid",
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
            "reference_backend": "bruteforce_wgs84_vincenty",
            "postgis_geography_spheroid_available": True,
            "postgis_geography_spheroid_expected": True,
            "parity": "ok",
            "availability_criterion": "ok",
            "criterion": "ok",
            "build_ms": {
                "reference_total": 4322.317405,
                "postgis_geography_spheroid_insert": 0.870426,
                "postgis_geography_spheroid_finalize": 1818.239782,
                "postgis_geography_spheroid_build": 1819.110208,
            },
            "hits_avg": {"radius100km": 247.01, "radius500km": 4086.15, "bbox2deg": 263.82},
            "radius100km_ms": {"p50": 0.8939335, "p85": 3.0809197, "p95": 4.6237458},
            "radius500km_ms": {"p50": 4.5668565, "p85": 41.84411875, "p95": 60.19897615},
            "bbox2deg_ms": {"p50": 0.4094255, "p85": 0.8537636, "p95": 1.09345905},
            "nearest_ms": {"p50": 0.6595785, "p85": 0.8426502, "p95": 1.07513095},
            "honest_note": (
                "No speed criterion was pre-registered and no speed advantage is claimed. Spheroid build is "
                "~1819 ms (two GiST indexes) and queries go over local TCP; P50 0.409-4.567 ms. The benchmark "
                "reference is an independent brute-force WGS84 Vincenty scan (not in-process Flat) and is "
                "honestly reported."
            ),
            "verify_rerun": {
                "logs": [
                    ".csiv/s19/evidence/verify-spheroid-public.log",
                    ".csiv/s19/evidence/verify-zero-spheroid-public.log",
                    ".csiv/s19/evidence/verify-geography-public.log",
                    ".csiv/s19/evidence/verify-postgis-public.log",
                    ".csiv/s19/evidence/verify-rstar-public-postgis.log",
                    ".csiv/s19/evidence/verify-legacy-bench.log",
                ],
                "spheroid": {
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                    "build_ms": 1428.770877,
                    "reference_total_ms": 4329.298847,
                    "radius100km_p50": 0.831081,
                    "radius500km_p50": 4.227511,
                    "bbox2deg_p50": 0.37814,
                    "nearest_p50": 0.632988,
                },
                "zero_dependency": {
                    "available": False,
                    "expected": False,
                    "parity": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                },
                "s18_spherical_geography": {"parity": "ok", "criterion": "ok", "exit_code": 0},
                "s17_planar": {"parity": "ok", "criterion": "ok", "exit_code": 0},
                "s16_rstar": {
                    "parity": "ok", "criterion": "ok", "metric_parity": "ok",
                    "metric_criterion": "ok", "exit_code": 0,
                },
                "legacy": {"backend_rtree": True, "parity": "ok", "exit_code": 0},
            },
            "zero_dep": {
                "postgis_geography_spheroid_available": False,
                "postgis_geography_spheroid_expected": False,
                "parity": "ok",
                "availability_criterion": "ok",
                "criterion": "ok",
                "exit_code": 0,
            },
            "logs": [
                ".csiv/s19/evidence/spheroid-public.log",
                ".csiv/s19/evidence/zero-spheroid-public.log",
                ".csiv/s19/evidence/geography-public.log",
                ".csiv/s19/evidence/zero-geography-public.log",
                ".csiv/s19/evidence/postgis-public.log",
                ".csiv/s19/evidence/zero-postgis-public.log",
                ".csiv/s19/evidence/rstar-public-postgis.log",
                ".csiv/s19/evidence/rstar-regression.log",
                ".csiv/s19/evidence/legacy-bench.log",
                ".csiv/s19/evidence/legacy-zero.log",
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
            "loop_value_rate": 0.3913,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s19/evidence/verify-summary.txt",
        "report": ".csiv/s19/执行报告.md",
        "clang": "138/138 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": (
        "51931253670 success (12/12 jobs success; PostGIS job 160560564403 spheroid criterion=ok, "
        "build 981.481742 ms, 100km/500km/bbox/nearest P50 0.592466/3.9850955/0.2838295/0.472278 ms); "
        "51931586567 success (12/12 jobs success; PostGIS job 160561644781 spheroid criterion=ok, "
        "build 765.865115 ms, P50 0.646495/3.2495445/0.2023345/0.315596 ms); two consecutive CI greens "
        "confirmed; evidence .csiv/s19/evidence/ci-jobs-summary*.txt, ci-spheroid-benchmark-extract*.txt"
    ),
    "retro": {
        "issues_total": 92,
        "issues_open": 0,
        "issues_closed": 92,
        "counts": {"blocker": 0, "major": 23, "minor": 54, "nit": 15},
        "round_new": {"blocker": 0, "major": 0, "minor": 3, "nit": 1},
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
entry = next((h for h in history if h.get("task_id") == "S19-POSTGIS-GEOGRAPHY-SPHEROID"), None)
if entry is None:
    history.insert(0, {
        "task_id": "S19-POSTGIS-GEOGRAPHY-SPHEROID",
        "commit": commit,
        "report": ".csiv/s19/执行报告.md",
        "counts": {"blocker": 0, "major": 0, "minor": 3, "nit": 1},
    })
else:
    entry["commit"] = commit

p.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", st["task_id"], "head", st["head"], "history", len(history))