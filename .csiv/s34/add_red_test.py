from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "agent/rag/tests/test_rag.py"
text = path.read_text(encoding="utf-8")
if "class TestRagRetrievalEval" in text:
    raise SystemExit("S34 test class already exists")
marker = '\nif __name__ == "__main__":\n    unittest.main()'
if marker not in text:
    raise SystemExit("main marker not found")
new_class = '''

class TestRagRetrievalEval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index(REPO_ROOT)
        cls.dataset_path = RAG_DIR / "eval_queries.json"

    def _write_raw_dataset(self, path, raw):
        path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    def test_rag_eval_dataset_passes_and_cli_reports_metrics(self):
        from rag import evaluate_retrieval, load_eval_dataset

        dataset = load_eval_dataset(self.dataset_path)
        self.assertEqual(dataset["version"], 1)
        self.assertEqual(dataset["k"], 5)
        self.assertEqual(len(dataset["queries"]), 12)
        self.assertEqual(set(dataset["thresholds"]), {"recall_at_k", "mrr_at_k", "ndcg_at_k"})
        result = evaluate_retrieval(self.index, dataset)
        self.assertTrue(result["passed"], result["failures"])
        self.assertEqual(result["query_count"], 12)
        self.assertEqual(result["k"], 5)
        metrics = result["metrics"]
        for name, threshold in dataset["thresholds"].items():
            self.assertGreaterEqual(metrics[name], threshold, (name, metrics, result["failures"]))
        self.assertGreaterEqual(metrics["recall_at_k"], 0.9)
        self.assertEqual(len(result["queries"]), 12)
        first = result["queries"][0]
        self.assertIn("hit_rank", first)
        self.assertIn("top_sources", first)
        self.assertNotIn("expected_source", result["queries"][0].get("top_sources", []))

        proc = subprocess.run(
            [sys.executable, str(RAG_DIR / "rag.py"), "eval", "--json"],
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=60,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertTrue(payload["passed"])
        self.assertEqual(payload["query_count"], 12)
        self.assertEqual(payload["k"], 5)
        self.assertEqual(payload["metrics"]["recall_at_k"], metrics["recall_at_k"])

    def test_rag_eval_fails_on_missing_source_and_threshold_breach(self):
        from rag import evaluate_retrieval, load_eval_dataset

        raw = json.loads(self.dataset_path.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = json.loads(json.dumps(raw))
            missing["thresholds"]["recall_at_k"] = 0.95
            missing["queries"][0]["expected_source"] = "docs/missing-eval-source.md"
            missing_path = root / "missing.json"
            self._write_raw_dataset(missing_path, missing)
            result = evaluate_retrieval(self.index, load_eval_dataset(missing_path))
            self.assertFalse(result["passed"])
            self.assertTrue(any(f.startswith("recall_at_k=") for f in result["failures"]), result["failures"])
            self.assertEqual(result["queries"][0]["hit_rank"], 0)

            proc = subprocess.run(
                [sys.executable, str(RAG_DIR / "rag.py"), "eval", "--dataset", str(missing_path)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("RAG EVAL FAIL", proc.stdout)
            self.assertIn("recall_at_k=", proc.stdout)

            breach = json.loads(json.dumps(raw))
            breach["thresholds"]["mrr_at_k"] = 0.99
            breach_path = root / "breach.json"
            self._write_raw_dataset(breach_path, breach)
            result2 = evaluate_retrieval(self.index, load_eval_dataset(breach_path))
            self.assertFalse(result2["passed"])
            self.assertTrue(any(f.startswith("mrr_at_k=") for f in result2["failures"]), result2["failures"])
            proc2 = subprocess.run(
                [sys.executable, str(RAG_DIR / "rag.py"), "eval", "--dataset", str(breach_path)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc2.returncode, 1, proc2.stdout + proc2.stderr)
            self.assertIn("RAG EVAL FAIL", proc2.stdout)
            self.assertIn("mrr_at_k=", proc2.stdout)

    def test_rag_eval_dataset_validation_errors(self):
        from rag import load_eval_dataset

        raw = json.loads(self.dataset_path.read_text(encoding="utf-8"))
        duplicate = json.loads(json.dumps(raw))
        duplicate["queries"][1]["id"] = duplicate["queries"][0]["id"]
        empty_query = json.loads(json.dumps(raw))
        empty_query["queries"][0]["query"] = "  "
        bad_source = json.loads(json.dumps(raw))
        bad_source["queries"][0]["expected_source"] = "../secret.md"
        not_md = json.loads(json.dumps(raw))
        not_md["queries"][0]["expected_source"] = "docs/notes.txt"
        cases = [
            ("{not valid json", "invalid RAG eval dataset JSON"),
            (json.dumps([]), "expected a JSON object"),
            (json.dumps(dict(raw, version=2)), "version must be 1"),
            (json.dumps(dict(raw, k=0)), "k must be between 1 and 20"),
            (json.dumps(dict(raw, thresholds={})), "thresholds.recall_at_k"),
            (json.dumps(dict(raw, thresholds=dict(raw["thresholds"], recall_at_k=1.5))), "thresholds.recall_at_k"),
            (json.dumps(dict(raw, queries=raw["queries"][:2])), "at least 10 queries"),
            (json.dumps(duplicate), "duplicate query id"),
            (json.dumps(empty_query), "query must be a non-empty string"),
            (json.dumps(bad_source), "expected_source must be a repo-relative .md path"),
            (json.dumps(not_md), "expected_source must be a repo-relative .md path"),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for idx, (content, token) in enumerate(cases):
                with self.subTest(token=token, idx=idx):
                    bad = root / f"bad-{idx}.json"
                    bad.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError) as ctx:
                        load_eval_dataset(bad)
                    self.assertIn(token, str(ctx.exception))

            with self.assertRaises(ValueError) as ctx:
                load_eval_dataset(root / "missing.json")
            self.assertIn("RAG eval dataset not found", str(ctx.exception))

            malformed = root / "malformed.json"
            malformed.write_text("{broken", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(RAG_DIR / "rag.py"), "eval", "--dataset", str(malformed)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("RAG ERROR", proc.stdout)
            self.assertIn("invalid RAG eval dataset JSON", proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)
'''
text = text.replace(marker, new_class + marker, 1)
path.write_text(text, encoding="utf-8")
print("inserted TestRagRetrievalEval")