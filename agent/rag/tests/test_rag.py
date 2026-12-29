import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RAG_DIR = Path(__file__).resolve().parents[1]
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from rag import (  # noqa: E402
    KnowledgeIndex,
    build_index,
    check_saved_index,
    chunk_markdown,
    compare_payloads,
    load_config,
    tokenize,
)
from embeddings import get_embedding_backend, list_embedding_backends  # noqa: E402


class TestTokenizerAndChunking(unittest.TestCase):
    def test_mixed_tokenizer_keeps_identifiers_and_cjk_bigrams(self):
        tokens = tokenize("PostGISGeographyPersistent postgis_geography_persistent 连接池 临时表")
        self.assertIn("postgisgeographypersistent", tokens)
        self.assertIn("postgis_geography_persistent", tokens)
        self.assertIn("postgis", tokens)
        self.assertIn("连接", tokens)
        self.assertIn("接池", tokens)
        self.assertIn("临时", tokens)

    def test_chunk_markdown_splits_heading_and_respects_max_chars(self):
        text = "# Title\n\n## A\n\n" + ("alpha " * 200) + "\n\n## B\n\nbeta gamma\n"
        chunks = chunk_markdown(text, "docs/demo.md", 1.0, max_chars=160, overlap=20)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(all(len(c.text) <= 160 for c in chunks))
        self.assertEqual(chunks[-1].heading, "B")
        self.assertIn("beta", chunks[-1].text)


class TestRagCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = build_index(REPO_ROOT)

    def test_corpus_stats(self):
        stats = self.index.stats()
        self.assertGreaterEqual(stats["sources"], 40)
        self.assertGreaterEqual(stats["chunks"], 200)
        self.assertGreater(stats["vocabulary"], 500)
        self.assertIn("docs/build.md", stats["files"])
        self.assertIn("agent/knowledge/04-gis-postgis-and-datasets.md", stats["files"])
        self.assertIn("agent/skills/spatial-ai/SKILL.md", stats["files"])
        self.assertIn("AGENTS.md", stats["files"])

    def _top_paths(self, query, top_k=5):
        hits = self.index.search(query, top_k)
        self.assertTrue(hits, f"no hits for {query}")
        return [h.path for h in hits]

    def test_postgis_connection_pool_query(self):
        hits = self.index.search("PostGIS 连接池 临时表 隔离 reused", 5)
        self.assertEqual(len(hits), 5)
        self.assertTrue(any("s21-postgis-connection-pool-report" in h.path for h in hits))
        self.assertTrue(all(h.score > 0 for h in hits))
        self.assertTrue(all(h.snippet for h in hits))

    def test_h3_spherical_index_query(self):
        paths = self._top_paths("H3 球面索引 spherical index", 5)
        self.assertTrue(any("s14-h3-fastpath" in p or "h3" in p.lower() for p in paths), paths)

    def test_ourairports_query(self):
        paths = self._top_paths("OurAirports airports.csv 86611 机场", 5)
        self.assertTrue(any("ourairports" in p.lower() for p in paths), paths)

    def test_csiv_process_query(self):
        paths = self._top_paths("CSIV 复盘 设计过程 预登记 门禁", 5)
        self.assertTrue(
            any("design-development-process-overview" in p or "csiv" in p.lower() or "testing-system" in p for p in paths),
            paths,
        )

    def test_build_save_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            index_path = Path(tmp) / "index.json"
            self.index.save(index_path)
            loaded = KnowledgeIndex.load(index_path, repo_root=REPO_ROOT)
            self.assertEqual(loaded.stats()["chunks"], self.index.stats()["chunks"])
            original = [h.path for h in self.index.search("PostGIS geography spheroid", 3)]
            roundtrip = [h.path for h in loaded.search("PostGIS geography spheroid", 3)]
            self.assertEqual(original, roundtrip)

    def test_search_empty_query_returns_empty(self):
        self.assertEqual(self.index.search("", 5), [])
        self.assertEqual(self.index.search("   ", 5), [])

    def test_rag_index_check_roundtrip_and_stale_detection(self):
        live_payload = self.index.to_payload()
        self.assertEqual([], compare_payloads(live_payload, copy.deepcopy(live_payload)))

        stale = copy.deepcopy(live_payload)
        stale["stats"]["chunks"] = int(stale["stats"]["chunks"]) + 1
        stale["chunks"][0]["text"] = stale["chunks"][0]["text"] + "\nstale"
        diffs = compare_payloads(live_payload, stale)
        self.assertTrue(any("stats.chunks" in d for d in diffs), diffs)
        self.assertTrue(any("chunks[0].text" in d for d in diffs), diffs)

        with tempfile.TemporaryDirectory() as tmp:
            index_path = Path(tmp) / "index.json"
            index_path.write_text(json.dumps(live_payload, ensure_ascii=False), encoding="utf-8")
            ok = check_saved_index(index_path, repo_root=REPO_ROOT)
            self.assertTrue(ok["passed"], ok)
            self.assertEqual([], ok["mismatches"])
            self.assertEqual(ok["stats"]["chunks"], live_payload["stats"]["chunks"])

            index_path.write_text(json.dumps(stale, ensure_ascii=False), encoding="utf-8")
            bad = check_saved_index(index_path, repo_root=REPO_ROOT)
            self.assertFalse(bad["passed"])
            self.assertTrue(any("stats.chunks" in d for d in bad["mismatches"]), bad)
            self.assertTrue(any("chunks[0].text" in d for d in bad["mismatches"]), bad)

    def test_rag_index_check_missing_and_corrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing-index.json"
            result = check_saved_index(missing, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("RAG index not found", result["error"])
            self.assertIn("missing-index.json", result["error"])

            corrupt = Path(tmp) / "corrupt-index.json"
            corrupt.write_text("{not valid json", encoding="utf-8")
            result = check_saved_index(corrupt, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("invalid RAG index JSON", result["error"])
            self.assertIn("corrupt-index.json", result["error"])

            not_object = Path(tmp) / "list-index.json"
            not_object.write_text("[]", encoding="utf-8")
            result = check_saved_index(not_object, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("expected JSON object", result["error"])
            self.assertIn("list-index.json", result["error"])


class TestRagEmbeddingBackends(unittest.TestCase):
    BASE_EMBEDDING = {
        "enabled": True,
        "backend": "hashed_ngram",
        "weight": 0.5,
        "min_similarity": 0.15,
        "dimensions": 256,
        "ngram_min": 3,
        "ngram_max": 4,
        "include_tokens": True,
    }

    @staticmethod
    def _make_tiny_repo(root: Path) -> None:
        docs = root / "docs"
        docs.mkdir(parents=True, exist_ok=True)
        (docs / "airports.md").write_text(
            "# OurAirports dataset\n\nOurAirports airports.csv parser supports quoted fields and 86611 airports.\n",
            encoding="utf-8",
        )
        (docs / "postgis.md").write_text(
            "# PostGIS pool\n\nPostGIS connection pool reuses temporary tables safely.\n",
            encoding="utf-8",
        )

    @staticmethod
    def _write_config(path: Path, embedding: dict) -> Path:
        config = {
            "version": 1,
            "sources": [{"root": "docs", "patterns": ["*.md"], "weight": 1.0}],
            "chunk_chars": 800,
            "chunk_overlap": 80,
            "bm25": {"k1": 1.5, "b": 0.75},
            "embedding": embedding,
        }
        path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
        return path

    @staticmethod
    def _disabled_embedding() -> dict:
        return {
            "enabled": False,
            "backend": "none",
            "weight": 0.5,
            "min_similarity": 0.15,
            "dimensions": 256,
            "ngram_min": 3,
            "ngram_max": 4,
            "include_tokens": True,
        }

    def test_embedding_registry_and_unknown_backend(self):
        names = {b["name"] for b in list_embedding_backends()}
        self.assertTrue({"none", "hashed_ngram"}.issubset(names), names)
        self.assertTrue(all(b.get("builtin") for b in list_embedding_backends()))
        with self.assertRaisesRegex(ValueError, "unknown embedding backend.*does_not_exist"):
            get_embedding_backend("does_not_exist", {})
        with self.assertRaisesRegex(ValueError, "invalid embedding backend"):
            get_embedding_backend("../evil", {})

    def test_hashed_ngram_deterministic_normalized_and_similar(self):
        options = {"dimensions": 256, "ngram_min": 3, "ngram_max": 4, "include_tokens": True}
        backend = get_embedding_backend("hashed_ngram", options)
        v1 = backend.embed("PostGIS connection pool reuse")
        v2 = backend.embed("PostGIS connection pool reuse")
        v3 = backend.embed("OurAirports airports.csv parser")
        self.assertEqual(v1, v2)
        self.assertAlmostEqual(sum(v * v for v in v1.values()), 1.0, places=9)
        self.assertAlmostEqual(backend.cosine(v1, v2), 1.0, places=9)
        self.assertLess(backend.cosine(v1, v3), 0.4)
        self.assertEqual(backend.cosine(v1, {}), 0.0)
        info = backend.info()
        self.assertEqual(info["name"], "hashed_ngram")
        self.assertEqual(info["kind"], "feature-hash")
        self.assertEqual(info["dimensions"], 256)

    def test_hybrid_embedding_recalls_typo_query(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tiny_repo(root)
            off_cfg = self._write_config(root / "off.json", self._disabled_embedding())
            on_embedding = dict(self.BASE_EMBEDDING, min_similarity=0.05)
            on_cfg = self._write_config(root / "on.json", on_embedding)
            off_index = build_index(root, off_cfg)
            on_index = build_index(root, on_cfg)
            self.assertEqual([], off_index.search("ourairport", 5))
            hits = on_index.search("ourairport", 5)
            self.assertTrue(hits, "hashed_ngram should recall typo query")
            self.assertEqual(hits[0].path, "docs/airports.md")
            self.assertGreater(hits[0].embedding_score, 0.05)
            self.assertGreater(hits[0].score, 0.0)

    def test_embedding_disabled_keeps_bm25_ranking(self):
        full = build_index(REPO_ROOT)
        legacy_config = copy.deepcopy(full.config)
        legacy_config.pop("embedding", None)
        legacy = KnowledgeIndex(copy.deepcopy(full.chunks), config=legacy_config, repo_root=REPO_ROOT)
        for query in ["PostGIS 连接池 临时表 隔离 reused", "OurAirports airports.csv 86611", "H3 球面索引"]:
            got = full.search(query, 5)
            expected = legacy.search(query, 5)
            self.assertEqual(
                [(h.path, h.heading, h.score, h.embedding_score) for h in got],
                [(h.path, h.heading, h.score, h.embedding_score) for h in expected],
                query,
            )
            self.assertTrue(all(h.embedding_score == 0.0 for h in got))

    def test_embedding_weight_and_min_similarity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tiny_repo(root)
            low_cfg = self._write_config(
                root / "low.json",
                dict(self.BASE_EMBEDDING, weight=0.2, min_similarity=0.05),
            )
            high_cfg = self._write_config(
                root / "high.json",
                dict(self.BASE_EMBEDDING, weight=1.0, min_similarity=0.05),
            )
            zero_cfg = self._write_config(
                root / "zero.json",
                dict(self.BASE_EMBEDDING, weight=0.0, min_similarity=0.05),
            )
            strict_cfg = self._write_config(
                root / "strict.json",
                dict(self.BASE_EMBEDDING, weight=0.5, min_similarity=0.999),
            )
            low = build_index(root, low_cfg).search("ourairport", 5)
            high = build_index(root, high_cfg).search("ourairport", 5)
            zero = build_index(root, zero_cfg).search("ourairport", 5)
            strict = build_index(root, strict_cfg).search("ourairport", 5)
            self.assertTrue(low and high)
            self.assertGreater(high[0].score, low[0].score)
            self.assertAlmostEqual(high[0].embedding_score, low[0].embedding_score, places=9)
            self.assertEqual([], zero)
            self.assertEqual([], strict)

    def test_embedding_config_validation_and_cli_info(self):
        def bad_config(mutation):
            embedding = copy.deepcopy(self.BASE_EMBEDDING)
            embedding.update(mutation)
            return {"bm25": {"k1": 1.5, "b": 0.75}, "embedding": embedding}

        cases = [
            ({"backend": "missing_backend"}, "unknown embedding backend: missing_backend"),
            ({"backend": "none"}, "embedding.backend"),
            ({"dimensions": 0}, "embedding.dimensions"),
            ({"weight": -1}, "embedding.weight"),
            ({"min_similarity": 1.5}, "embedding.min_similarity"),
            ({"ngram_min": 0}, "embedding.ngram_min"),
            ({"ngram_min": 5, "ngram_max": 4}, "embedding.ngram_min"),
            ({"include_tokens": "yes"}, "embedding.include_tokens"),
        ]
        for mutation, token in cases:
            with self.subTest(mutation=mutation):
                with self.assertRaises(ValueError) as ctx:
                    KnowledgeIndex([], config=bad_config(mutation))
                self.assertIn(token, str(ctx.exception))

        proc = subprocess.run(
            [sys.executable, str(RAG_DIR / "rag.py"), "embedding-info", "--json"],
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=60,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        info = json.loads(proc.stdout)
        self.assertFalse(info["enabled"])
        self.assertEqual(info["backend"], "none")
        self.assertIn("hashed_ngram", {b["name"] for b in info["backends"]})

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tiny_repo(root)
            bad_cfg = self._write_config(
                root / "bad.json", dict(self.BASE_EMBEDDING, backend="missing_backend")
            )
            proc = subprocess.run(
                [sys.executable, str(RAG_DIR / "rag.py"), "--config", str(bad_cfg), "embedding-info", "--json"],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("RAG ERROR", proc.stdout)
            self.assertIn("missing_backend", proc.stdout)

    def test_rag_config_structure_validation(self):
        base = {
            "version": 1,
            "sources": [{"root": "docs", "patterns": ["*.md"], "weight": 1.0}],
            "chunk_chars": 800,
            "chunk_overlap": 80,
            "bm25": {"k1": 1.5, "b": 0.75},
            "embedding": self._disabled_embedding(),
        }
        cases = [
            (dict(base, chunk_chars=0), "chunk_chars"),
            (dict(base, chunk_chars=True), "chunk_chars"),
            (dict(base, chunk_overlap=-1), "chunk_overlap"),
            (dict(base, chunk_overlap=800), "chunk_overlap"),
            (dict(base, bm25=[]), "bm25 must be a JSON object"),
            (dict(base, bm25={"k1": float("nan"), "b": 0.75}), "bm25.k1"),
            (dict(base, bm25={"k1": 1.5, "b": 1.5}), "bm25.b"),
            (dict(base, sources="docs"), "sources must be a list"),
            (dict(base, sources=[{"root": 1, "patterns": ["*.md"]}]), "sources[0].root"),
            (dict(base, sources=[{"root": "docs", "patterns": "*.md"}]), "sources[0].patterns"),
            (dict(base, sources=[{"root": "docs", "patterns": [""]}]), "sources[0].patterns[0]"),
            (dict(base, sources=[{"root": "docs", "patterns": ["*.md"], "weight": 0}]), "sources[0].weight"),
            (dict(base, sources=[{"root": "docs", "patterns": ["*.md"], "weight": float("inf")}]), "sources[0].weight"),
        ]
        for cfg, token in cases:
            with self.subTest(token=token):
                with self.assertRaises(ValueError) as ctx:
                    KnowledgeIndex([], config=cfg)
                self.assertIn(token, str(ctx.exception))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tiny_repo(root)
            good_cfg = self._write_config(root / "good.json", self._disabled_embedding())
            bad_cfg = self._write_config(root / "bad-chunk.json", self._disabled_embedding())
            cfg = json.loads(bad_cfg.read_text(encoding="utf-8"))
            cfg["chunk_chars"] = 0
            bad_cfg.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            index_path = root / "index.json"
            build_index(root, good_cfg).save(index_path)

            checked = check_saved_index(index_path, repo_root=root, config_path=bad_cfg)
            self.assertFalse(checked["passed"])
            self.assertIn("invalid RAG config", checked["error"])
            self.assertIn("chunk_chars", checked["error"])

            proc = subprocess.run(
                [
                    sys.executable,
                    str(RAG_DIR / "rag.py"),
                    "--config",
                    str(bad_cfg),
                    "build",
                    "--out",
                    str(root / "bad-index.json"),
                ],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("RAG ERROR", proc.stdout)
            self.assertIn("chunk_chars", proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)

    def test_rag_index_payload_validation_and_cli(self):
        valid = {
            "version": 2,
            "config": {"bm25": {"k1": 1.5, "b": 0.75}},
            "chunks": [
                {
                    "id": "docs/a.md#1",
                    "path": "docs/a.md",
                    "title": "A",
                    "heading": "A",
                    "line_start": 1,
                    "line_end": 2,
                    "text": "hello",
                    "weight": 1.0,
                }
            ],
        }
        loaded = KnowledgeIndex.from_payload(copy.deepcopy(valid))
        self.assertEqual(loaded.stats()["chunks"], 1)
        self.assertEqual(loaded.chunks[0].path, "docs/a.md")

        def mutated(fn):
            payload = copy.deepcopy(valid)
            fn(payload)
            return payload

        cases = [
            ([], "expected JSON object"),
            ({"chunks": "x"}, "chunks must be a list"),
            ({"chunks": ["x"]}, "chunks[0]: expected JSON object"),
            (mutated(lambda p: p["chunks"][0].pop("text")), "missing field: text"),
            (mutated(lambda p: p["chunks"][0].update(extra=1)), "unexpected field: extra"),
            (mutated(lambda p: p["chunks"][0].update(text="")), "chunks[0].text"),
            (mutated(lambda p: p["chunks"][0].update(line_start=3)), "chunks[0].line_start"),
            (mutated(lambda p: p["chunks"][0].update(line_end=True)), "chunks[0].line_end"),
            (mutated(lambda p: p["chunks"][0].update(weight=0)), "chunks[0].weight"),
            (mutated(lambda p: p["chunks"][0].update(weight=float("nan"))), "chunks[0].weight"),
        ]
        for payload, token in cases:
            with self.subTest(token=token):
                with self.assertRaises(ValueError) as ctx:
                    KnowledgeIndex.from_payload(payload)
                self.assertIn(token, str(ctx.exception))

        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad-index.json"
            bad.write_text(json.dumps({"chunks": [{"id": "x"}]}), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(RAG_DIR / "rag.py"), "stats", "--index", str(bad)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=60,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("RAG ERROR", proc.stdout)
            self.assertIn("chunks[0]", proc.stdout)
            self.assertNotIn("Traceback", proc.stderr)

    def test_embedding_config_drift_detected_by_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._make_tiny_repo(root)
            off_cfg = self._write_config(root / "off.json", self._disabled_embedding())
            on_cfg = self._write_config(root / "on.json", dict(self.BASE_EMBEDDING))
            bad_cfg = self._write_config(
                root / "bad.json", dict(self.BASE_EMBEDDING, backend="missing_backend")
            )
            index_path = root / "index.json"
            build_index(root, off_cfg).save(index_path)

            drifted = check_saved_index(index_path, repo_root=root, config_path=on_cfg)
            self.assertFalse(drifted["passed"])
            self.assertTrue(
                any("config.embedding.backend" in d for d in drifted["mismatches"]),
                drifted,
            )
            self.assertTrue(
                any("config.embedding.enabled" in d for d in drifted["mismatches"]),
                drifted,
            )
            invalid = check_saved_index(index_path, repo_root=root, config_path=bad_cfg)
            self.assertFalse(invalid["passed"])
            self.assertIn("invalid RAG config", invalid["error"])
            self.assertIn("missing_backend", invalid["error"])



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

class TestRagEvalSummary(unittest.TestCase):
    def test_rag_eval_summary_build_and_check_match_live(self):
        from eval_summary import build_summary, check_saved_summary, write_summary
        from rag import evaluate_retrieval, load_eval_dataset

        summary = build_summary(REPO_ROOT)
        self.assertEqual(summary["schema_version"], 1)
        self.assertEqual(summary["sprint"], "S35-RAG-EVAL-SUMMARY-MCP")
        self.assertEqual(summary["generated_by"], "agent/rag/eval_summary.py")
        dataset = summary["dataset"]
        self.assertEqual(dataset["path"], "agent/rag/eval_queries.json")
        self.assertEqual(dataset["eval_version"], 1)
        self.assertEqual(len(dataset["sha256"]), 64)
        self.assertGreaterEqual(summary["index"]["sources"], 52)
        self.assertGreater(summary["index"]["chunks"], 0)
        self.assertGreater(summary["index"]["vocabulary"], 0)
        evaluation = summary["evaluation"]
        self.assertEqual(evaluation["k"], 5)
        self.assertEqual(evaluation["query_count"], 12)
        self.assertTrue(evaluation["passed"], evaluation["failures"])
        self.assertEqual(set(evaluation["metrics"]), {"recall_at_k", "mrr_at_k", "ndcg_at_k"})
        live = evaluate_retrieval(build_index(REPO_ROOT), load_eval_dataset(RAG_DIR / "eval_queries.json"))
        self.assertEqual(evaluation, live)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "summary.json"
            written = write_summary(out, REPO_ROOT)
            self.assertEqual(written, summary)
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(loaded["evaluation"]["query_count"], 12)
            result = check_saved_summary(out, REPO_ROOT)
            self.assertTrue(result["passed"], result)
            self.assertEqual(result["mismatches"], [])
            self.assertEqual(result["queries"], 12)
            proc_check = subprocess.run(
                [sys.executable, str(RAG_DIR / "eval_summary.py"), "check", "--file", str(out)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc_check.returncode, 0, proc_check.stdout + proc_check.stderr)
            self.assertIn("RAG EVAL SUMMARY CHECK OK", proc_check.stdout)
            self.assertIn("queries=12", proc_check.stdout)
            self.assertIn(f"recall_at_k={evaluation['metrics']['recall_at_k']:.4f}", proc_check.stdout)
            self.assertIn(f"mrr_at_k={evaluation['metrics']['mrr_at_k']:.4f}", proc_check.stdout)
            self.assertIn(f"ndcg_at_k={evaluation['metrics']['ndcg_at_k']:.4f}", proc_check.stdout)
            built_out = root / "built.json"
            proc_build = subprocess.run(
                [sys.executable, str(RAG_DIR / "eval_summary.py"), "build", "--out", str(built_out)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc_build.returncode, 0, proc_build.stdout + proc_build.stderr)
            self.assertIn("RAG EVAL SUMMARY BUILT", proc_build.stdout)
            self.assertIn("queries=12", proc_build.stdout)
            self.assertEqual(json.loads(built_out.read_text(encoding="utf-8")), summary)

    def test_rag_eval_summary_check_detects_stale_summary(self):
        from eval_summary import check_saved_summary, write_summary

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "summary.json"
            write_summary(out, REPO_ROOT)
            data = json.loads(out.read_text(encoding="utf-8"))
            data["evaluation"]["metrics"]["mrr_at_k"] = round(
                data["evaluation"]["metrics"]["mrr_at_k"] + 0.01, 6
            )
            data["evaluation"]["queries"][0]["hit_rank"] = 999
            stale = root / "stale-summary.json"
            stale.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            result = check_saved_summary(stale, REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertTrue(
                any("evaluation.metrics.mrr_at_k" in item for item in result["mismatches"]),
                result["mismatches"],
            )
            self.assertTrue(
                any("evaluation.queries[0].hit_rank" in item for item in result["mismatches"]),
                result["mismatches"],
            )
            proc = subprocess.run(
                [sys.executable, str(RAG_DIR / "eval_summary.py"), "check", "--file", str(stale)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("RAG EVAL SUMMARY CHECK FAIL", proc.stdout)
            self.assertIn("mismatches=", proc.stdout)
            self.assertIn("evaluation.metrics.mrr_at_k", proc.stdout)
            self.assertIn("evaluation.queries[0].hit_rank", proc.stdout)

    def test_rag_eval_summary_check_handles_missing_and_corrupt(self):
        from eval_summary import check_saved_summary

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            missing = root / "missing-summary.json"
            result = check_saved_summary(missing, REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("RAG eval summary not found", result["error"] or "")
            proc_missing = subprocess.run(
                [sys.executable, str(RAG_DIR / "eval_summary.py"), "check", "--file", str(missing)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc_missing.returncode, 2, proc_missing.stdout + proc_missing.stderr)
            self.assertIn("RAG EVAL SUMMARY CHECK FAIL", proc_missing.stdout)
            self.assertIn("RAG eval summary not found", proc_missing.stdout)
            self.assertNotIn("Traceback", proc_missing.stderr)

            corrupt = root / "corrupt-summary.json"
            corrupt.write_text("{not valid json", encoding="utf-8")
            result_corrupt = check_saved_summary(corrupt, REPO_ROOT)
            self.assertIn("invalid RAG eval summary JSON", result_corrupt["error"] or "")
            non_object = root / "non-object-summary.json"
            non_object.write_text("[]", encoding="utf-8")
            result_non_object = check_saved_summary(non_object, REPO_ROOT)
            self.assertIn("expected JSON object", result_non_object["error"] or "")
            proc_corrupt = subprocess.run(
                [sys.executable, str(RAG_DIR / "eval_summary.py"), "check", "--file", str(corrupt)],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc_corrupt.returncode, 2, proc_corrupt.stdout + proc_corrupt.stderr)
            self.assertIn("invalid RAG eval summary JSON", proc_corrupt.stdout)
            self.assertNotIn("Traceback", proc_corrupt.stderr)

            bad_dataset = root / "bad-dataset.json"
            bad_dataset.write_text("{broken", encoding="utf-8")
            out = root / "bad-out.json"
            proc_build = subprocess.run(
                [
                    sys.executable,
                    str(RAG_DIR / "eval_summary.py"),
                    "build",
                    "--dataset",
                    str(bad_dataset),
                    "--out",
                    str(out),
                ],
                text=True,
                encoding="utf-8",
                capture_output=True,
                timeout=90,
                cwd=str(REPO_ROOT),
            )
            self.assertEqual(proc_build.returncode, 2, proc_build.stdout + proc_build.stderr)
            self.assertIn("RAG ERROR", proc_build.stdout)
            self.assertIn("invalid RAG eval dataset JSON", proc_build.stdout)
            self.assertNotIn("Traceback", proc_build.stderr)
            self.assertFalse(out.exists())

if __name__ == "__main__":
    unittest.main()