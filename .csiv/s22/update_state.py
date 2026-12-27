import json
import sys
from pathlib import Path

commit = sys.argv[1] if len(sys.argv) > 1 else "PENDING_COMMIT"
root = Path("/mnt/d/forWorkbuddy/spatial-ai")
p = root / ".csiv/state.json"
st = json.loads(p.read_text(encoding="utf-8"))
prev_history = st.get("history", [])
prev_history = [h for h in prev_history if h.get("task_id") != "S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN"]
new_history = [{
    "task_id": "S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN",
    "commit": commit,
    "report": ".csiv/s22/执行报告.md",
    "counts": {"blocker": 0, "major": 0, "minor": 1, "nit": 2},
}] + prev_history

ci_file = root / ".csiv/s22/evidence/ci_evidence.json"
if ci_file.exists():
    remote_ci = json.loads(ci_file.read_text(encoding="utf-8"))
else:
    remote_ci = {
        "status": "pending",
        "two_green": False,
        "runs": [],
        "note": "CI 首次推送后回填。",
    }

st.update({
    "task_id": "S22-POSTGIS-GEOGRAPHY-PERSISTENT-TXN",
    "tier": "M",
    "stage": "DONE",
    "goal": (
        "把 S20 的持久化业务表/显式事务契约（IPostGISPersistentIndex）扩展到 S18/S19 的 "
        "PostGISGeography 与 PostGISGeographySpheroid：新增 SpatialIndexBackend::PostGISGeographyPersistent / "
        "PostGISGeographySpheroidPersistent 与 make_postgis_geography_persistent_spatial_index / "
        "make_postgis_geography_spheroid_persistent_spatial_index；普通表 (entry_id, lon, lat, geom geometry(Point,4326), "
        "geog geography(Point,4326)) + <table>_geom / <table>_geog 双 GiST；默认表 spatialai_geo_persistent_points、"
        "表白名单同 S20；析构保留、同名重开 count(*) 恢复行数；显式 begin/commit/rollback 事务、pending_inserts()、"
        "clear()、drop_table()；公开 GeoNames cities1000 geography 持久化基准 parity/reopen_count/availability 全 ok；"
        "Auto 与 S17–S21 语义不变；新增 6 项测试（154/165）与 CI 基准步骤；ISpatialIndex 维持 L2"
    ),
    "spec": ".csiv/s22/规格卡.md",
    "task_card": ".csiv/s22/任务卡.md",
    "verification_matrix": ".csiv/s22/验证矩阵.md",
    "base_commit": "5c387a7",
    "head": commit,
    "status": "done",
    "skill_version": (
        "1.48.0 (private copy auto-synced via sync_publish.py --mode auto; status=upgraded 1.45.0->1.48.0; "
        "doctor PASS; maturity M1 gate_fit effective; 度量 insufficient-data; design-process ledger 5 records)"
    ),
    "started_at": "2026-12-27",
    "finished_at": "2026-12-27",
    "verify": {
        "tests": (
            "154/154 zero-dependency ci (PostGIS=OFF); 165/165 PostGIS+Ceres+GTSAM+libspatialindex /WX "
            "(DSN set); 154/154 zero-dependency+bench; 154/154 Clang 18+PostGIS; "
            "154/154 Debug ASan/UBSan+PostGIS"
        ),
        "asan": "154/154 clean (PostGIS ON)",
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
            "postgis_version": "POSTGIS 3.4.2 c19ce56",
            "dsn_env": "SPATIALAI_POSTGIS_DSN",
            "table_env": "SPATIALAI_POSTGIS_TABLE",
            "setup_script": ".csiv/s18/setup-db.sh",
            "probe": (
                "s22_geography_persistent_probe: server_version=16.16, POSTGIS=3.4.2 c19ce56, "
                "spatialai_sessions=1, in_recovery=f, max_connections=100, "
                "spheroid_one_degree_m=110574.3885578, sphere_dwithin=t, spheroid_dwithin=t"
            ),
        },
        "benchmark": {
            "binary": "bench_spatial_index_postgis_geography_persistent",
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
            "sphere": {
                "backend": "postgis_geography_persistent",
                "table": "spatialai_bench_geopersist_85098879935",
                "available": True,
                "built_rows": 135233,
                "reopened_rows": 135233,
                "dropped": 1,
                "insert_ms": 1.019232,
                "finalize_ms": 7401.568283,
                "build_ms": 7402.587515,
                "reopen_ms": 11.440752,
                "radius100km": {"hits_avg": 335.99, "p50": 0.6765105, "p85": 1.61870775, "p95": 2.3681911},
                "radius500km": {"hits_avg": 4783.81, "p50": 4.642254, "p85": 17.20224025, "p95": 23.24816625},
                "bbox2deg": {"hits_avg": 378.85, "p50": 0.454007, "p85": 0.94003765, "p95": 1.18880635},
                "nearest": {"p50": 0.3666505, "p85": 0.4842955, "p95": 0.61709595},
            },
            "spheroid": {
                "backend": "postgis_geography_spheroid_persistent",
                "table": "spatialai_bench_geopersist_e_85098887491",
                "available": True,
                "built_rows": 135233,
                "reopened_rows": 135233,
                "dropped": 1,
                "insert_ms": 1.043395,
                "finalize_ms": 7484.413878,
                "build_ms": 7485.457273,
                "reopen_ms": 11.906775,
                "radius100km": {"hits_avg": 335.7, "p50": 1.18266, "p85": 3.7112639, "p95": 5.52441485},
                "radius500km": {"hits_avg": 4774.34, "p50": 10.1917185, "p85": 47.4423689, "p95": 64.9809125},
                "bbox2deg": {"hits_avg": 378.85, "p50": 0.505618, "p85": 0.99622955, "p95": 1.3225547},
                "nearest": {"p50": 0.917642, "p85": 1.39626935, "p95": 1.75741125},
            },
            "tokens": [
                "geography_persistent_available=1",
                "geography_spheroid_persistent_available=1",
                "geography_persistent_expected=1",
                "geography_spheroid_persistent_expected=1",
                "sphere_parity=ok",
                "spheroid_parity=ok",
                "reopen_count_ok=ok",
                "parity=ok",
                "availability_criterion=ok",
                "criterion=ok",
            ],
            "reference_lifecycle_note": (
                "Reference temp backends print insert_ms/finalize_ms/build_ms/reopen_ms/dropped=0 "
                "to mean lifecycle timing not collected (not 0 ms)."
            ),
            "honest_note": (
                "No speed criterion was pre-registered and no speed advantage is claimed. Persistent geography "
                "ordinary-table WAL + local TCP build is ~7.4-7.5 s (matrix), reopen ~11.4-11.9 ms, query P50 "
                "0.37-1.18 ms; honestly disclosed as slower than temp-table backend build by ~1.3-2.9 s. "
                "Reopen row count, 100-query parity and drop_table cleanup all ok."
            ),
            "verify_rerun": {
                "logs": [
                    ".csiv/s22/evidence/verify-geo-persist-public.log",
                    ".csiv/s22/evidence/verify-zero-geo-persist-public.log",
                    ".csiv/s22/evidence/verify-pool.log",
                    ".csiv/s22/evidence/verify-persistent.log",
                    ".csiv/s22/evidence/verify-spheroid.log",
                    ".csiv/s22/evidence/verify-geography.log",
                    ".csiv/s22/evidence/verify-postgis.log",
                    ".csiv/s22/evidence/verify-rstar.log",
                    ".csiv/s22/evidence/verify-legacy-bench.log",
                ],
                "sphere_persistent": {
                    "build_ms": 7985.660924, "reopen_ms": 10.641307,
                    "radius100km_p50": 0.680982, "radius500km_p50": 3.83171,
                    "bbox2deg_p50": 0.4236795, "nearest_p50": 0.3572585,
                },
                "spheroid_persistent": {
                    "build_ms": 5357.722143, "reopen_ms": 10.917641,
                    "radius100km_p50": 1.3329785, "radius500km_p50": 10.4117755,
                    "bbox2deg_p50": 0.502591, "nearest_p50": 0.629117,
                },
                "zero_dependency": {
                    "available": False, "expected": False,
                    "reopen_count_ok": "ok", "parity": "ok",
                    "availability_criterion": "ok", "criterion": "ok", "exit_code": 0,
                },
                "s21_pool": {"pool_created": 1, "pool_reused": 3, "parity": "ok", "criterion": "ok", "exit_code": 0},
                "s20_persistent": {"parity": "ok", "criterion": "ok", "exit_code": 0, "build_ms": 3021.195248, "reopen_ms": 10.156878},
                "s19_spheroid": {"parity": "ok", "criterion": "ok", "exit_code": 0, "build_ms": 1943.285999},
                "s18_geography": {"parity": "ok", "criterion": "ok", "exit_code": 0, "build_ms": 2595.766763},
                "s17_postgis": {"parity": "ok", "criterion": "ok", "exit_code": 0, "build_ms": 1362.471511},
                "s16_rstar": {"parity": "ok", "criterion": "ok", "metric_parity": "ok", "metric_criterion": "ok", "exit_code": 0},
                "legacy": {"backend_rtree": True, "parity": "ok", "exit_code": 0},
            },
            "logs": [
                ".csiv/s22/evidence/geo-persist-public.log",
                ".csiv/s22/evidence/zero-geo-persist-public.log",
                ".csiv/s22/evidence/pool-public.log",
                ".csiv/s22/evidence/zero-pool-public.log",
                ".csiv/s22/evidence/persistent-public.log",
                ".csiv/s22/evidence/zero-persistent-public.log",
                ".csiv/s22/evidence/spheroid-public.log",
                ".csiv/s22/evidence/zero-spheroid-public.log",
                ".csiv/s22/evidence/geography-public.log",
                ".csiv/s22/evidence/zero-geography-public.log",
                ".csiv/s22/evidence/postgis-public.log",
                ".csiv/s22/evidence/zero-postgis-public.log",
                ".csiv/s22/evidence/rstar-public-postgis.log",
                ".csiv/s22/evidence/rstar-regression.log",
                ".csiv/s22/evidence/legacy-bench.log",
                ".csiv/s22/evidence/legacy-zero.log",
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
            "loop_value_rate": 0.451,
            "loop_value_closed": 102,
            "loop_value_asseted": 46,
            "note": "只采集到通过率 p=1.0；diff coverage / defect density / escape rate / MTTR / feedback / flaky 未采集，不填 0 不估造",
        },
        "summary": ".csiv/s22/evidence/verify-summary.txt",
        "report": ".csiv/s22/执行报告.md",
        "clang": "154/154 (Clang 18.1.3 + PostGIS, /WX; local reproduction of CI clang++ gate)",
        "design_process": ".csiv/设计过程.jsonl (5 records, --check rc=0, --render rc=0)",
    },
    "remote_ci": remote_ci,
    "retro": {
        "issues_total": 102,
        "issues_open": 0,
        "issues_closed": 102,
        "counts": {"blocker": 0, "major": 24, "minor": 59, "nit": 19},
        "round_new": {"blocker": 0, "major": 0, "minor": 1, "nit": 2},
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