import json
import shutil
import subprocess
import sys
import tempfile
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


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_manifest_entrypoints(agent_dir: Path, repo_root: Path) -> list[str]:
    errors: list[str] = []
    manifest_path = agent_dir / "manifest.json"
    if not manifest_path.is_file():
        return [f"missing manifest: {manifest_path}"]
    try:
        manifest = _load_json(manifest_path)
    except json.JSONDecodeError as exc:
        return [f"invalid manifest JSON: {manifest_path}: {exc}"]
    entrypoints = manifest.get("entrypoints")
    if not isinstance(entrypoints, dict) or not entrypoints:
        return ["manifest entrypoints missing or empty"]
    for name, rel in entrypoints.items():
        path = repo_root / rel
        if not path.is_file():
            errors.append(f"missing entrypoint {name}: {rel}")
        elif path.stat().st_size == 0:
            errors.append(f"empty entrypoint {name}: {rel}")
    return errors


def validate_skills(agent_dir: Path) -> list[str]:
    errors: list[str] = []
    skills = sorted((agent_dir / "skills").glob("*/SKILL.md"))
    if len(skills) < 3:
        errors.append(f"expected at least 3 skills, found {len(skills)}")
    skill_names = {p.parent.name for p in skills}
    for skill_md in skills:
        text = skill_md.read_text(encoding="utf-8")
        if not text.startswith("---"):
            errors.append(f"missing frontmatter: {skill_md}")
            continue
        meta = read_frontmatter(text)
        if meta.get("name") != skill_md.parent.name:
            errors.append(f"skill name mismatch in {skill_md}: {meta.get('name')!r}")
        if not meta.get("description"):
            errors.append(f"missing description: {skill_md}")
        if "## " not in text:
            errors.append(f"missing section heading: {skill_md}")
    manifest_path = agent_dir / "manifest.json"
    if not manifest_path.is_file():
        errors.append(f"missing manifest: {manifest_path}")
    else:
        manifest = _load_json(manifest_path)
        manifest_names = {item.get("name") for item in manifest.get("skills", [])}
        if manifest_names != skill_names:
            errors.append(f"skill manifest mismatch: {sorted(manifest_names)} vs {sorted(skill_names)}")
    return errors


def validate_rules(agent_dir: Path, repo_root: Path) -> list[str]:
    errors: list[str] = []
    rules_path = agent_dir / "rules" / "rules.json"
    if not rules_path.is_file():
        return [f"missing rules file: {rules_path}"]
    rules = _load_json(rules_path)
    ids = [r.get("id") for r in rules.get("rules", [])]
    expected = [f"R{i}" for i in range(1, 13)]
    if ids != expected:
        missing_ids = [rid for rid in expected if rid not in ids]
        errors.append(f"rules ids mismatch: {ids}; missing={missing_ids}")
    rules_md_path = agent_dir / "rules" / "README.md"
    if not rules_md_path.is_file():
        errors.append(f"missing rules README: {rules_md_path}")
    else:
        readme = rules_md_path.read_text(encoding="utf-8")
        for rid in expected:
            if f"| {rid} |" not in readme:
                errors.append(f"rules README missing {rid}")
    agents_path = repo_root / "AGENTS.md"
    if not agents_path.is_file():
        errors.append(f"missing root AGENTS.md: {agents_path}")
    elif "agent/rules/README.md" not in agents_path.read_text(encoding="utf-8"):
        errors.append("AGENTS.md does not reference agent/rules/README.md")
    cursor_path = repo_root / ".cursor" / "rules" / "spatial-ai.mdc"
    if not cursor_path.is_file():
        errors.append(f"missing cursor rule: {cursor_path}")
    else:
        cursor_rule = cursor_path.read_text(encoding="utf-8")
        if "alwaysApply: true" not in cursor_rule:
            errors.append("cursor rule missing alwaysApply: true")
        if "AGENTS.md" not in cursor_rule:
            errors.append("cursor rule does not reference AGENTS.md")
    manifest_path = agent_dir / "manifest.json"
    if manifest_path.is_file():
        manifest = _load_json(manifest_path)
        if manifest.get("rules", {}).get("count") != len(expected):
            errors.append(f"manifest rules count mismatch: {manifest.get('rules', {}).get('count')}")
        if manifest.get("rules", {}).get("ids") != ids:
            errors.append("manifest rules ids mismatch")
    return errors


def validate_knowledge(agent_dir: Path) -> list[str]:
    errors: list[str] = []
    kb_dir = agent_dir / "knowledge"
    manifest_path = kb_dir / "manifest.json"
    if not manifest_path.is_file():
        return [f"missing knowledge manifest: {manifest_path}"]
    manifest = _load_json(manifest_path)
    listed = [d.get("file") for d in manifest.get("documents", [])]
    actual = sorted(p.name for p in kb_dir.glob("*.md"))
    if sorted(listed) != actual:
        errors.append(f"knowledge manifest mismatch: {listed} vs {actual}")
    if len(listed) < 6:
        errors.append(f"knowledge docs < 6: {len(listed)}")
    for name in listed:
        doc = kb_dir / name
        if not doc.is_file():
            errors.append(f"knowledge manifest references missing file: {name}")
            continue
        text = doc.read_text(encoding="utf-8")
        if len(text) <= 500:
            errors.append(f"knowledge doc too short: {name}")
        if not text.startswith("# "):
            errors.append(f"missing H1: {name}")
    agent_manifest_path = agent_dir / "manifest.json"
    if agent_manifest_path.is_file():
        agent_manifest = _load_json(agent_manifest_path)
        expected = [f"agent/knowledge/{n}" for n in actual]
        if sorted(agent_manifest.get("knowledge", [])) != sorted(expected):
            errors.append("agent manifest knowledge list mismatch")
    return errors


def _make_temp_repo() -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    shutil.copytree(
        AGENT_DIR,
        root / "agent",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "index.json"),
    )
    shutil.copy(REPO_ROOT / "AGENTS.md", root / "AGENTS.md")
    cursor_dir = root / ".cursor" / "rules"
    cursor_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO_ROOT / ".cursor" / "rules" / "spatial-ai.mdc", cursor_dir / "spatial-ai.mdc")
    return tmp, root


class TestAgentManifestAndKnowledge(unittest.TestCase):
    def test_manifest_entrypoints_exist(self):
        self.assertEqual([], validate_manifest_entrypoints(AGENT_DIR, REPO_ROOT))

    def test_skills_frontmatter_and_names(self):
        self.assertEqual([], validate_skills(AGENT_DIR))

    def test_rules_catalog_and_entrypoints(self):
        self.assertEqual([], validate_rules(AGENT_DIR, REPO_ROOT))

    def test_knowledge_manifest_matches_files(self):
        self.assertEqual([], validate_knowledge(AGENT_DIR))

    def test_rag_index_is_current(self):
        live = build_index(REPO_ROOT)
        index_path = AGENT_DIR / "rag" / "index.json"
        self.assertTrue(index_path.is_file(), "agent/rag/index.json missing; run python agent/rag/rag.py build")
        saved = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["repo_root"], ".")
        self.assertEqual(saved["stats"]["chunks"], live.stats()["chunks"])
        self.assertEqual(saved["stats"]["sources"], live.stats()["sources"])
        self.assertEqual(len(saved["chunks"]), live.stats()["chunks"])

    def test_negative_missing_skill_frontmatter(self):
        tmp, root = _make_temp_repo()
        try:
            skill_md = root / "agent" / "skills" / "spatial-ai" / "SKILL.md"
            text = skill_md.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---"))
            skill_md.write_text(text[3:].lstrip("\n"), encoding="utf-8")
            errors = validate_skills(root / "agent")
            self.assertTrue(any("frontmatter" in e and "SKILL.md" in e for e in errors), errors)
        finally:
            tmp.cleanup()

    def test_negative_rules_missing_rule_id(self):
        tmp, root = _make_temp_repo()
        try:
            rules_path = root / "agent" / "rules" / "rules.json"
            data = json.loads(rules_path.read_text(encoding="utf-8"))
            data["rules"] = [r for r in data["rules"] if r["id"] != "R12"]
            rules_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            errors = validate_rules(root / "agent", root)
            self.assertTrue(any("rules ids mismatch" in e and "R12" in e for e in errors), errors)
        finally:
            tmp.cleanup()

    def test_negative_knowledge_manifest_missing_file(self):
        tmp, root = _make_temp_repo()
        try:
            manifest_path = root / "agent" / "knowledge" / "manifest.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["documents"].append(
                {"file": "99-missing.md", "title": "Missing", "description": "negative fixture"}
            )
            manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            errors = validate_knowledge(root / "agent")
            self.assertTrue(any("99-missing.md" in e for e in errors), errors)
        finally:
            tmp.cleanup()

    def test_negative_manifest_missing_entrypoint(self):
        tmp, root = _make_temp_repo()
        try:
            manifest_path = root / "agent" / "manifest.json"
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            data["entrypoints"]["readme"] = "agent/DOES_NOT_EXIST.md"
            manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            errors = validate_manifest_entrypoints(root / "agent", root)
            self.assertTrue(any("missing entrypoint" in e and "readme" in e for e in errors), errors)
        finally:
            tmp.cleanup()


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

    def test_mcp_extended_tools_and_resources(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_value_ledger", "arguments": {}}},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": "ISpatialIndex"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": "NoSuchSeam"}},
            },
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "run_doc_audit", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 7, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "spatialai://rules/rules.json"}},
            {"jsonrpc": "2.0", "id": 9, "method": "resources/read", "params": {"uri": "spatialai://ledger/value-ledger.json"}},
            {"jsonrpc": "2.0", "id": 10, "method": "resources/read", "params": {"uri": "spatialai://knowledge/manifest.json"}},
            {"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "spatialai://rules/unknown.txt"}},
            {"jsonrpc": "2.0", "id": 12, "method": "resources/read", "params": {"uri": "spatialai://ledger/unknown.json"}},
            {"jsonrpc": "2.0", "id": 13, "method": "tools/call", "params": {"name": "no_such_tool", "arguments": {}}},
        ]
        payload = "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n"
        proc = subprocess.run(
            [sys.executable, str(server)],
            input=payload,
            text=True,
            encoding="utf-8",
            capture_output=True,
            timeout=90,
            cwd=str(REPO_ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        responses = {}
        for line in proc.stdout.splitlines():
            if line.strip():
                obj = json.loads(line)
                responses[obj.get("id")] = obj
        self.assertEqual(len(responses), 13, proc.stdout)

        tools = {t["name"] for t in responses[2]["result"]["tools"]}
        self.assertEqual(len(tools), 10)
        self.assertIn("get_value_ledger", tools)
        self.assertIn("run_doc_audit", tools)

        ledger_all = responses[3]["result"]
        self.assertFalse(ledger_all["isError"])
        ledger_data = json.loads(ledger_all["content"][0]["text"])
        self.assertEqual(ledger_data["count"], 5)
        seam_names = {s["seam"] for s in ledger_data["seams"]}
        self.assertIn("ISpatialIndex", seam_names)
        self.assertIn("PoseGraphSolver", seam_names)
        ispatial = next(s for s in ledger_data["seams"] if s["seam"] == "ISpatialIndex")
        self.assertEqual(ispatial["level"], "L2")
        self.assertTrue(ispatial["criterion_met"])
        self.assertTrue(ispatial["measured"])

        ledger_filtered = json.loads(responses[4]["result"]["content"][0]["text"])
        self.assertEqual(ledger_filtered["count"], 1)
        self.assertEqual(ledger_filtered["seams"][0]["seam"], "ISpatialIndex")
        self.assertIn("next_action", ledger_filtered["seams"][0])

        unknown_seam = responses[5]["result"]
        self.assertTrue(unknown_seam["isError"])
        self.assertIn("seam not found", unknown_seam["content"][0]["text"])

        audit = responses[6]["result"]
        self.assertFalse(audit["isError"], audit)
        audit_data = json.loads(audit["content"][0]["text"])
        self.assertTrue(audit_data["passed"], audit_data)
        self.assertEqual(audit_data["returncode"], 0)
        self.assertIn("S27 DOC AUDIT OK", audit_data["output_tail"])

        uris = {r["uri"] for r in responses[7]["result"]["resources"]}
        for uri in [
            "spatialai://knowledge/manifest.json",
            "spatialai://rules/README.md",
            "spatialai://rules/rules.json",
            "spatialai://ledger/value-ledger.json",
        ]:
            self.assertIn(uri, uris)

        rules_resource = json.loads(responses[8]["result"]["contents"][0]["text"])
        self.assertEqual(len(rules_resource["rules"]), 12)
        self.assertEqual(responses[8]["result"]["contents"][0]["mimeType"], "application/json")

        ledger_resource = json.loads(responses[9]["result"]["contents"][0]["text"])
        self.assertEqual(len(ledger_resource["seams"]), 5)
        self.assertEqual(responses[9]["result"]["contents"][0]["mimeType"], "application/json")

        kb_manifest = json.loads(responses[10]["result"]["contents"][0]["text"])
        self.assertGreaterEqual(len(kb_manifest["documents"]), 6)
        self.assertEqual(responses[10]["result"]["contents"][0]["mimeType"], "application/json")

        self.assertEqual(responses[11]["error"]["code"], -32602)
        self.assertEqual(responses[12]["error"]["code"], -32602)
        self.assertEqual(responses[13]["error"]["code"], -32602)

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
            "get_value_ledger",
            "run_doc_audit",
        ]


if __name__ == "__main__":
    unittest.main()