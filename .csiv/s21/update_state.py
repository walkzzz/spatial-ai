import json
import sys
from pathlib import Path

commit = sys.argv[1] if len(sys.argv) > 1 else "PENDING_COMMIT"
p = Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/state.json")
st = json.loads(p.read_text(encoding="utf-8"))
prev_history = st.get("history", [])
prev_history = [h for h in prev_history if h.get("task_id") != "S21-POSTGIS-CONNECTION-POOL"]
new_history = [{
    "task_id": "S21-POSTGIS-CONNECTION-POOL",
    "commit": commit,
    "report": ".csiv/s21/执行报告.md",
    "counts": {"blocker": 0, "major": 1, "minor": 2, "nit": 1},
}] + prev_history

st.update({
    "task_id": "S21-POSTGIS-CONNECTION-POOL",
    "tier": "M",
    "stage": "DONE",
    "goal": (
        "实现进程级 PostGIS 连接池与生命周期管理，补齐 ISpatialIndex L2 gap 首项：新增 "
        "PostGISConnectionPoolConfig{max_connections=4,checkout_timeout_ms=3000,idle_timeout_ms=60000,"
        "max_lifetime_ms=300000}、PostGISConnectionPoolStats 与 configure/reset/stats API；"
        "PostGIS/PostGISGeography/PostGISGeographySpheroid/PostGISPersistent 四类后端统一从按规范化 DSN 分桶的池租借 RAII 连接；"
        "容量上限 + checkout 超时、空闲/最大寿命淘汰、SELECT 1 健康校验、失效连接丢弃重建、归还前 ROLLBACK 未决事务 + DISCARD TEMP 隔离临时表；"
        "公开 GeoNames cities1000 连接池生命周期基准 pool_created=1 pool_reused=3 temp_isolation_ok=ok reopen_count_ok=ok pool_reuse_ok=ok parity=ok criterion=ok；"
        "Auto 与 S17–S20 语义不变；新增 5 项测试（148/159）与 CI 连接池基准步骤；ISpatialIndex 维持 L2"
    ),
    "spec": ".csiv/s21/规格卡.md",
    "task_card": ".csiv/s21/任务卡.md",
    "verification_matrix": ".csiv/s21/验证矩阵.md",
    "base_commit": "8ec68f8",
    "head": commit,
    "status": "done",
    "skill_version": (
        "1.45.0 (private copy auto-synced via sync_publish.py --mode auto; status=upgraded; "
        "doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)"
    ),
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": (
            "148/148 zero-dependency ci (PostGIS=OFF); 159/159 PostGIS+Ceres+GTSAM+libspatialindex /WX "
            "(DSN set); 148/148 zero-dependency+bench; 148/148 Clang 18+PostGIS; "
            "148/148 Debug ASan/UBSan+PostGIS"
        ),
        "asan": "148/148 clean (PostGIS ON)",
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
            "table_env": "SPATIALAI_POSTGIS_TABLE",
            "setup_script": ".csiv/s18/setup-db.sh",
            "pool_probe": (
                "s21_pool_capability_probe: server_version=16.16, postgis_full_version=POSTGIS 3.4.2, "
                "spatialai_sessions=1, in_recovery=f, max_connections=100, DISCARD TEMP ok, "
                "select_one_healthcheck=1"
            ),
        },
        "benchmark": {
            "binary": "bench_spatial_index_postgis_pool",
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
            "pool_backend": "postgis_persistent",
            "available": True,
            "postgis_pool_available": True,
            "postgis_pool_expected": True,
            "temp_isolation_ok": "ok",
            "reopen_count_ok": "ok",
            "pool_reuse_ok": "ok",
            "parity": "ok",
            "availability_criterion": "ok",
            "criterion": "ok",
            "rows": {"built": 135233, "reopened": 135233, "dropped": 1},
            "pool_config": {
                "max_connections": 4,
                "checkout_timeout_ms": 3000,
                "idle_timeout_ms": 60000,
                "max_lifetime_ms": 300000,
            },
            "pool_stats": {
                "created": 1,
                "reused": 3,
                "closed": 0,
                "discarded": 0,
                "timed_out": 0,
                "in_use": 0,
                "idle": 1,
            },
            "build_ms": {
                "insert": 0.897987,
                "finalize": 3047.681796,
                "build": 3048.579783,
                "reopen": 8.634986,
                "flat_insert": 1.815937,
            },
            "hits_avg": {"radius1deg": 217.65, "bbox2deg": 263.82},
            "radius1deg_ms": {"p50": 0.4091115, "p85": 1.0222883, "p95": 1.22529105},
            "bbox2deg_ms": {"p50": 0.440293, "p85": 0.8472961, "p95": 1.32804265},
            "nearest_ms": {"p50": 0.353809, "p85": 0.47580055, "p95": 0.5818545},
            "flat_ms": {
                "radius1deg_p50": 0.1204505,
                "bbox2deg_p50": 0.133559,
                "nearest_p50": 0.1179895,
            },
            "honest_note": (
                "No speed criterion was pre-registered and no speed advantage is claimed. Build is ~3048.6 ms "
                "(WAL + COPY + GiST over local TCP), pooled reopen ~8.63 ms, queries P50 0.354-0.440 ms; honestly "
                "disclosed as ~3.0-3.4x slower than in-process Flat on queries. Temp-table isolation, pooled "
                "reuse, reopen row count and 100-query parity all ok."
            ),
            "verify_rerun": {
                "logs": [
                    ".csiv/s21/evidence/verify-pool-public.log",
                    ".csiv/s21/evidence/verify-zero-pool-public.log",
                    ".csiv/s21/evidence/verify-persistent-public.log",
                    ".csiv/s21/evidence/verify-zero-persistent-public.log",
                    ".csiv/s21/evidence/verify-spheroid-public.log",
                    ".csiv/s21/evidence/verify-geography-public.log",
                    ".csiv/s21/evidence/verify-postgis-public.log",
                    ".csiv/s21/evidence/verify-rstar-public-postgis.log",
                    ".csiv/s21/evidence/verify-legacy-bench.log",
                ],
                "pool": {
                    "available": True,
                    "expected": True,
                    "pool_created": 1,
                    "pool_reused": 3,
                    "temp_isolation_ok": "ok",
                    "reopen_count_ok": "ok",
                    "pool_reuse_ok": "ok",
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                    "build_ms": 3168.644717,
                    "reopen_ms": 8.969605,
                    "radius1deg_p50": 0.410818,
                    "bbox2deg_p50": 0.3217545,
                    "nearest_p50": 0.2608975,
                    "flat_insert_ms": 1.42236,
                    "flat_radius1deg_p50": 0.103968,
                    "flat_bbox2deg_p50": 0.1133845,
                    "flat_nearest_p50": 0.0996185,
                },
                "zero_dependency": {
                    "available": False,
                    "expected": False,
                    "temp_isolation_ok": "ok",
                    "reopen_count_ok": "ok",
                    "pool_reuse_ok": "ok",
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                },
                "s20_persistent": {
                    "parity": "ok", "reopen_count_ok": "ok",
                    "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                    "build_ms": 3247.277776, "reopen_ms": 8.760737,
                },
                "s19_spheroid": {
                    "parity": "ok", "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                    "build_ms": 1780.440697,
                    "radius100km_p50": 0.7289445, "radius500km_p50": 4.4863465,
                    "bbox2deg_p50": 0.370471, "nearest_p50": 0.5786755,
                },
                "s18_spherical_geography": {
                    "parity": "ok", "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                    "build_ms": 1596.054673,
                    "radius100km_p50": 0.603018, "radius500km_p50": 1.997994,
                    "bbox2deg_p50": 0.3504465, "nearest_p50": 0.3740045,
                },
                "s17_planar": {"parity": "ok", "availability_criterion": "ok", "criterion": "ok", "exit_code": 0},
                "s16_rstar": {
                    "parity": "ok", "criterion": "ok", "metric_parity": "ok",
                    "metric_criterion": "ok", "exit_code": 0,
                },
                "legacy": {"backend_rtree": True, "parity": "ok", "exit_code": 0},
            },
            "zero_dep": {
                "postgis_dsn": "none",
                "postgis_pool_available": False,
                "postgis_pool_expected": False,
                "temp_isolation_ok": "ok",
                "reopen_count_ok": "ok",
                "pool_reuse_ok": "ok",
                "parity": "ok",
                "availability_criterion": "ok",
                "criterion": "ok",
                "exit_code": 0,
            },
            "logs": [
                ".csiv/s21/evidence/pool-public.log",
                ".csiv/s21/evidence/zero-pool-public.log",
                ".csiv/s21/evidence/persistent-public.log",
                ".csiv/s21/evidence/zero-persistent-public.log",
                ".csiv/s21/evidence/spheroid-public.log",
                ".csiv/s21/evidence/zero-spheroid-public.log",
                ".csiv/s21/evidence/geography-public.log",
                ".csiv/s21/evidence/zero-geography-public.log",
                ".csiv/s21/evidence/postgis-public.log",
                ".csiv/s21/evidence/zero-postgis-public.log",
                ".csiv/s21/evidence/rstar-public-postgis.log",
                ".csiv/s21/evidence/rstar-regression.log",
                ".csiv/s21/evidence/legacy-bench.log",
                ".csiv/s21/evidence/legacy-zero.log",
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
            "loop_value_rate": 0.4343,
            "loop_value_closed": 99,
            "loop_value_asseted": 43,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s21/evidence/verify-summary.txt",
        "report": ".csiv/s21/执行报告.md",
        "clang": "148/148 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": {
        "status": "two-consecutive-green",
        "two_green": True,
        "runs": [
            {
                "run_id": "51976792801",
                "head": "9b413fc82cd295ba78cf8bca6f8f28848eb71bed",
                "status": "completed",
                "conclusion": "success",
                "jobs_total": 12,
                "jobs_success": 12,
                "artifact": "postgis-pool-benchmark.txt",
                "summary": ".csiv/s21/evidence/ci-jobs-summary.txt",
                "benchmark_extract": ".csiv/s21/evidence/ci-pool-benchmark-extract.txt",
                "note": (
                    "postgis-backend connection-pool step passed; CI build 669.224 ms, reopen 6.494 ms, "
                    "radius P50 0.1807 ms, bbox 0.1574 ms, nearest 0.1085 ms, pool_created=1 pool_reused=3 "
                    "temp_isolation_ok=ok parity=ok criterion=ok"
                ),
            },
            {
                "run_id": "51977222780",
                "head": "a2256fd6b45a5f1611b8161e9dd4d7426927965e",
                "status": "completed",
                "conclusion": "success",
                "jobs_total": 12,
                "jobs_success": 12,
                "artifact": "postgis-pool-benchmark.txt",
                "summary": ".csiv/s21/evidence/ci-jobs-summary-2.txt",
                "benchmark_extract": ".csiv/s21/evidence/ci-pool-benchmark-extract-2.txt",
                "note": (
                    "postgis-backend connection-pool step passed; CI build 955.024 ms, reopen 8.124 ms, "
                    "radius P50 0.2657 ms, bbox 0.2549 ms, nearest 0.1969 ms, pool_created=1 pool_reused=3 "
                    "temp_isolation_ok=ok parity=ok criterion=ok"
                ),
            },
        ],
        "note": (
            "consecutive runs 51976792801 (9b413fc) and 51977222780 (a2256fd) both 12/12 jobs success; "
            "postgis-pool-benchmark.txt artifact uploaded in both. First run 51976246162 failed at ci.yml "
            "grep -qx pool_created=1 (inline token); fixed in 9b413fc and guarded by doc_audit.py."
        ),
    },
    "retro": {
        "issues_total": 99,
        "issues_open": 0,
        "issues_closed": 99,
        "counts": {"blocker": 0, "major": 24, "minor": 58, "nit": 17},
        "round_new": {"blocker": 0, "major": 1, "minor": 2, "nit": 1},
        "blocking": False,
        "iterations_proposals": 30,
        "applied": 0,
    },
    "retrospective": {
        "status": "done",
        "issues_path": ".csiv/issues.json",
        "counts": {"blocker": 0, "major": 0, "minor": 0, "nit": 0},
    },
    "history": new_history,
})
p.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", st["task_id"], st["head"], "history", len(new_history))