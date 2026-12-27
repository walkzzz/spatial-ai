import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RAG_DIR = Path(__file__).resolve().parents[1]
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from rag import KnowledgeIndex, build_index, chunk_markdown, tokenize  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()