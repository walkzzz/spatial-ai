import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = AGENT_DIR.parent
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

import benchmark_summary as bs  # noqa: E402


class TestBenchmarkSummary(unittest.TestCase):
    def test_build_extracts_expected_suites_and_values(self):
        payload = bs.build_summary(REPO_ROOT)
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["sprint"], "S29-AGENT-BENCHMARK-SUMMARY")
        suites = {s["suite"]: s for s in payload["suites"]}
        self.assertEqual(
            set(suites),
            {
                "geonames-geodesic-h3-s14",
                "geonames-flat-vs-rstar-s15",
                "ourairports-rstar-bulk-s25",
                "ourairports-postgis-s25",
            },
        )
        geo = suites["geonames-geodesic-h3-s14"]
        self.assertEqual(geo["dataset"]["records"], 135233)
        self.assertEqual(geo["dataset"]["queries"], 100)
        self.assertEqual(geo["criteria"], {"parity": "ok", "criterion": "ok"})
        self.assertAlmostEqual(geo["highlights"]["h3_radius_10km_speedup"], 598.9594238)
        self.assertAlmostEqual(geo["backends"]["h3"]["radius_10km_ms_p50"], 0.009476)
        self.assertAlmostEqual(geo["backends"]["geohash"]["build_ms"], 49.493976)

        flat_rstar = suites["geonames-flat-vs-rstar-s15"]
        self.assertEqual(flat_rstar["dataset"]["records"], 135233)
        self.assertAlmostEqual(flat_rstar["backends"]["flat"]["build_ms"], 1.580137)
        self.assertAlmostEqual(flat_rstar["backends"]["rstar"]["build_ms"], 70.988445)
        self.assertEqual(flat_rstar["criteria"], {"parity": "ok", "criterion": "ok"})

        airports = suites["ourairports-rstar-bulk-s25"]
        self.assertEqual(airports["dataset"]["records"], 86611)
        self.assertEqual(airports["dataset"]["queries"], 100)
        self.assertAlmostEqual(airports["backends"]["degree"]["rstar_bulk"]["build_ms"], 3.239812)
        self.assertAlmostEqual(airports["highlights"]["degree_build_speedup"], 2.861894456)
        self.assertAlmostEqual(airports["highlights"]["degree_radius_speedup"], 20.29422582)
        self.assertAlmostEqual(airports["highlights"]["metric_radius_speedup"], 21.03735926)
        self.assertEqual(airports["criteria"]["criterion"], "ok")
        self.assertEqual(airports["criteria"]["metric_criterion"], "ok")

        postgis = suites["ourairports-postgis-s25"]
        self.assertEqual(postgis["dataset"]["records"], 86611)
        self.assertEqual(postgis["backends"]["postgis_persistent"]["built_rows"], 86611)
        self.assertEqual(postgis["backends"]["postgis_geography_spheroid_persistent"]["reopened_rows"], 86611)
        self.assertEqual(postgis["pool"]["created"], 1)
        self.assertEqual(postgis["pool"]["reused"], 10)
        self.assertEqual(postgis["criteria"]["overall_criterion"], "ok")
        self.assertEqual(postgis["criteria"]["postgis_geography_spheroid_persistent_parity"], "ok")

    def test_check_saved_summary_is_current(self):
        path = AGENT_DIR / "benchmark-summary.json"
        self.assertTrue(path.is_file(), "agent/benchmark-summary.json missing; run python agent/benchmark_summary.py build")
        result = bs.check_saved_summary(path, repo_root=REPO_ROOT)
        self.assertTrue(result["passed"], result)
        self.assertEqual([], result["mismatches"])
        self.assertEqual(result["suites"], 4)
        self.assertEqual(result["sources"], 4)

    def test_check_detects_stale_field_and_missing_corrupt(self):
        live = bs.build_summary(REPO_ROOT)
        stale = json.loads(json.dumps(live))
        stale["suites"][0]["dataset"]["records"] = 1
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "stale.json"
            p.write_text(json.dumps(stale, ensure_ascii=False), encoding="utf-8")
            result = bs.check_saved_summary(p, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertTrue(
                any("suites[0].dataset.records" in d for d in result["mismatches"]),
                result["mismatches"],
            )

            missing = Path(tmp) / "missing-summary.json"
            result = bs.check_saved_summary(missing, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("benchmark summary not found", result["error"])
            self.assertIn("missing-summary.json", result["error"])

            corrupt = Path(tmp) / "corrupt.json"
            corrupt.write_text("{not-json", encoding="utf-8")
            result = bs.check_saved_summary(corrupt, repo_root=REPO_ROOT)
            self.assertIn("invalid benchmark summary JSON", result["error"])

            non_object = Path(tmp) / "array.json"
            non_object.write_text("[]", encoding="utf-8")
            result = bs.check_saved_summary(non_object, repo_root=REPO_ROOT)
            self.assertIn("expected JSON object", result["error"])

    def test_cli_build_and_check_roundtrip(self):
        script = AGENT_DIR / "benchmark_summary.py"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "benchmark-summary.json"
            proc = subprocess.run(
                [sys.executable, str(script), "build", "--out", str(out)],
                text=True, encoding="utf-8", capture_output=True, cwd=str(REPO_ROOT), timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn("benchmark summary written", proc.stdout)
            self.assertTrue(out.is_file())

            check = subprocess.run(
                [sys.executable, str(script), "check", "--file", str(out)],
                text=True, encoding="utf-8", capture_output=True, cwd=str(REPO_ROOT), timeout=60,
            )
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("BENCHMARK SUMMARY CHECK OK suites=4 sources=4", check.stdout)

            data = json.loads(out.read_text(encoding="utf-8"))
            data["schema_version"] = 99
            out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            stale = subprocess.run(
                [sys.executable, str(script), "check", "--file", str(out)],
                text=True, encoding="utf-8", capture_output=True, cwd=str(REPO_ROOT), timeout=60,
            )
            self.assertEqual(stale.returncode, 1)
            self.assertIn("BENCHMARK SUMMARY CHECK FAIL", stale.stdout)
            self.assertIn("schema_version", stale.stdout)

            missing = subprocess.run(
                [sys.executable, str(script), "check", "--file", str(Path(tmp) / "missing.json")],
                text=True, encoding="utf-8", capture_output=True, cwd=str(REPO_ROOT), timeout=60,
            )
            self.assertEqual(missing.returncode, 2)

    def test_sources_are_committed_and_sha256_stable(self):
        payload = bs.build_summary(REPO_ROOT)
        self.assertEqual(len(payload["sources"]), 4)
        for source in payload["sources"]:
            path = REPO_ROOT / source["path"]
            self.assertTrue(path.is_file(), source["path"])
            self.assertEqual(len(source["sha256"]), 64)
            import hashlib

            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), source["sha256"])
        for suite in payload["suites"]:
            self.assertIn(suite["source"], {s["path"] for s in payload["sources"]})
            self.assertNotIn("speed_threshold", suite)


if __name__ == "__main__":
    unittest.main()