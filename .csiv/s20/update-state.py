import json
import sys
from pathlib import Path

commit = sys.argv[1] if len(sys.argv) > 1 else "PENDING_COMMIT"
p = Path(".csiv/state.json")
st = json.loads(p.read_text(encoding="utf-8"))

st.update({
    "task_id": "S20-POSTGIS-PERSISTENT-TXN",
    "tier": "M",
    "stage": "DONE",
    "goal": (
        "在 S17/S18/S19 PostGIS 临时表后端之上新增显式 SpatialIndexBackend::PostGISPersistent / "
        "IPostGISPersistentIndex / make_postgis_persistent_spatial_index(dsn, table)：普通业务表 "
        "(entry_id,x,y,geom geometry(Point,0)) + <table>_gist GiST，表名白名单 [a-z_][a-z0-9_]{0,57}"
        "（拒绝 pg_ 前缀/空串/大写/分号/连字符/数字开头/超长），析构保留、同名重开恢复计数、clear 仅 TRUNCATE、"
        "drop_table DROP；显式 begin/commit/rollback 事务与批处理（事务内 insert 缓冲、build 不提交且事务内可见、"
        "commit 刷 pending、rollback 恢复行与 size）；公开 GeoNames cities1000 持久化基准 "
        "postgis_persistent_available=1 reopen_count_ok=ok parity=ok criterion=ok；零依赖/无 DSN 返回 nullptr；"
        "不实现连接池、不改 S17/S18/S19 临时表语义与 Auto；新增 5 项测试（143/154）与 CI 持久化基准步骤；"
        "ISpatialIndex 维持 L2"
    ),
    "spec": ".csiv/s20/规格卡.md",
    "task_card": ".csiv/s20/任务卡.md",
    "verification_matrix": ".csiv/s20/验证矩阵.md",
    "base_commit": "01e9810",
    "head": commit,
    "status": "done",
    "skill_version": (
        "1.38.0 (private copy auto-synced via sync_publish.py --mode auto; status=up-to-date-unverified; "
        "doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data)"
    ),
    "started_at": "2026-12-26",
    "finished_at": "2026-12-26",
    "verify": {
        "tests": (
            "143/143 zero-dependency ci (PostGIS=OFF); 154/154 PostGIS+Ceres+GTSAM+libspatialindex /WX "
            "(DSN set); 143/143 zero-dependency+bench; 143/143 Clang 18+PostGIS; "
            "143/143 Debug ASan/UBSan+PostGIS"
        ),
        "asan": "143/143 clean (PostGIS ON)",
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
            "persistence_probe": (
                "s20_persistent_ddl_probe: persisted_rows_after_rollback=1000 visible_inside_tx=0; "
                "env-probe: in_tx_rows=2 after_rollback_rows=0 after_commit_rows=1; "
                "env-explain: Bitmap Index Scan on s20_probe_gist + Index Cond (geom && st_expand(...)); "
                "KNN Index Scan using s20_probe_gist"
            ),
        },
        "benchmark": {
            "binary": "bench_spatial_index_postgis_persistent",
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
            "postgis_persistent_available": True,
            "postgis_persistent_expected": True,
            "reopen_count_ok": "ok",
            "parity": "ok",
            "availability_criterion": "ok",
            "criterion": "ok",
            "rows": {"built": 135233, "reopened": 135233, "dropped": 1},
            "build_ms": {
                "insert": 1.106598,
                "finalize": 3484.037159,
                "build": 3485.143757,
                "reopen": 25.638447,
                "flat_insert": 1.437207,
            },
            "hits_avg": {"radius1deg": 217.65, "bbox2deg": 263.82},
            "radius1deg_ms": {"p50": 0.39276, "p85": 0.8981968, "p95": 1.1682568},
            "bbox2deg_ms": {"p50": 0.3487475, "p85": 0.7869819, "p95": 0.9956716},
            "nearest_ms": {"p50": 0.218548, "p85": 0.2816402, "p95": 0.3550874},
            "flat_ms": {"radius1deg_p50": 0.1039595, "bbox2deg_p50": 0.116592, "nearest_p50": 0.10724},
            "honest_note": (
                "No speed criterion was pre-registered and no speed advantage is claimed. Persistent business-table "
                "build is ~3485 ms (WAL + COPY + GiST over local TCP), reopen ~25.6 ms, queries P50 0.219-0.393 ms; "
                "honestly disclosed as ~2.0-3.8x slower than in-process Flat on queries. Rows survived drop/reopen "
                "count check and parity against Flat."
            ),
            "verify_rerun": {
                "logs": [
                    ".csiv/s20/evidence/verify-persistent-public.log",
                    ".csiv/s20/evidence/verify-zero-persistent-public.log",
                    ".csiv/s20/evidence/verify-spheroid-public.log",
                    ".csiv/s20/evidence/verify-geography-public.log",
                    ".csiv/s20/evidence/verify-postgis-public.log",
                    ".csiv/s20/evidence/verify-rstar-public-postgis.log",
                    ".csiv/s20/evidence/verify-legacy-bench.log",
                ],
                "persistent": {
                    "available": True,
                    "expected": True,
                    "reopen_count_ok": "ok",
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                    "build_ms": 2474.15077,
                    "reopen_ms": 23.845994,
                    "radius1deg_p50": 0.355545,
                    "bbox2deg_p50": 0.3074125,
                    "nearest_p50": 0.232281,
                    "flat_insert_ms": 1.608257,
                    "flat_radius1deg_p50": 0.0991015,
                    "flat_bbox2deg_p50": 0.118103,
                    "flat_nearest_p50": 0.1070595,
                },
                "zero_dependency": {
                    "available": False,
                    "expected": False,
                    "reopen_count_ok": "ok",
                    "parity": "ok",
                    "availability_criterion": "ok",
                    "criterion": "ok",
                    "exit_code": 0,
                },
                "s19_spheroid": {
                    "parity": "ok", "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                    "build_ms": 1675.321953,
                    "radius100km_p50": 0.8220565,
                    "radius500km_p50": 4.5218045,
                    "bbox2deg_p50": 0.354973,
                    "nearest_p50": 0.583743,
                },
                "s18_spherical_geography": {
                    "parity": "ok", "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                    "build_ms": 1534.942637,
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
                "postgis_persistent_available": False,
                "postgis_persistent_expected": False,
                "reopen_count_ok": "ok",
                "parity": "ok",
                "availability_criterion": "ok",
                "criterion": "ok",
                "exit_code": 0,
            },
            "logs": [
                ".csiv/s20/evidence/persistent-public.log",
                ".csiv/s20/evidence/zero-persistent-public.log",
                ".csiv/s20/evidence/spheroid-public.log",
                ".csiv/s20/evidence/zero-spheroid-public.log",
                ".csiv/s20/evidence/geography-public.log",
                ".csiv/s20/evidence/zero-geography-public.log",
                ".csiv/s20/evidence/postgis-public.log",
                ".csiv/s20/evidence/zero-postgis-public.log",
                ".csiv/s20/evidence/rstar-public-postgis.log",
                ".csiv/s20/evidence/rstar-regression.log",
                ".csiv/s20/evidence/legacy-bench.log",
                ".csiv/s20/evidence/legacy-zero.log",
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
            "loop_value_rate": 0.4105,
            "loop_value_closed": 95,
            "loop_value_asseted": 39,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s20/evidence/verify-summary.txt",
        "report": ".csiv/s20/执行报告.md",
        "clang": "143/143 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
    },
    "remote_ci": {
        "status": "two-consecutive-green",
        "two_green": True,
        "runs": [{
            "run_id": "51967406155",
            "head": "57159d9d08b089ae9545f391f4cf50d2ad8c2c95",
            "status": "completed",
            "conclusion": "success",
            "jobs_total": 12,
            "jobs_success": 12,
            "artifact": "postgis-persistent-benchmark.txt",
            "summary": ".csiv/s20/evidence/ci-jobs-summary.txt",
            "benchmark_extract": ".csiv/s20/evidence/ci-persistent-benchmark-extract.txt",
            "note": "postgis-backend persistent step passed; CI build 682.966 ms, reopen 18.924 ms, radius P50 0.2439 ms, bbox 0.2415 ms, nearest 0.1868 ms, parity=ok criterion=ok",
        }, {
            "run_id": "51968441798",
            "head": "39f48c04b427f663b362197ff612e396b4cf6c39",
            "status": "completed",
            "conclusion": "success",
            "jobs_total": 12,
            "jobs_success": 12,
            "artifact": "postgis-persistent-benchmark.txt",
            "summary": ".csiv/s20/evidence/ci-jobs-summary-2.txt",
            "benchmark_extract": ".csiv/s20/evidence/ci-persistent-benchmark-extract-2.txt",
            "note": "postgis-backend persistent step passed; CI build 970.891 ms, reopen 26.722 ms, radius P50 0.3804 ms, bbox 0.3342 ms, nearest 0.2808 ms, parity=ok criterion=ok",
        }],
        "note": "consecutive runs 51967406155 (57159d9) and 51968441798 (39f48c0) both 12/12 jobs success; persistent benchmark artifact uploaded in both",
    },
    "retro": {
        "issues_total": 95,
        "issues_open": 0,
        "issues_closed": 95,
        "counts": {"blocker": 0, "major": 23, "minor": 56, "nit": 16},
        "round_new": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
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
entry = next((h for h in history if h.get("task_id") == "S20-POSTGIS-PERSISTENT-TXN"), None)
if entry is None:
    history.insert(0, {
        "task_id": "S20-POSTGIS-PERSISTENT-TXN",
        "commit": commit,
        "report": ".csiv/s20/执行报告.md",
        "counts": {"blocker": 0, "major": 0, "minor": 2, "nit": 1},
    })
else:
    entry["commit"] = commit

p.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("state updated:", st["task_id"], "head", st["head"], "history", len(history))