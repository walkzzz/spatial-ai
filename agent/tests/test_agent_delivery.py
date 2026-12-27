import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = AGENT_DIR.parent
RAG_DIR = AGENT_DIR / "rag"
if str(RAG_DIR) not in sys.path:
    sys.path.insert(0, str(RAG_DIR))

from rag import build_index  # noqa: E402


def read_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    meta = {}
    if not lines or lines[0].strip() != "---":
        return meta
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip()] = value.strip().strip("\"'")
    return meta


class TestAgentManifestAndKnowledge(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((AGENT_DIR / "manifest.json").read_text(encoding="utf-8"))

    def test_manifest_entrypoints_exist(self):
        for name, rel in self.manifest["entrypoints"].items():
            path = REPO_ROOT / rel
            self.assertTrue(path.is_file(), f"missing entrypoint {name}: {rel}")
            self.assertGreater(path.stat().st_size, 0, f"empty entrypoint {name}: {rel}")

    def test_skills_frontmatter_and_names(self):
        skills = sorted((AGENT_DIR / "skills").glob("*/SKILL.md"))
        self.assertGreaterEqual(len(skills), 3)
        for skill_md in skills:
            text = skill_md.read_text(encoding="utf-8")
            meta = read_frontmatter(text)
            self.assertEqual(meta.get("name"), skill_md.parent.name)
            self.assertTrue(meta.get("description"), f"missing description: {skill_md}")
            self.assertIn("## ", text)
        manifest_names = {item["name"] for item in self.manifest["skills"]}
        self.assertEqual(manifest_names, {p.parent.name for p in skills})

    def test_rules_catalog_and_entrypoints(self):
        rules = json.loads((AGENT_DIR / "rules" / "rules.json").read_text(encoding="utf-8"))
        ids = [r["id"] for r in rules["rules"]]
        self.assertEqual(ids, [f"R{i}" for i in range(1, 13)])
        self.assertEqual(rules["count"] if "count" in rules else len(ids), 12)
        self.assertEqual(self.manifest["rules"]["count"], 12)
        self.assertEqual(self.manifest["rules"]["ids"], ids)
        readme = (AGENT_DIR / "rules" / "README.md").read_text(encoding="utf-8")
        for rid in ids:
            self.assertIn(f"| {rid} |", readme)
        agents = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("agent/rules/README.md", agents)
        cursor_rule = (REPO_ROOT / ".cursor" / "rules" / "spatial-ai.mdc").read_text(encoding="utf-8")
        self.assertIn("alwaysApply: true", cursor_rule)
        self.assertIn("AGENTS.md", cursor_rule)

    def test_knowledge_manifest_matches_files(self):
        kb_dir = AGENT_DIR / "knowledge"
        manifest = json.loads((kb_dir / "manifest.json").read_text(encoding="utf-8"))
        listed = [d["file"] for d in manifest["documents"]]
        actual = sorted(p.name for p in kb_dir.glob("*.md"))
        self.assertEqual(sorted(listed), actual)
        self.assertEqual(sorted(self.manifest["knowledge"]), sorted(f"agent/knowledge/{n}" for n in actual))
        for name in listed:
            text = (kb_dir / name).read_text(encoding="utf-8")
            self.assertGreater(len(text), 500, f"knowledge doc too short: {name}")
            self.assertTrue(text.startswith("# "), f"missing H1: {name}")

    def test_rag_index_is_current(self):
        live = build_index(REPO_ROOT)
        index_path = AGENT_DIR / "rag" / "index.json"
        self.assertTrue(index_path.is_file(), "agent/rag/index.json missing; run python agent/rag/rag.py build")
        saved = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["stats"]["chunks"], live.stats()["chunks"])
        self.assertEqual(saved["stats"]["sources"], live.stats()["sources"])
        self.assertEqual(len(saved["chunks"]), live.stats()["chunks"])


class TestMcpServer(unittest.TestCase):
    def test_mcp_stdio_protocol_roundtrip(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "ping"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "PostGIS geography persistent", "top_k": 3}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "agent/knowledge/01-project-overview.md", "max_chars": 600}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "../../etc/passwd"}},
            },
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "list_modules", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "get_project_status", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 9, "method": "resources/list"},
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/01-project-overview.md"},
            },
            {"jsonrpc": "2.0", "id": 11, "method": "prompts/list"},
            {"jsonrpc": "2.0", "id": 12, "method": "unknown/method"},
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "agent/mcp/server.py"}},
            },
        ]
        payload = "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n"
        proc = subprocess.run(
            [sys.executable, str(server)],
            input=payload,
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=60,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = {}
        for line in proc.stdout.splitlines():
            if line.strip():
                obj = json.loads(line)
                responses[obj.get("id")] = obj
        self.assertEqual(len(responses), 13, proc.stdout)

        init = responses[1]["result"]
        self.assertEqual(init["serverInfo"]["name"], "spatial-ai-agent")
        self.assertIn("tools", init["capabilities"])
        self.assertIn("resources", init["capabilities"])
        self.assertEqual(responses[2]["result"], {})

        tools = [t["name"] for t in responses[3]["result"]["tools"]]
        for expected in self._tools():
            self.assertIn(expected, tools)

        search_result = responses[4]["result"]
        self.assertFalse(search_result["isError"])
        search_data = json.loads(search_result["content"][0]["text"])
        self.assertEqual(search_data["count"], 3)
        self.assertTrue(search_data["results"])
        self.assertIn("path", search_data["results"][0])
        self.assertIn("snippet", search_data["results"][0])

        doc_result = responses[5]["result"]
        self.assertFalse(doc_result["isError"])
        doc_data = json.loads(doc_result["content"][0]["text"])
        self.assertIn("SpatialAI", doc_data["content"])

        traversal = responses[6]["result"]
        self.assertTrue(traversal["isError"])
        self.assertIn("escapes", traversal["content"][0]["text"])

        modules = json.loads(responses[7]["result"]["content"][0]["text"])
        names = {m["name"] for m in modules["modules"]}
        self.assertTrue({"core", "geometry", "gis", "slam"}.issubset(names))
        gis = next(m for m in modules["modules"] if m["name"] == "gis")
        self.assertEqual(gis["target"], "SpatialAI::gis")
        self.assertTrue(any(h.endswith("index.hpp") for h in gis["headers"]))

        status = json.loads(responses[8]["result"]["content"][0]["text"])
        self.assertIn("repo_root", status)
        self.assertIn("csiv_state", status)
        self.assertIn("module_count", status)

        resources = responses[9]["result"]["resources"]
        uris = {r["uri"] for r in resources}
        self.assertIn("spatialai://knowledge/01-project-overview.md", uris)
        self.assertIn("spatialai://skill/spatial-ai", uris)

        resource_doc = responses[10]["result"]["contents"][0]["text"]
        self.assertIn("SpatialAI", resource_doc)

        prompts = [p["name"] for p in responses[11]["result"]["prompts"]]
        self.assertIn("project-onboarding", prompts)
        self.assertIn("gis-change-checklist", prompts)

        self.assertEqual(responses[12]["error"]["code"], -32601)

        denied_suffix = responses[13]["result"]
        self.assertTrue(denied_suffix["isError"])
        self.assertIn("not allowed", denied_suffix["content"][0]["text"])

    def _tools(self):
        return [
            "search_knowledge",
            "get_document",
            "list_modules",
            "get_project_status",
            "list_skills",
            "get_skill",
            "git_status",
            "run_project_check",
        ]


if __name__ == "__main__":
    unittest.main()