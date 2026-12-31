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

from rag import build_index, check_saved_index, compare_payloads  # noqa: E402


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
        index_path = AGENT_DIR / "rag" / "index.json"
        self.assertTrue(index_path.is_file(), "agent/rag/index.json missing; run python agent/rag/rag.py build")
        result = check_saved_index(index_path, repo_root=REPO_ROOT)
        self.assertTrue(result["passed"], result)
        self.assertEqual([], result["mismatches"])
        saved = json.loads(index_path.read_text(encoding="utf-8"))
        self.assertEqual(saved["repo_root"], ".")
        self.assertEqual(saved["stats"]["chunks"], result["stats"]["chunks"])

    def test_rag_embedding_default_and_manifest(self):
        config = _load_json(AGENT_DIR / "rag" / "config.json")
        embedding = config.get("embedding")
        self.assertIsInstance(embedding, dict)
        self.assertIs(embedding.get("enabled"), False)
        self.assertEqual(embedding.get("backend"), "none")
        self.assertGreater(embedding.get("weight", 0), 0)
        self.assertGreaterEqual(embedding.get("min_similarity", -1), 0)
        manifest = _load_json(AGENT_DIR / "manifest.json")
        self.assertEqual(manifest["task_id"], "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION")
        self.assertEqual(manifest["version"], "1.33.0")
        self.assertEqual(manifest["mcp"]["server_version"], "1.32.0")
        rag = manifest.get("rag", {})
        self.assertIn("embedding", rag)
        self.assertEqual(rag["embedding"].get("default"), "none")
        self.assertIn("hashed_ngram", rag["embedding"].get("backends", []))
        index = build_index(REPO_ROOT)
        hits = index.search("PostGIS geography persistent", 3)
        self.assertTrue(hits)
        self.assertTrue(all(h.embedding_score == 0.0 for h in hits))

    def test_negative_rag_index_stale_and_missing(self):
        live_payload = build_index(REPO_ROOT).to_payload()
        self.assertEqual([], compare_payloads(live_payload, build_index(REPO_ROOT).to_payload()))
        stale = json.loads(json.dumps(live_payload))
        stale["chunks"][0]["text"] = stale["chunks"][0]["text"] + "\nstale-negative-fixture"
        diffs = compare_payloads(live_payload, stale)
        self.assertTrue(any("chunks[0].text" in d for d in diffs), diffs)
        with tempfile.TemporaryDirectory() as tmp:
            index_path = Path(tmp) / "index.json"
            index_path.write_text(json.dumps(stale, ensure_ascii=False), encoding="utf-8")
            result = check_saved_index(index_path, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertTrue(any("chunks[0].text" in d for d in result["mismatches"]), result)
            missing = Path(tmp) / "missing-index.json"
            result = check_saved_index(missing, repo_root=REPO_ROOT)
            self.assertFalse(result["passed"])
            self.assertIn("RAG index not found", result["error"])
            self.assertIn("missing-index.json", result["error"])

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
            {"jsonrpc": "2.0", "id": 11, "method": "resources/read", "params": {"uri": "spatialai://agent/manifest.json"}},
            {"jsonrpc": "2.0", "id": 12, "method": "resources/read", "params": {"uri": "spatialai://agent/README.md"}},
            {"jsonrpc": "2.0", "id": 13, "method": "resources/read", "params": {"uri": "spatialai://rag/config.json"}},
            {"jsonrpc": "2.0", "id": 14, "method": "resources/read", "params": {"uri": "spatialai://rules/unknown.txt"}},
            {"jsonrpc": "2.0", "id": 15, "method": "resources/read", "params": {"uri": "spatialai://ledger/unknown.json"}},
            {"jsonrpc": "2.0", "id": 16, "method": "resources/read", "params": {"uri": "spatialai://agent/unknown.json"}},
            {"jsonrpc": "2.0", "id": 17, "method": "resources/read", "params": {"uri": "spatialai://rag/unknown.json"}},
            {"jsonrpc": "2.0", "id": 18, "method": "tools/call", "params": {"name": "check_rag_index", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 19, "method": "tools/call", "params": {"name": "no_such_tool", "arguments": {}}},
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
        self.assertEqual(len(responses), 19, proc.stdout)

        tools = {t["name"] for t in responses[2]["result"]["tools"]}
        self.assertEqual(len(tools), 13)
        self.assertIn("get_value_ledger", tools)
        self.assertIn("run_doc_audit", tools)
        self.assertIn("check_rag_index", tools)
        self.assertIn("get_benchmark_summary", tools)
        self.assertIn("get_rag_eval_summary", tools)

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
        self.assertIn("S59 DOC AUDIT OK", audit_data["output_tail"])

        uris = {r["uri"] for r in responses[7]["result"]["resources"]}
        for uri in [
            "spatialai://knowledge/manifest.json",
            "spatialai://rules/README.md",
            "spatialai://rules/rules.json",
            "spatialai://ledger/value-ledger.json",
            "spatialai://agent/manifest.json",
            "spatialai://agent/README.md",
            "spatialai://rag/config.json",
            "spatialai://benchmarks/summary.json",
            "spatialai://rag/eval-summary.json",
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

        agent_manifest = json.loads(responses[11]["result"]["contents"][0]["text"])
        self.assertEqual(agent_manifest["task_id"], "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION")
        self.assertEqual(agent_manifest["version"], "1.33.0")
        self.assertEqual(agent_manifest["mcp"]["server_version"], "1.32.0")
        self.assertEqual(responses[11]["result"]["contents"][0]["mimeType"], "application/json")

        agent_readme = responses[12]["result"]["contents"][0]["text"]
        self.assertIn("SpatialAI Agent", agent_readme)
        self.assertEqual(responses[12]["result"]["contents"][0]["mimeType"], "text/markdown")

        rag_config = json.loads(responses[13]["result"]["contents"][0]["text"])
        self.assertIn("bm25", rag_config)
        self.assertIn("embedding", rag_config)
        self.assertIs(rag_config["embedding"]["enabled"], False)
        self.assertEqual(rag_config["embedding"]["backend"], "none")
        self.assertEqual(responses[13]["result"]["contents"][0]["mimeType"], "application/json")

        for rid in (14, 15, 16, 17, 19):
            self.assertEqual(responses[rid]["error"]["code"], -32602, responses[rid])

        rag_check = responses[18]["result"]
        self.assertFalse(rag_check["isError"], rag_check)
        rag_check_data = json.loads(rag_check["content"][0]["text"])
        self.assertEqual(rag_check_data["check"], "rag-index")
        self.assertTrue(rag_check_data["passed"], rag_check_data)
        self.assertEqual([], rag_check_data["mismatches"])
        self.assertGreater(rag_check_data["stats"]["chunks"], 0)

    def test_negative_mcp_invalid_params_and_prompts(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": []},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/list", "params": []},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": []},
            },
            {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": 123}},
            {"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {}},
            {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "spatialai://rag/../config.json"}},
            {"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "spatialai://agent/unknown.json"}},
            {"jsonrpc": "2.0", "id": 9, "method": "prompts/get", "params": {"name": "no_such_prompt", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 10, "method": "prompts/get", "params": {"name": "project-onboarding", "arguments": []}},
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "/etc/passwd"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "tools/call",
                "params": {"name": "get_skill", "arguments": {"name": "../spatial-ai"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": ""}},
            },
            {
                "jsonrpc": "2.0",
                "id": 14,
                "method": "tools/call",
                "params": {"name": "run_project_check", "arguments": {"check": "bogus"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 15,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": ""}},
            },
            {
                "jsonrpc": "2.0",
                "id": 16,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "x", "top_k": "abc"}},
            },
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
        self.assertEqual(len(responses), 16, proc.stdout)

        for rid in range(2, 11):
            self.assertEqual(responses[rid]["error"]["code"], -32602, responses[rid])
        for rid in range(11, 17):
            result = responses[rid]["result"]
            self.assertTrue(result["isError"], (rid, result))

    def test_mcp_agent_rag_resources_and_rag_check(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "check_rag_index", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "spatialai://agent/manifest.json"}},
            {"jsonrpc": "2.0", "id": 4, "method": "resources/read", "params": {"uri": "spatialai://agent/README.md"}},
            {"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "spatialai://rag/config.json"}},
            {"jsonrpc": "2.0", "id": 6, "method": "resources/read", "params": {"uri": "spatialai://agent/missing.json"}},
            {"jsonrpc": "2.0", "id": 7, "method": "prompts/get", "params": {"name": "project-onboarding"}},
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
        self.assertEqual(len(responses), 7, proc.stdout)

        rag_check = responses[2]["result"]
        self.assertFalse(rag_check["isError"], rag_check)
        rag_data = json.loads(rag_check["content"][0]["text"])
        self.assertEqual(rag_data["check"], "rag-index")
        self.assertTrue(rag_data["passed"], rag_data)
        self.assertGreater(rag_data["stats"]["chunks"], 0)

        manifest = json.loads(responses[3]["result"]["contents"][0]["text"])
        self.assertEqual(manifest["task_id"], "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION")
        self.assertEqual(manifest["version"], "1.33.0")
        self.assertEqual(responses[3]["result"]["contents"][0]["mimeType"], "application/json")

        readme = responses[4]["result"]["contents"][0]
        self.assertEqual(readme["mimeType"], "text/markdown")
        self.assertIn("SpatialAI Agent", readme["text"])

        config_text = responses[5]["result"]["contents"][0]
        self.assertEqual(config_text["mimeType"], "application/json")
        config = json.loads(config_text["text"])
        self.assertIn("bm25", config)

        self.assertEqual(responses[6]["error"]["code"], -32602)
        prompt_text = responses[7]["result"]["messages"][0]["content"]["text"]
        self.assertIn("SpatialAI", prompt_text)

    def test_mcp_benchmark_summary_tool_and_resource(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "get_benchmark_summary", "arguments": {}}},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "get_benchmark_summary", "arguments": {"suite": "ourairports-rstar-bulk-s25"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_benchmark_summary", "arguments": {"suite": "no-such-suite"}},
            },
            {"jsonrpc": "2.0", "id": 6, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 7, "method": "resources/read", "params": {"uri": "spatialai://benchmarks/summary.json"}},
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
        self.assertEqual(len(responses), 7, proc.stdout)

        tools = responses[2]["result"]["tools"]
        self.assertEqual(len(tools), 13)
        self.assertEqual(responses[1]["result"]["serverInfo"]["version"], "1.32.0")
        names = {t["name"] for t in tools}
        self.assertIn("get_benchmark_summary", names)

        full = responses[3]["result"]
        self.assertFalse(full["isError"], full)
        full_data = json.loads(full["content"][0]["text"])
        self.assertEqual(len(full_data["suites"]), 4)
        self.assertTrue(full_data["summary_path"].endswith("agent/benchmark-summary.json"))

        filtered = responses[4]["result"]
        self.assertFalse(filtered["isError"], filtered)
        filtered_data = json.loads(filtered["content"][0]["text"])
        self.assertEqual([s["suite"] for s in filtered_data["suites"]], ["ourairports-rstar-bulk-s25"])

        unknown = responses[5]["result"]
        self.assertTrue(unknown["isError"], unknown)
        self.assertIn("suite not found", unknown["content"][0]["text"])

        resource_uris = {r["uri"] for r in responses[6]["result"]["resources"]}
        self.assertIn("spatialai://benchmarks/summary.json", resource_uris)
        self.assertEqual(len(responses[6]["result"]["resources"]), 18)

        resource = responses[7]["result"]["contents"][0]
        self.assertEqual(resource["mimeType"], "application/json")
        resource_data = json.loads(resource["text"])
        self.assertEqual(len(resource_data["suites"]), 4)

    def test_mcp_rag_eval_summary_tool_and_resource(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_rag_eval_summary", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "get_rag_eval_summary", "arguments": {"query_id": "postgis_pool"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_rag_eval_summary", "arguments": {"query_id": "no-such-query"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "get_rag_eval_summary", "arguments": {"query_id": "Bad Query!"}},
            },
            {"jsonrpc": "2.0", "id": 7, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 8, "method": "resources/read", "params": {"uri": "spatialai://rag/eval-summary.json"}},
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
        self.assertEqual(len(responses), 8, proc.stdout)

        tools = responses[2]["result"]["tools"]
        self.assertEqual(len(tools), 13)
        self.assertEqual(responses[1]["result"]["serverInfo"]["version"], "1.32.0")
        names = {t["name"] for t in tools}
        self.assertIn("get_rag_eval_summary", names)
        tool_schema = next(t for t in tools if t["name"] == "get_rag_eval_summary")["inputSchema"]
        self.assertEqual(tool_schema["properties"]["query_id"]["maxLength"], 128)
        self.assertFalse(tool_schema["additionalProperties"])

        full = responses[3]["result"]
        self.assertFalse(full["isError"], full)
        full_data = json.loads(full["content"][0]["text"])
        self.assertTrue(full_data["summary_path"].endswith("agent/rag/eval-summary.json"))
        self.assertEqual(full_data["schema_version"], 1)
        self.assertEqual(full_data["sprint"], "S35-RAG-EVAL-SUMMARY-MCP")
        self.assertEqual(full_data["count"], 12)
        self.assertEqual(full_data["dataset"]["path"], "agent/rag/eval_queries.json")
        self.assertTrue(full_data["passed"])
        self.assertEqual(set(full_data["metrics"]), {"recall_at_k", "mrr_at_k", "ndcg_at_k"})
        self.assertGreaterEqual(full_data["index"]["sources"], 52)

        filtered = responses[4]["result"]
        self.assertFalse(filtered["isError"], filtered)
        filtered_data = json.loads(filtered["content"][0]["text"])
        self.assertEqual(filtered_data["count"], 1)
        self.assertEqual([q["id"] for q in filtered_data["queries"]], ["postgis_pool"])
        self.assertEqual(filtered_data["queries"][0]["expected_source"], "docs/s21-postgis-connection-pool-report.md")

        unknown = responses[5]["result"]
        self.assertTrue(unknown["isError"], unknown)
        self.assertIn("query not found", unknown["content"][0]["text"])

        invalid = responses[6]["result"]
        self.assertTrue(invalid["isError"], invalid)
        self.assertIn("invalid arguments for get_rag_eval_summary", invalid["content"][0]["text"])
        self.assertIn("query_id must match pattern", invalid["content"][0]["text"])

        resource_uris = {r["uri"] for r in responses[7]["result"]["resources"]}
        self.assertIn("spatialai://rag/eval-summary.json", resource_uris)
        self.assertEqual(len(responses[7]["result"]["resources"]), 18)

        resource = responses[8]["result"]["contents"][0]
        self.assertEqual(resource["mimeType"], "application/json")
        resource_data = json.loads(resource["text"])
        self.assertEqual(resource_data["schema_version"], 1)
        self.assertTrue(resource_data["evaluation"]["passed"])
        self.assertEqual(resource_data["evaluation"]["query_count"], 12)

    def test_mcp_boundary_validation_hardening(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "PostGIS", "top_k": 2}},
            },
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "spatialai://knowledge/manifest.json"}},
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "prompts/get",
                "params": {"name": "gis-change-checklist", "arguments": {"goal": "PostGIS geography"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "list_modules", "arguments": {"extra": 1}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "x", "top_k": True}},
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "x", "top_k": 0}},
            },
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {}},
            },
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "README.md", "max_chars": "x"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {"name": "run_project_check", "arguments": {"check": "bogus"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": 123}},
            },
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/manifest.json?x=1"},
            },
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/manifest.json#frag"},
            },
            {
                "jsonrpc": "2.0",
                "id": 14,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/manifest%2Ejson"},
            },
            {
                "jsonrpc": "2.0",
                "id": 15,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge//manifest.json"},
            },
            {
                "jsonrpc": "2.0",
                "id": 16,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/manifest.json/"},
            },
            {
                "jsonrpc": "2.0",
                "id": 17,
                "method": "resources/read",
                "params": {"uri": "spatialai://knowledge/manifest.json;v=1"},
            },
            {
                "jsonrpc": "2.0",
                "id": 18,
                "method": "prompts/get",
                "params": {"name": "project-onboarding", "arguments": {"extra": "x"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 19,
                "method": "prompts/get",
                "params": {"name": "gis-change-checklist", "arguments": {"goal": 123}},
            },
            {
                "jsonrpc": "2.0",
                "id": 20,
                "method": "prompts/get",
                "params": {"name": "gis-change-checklist", "arguments": {"goal": None}},
            },
            {
                "jsonrpc": "2.0",
                "id": 21,
                "method": "prompts/get",
                "params": {"name": "gis-change-checklist", "arguments": {"unknown": "x"}},
            },
            {"jsonrpc": "2.0", "id": 22, "method": "prompts/get", "params": {"name": "", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 23, "method": "prompts/get", "params": {"name": 123, "arguments": {}}},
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
        self.assertEqual(len(responses), 23, proc.stdout)

        for rid in (2, 3, 4):
            self.assertNotIn("error", responses[rid], responses[rid])
            self.assertFalse(responses[rid]["result"].get("isError", False), responses[rid])

        tool_errors = {
            5: "unknown argument: extra",
            6: "top_k must be integer",
            7: "top_k must be >= 1",
            8: "missing required argument: query",
            9: "max_chars must be integer",
            10: "check must be one of",
            11: "seam must be string",
        }
        for rid, token in tool_errors.items():
            result = responses[rid]["result"]
            self.assertTrue(result["isError"], (rid, result))
            self.assertIn(token, result["content"][0]["text"], (rid, result))

        jsonrpc_errors = {
            12: "query, fragment or params",
            13: "query, fragment or params",
            14: "percent escapes",
            15: "invalid resource URI path",
            16: "invalid resource URI path",
            17: "query, fragment or params",
            18: "unknown prompt argument: extra",
            19: "prompt argument goal must be a string",
            20: "prompt argument goal must be a string",
            21: "unknown prompt argument: unknown",
            22: "prompt name must be a non-empty string",
            23: "prompt name must be a non-empty string",
        }
        for rid, token in jsonrpc_errors.items():
            error = responses[rid]["error"]
            self.assertEqual(error["code"], -32602, (rid, responses[rid]))
            self.assertIn(token, error["message"], (rid, error))

    def test_mcp_schema_constraint_extension(self):
        server = AGENT_DIR / "mcp" / "server.py"
        messages = [
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": ""}},
            },
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "   "}},
            },
            {
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "x" * 2001}},
            },
            {
                "jsonrpc": "2.0",
                "id": 5,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": ""}},
            },
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "docs/a b.md"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {"name": "get_skill", "arguments": {"name": "Bad_Name"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 8,
                "method": "tools/call",
                "params": {"name": "get_skill", "arguments": {"name": "a" * 65}},
            },
            {
                "jsonrpc": "2.0",
                "id": 9,
                "method": "tools/call",
                "params": {"name": "run_project_check", "arguments": {"check": "ctest", "build_dir": "../build"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 10,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": "123bad"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 11,
                "method": "tools/call",
                "params": {"name": "get_benchmark_summary", "arguments": {"suite": "BadSuite"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 12,
                "method": "tools/call",
                "params": {"name": "search_knowledge", "arguments": {"query": "PostGIS", "top_k": 2}},
            },
            {
                "jsonrpc": "2.0",
                "id": 13,
                "method": "tools/call",
                "params": {"name": "get_document", "arguments": {"path": "README.md", "max_chars": 128}},
            },
            {
                "jsonrpc": "2.0",
                "id": 14,
                "method": "tools/call",
                "params": {"name": "get_skill", "arguments": {"name": "spatial-ai"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 15,
                "method": "tools/call",
                "params": {"name": "get_value_ledger", "arguments": {"seam": "ISpatialIndex"}},
            },
            {
                "jsonrpc": "2.0",
                "id": 16,
                "method": "tools/call",
                "params": {"name": "get_benchmark_summary", "arguments": {"suite": "ourairports-rstar-bulk-s25"}},
            },
            {"jsonrpc": "2.0", "id": 17, "method": "resources/read", "params": {"uri": "spatialai://agent/manifest.json"}},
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
        self.assertEqual(len(responses), 17, proc.stdout)

        tool_errors = {
            2: ("search_knowledge", "query must be at least 1 characters"),
            3: ("search_knowledge", "query must match pattern: \\S"),
            4: ("search_knowledge", "query must be at most 2000 characters"),
            5: ("get_document", "path must be at least 1 characters"),
            6: ("get_document", "path must match pattern: ^[A-Za-z0-9._/-]+$"),
            7: ("get_skill", "name must match pattern: ^[a-z0-9][a-z0-9-]*$"),
            8: ("get_skill", "name must be at most 64 characters"),
            9: ("run_project_check", "build_dir must match pattern: ^[A-Za-z0-9][A-Za-z0-9._/-]*$"),
            10: ("get_value_ledger", "seam must match pattern: ^[A-Za-z][A-Za-z0-9_]*$"),
            11: ("get_benchmark_summary", "suite must match pattern: ^[a-z0-9][a-z0-9-]*$"),
        }
        for rid, (tool, token) in tool_errors.items():
            result = responses[rid]["result"]
            self.assertTrue(result["isError"], (rid, result))
            text = result["content"][0]["text"]
            self.assertIn(f"invalid arguments for {tool}:", text, (rid, result))
            self.assertIn(token, text, (rid, result))

        for rid in (12, 13, 14, 15, 16, 17):
            self.assertNotIn("error", responses[rid], responses[rid])
            self.assertFalse(responses[rid]["result"].get("isError", False), responses[rid])

    def test_mcp_schema_combinator_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s33", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        ref_schema = {
            "type": "object",
            "$defs": {
                "base": {"type": "string", "minLength": 1, "pattern": "^[a-z]+$"},
                "alias": {"$ref": "#/$defs/base"},
                "a/b": {"type": "string", "pattern": "^x$"},
            },
            "properties": {
                "name": {"$ref": "#/$defs/alias", "maxLength": 3},
                "slash": {"$ref": "#/$defs/a~1b"},
            },
            "required": ["name"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(ref_schema, {"name": "abc"}))
        self.assertIsNone(check(ref_schema, {"name": "abc", "slash": "x"}))
        self.assertIn("name must be at most 3 characters", check(ref_schema, {"name": "abcd"}) or "")
        self.assertIn("name must match pattern", check(ref_schema, {"name": "A"}) or "")
        self.assertIn("name must be at least 1 characters", check(ref_schema, {"name": ""}) or "")
        self.assertIn("slash must match pattern", check(ref_schema, {"name": "abc", "slash": "y"}) or "")

        allof_schema = {
            "type": "object",
            "properties": {
                "value": {
                    "allOf": [
                        {"type": "string", "minLength": 2},
                        {"maxLength": 4},
                        {"pattern": "^[a-z]+$"},
                    ]
                }
            },
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(allof_schema, {"value": "abc"}))
        self.assertIn("value must be at least 2 characters", check(allof_schema, {"value": "a"}) or "")
        self.assertIn("value must be at most 4 characters", check(allof_schema, {"value": "abcde"}) or "")
        self.assertIn("value must match pattern", check(allof_schema, {"value": "AB"}) or "")
        self.assertIn("invalid schema for value: allOf must be a list", check({"type": "object", "properties": {"value": {"allOf": "string"}}}, {"value": "abc"}) or "")

        anyof_schema = {
            "type": "object",
            "properties": {
                "value": {
                    "anyOf": [
                        {"type": "string", "pattern": "^a"},
                        {"type": "integer", "minimum": 1},
                    ]
                }
            },
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(anyof_schema, {"value": "abc"}))
        self.assertIsNone(check(anyof_schema, {"value": 3}))
        for bad in ("xyz", 0, True):
            self.assertIn("value must match at least one anyOf schema", check(anyof_schema, {"value": bad}) or "")
        self.assertIn("invalid schema for value: anyOf must be a non-empty list", check({"type": "object", "properties": {"value": {"anyOf": []}}}, {"value": "a"}) or "")
        self.assertIn("invalid schema for value: anyOf must be a non-empty list", check({"type": "object", "properties": {"value": {"anyOf": "string"}}}, {"value": "a"}) or "")

        root_ref = {
            "$ref": "#/$defs/Args",
            "$defs": {
                "Args": {
                    "type": "object",
                    "properties": {"count": {"type": "integer", "minimum": 1}},
                    "required": ["count"],
                    "additionalProperties": False,
                }
            },
        }
        self.assertIsNone(check(root_ref, {"count": 2}))
        self.assertIn("missing required argument: count", check(root_ref, {}) or "")
        self.assertIn("unknown argument: extra", check(root_ref, {"count": 2, "extra": 1}) or "")
        self.assertIn("count must be >= 1", check(root_ref, {"count": 0}) or "")

        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"type": "object", "properties": {"value": {"$ref": "https://example.com/schema.json"}}}, {"value": "x"}) or "",
        )
        self.assertIn(
            "unresolved schema reference: #/$defs/missing",
            check({"type": "object", "properties": {"value": {"$ref": "#/$defs/missing"}}}, {"value": "x"}) or "",
        )
        cycle_schema = {
            "type": "object",
            "$defs": {
                "a": {"$ref": "#/$defs/b"},
                "b": {"$ref": "#/$defs/a"},
            },
            "properties": {"value": {"$ref": "#/$defs/a"}},
        }
        self.assertIn("schema reference cycle", check(cycle_schema, {"value": "x"}) or "")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s31", description.lower())
        self.assertNotIn("s33", description.lower())
        self.assertNotIn("s35", description.lower())
        self.assertNotIn("s36", description.lower())


    def test_mcp_schema_oneof_and_array_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s37", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        oneof_schema = {
            "type": "object",
            "properties": {
                "value": {
                    "oneOf": [
                        {"type": "string", "pattern": "^a"},
                        {"type": "integer", "minimum": 1},
                    ]
                }
            },
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(oneof_schema, {"value": "abc"}))
        self.assertIsNone(check(oneof_schema, {"value": 3}))
        for bad in ("xyz", 0, True):
            self.assertIn("value must match exactly one oneOf schema", check(oneof_schema, {"value": bad}) or "")
        self.assertIn(
            "invalid schema for value: oneOf must be a non-empty list",
            check({"type": "object", "properties": {"value": {"oneOf": []}}}, {"value": "a"}) or "",
        )
        self.assertIn(
            "invalid schema for value: oneOf must be a non-empty list",
            check({"type": "object", "properties": {"value": {"oneOf": "string"}}}, {"value": "a"}) or "",
        )
        overlap_schema = {
            "type": "object",
            "properties": {
                "value": {"oneOf": [{"type": "string"}, {"type": "string", "minLength": 1}]}
            },
            "required": ["value"],
        }
        self.assertIsNone(check(overlap_schema, {"value": ""}))
        self.assertIn("value must match exactly one oneOf schema", check(overlap_schema, {"value": "a"}) or "")
        self.assertIn("value must match exactly one oneOf schema", check(overlap_schema, {"value": 1}) or "")

        array_schema = {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "array",
                    "minItems": 1,
                    "maxItems": 3,
                    "uniqueItems": True,
                    "items": {"type": "string", "minLength": 2, "pattern": "^[a-z]+$"},
                }
            },
            "required": ["tags"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(array_schema, {"tags": ["ab", "cd"]}))
        self.assertIsNone(check(array_schema, {"tags": ["ab", "cd", "ef"]}))
        self.assertIn("tags must have at least 1 items", check(array_schema, {"tags": []}) or "")
        self.assertIn("tags must have at most 3 items", check(array_schema, {"tags": ["ab", "cd", "ef", "gh"]}) or "")
        self.assertIn("tags must contain unique items", check(array_schema, {"tags": ["ab", "ab"]}) or "")
        self.assertIn("tags[1] must be at least 2 characters", check(array_schema, {"tags": ["ab", "c"]}) or "")
        self.assertIn("tags[0] must be string", check(array_schema, {"tags": [3]}) or "")
        self.assertIn("tags must be array", check(array_schema, {"tags": "ab"}) or "")
        self.assertIn(
            "invalid schema for tags: items must be a schema object",
            check({"type": "object", "properties": {"tags": {"type": "array", "items": "string"}}}, {"tags": ["a"]}) or "",
        )
        self.assertIn(
            "invalid schema for tags: minItems must be a non-negative integer",
            check({"type": "object", "properties": {"tags": {"type": "array", "minItems": -1}}}, {"tags": []}) or "",
        )
        self.assertIn(
            "invalid schema for tags: maxItems must be a non-negative integer",
            check({"type": "object", "properties": {"tags": {"type": "array", "maxItems": True}}}, {"tags": []}) or "",
        )
        self.assertIn(
            "invalid schema for tags: uniqueItems must be a boolean",
            check({"type": "object", "properties": {"tags": {"type": "array", "uniqueItems": "yes"}}}, {"tags": []}) or "",
        )

        unique_false = {
            "type": "object",
            "properties": {"tags": {"type": "array", "uniqueItems": False}},
            "required": ["tags"],
        }
        self.assertIsNone(check(unique_false, {"tags": ["a", "a"]}))
        unique_bool_int = {
            "type": "object",
            "properties": {
                "tags": {
                    "type": "array",
                    "uniqueItems": True,
                    "items": {},
                }
            },
            "required": ["tags"],
        }
        self.assertIn("tags must contain unique items", check(unique_bool_int, {"tags": [True, True]}) or "")
        self.assertIsNone(check(unique_bool_int, {"tags": [True, 1]}))

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s35", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_not_and_conditional_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s37", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        not_schema = {
            "type": "object",
            "properties": {
                "value": {
                    "type": "string",
                    "minLength": 2,
                    "not": {"enum": ["no"]},
                }
            },
            "required": ["value"],
            "additionalProperties": False,
        }
        self.assertIsNone(check(not_schema, {"value": "ok"}))
        self.assertIn("value must not match the not schema", check(not_schema, {"value": "no"}) or "")
        self.assertIn("value must be at least 2 characters", check(not_schema, {"value": "n"}) or "")
        self.assertIn(
            "invalid schema for value: not must be a schema object",
            check({"type": "object", "properties": {"value": {"not": "string"}}}, {"value": "a"}) or "",
        )
        self.assertIn(
            "value must not match the not schema",
            check({"type": "object", "properties": {"value": {"not": {}}}}, {"value": "a"}) or "",
        )
        not_ref_schema = {
            "type": "object",
            "$defs": {"Banned": {"type": "string", "pattern": "^bad"}},
            "properties": {"value": {"not": {"$ref": "#/$defs/Banned"}}},
            "required": ["value"],
        }
        self.assertIsNone(check(not_ref_schema, {"value": "good"}))
        self.assertIn("value must not match the not schema", check(not_ref_schema, {"value": "bad-1"}) or "")
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {"type": "object", "properties": {"value": {"not": {"$ref": "https://example.com/schema.json"}}}},
                {"value": "a"},
            ) or "",
        )

        conditional_schema = {
            "type": "object",
            "properties": {
                "kind": {"type": "string"},
                "count": {"type": "integer"},
                "note": {"type": "string"},
            },
            "required": ["kind"],
            "if": {"properties": {"kind": {"enum": ["strict"]}}, "required": ["kind"]},
            "then": {"required": ["count"], "properties": {"count": {"minimum": 10}}},
            "else": {"required": ["note"], "properties": {"note": {"minLength": 2}}},
        }
        self.assertIsNone(check(conditional_schema, {"kind": "strict", "count": 10}))
        self.assertIn("count must be >= 10", check(conditional_schema, {"kind": "strict", "count": 5}) or "")
        self.assertIn("missing required argument: count", check(conditional_schema, {"kind": "strict"}) or "")
        self.assertIsNone(check(conditional_schema, {"kind": "lax", "note": "ok"}))
        self.assertIn("note must be at least 2 characters", check(conditional_schema, {"kind": "lax", "note": "x"}) or "")
        self.assertIn("missing required argument: note", check(conditional_schema, {"kind": "lax"}) or "")

        if_without_then = {
            "type": "object",
            "properties": {"value": {"if": {"type": "string"}, "then": {"minLength": 4}}},
        }
        self.assertIsNone(check(if_without_then, {"value": "abcd"}))
        self.assertIsNone(check(if_without_then, {"value": 3}))
        self.assertIn("value must be at least 4 characters", check(if_without_then, {"value": "ab"}) or "")
        if_without_else = {
            "type": "object",
            "properties": {"value": {"if": {"type": "string"}, "else": {"type": "integer", "minimum": 1}}},
        }
        self.assertIsNone(check(if_without_else, {"value": "ab"}))
        self.assertIsNone(check(if_without_else, {"value": 2}))
        self.assertIn("value must be >= 1", check(if_without_else, {"value": 0}) or "")
        self.assertIn("value must be integer", check(if_without_else, {"value": True}) or "")

        ignored_branches = {
            "type": "object",
            "properties": {
                "a": {"then": {"minLength": 10}},
                "b": {"else": {"type": "integer"}},
            },
        }
        self.assertIsNone(check(ignored_branches, {"a": "x", "b": "y"}))
        self.assertIn(
            "invalid schema for value: if must be a schema object",
            check({"type": "object", "properties": {"value": {"if": "string"}}}, {"value": "a"}) or "",
        )
        self.assertIn(
            "invalid schema for value: then must be a schema object",
            check({"type": "object", "properties": {"value": {"if": {"type": "string"}, "then": []}}}, {"value": "a"}) or "",
        )
        self.assertIn(
            "invalid schema for value: then must be a schema object",
            check({"type": "object", "properties": {"value": {"then": []}}}, {"value": "a"}) or "",
        )
        self.assertIn(
            "invalid schema for value: else must be a schema object",
            check({"type": "object", "properties": {"value": {"if": {"type": "string"}, "else": "string"}}}, {"value": 1}) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s36", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_tuple_items_and_pattern_properties(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        tuple_schema = {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "array",
                    "items": [
                        {"type": "string", "minLength": 2},
                        {"type": "integer", "minimum": 1},
                    ],
                }
            },
            "required": ["pair"],
        }
        self.assertIsNone(check(tuple_schema, {"pair": ["id", 2]}))
        self.assertIsNone(check(tuple_schema, {"pair": ["id", 2, "extra"]}))
        self.assertIn("pair[0] must be at least 2 characters", check(tuple_schema, {"pair": ["x", 2]}) or "")
        self.assertIn("pair[1] must be >= 1", check(tuple_schema, {"pair": ["id", 0]}) or "")
        self.assertIn("pair[0] must be string", check(tuple_schema, {"pair": [1, 2]}) or "")
        self.assertIn(
            "invalid schema for pair: items tuple must be a non-empty list of schema objects",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": []}}}, {"pair": []}) or "",
        )
        self.assertIn(
            "invalid schema for pair: items tuple must contain schema objects",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}, "bad"]}}}, {"pair": ["ok"]}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "pair": {"type": "array", "items": [{"$ref": "https://example.com/schema.json"}]}
                    },
                },
                {"pair": ["a"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for pair: items must be a schema object",
            check({"type": "object", "properties": {"pair": {"type": "array", "items": "string"}}}, {"pair": ["a"]}) or "",
        )

        pattern_schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "patternProperties": {
                "^x_": {"type": "string", "minLength": 2},
                "^n_": {"type": "integer", "minimum": 1},
            },
            "additionalProperties": False,
        }
        self.assertIsNone(check(pattern_schema, {"name": "ok", "x_a": "ab", "n_b": 2}))
        self.assertIn("x_a must be at least 2 characters", check(pattern_schema, {"x_a": "a"}) or "")
        self.assertIn("n_b must be >= 1", check(pattern_schema, {"n_b": 0}) or "")
        self.assertIn("n_b must be integer", check(pattern_schema, {"n_b": "2"}) or "")
        self.assertIn("unknown argument: other", check(pattern_schema, {"other": 1}) or "")

        overlap_schema = {
            "type": "object",
            "properties": {"x_a": {"type": "string"}},
            "patternProperties": {"^x_": {"minLength": 2}, "a$": {"minLength": 3}},
            "additionalProperties": False,
        }
        self.assertIsNone(check(overlap_schema, {"x_a": "abc"}))
        self.assertIn("x_a must be at least 3 characters", check(overlap_schema, {"x_a": "ab"}) or "")
        self.assertIn("x_a must be string", check(overlap_schema, {"x_a": 1}) or "")
        self.assertIn(
            "invalid schema for obj: patternProperties must be an object",
            check({"type": "object", "properties": {"obj": {"patternProperties": []}}}, {"obj": {}}) or "",
        )
        self.assertIn(
            "invalid schema for obj: patternProperties pattern must be a valid regex",
            check({"type": "object", "properties": {"obj": {"patternProperties": {"[": {"type": "string"}}}}}, {"obj": {"x": "a"}}) or "",
        )
        self.assertIn(
            "invalid schema for obj: patternProperties values must be schema objects",
            check({"type": "object", "properties": {"obj": {"patternProperties": {"^x": "string"}}}}, {"obj": {"x": "a"}}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "obj": {
                            "patternProperties": {
                                "^x": {"$ref": "https://example.com/schema.json"}
                            }
                        }
                    },
                },
                {"obj": {"x": "a"}},
            ) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s40", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_additional_items_and_properties(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        closed_tail = {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "array",
                    "items": [{"type": "string", "minLength": 2}, {"type": "integer", "minimum": 1}],
                    "additionalItems": False,
                }
            },
            "required": ["pair"],
        }
        self.assertIsNone(check(closed_tail, {"pair": ["id", 2]}))
        self.assertIn("pair must not contain additional items", check(closed_tail, {"pair": ["id", 2, 3]}) or "")
        self.assertIn("pair[0] must be at least 2 characters", check(closed_tail, {"pair": ["x", 2]}) or "")

        open_tail = {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "array",
                    "items": [{"type": "string"}, {"type": "integer"}],
                    "additionalItems": True,
                }
            },
        }
        self.assertIsNone(check(open_tail, {"pair": ["id", 2, "extra"]}))
        self.assertIsNone(check(
            {"type": "object", "properties": {"pair": {"type": "array", "items": [{"type": "string"}]}}},
            {"pair": ["id", "extra"]},
        ))

        typed_tail = {
            "type": "object",
            "properties": {
                "pair": {
                    "type": "array",
                    "items": [{"type": "string"}, {"type": "integer"}],
                    "additionalItems": {"type": "boolean"},
                }
            },
        }
        self.assertIsNone(check(typed_tail, {"pair": ["id", 2, True, False]}))
        self.assertIn("pair[2] must be boolean", check(typed_tail, {"pair": ["id", 2, "yes"]}) or "")
        self.assertIn("pair[3] must be boolean", check(typed_tail, {"pair": ["id", 2, True, 1]}) or "")
        self.assertIn("pair[1] must be integer", check(typed_tail, {"pair": ["id", "x", True]}) or "")
        self.assertIn(
            "invalid schema for pair: additionalItems must be a boolean or schema object",
            check(
                {
                    "type": "object",
                    "properties": {
                        "pair": {
                            "type": "array",
                            "items": [{"type": "string"}],
                            "additionalItems": "yes",
                        }
                    },
                },
                {"pair": ["id"]},
            ) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "pair": {
                            "type": "array",
                            "items": [{"type": "string"}],
                            "additionalItems": {"$ref": "https://example.com/schema.json"},
                        }
                    },
                },
                {"pair": ["id", "extra"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for pair: additionalItems must be a boolean or schema object",
            check(
                {"type": "object", "properties": {"pair": {"type": "array", "items": {"type": "string"}, "additionalItems": "ignored"}}},
                {"pair": ["a", "b"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for pair: additionalItems must be a boolean or schema object",
            check(
                {"type": "object", "properties": {"pair": {"type": "array", "additionalItems": "ignored"}}},
                {"pair": ["a", "b"]},
            ) or "",
        )

        tail_object = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "patternProperties": {"^x_": {"type": "string", "minLength": 2}},
            "additionalProperties": {"type": "integer", "minimum": 1},
        }
        self.assertIsNone(check(tail_object, {"name": "ok", "x_a": "ab", "count": 3}))
        self.assertIn("count must be >= 1", check(tail_object, {"count": 0}) or "")
        self.assertIn("count must be integer", check(tail_object, {"count": "3"}) or "")
        self.assertIsNone(check(tail_object, {"name": "ok", "x_a": "ab"}))
        self.assertIn("x_a must be at least 2 characters", check(tail_object, {"x_a": "a"}) or "")

        closed_object = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "patternProperties": {"^x_": {"type": "string"}},
            "additionalProperties": False,
        }
        self.assertIsNone(check(closed_object, {"name": "ok", "x_a": "a"}))
        self.assertIn("unknown argument: other", check(closed_object, {"other": 1}) or "")
        self.assertIsNone(check(
            {"type": "object", "properties": {"name": {"type": "string"}}, "additionalProperties": True},
            {"other": 1},
        ))
        self.assertIsNone(check(
            {"type": "object", "properties": {"name": {"type": "string"}}},
            {"other": 1},
        ))

        only_additional = {"additionalProperties": {"type": "string", "minLength": 2}}
        self.assertIsNone(check(only_additional, {"a": "ab"}))
        self.assertIn("a must be at least 2 characters", check(only_additional, {"a": "x"}) or "")
        self.assertIn("a must be string", check(only_additional, {"a": 1}) or "")
        self.assertIn(
            "invalid schema for obj: additionalProperties must be a boolean or schema object",
            check(
                {"type": "object", "properties": {"obj": {"additionalProperties": ["bad"]}}},
                {"obj": {"a": 1}},
            ) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {
                    "type": "object",
                    "properties": {
                        "obj": {
                            "additionalProperties": {"$ref": "https://example.com/schema.json"}
                        }
                    },
                },
                {"obj": {"a": 1}},
            ) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s40", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_dependent_required_property_names_contains(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        dep_schema = {
            "type": "object",
            "properties": {"card": {"type": "string"}, "billing": {"type": "string"}},
            "dependentRequired": {"card": ["billing"]},
        }
        self.assertIsNone(check(dep_schema, {"billing": "addr"}))
        self.assertIsNone(check(dep_schema, {"card": "4242", "billing": "addr"}))
        self.assertIn("missing dependent required argument: billing", check(dep_schema, {"card": "4242"}) or "")
        self.assertIsNone(check({"dependentRequired": {"card": []}}, {"card": "4242"}))
        self.assertIsNone(check({"dependentRequired": {"card": ["billing"]}}, {"other": 1}))
        self.assertIn(
            "invalid schema for arguments: dependentRequired must be an object",
            check({"dependentRequired": ["card"]}, {"card": "4242"}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: dependentRequired values must be lists of strings",
            check({"dependentRequired": {"card": "billing"}}, {"card": "4242"}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: dependentRequired values must be lists of strings",
            check({"dependentRequired": {"card": [1]}}, {"card": "4242"}) or "",
        )
        self.assertIn(
            "missing dependent required argument: billing",
            check({"dependentRequired": {"card": ["billing"]}}, {"card": "4242"}) or "",
        )
        self.assertIsNone(check(
            {"type": "object", "properties": {"obj": {"dependentRequired": {"a": ["b"]}}}},
            {"obj": "not-an-object"},
        ))

        name_schema = {"type": "object", "propertyNames": {"type": "string", "pattern": "^[a-z_]+$"}}
        self.assertIsNone(check(name_schema, {"good_key": 1}))
        self.assertIn(
            "property name 'Bad Key' must match pattern: ^[a-z_]+$",
            check(name_schema, {"Bad Key": 1}) or "",
        )
        self.assertIn(
            "property name 'Bad Key' must match pattern: ^[a-z_]+$",
            check(
                {"type": "object", "properties": {"Bad Key": {"type": "integer"}}, "propertyNames": {"type": "string", "pattern": "^[a-z_]+$"}},
                {"Bad Key": 1},
            ) or "",
        )
        self.assertIsNone(check({"propertyNames": {"type": "string", "minLength": 2}}, {"ab": 1}))
        self.assertIn(
            "property name 'a' must be at least 2 characters",
            check({"propertyNames": {"type": "string", "minLength": 2}}, {"a": 1}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: propertyNames must be a schema object",
            check({"propertyNames": ["bad"]}, {"a": 1}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"propertyNames": {"$ref": "https://example.com/schema.json"}}, {"a": 1}) or "",
        )
        self.assertIn(
            "invalid schema for obj: propertyNames must be a schema object",
            check(
                {"type": "object", "properties": {"obj": {"propertyNames": ["ignored"]}}},
                {"obj": "not-an-object"},
            ) or "",
        )

        contains_schema = {"type": "array", "contains": {"type": "integer", "minimum": 10}}
        self.assertIsNone(check(contains_schema, [1, 10, 2]))
        self.assertIn("arguments must contain at least one matching item", check(contains_schema, [1, 2]) or "")
        self.assertIn("arguments must contain at least one matching item", check(contains_schema, []) or "")
        self.assertIsNone(check({"contains": {"type": "string", "pattern": "^ok"}}, ["no", "ok!" ]))
        self.assertIn(
            "arguments must contain at least one matching item",
            check({"contains": {"type": "string", "pattern": "^ok"}}, ["no", "bad"]) or "",
        )
        self.assertIn(
            "invalid schema for arguments: contains must be a schema object",
            check({"contains": "bad"}, [1]) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"contains": {"$ref": "https://example.com/schema.json"}}, [1]) or "",
        )
        self.assertIn(
            "items must contain at least one matching item",
            check(
                {"type": "object", "properties": {"items": {"type": "array", "contains": {"type": "integer"}}}},
                {"items": ["x"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for obj: contains must be a schema object",
            check(
                {"type": "object", "properties": {"obj": {"contains": ["ignored"]}}},
                {"obj": "not-an-array"},
            ) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s40", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_dependent_schemas_min_max_contains(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        dep_schema = {
            "type": "object",
            "properties": {"card": {"type": "string"}, "billing": {"type": "string"}},
            "dependentSchemas": {
                "card": {
                    "properties": {"billing": {"type": "string", "minLength": 2}},
                    "required": ["billing"],
                }
            },
        }
        self.assertIsNone(check(dep_schema, {"billing": "addr"}))
        self.assertIsNone(check(dep_schema, {"card": "4242", "billing": "addr"}))
        self.assertIn("missing required argument: billing", check(dep_schema, {"card": "4242"}) or "")
        self.assertIn(
            "billing must be at least 2 characters",
            check(dep_schema, {"card": "4242", "billing": "x"}) or "",
        )
        self.assertIn(
            "card must be at least 4 characters",
            check(
                {"dependentSchemas": {"card": {"properties": {"card": {"minLength": 4}}}}},
                {"card": "42"},
            ) or "",
        )
        self.assertIsNone(check(
            {"dependentSchemas": {"card": {"required": ["billing"]}}},
            {"other": 1},
        ))
        self.assertIn(
            "missing required argument: a_dep",
            check(
                {
                    "dependentSchemas": {
                        "b": {"required": ["b_dep"]},
                        "a": {"required": ["a_dep"]},
                    }
                },
                {"a": 1, "b": 2},
            ) or "",
        )
        self.assertIn(
            "invalid schema for arguments: dependentSchemas must be an object",
            check({"dependentSchemas": ["card"]}, {"card": "4242"}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: dependentSchemas values must be schema objects",
            check({"dependentSchemas": {"card": "billing"}}, {"card": "4242"}) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check(
                {"dependentSchemas": {"card": {"$ref": "https://example.com/schema.json"}}},
                {"card": "4242"},
            ) or "",
        )
        self.assertIn(
            "invalid schema for obj: dependentSchemas must be an object",
            check(
                {"type": "object", "properties": {"obj": {"dependentSchemas": ["ignored"]}}},
                {"obj": "not-an-object"},
            ) or "",
        )

        counted = {
            "type": "array",
            "contains": {"type": "integer", "minimum": 10},
            "minContains": 2,
            "maxContains": 3,
        }
        self.assertIsNone(check(counted, [10, 11, 1]))
        self.assertIn("arguments must contain at least 2 matching items", check(counted, [10, 1]) or "")
        self.assertIsNone(check(counted, [10, 11, 12, 1]))
        self.assertIn("arguments must contain at most 3 matching items", check(counted, [10, 11, 12, 13]) or "")
        default_min = {"type": "array", "contains": {"type": "integer", "minimum": 10}, "maxContains": 2}
        self.assertIsNone(check(default_min, [10, 11, 1]))
        self.assertIn("arguments must contain at most 2 matching items", check(default_min, [10, 11, 12]) or "")
        self.assertIn("arguments must contain at least one matching item", check(default_min, [1]) or "")
        self.assertIsNone(check({"contains": {"type": "integer"}, "minContains": 0}, []))
        self.assertIsNone(check({"contains": {"type": "integer"}, "minContains": 0}, [1, 2]))
        self.assertIsNone(check({"contains": {"type": "integer"}, "minContains": 0, "maxContains": 0}, []))
        self.assertIsNone(check({"contains": {"type": "integer"}, "minContains": 0, "maxContains": 0}, ["x"]))
        self.assertIn(
            "arguments must contain at most 0 matching items",
            check({"contains": {"type": "integer"}, "minContains": 0, "maxContains": 0}, [10]) or "",
        )
        self.assertIn(
            "items must contain at least 2 matching items",
            check(
                {"type": "object", "properties": {"items": {"type": "array", "contains": {"type": "integer"}, "minContains": 2}}},
                {"items": [1, "x"]},
            ) or "",
        )
        self.assertIn(
            "invalid schema for arguments: minContains must not exceed maxContains",
            check({"contains": {"type": "integer"}, "minContains": 3, "maxContains": 2}, []) or "",
        )
        for bad in ["2", -1, True]:
            self.assertIn(
                "invalid schema for arguments: minContains must be a non-negative integer",
                check({"contains": {"type": "integer"}, "minContains": bad}, []) or "",
            )
        for bad in ["2", -1, True]:
            self.assertIn(
                "invalid schema for arguments: maxContains must be a non-negative integer",
                check({"contains": {"type": "integer"}, "maxContains": bad}, []) or "",
            )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"contains": {"$ref": "https://example.com/schema.json"}, "minContains": 2}, [1]) or "",
        )
        self.assertIn(
            "invalid schema for arguments: minContains must be a non-negative integer",
            check({"minContains": "ignored", "maxContains": -1}, []) or "",
        )
        self.assertIsNone(check(
            {"type": "object", "properties": {"obj": {"contains": {"type": "integer"}, "minContains": 2}}},
            {"obj": "not-an-array"},
        ))

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s40", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_prefix_items_and_pattern_required(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        positional = {"type": "array", "prefixItems": [{"type": "string"}, {"type": "integer"}]}
        self.assertIsNone(check(positional, ["a", 1]))
        self.assertIsNone(check(positional, ["a"]))
        self.assertIsNone(check(positional, ["a", 1, True, {"x": 1}]))
        self.assertIn("arguments[0] must be string", check(positional, [1]) or "")
        self.assertIn("arguments[1] must be integer", check(positional, ["a", "b"]) or "")
        self.assertIn(
            "pair[1] must be integer",
            check(
                {"type": "object", "properties": {"pair": positional}},
                {"pair": ["a", "b"]},
            ) or "",
        )
        self.assertIsNone(check(
            {
                "type": "array",
                "prefixItems": [{"type": "string"}],
                "contains": {"type": "integer"},
                "minContains": 1,
            },
            ["a", 1],
        ))
        self.assertIn(
            "arguments must contain at least one matching item",
            check(
                {
                    "type": "array",
                    "prefixItems": [{"type": "string"}],
                    "contains": {"type": "integer"},
                    "minContains": 1,
                },
                ["a", "b"],
            ) or "",
        )

        tail_items = {
            "type": "array",
            "prefixItems": [{"type": "string"}],
            "items": {"type": "integer"},
        }
        self.assertIsNone(check(tail_items, ["a", 1, 2]))
        self.assertIsNone(check(tail_items, []))
        self.assertIn("arguments[0] must be string", check(tail_items, [1]) or "")
        self.assertIn("arguments[2] must be integer", check(tail_items, ["a", 1, "x"]) or "")
        self.assertIn(
            "invalid schema for arguments: prefixItems cannot be combined with tuple items",
            check(
                {"prefixItems": [{"type": "string"}], "items": [{"type": "integer"}]},
                ["a"],
            ) or "",
        )
        self.assertIn(
            "invalid schema for arguments: prefixItems must be a non-empty list of schema objects",
            check({"prefixItems": []}, ["a"]) or "",
        )
        self.assertIn(
            "invalid schema for arguments: prefixItems must be a non-empty list of schema objects",
            check({"prefixItems": "ignored"}, ["a"]) or "",
        )
        self.assertIn(
            "invalid schema for arguments: prefixItems must contain schema objects",
            check({"prefixItems": [{"type": "string"}, "ignored"]}, ["a"]) or "",
        )
        self.assertIn(
            "unsupported schema reference: https://example.com/schema.json",
            check({"prefixItems": [{"$ref": "https://example.com/schema.json"}]}, ["a"]) or "",
        )
        self.assertIn(
            "invalid schema for obj: prefixItems must contain schema objects",
            check(
                {"type": "object", "properties": {"obj": {"prefixItems": ["ignored"]}}},
                {"obj": "not-an-array"},
            ) or "",
        )

        patterned = {
            "type": "object",
            "properties": {"name": {"type": "string"}, "nickname": {"type": "string"}},
            "patternRequired": ["^nick", "^name"],
        }
        self.assertIsNone(check(patterned, {"name": "a", "nickname": "b"}))
        self.assertIn(
            "arguments must contain a property matching pattern: ^nick",
            check(patterned, {"name": "a"}) or "",
        )
        self.assertIn(
            "arguments must contain a property matching pattern: ^b",
            check({"patternRequired": ["^a", "^b"]}, {"a": 1}) or "",
        )
        self.assertIn(
            "arguments must contain a property matching pattern: ^a",
            check({"patternRequired": ["^a", "^b"]}, {"c": 1}) or "",
        )
        self.assertIsNone(check({"patternRequired": ["id$"]}, {"user_id": 1}))
        self.assertIn(
            "arguments must contain a property matching pattern: ^user",
            check({"patternRequired": ["^user"]}, {"superuser": 1}) or "",
        )
        self.assertIn(
            "missing required argument: target",
            check(
                {"required": ["target"], "patternRequired": ["^nick"]},
                {"name": "a"},
            ) or "",
        )
        self.assertIn(
            "a must be integer",
            check(
                {"properties": {"a": {"type": "integer"}}, "patternRequired": ["^b"]},
                {"a": "bad"},
            ) or "",
        )
        self.assertIn(
            "invalid schema for arguments: patternRequired must be a non-empty list of regex strings",
            check({"patternRequired": []}, {}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: patternRequired must be a non-empty list of regex strings",
            check({"patternRequired": "ignored"}, {}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: patternRequired values must be regex strings",
            check({"patternRequired": ["^a", 123]}, {"a": 1}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: patternRequired pattern must be a valid regex",
            check({"patternRequired": ["("]}, {"a": 1}) or "",
        )
        self.assertIn(
            "invalid schema for obj: patternRequired pattern must be a valid regex",
            check(
                {"type": "object", "properties": {"obj": {"patternRequired": ["("]}}},
                {"obj": "not-an-object"},
            ) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s41", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_min_max_properties(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        minimum = {"type": "object", "minProperties": 2}
        self.assertIsNone(check(minimum, {"a": 1, "b": 2}))
        self.assertIsNone(check(minimum, {"a": 1, "b": 2, "c": 3}))
        self.assertIn(
            "arguments must have at least 2 properties",
            check(minimum, {"a": 1}) or "",
        )
        self.assertIn(
            "arguments must have at least 2 properties",
            check(minimum, {}) or "",
        )
        self.assertIsNone(check({"minProperties": 0}, {}))

        maximum = {"type": "object", "maxProperties": 2}
        self.assertIsNone(check(maximum, {"a": 1}))
        self.assertIsNone(check(maximum, {"a": 1, "b": 2}))
        self.assertIn(
            "arguments must have at most 2 properties",
            check(maximum, {"a": 1, "b": 2, "c": 3}) or "",
        )
        self.assertIsNone(check({"maxProperties": 0}, {}))
        self.assertIn(
            "arguments must have at most 0 properties",
            check({"maxProperties": 0}, {"a": 1}) or "",
        )

        both = {"type": "object", "minProperties": 2, "maxProperties": 3}
        self.assertIsNone(check(both, {"a": 1, "b": 2}))
        self.assertIn(
            "arguments must have at least 2 properties",
            check(both, {"a": 1}) or "",
        )
        self.assertIn(
            "arguments must have at most 3 properties",
            check(both, {"a": 1, "b": 2, "c": 3, "d": 4}) or "",
        )
        self.assertIn(
            "arguments must have at least 2 properties",
            check({"minProperties": 2, "maxProperties": 1}, {}) or "",
        )
        self.assertIn(
            "arguments must have at most 1 properties",
            check({"minProperties": 2, "maxProperties": 1}, {"a": 1, "b": 2}) or "",
        )

        for bad in [-1, "2", True, 1.5]:
            self.assertIn(
                "invalid schema for arguments: minProperties must be a non-negative integer",
                check({"minProperties": bad}, {"a": 1}) or "",
            )
            self.assertIn(
                "invalid schema for arguments: maxProperties must be a non-negative integer",
                check({"maxProperties": bad}, {"a": 1}) or "",
            )
        self.assertIn(
            "invalid schema for arguments: minProperties must be a non-negative integer",
            check({"required": ["target"], "minProperties": -1}, {"a": 1}) or "",
        )
        self.assertIn(
            "invalid schema for arguments: maxProperties must be a non-negative integer",
            check({"required": ["target"], "maxProperties": "bad"}, {"a": 1}) or "",
        )
        self.assertIn(
            "missing required argument: target",
            check({"required": ["target"], "minProperties": 2}, {"a": 1}) or "",
        )
        self.assertIn(
            "payload must have at least 2 properties",
            check(
                {"type": "object", "properties": {"payload": minimum}},
                {"payload": {"a": 1}},
            ) or "",
        )
        self.assertIn(
            "payload must have at most 1 properties",
            check(
                {"type": "object", "properties": {"payload": {"maxProperties": 1}}},
                {"payload": {"a": 1, "b": 2}},
            ) or "",
        )
        self.assertIn(
            "invalid schema for obj: minProperties must be a non-negative integer",
            check(
                {"type": "object", "properties": {"obj": {"minProperties": "bad", "maxProperties": -1}}},
                {"obj": "not-an-object"},
            ) or "",
        )
        self.assertIn(
            "invalid schema for arguments: minProperties must be a non-negative integer",
            check({"minProperties": "bad", "maxProperties": -1}, "not-an-object") or "",
        )
        self.assertIsNone(check(
            {"type": "object", "properties": {"obj": {"minProperties": 1}}, "required": ["obj"]},
            {"obj": {"a": 1}},
        ))

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s44", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_numeric_constraints_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        exclusive = {"type": "number", "exclusiveMinimum": 1, "exclusiveMaximum": 3}
        self.assertIn("arguments must be > 1", check(exclusive, 1) or "")
        self.assertIn("arguments must be < 3", check(exclusive, 3) or "")
        self.assertIsNone(check(exclusive, 1.1))
        self.assertIsNone(check(exclusive, 2))
        self.assertIsNone(check(exclusive, 2.9))
        for bad in ["1", True, float("nan"), float("inf")]:
            self.assertIn(
                "invalid schema for arguments: exclusiveMinimum must be a number",
                check({"exclusiveMinimum": bad}, 2) or "",
            )
            self.assertIn(
                "invalid schema for arguments: exclusiveMaximum must be a number",
                check({"exclusiveMaximum": bad}, 2) or "",
            )

        bounds = {"type": "number", "minimum": 1.5, "maximum": 3.5}
        self.assertIn("arguments must be >= 1.5", check(bounds, 1.4) or "")
        self.assertIn("arguments must be <= 3.5", check(bounds, 3.6) or "")
        self.assertIsNone(check(bounds, 1.5))
        self.assertIsNone(check(bounds, 3.5))
        int_bounds = {"minimum": 2, "maximum": 4}
        self.assertIn("arguments must be >= 2", check(int_bounds, 1) or "")
        self.assertIn("arguments must be <= 4", check(int_bounds, 5) or "")
        self.assertIsNone(check(int_bounds, 2.5))
        for bad in ["1", True, float("nan"), float("inf")]:
            self.assertIn(
                "invalid schema for arguments: minimum must be a number",
                check({"minimum": bad}, 2) or "",
            )
            self.assertIn(
                "invalid schema for arguments: maximum must be a number",
                check({"maximum": bad}, 2) or "",
            )

        multiples = {"type": "number", "multipleOf": 2}
        self.assertIn("arguments must be a multiple of 2", check(multiples, 3) or "")
        self.assertIsNone(check(multiples, 0))
        self.assertIsNone(check(multiples, 2))
        self.assertIsNone(check(multiples, -4))
        self.assertIsNone(check(multiples, 4.0))
        self.assertIn("arguments must be a multiple of 2", check(multiples, 3.0) or "")
        self.assertIsNone(check({"multipleOf": 0.1}, 0.3))
        self.assertIsNone(check({"multipleOf": 0.1}, 0.7))
        self.assertIn("arguments must be a multiple of 0.1", check({"multipleOf": 0.1}, 0.35) or "")
        for bad in [0, -2, "2", True, float("nan"), float("inf")]:
            self.assertIn(
                "invalid schema for arguments: multipleOf must be a positive number",
                check({"multipleOf": bad}, 2) or "",
            )

        self.assertEqual(
            check(
                {
                    "minimum": "bad",
                    "maximum": "bad",
                    "exclusiveMinimum": "bad",
                    "exclusiveMaximum": "bad",
                    "multipleOf": "bad",
                },
                "not-a-number",
            ),
            "invalid schema for arguments: minimum must be a number",
        )
        self.assertEqual(
            check({"multipleOf": "bad"}, "not-a-number"),
            "invalid schema for arguments: multipleOf must be a positive number",
        )
        self.assertIsNone(check({"minimum": 1}, True))
        self.assertIsNone(check({"minimum": 1}, {"a": 1}))
        self.assertIsNone(check({"minimum": 1}, [1]))
        self.assertIsNone(check({"minimum": 1}, None))
        self.assertIn(
            "amount must be >= 2",
            check(
                {"type": "object", "properties": {"amount": {"minimum": 2, "multipleOf": 2}}},
                {"amount": 1},
            ) or "",
        )
        self.assertIn(
            "amount must be a multiple of 2",
            check(
                {"type": "object", "properties": {"amount": {"minimum": 2, "multipleOf": 2}}},
                {"amount": 3},
            ) or "",
        )
        self.assertIn(
            "invalid schema for amount: exclusiveMinimum must be a number",
            check(
                {"type": "object", "properties": {"amount": {"exclusiveMinimum": "bad"}}},
                {"amount": 5},
            ) or "",
        )

        self.assertIn(
            "invalid schema for arguments: multipleOf must be a positive number",
            check({"minimum": 5, "multipleOf": "2"}, 1) or "",
        )
        self.assertIn(
            "invalid schema for arguments: maximum must be a number",
            check({"exclusiveMinimum": 5, "maximum": "bad"}, 1) or "",
        )

        ordered = {
            "minimum": 0,
            "maximum": 10,
            "exclusiveMinimum": 4,
            "exclusiveMaximum": 9,
            "multipleOf": 2,
        }
        self.assertIn("arguments must be >= 0", check({"minimum": 0, "exclusiveMinimum": 4}, -1) or "")
        self.assertIn("arguments must be > 4", check(ordered, 4) or "")
        self.assertIn("arguments must be < 9", check(ordered, 9) or "")
        self.assertIn("arguments must be <= 10", check({"maximum": 10, "exclusiveMaximum": 9}, 11) or "")
        self.assertIn("arguments must be a multiple of 2", check(ordered, 5) or "")
        self.assertIsNone(check(ordered, 6))
        self.assertEqual(check({"type": "integer", "minimum": 2, "multipleOf": "bad"}, "x"), "invalid schema for arguments: multipleOf must be a positive number")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s44", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_const_and_enum_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s45", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # const scalar equality and bool/number distinction
        self.assertIsNone(check({"const": "free"}, "free"))
        self.assertIn("arguments must equal free", check({"const": "free"}, "paid") or "")
        self.assertIsNone(check({"const": 1}, 1.0))
        self.assertIsNone(check({"const": 1.0}, 1))
        self.assertIn("arguments must equal 1", check({"const": 1}, True) or "")
        self.assertIn("arguments must equal True", check({"const": True}, 1) or "")
        self.assertIn("arguments must equal False", check({"const": False}, 0) or "")
        self.assertIsNone(check({"const": None}, None))
        self.assertIn("arguments must equal None", check({"const": None}, "null") or "")

        # const structured equality (dict order irrelevant, bool vs int distinct)
        expected_obj = {"b": [1, {"c": True}], "a": "x"}
        self.assertIsNone(check({"const": expected_obj}, {"a": "x", "b": [1.0, {"c": True}]}))
        self.assertIn("arguments must equal", check({"const": expected_obj}, {"a": "x", "b": [True, {"c": True}]}) or "")
        self.assertIn("arguments must equal", check({"const": {"a": 1}}, {"a": True}) or "")
        self.assertIn("arguments must equal", check({"const": [1, 2]}, [1, 2, 3]) or "")
        self.assertIsNone(check({"const": [1, {"k": "v"}]}, [1, {"k": "v"}]))

        # const shape errors
        for bad_const in [
            float("nan"),
            float("inf"),
            float("-inf"),
            object(),
            {1: "x"},
            ("a",),
            [float("nan")],
            {"a": float("inf")},
        ]:
            self.assertIn(
                "invalid schema for arguments: const must be a JSON value",
                check({"const": bad_const}, "anything") or "",
            )

        # enum value equality and shape errors
        self.assertIsNone(check({"enum": ["a", "b", 1, True, None, [1, 2], {"x": 1}]}, "a"))
        self.assertIsNone(check({"enum": [1]}, 1.0))
        self.assertIsNone(check({"enum": [{"x": 1, "y": [True]}]}, {"y": [True], "x": 1.0}))
        self.assertIn("arguments must be one of: a, b", check({"enum": ["a", "b"]}, "c") or "")
        self.assertIn("arguments must be one of: 1, 2", check({"enum": [1, 2]}, True) or "")
        self.assertIn("arguments must be one of: True", check({"enum": [True]}, 1) or "")
        self.assertIn("arguments must be one of", check({"enum": [1]}, 1.5) or "")
        for bad_enum in ["abc", {"a": 1}, 1, None, True, []]:
            self.assertIn(
                "invalid schema for arguments: enum must be a non-empty list",
                check({"enum": bad_enum}, "x") or "",
            )
        for bad_enum in [[float("nan")], [object()], [{1: "x"}], [("a",)], [{"a": float("inf")}]]:
            self.assertIn(
                "invalid schema for arguments: enum values must be JSON values",
                check({"enum": bad_enum}, "x") or "",
            )

        # ordering: type first, then const shape, then enum shape, then object/array value checks,
        # then const value, then enum value, then numeric/string keywords
        self.assertIn("arguments must be integer", check({"type": "integer", "const": object(), "enum": []}, "no") or "")
        self.assertIn("invalid schema for arguments: const must be a JSON value", check({"const": object(), "enum": []}, 1) or "")
        self.assertIn("invalid schema for arguments: const must be a JSON value", check({"const": object(), "enum": []}, True) or "")
        self.assertIn("invalid schema for arguments: enum must be a non-empty list", check({"const": "ok", "enum": []}, "bad") or "")
        self.assertIn("invalid schema for arguments: enum values must be JSON values", check({"const": "ok", "enum": [float("nan")]}, "bad") or "")
        self.assertIn("arguments must equal ok", check({"const": "ok", "enum": ["other"]}, "bad") or "")
        self.assertIn("arguments must equal ok", check({"const": "ok", "minLength": 5}, "bad") or "")
        self.assertIn("invalid schema for arguments: enum must be a non-empty list", check({"enum": [], "minLength": 5}, "bad") or "")
        self.assertIn(
            "a must be integer",
            check({"type": "object", "properties": {"a": {"type": "integer"}}, "const": {"a": 2}}, {"a": "x"}) or "",
        )
        self.assertIn(
            "arguments must equal",
            check({"type": "object", "properties": {"a": {"type": "integer"}}, "const": {"a": 2}}, {"a": 3}) or "",
        )
        self.assertIn(
            "arguments[0] must be integer",
            check({"type": "array", "items": {"type": "integer"}, "enum": [[2]]}, ["bad"]) or "",
        )
        self.assertIn(
            "arguments must be one of: [2]",
            check({"type": "array", "items": {"type": "integer"}, "enum": [[2]]}, [1]) or "",
        )
        self.assertIn(
            "invalid schema for value: const must be a JSON value",
            check({"type": "object", "properties": {"value": {"const": object()}}}, {"value": 1}) or "",
        )
        self.assertIn("arguments must be integer", check({"type": "integer", "enum": [1, 2]}, "x") or "")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s44", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_unevaluated_properties_and_items_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s46", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # unevaluatedProperties: false/true/schema, existing sibling annotations
        schema_false = {
            "type": "object",
            "properties": {"a": {"type": "integer"}},
            "unevaluatedProperties": False,
        }
        self.assertIsNone(check(schema_false, {"a": 1}))
        self.assertIn("unknown argument: b", check(schema_false, {"a": 1, "b": 2}) or "")
        self.assertIsNone(check({"type": "object", "unevaluatedProperties": True}, {"b": 2}))
        schema_extra = {
            "type": "object",
            "properties": {"a": {"type": "integer"}},
            "unevaluatedProperties": {"type": "integer"},
        }
        self.assertIsNone(check(schema_extra, {"a": 1, "b": 2}))
        self.assertIn("b must be integer", check(schema_extra, {"a": 1, "b": "x"}) or "")

        # patternProperties and additionalProperties evaluate keys before unevaluatedProperties
        self.assertIsNone(check(
            {"type": "object", "properties": {"a": {}}, "patternProperties": {"^x-": {}}, "unevaluatedProperties": False},
            {"a": 1, "x-extra": 2},
        ))
        self.assertIn("unknown argument: other", check(
            {"type": "object", "properties": {"a": {}}, "patternProperties": {"^x-": {}}, "unevaluatedProperties": False},
            {"a": 1, "x-extra": 2, "other": 3},
        ) or "")
        self.assertIsNone(check(
            {"type": "object", "properties": {"a": {}}, "additionalProperties": True, "unevaluatedProperties": False},
            {"a": 1, "b": 2},
        ))

        # combinators, $ref and conditionals contribute evaluated keys
        self.assertIsNone(check(
            {
                "type": "object",
                "$defs": {"base": {"properties": {"a": {"type": "integer"}}}},
                "allOf": [{"$ref": "#/$defs/base"}],
                "unevaluatedProperties": False,
            },
            {"a": 1},
        ))
        self.assertIn("unknown argument: b", check(
            {
                "type": "object",
                "$defs": {"base": {"properties": {"a": {"type": "integer"}}}},
                "allOf": [{"$ref": "#/$defs/base"}],
                "unevaluatedProperties": False,
            },
            {"a": 1, "b": 2},
        ) or "")
        self.assertIsNone(check(
            {
                "type": "object",
                "anyOf": [
                    {"properties": {"a": {}}},
                    {"properties": {"b": {}}},
                ],
                "unevaluatedProperties": False,
            },
            {"a": 1, "b": 2},
        ))
        self.assertIsNone(check(
            {
                "type": "object",
                "if": {"required": ["a"], "properties": {"a": {}}},
                "then": {"properties": {"b": {}}},
                "else": {"properties": {"c": {}}},
                "unevaluatedProperties": False,
            },
            {"a": 1, "b": 2},
        ))
        self.assertIn("unknown argument: c", check(
            {
                "type": "object",
                "if": {"required": ["a"], "properties": {"a": {}}},
                "then": {"properties": {"b": {}}},
                "else": {"properties": {"c": {}}},
                "unevaluatedProperties": False,
            },
            {"a": 1, "b": 2, "c": 3},
        ) or "")

        # unevaluatedItems: false/true/schema and array annotation sources
        self.assertIn("arguments must not contain unevaluated items", check(
            {"type": "array", "unevaluatedItems": False}, [1]
        ) or "")
        self.assertIsNone(check({"type": "array", "unevaluatedItems": True}, [1]))
        self.assertIsNone(check({"type": "array", "unevaluatedItems": {"type": "integer"}}, [1, 2]))
        self.assertIn("arguments[1] must be integer", check(
            {"type": "array", "unevaluatedItems": {"type": "integer"}}, [1, "x"]
        ) or "")
        self.assertIsNone(check(
            {"type": "array", "prefixItems": [{"type": "string"}], "unevaluatedItems": False}, ["a"]
        ))
        self.assertIn("arguments must not contain unevaluated items", check(
            {"type": "array", "prefixItems": [{"type": "string"}], "unevaluatedItems": False}, ["a", 1]
        ) or "")
        self.assertIsNone(check(
            {"type": "array", "items": {"type": "string"}, "unevaluatedItems": False}, ["a", "b"]
        ))
        self.assertIsNone(check(
            {"type": "array", "contains": {"const": "x"}, "unevaluatedItems": False}, ["x"]
        ))
        self.assertIn("arguments must not contain unevaluated items", check(
            {"type": "array", "contains": {"const": "x"}, "unevaluatedItems": False}, ["x", "y"]
        ) or "")
        self.assertIsNone(check(
            {"type": "array", "allOf": [{"prefixItems": [{"type": "string"}]}], "unevaluatedItems": False}, ["a"]
        ))
        self.assertIn("arguments must not contain unevaluated items", check(
            {"type": "array", "allOf": [{"prefixItems": [{"type": "string"}]}], "unevaluatedItems": False}, ["a", 1]
        ) or "")

        # shape errors and ordering: type before shape, existing value errors before unevaluated
        for bad in [1, "x", [], None, [True]]:
            self.assertIn(
                "invalid schema for arguments: unevaluatedProperties must be a boolean or schema object",
                check({"unevaluatedProperties": bad}, {}) or "",
            )
            self.assertIn(
                "invalid schema for arguments: unevaluatedItems must be a boolean or schema object",
                check({"unevaluatedItems": bad}, []) or "",
            )
        self.assertIn("invalid schema for arguments: unevaluatedProperties must be a boolean or schema object", check(
            {"type": "object", "unevaluatedProperties": 1}, "x"
        ) or "")
        self.assertIn("invalid schema for arguments: unevaluatedItems must be a boolean or schema object", check(
            {"type": "array", "unevaluatedItems": 1}, "x"
        ) or "")
        self.assertIn("a must be integer", check(
            {"type": "object", "properties": {"a": {"type": "integer"}}, "unevaluatedProperties": False},
            {"a": "x", "b": 2},
        ) or "")
        self.assertIn(
            "invalid schema for value: unevaluatedProperties must be a boolean or schema object",
            check({"type": "object", "properties": {"value": {"unevaluatedProperties": 1}}}, {"value": {}}) or "",
        )
        self.assertIn(
            "invalid schema for arguments[0]: unevaluatedItems must be a boolean or schema object",
            check({"type": "array", "items": {"unevaluatedItems": 1}}, [[]]) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s45", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_type_union_and_null_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s47", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # null is a valid primitive type and only accepts None
        self.assertIsNone(check({"type": "null"}, None))
        for value in ("x", 0, False, [], {}):
            self.assertIn("arguments must be null", check({"type": "null"}, value) or "")

        # existing primitive types remain unchanged
        self.assertIsNone(check({"type": "string"}, "x"))
        self.assertIsNone(check({"type": "integer"}, 1))
        self.assertIsNone(check({"type": "number"}, 1.5))
        self.assertIsNone(check({"type": "boolean"}, True))
        self.assertIsNone(check({"type": "object"}, {}))
        self.assertIsNone(check({"type": "array"}, []))

        # type unions match any declared branch in order and report the declared list
        self.assertIsNone(check({"type": ["string", "null"]}, "x"))
        self.assertIsNone(check({"type": ["string", "null"]}, None))
        self.assertIn(
            "arguments must be one of: string, null",
            check({"type": ["string", "null"]}, 1) or "",
        )
        self.assertIsNone(check({"type": ["integer", "number"]}, 1))
        self.assertIsNone(check({"type": ["integer", "number"]}, 1.5))
        self.assertIn(
            "arguments must be one of: integer, number",
            check({"type": ["integer", "number"]}, True) or "",
        )

        # union with object/array keywords keeps branch validation and null pass-through
        object_union = {"type": ["object", "null"], "properties": {"a": {"type": "integer"}}}
        self.assertIsNone(check(object_union, None))
        self.assertIsNone(check(object_union, {"a": 1}))
        self.assertIn("a must be integer", check(object_union, {"a": "x"}) or "")
        self.assertIn("arguments must be one of: object, null", check(object_union, 3) or "")
        array_union = {"type": ["array", "null"], "items": {"type": "integer"}}
        self.assertIsNone(check(array_union, None))
        self.assertIsNone(check(array_union, [1]))
        self.assertIn("arguments[0] must be integer", check(array_union, ["x"]) or "")
        self.assertIn("arguments must be one of: array, null", check(array_union, 3) or "")

        # type shape errors: bad scalar, empty list, non-string list elements, unknown names
        for bad in (1, True, None, {}):
            self.assertIn(
                "invalid schema for arguments: type must be a string or list of strings",
                check({"type": bad}, "x") or "",
            )
        self.assertIn(
            "invalid schema for arguments: type must be a non-empty list of valid JSON Schema types",
            check({"type": []}, "x") or "",
        )
        for bad_list in ([1], ["string", None], [True]):
            self.assertIn(
                "invalid schema for arguments: type list must contain strings",
                check({"type": bad_list}, "x") or "",
            )
        for bad_name in ("bogus", ["bogus"], ["string", "bogus"]):
            self.assertIn(
                "invalid schema for arguments: unknown type: bogus",
                check({"type": bad_name}, "x") or "",
            )

        # nested labels carry property and positional item labels
        self.assertIn(
            "invalid schema for x: unknown type: bogus",
            check({"type": "object", "properties": {"x": {"type": ["bogus"]}}}, {"x": 1}) or "",
        )
        self.assertIn(
            "invalid schema for arguments[0]: type must be a non-empty list of valid JSON Schema types",
            check({"type": "array", "items": {"type": []}}, [1]) or "",
        )

        # type shape precedes type value and const/enum shapes; type value precedes const shapes
        self.assertIn(
            "invalid schema for arguments: unknown type: bogus",
            check({"type": "bogus", "const": object(), "enum": []}, "x") or "",
        )
        self.assertIn(
            "arguments must be one of: string, integer",
            check({"type": ["string", "integer"], "const": object()}, True) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s46", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_anchor_and_local_ref_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s48", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # valid $anchor names are accepted at root and nested schema positions
        for anchor in ("a", "_a", "a.b-c_1", "Node_2"):
            self.assertIsNone(check({"type": "object", "$anchor": anchor, "properties": {}}, {}))

        # invalid $anchor shapes report the schema label
        for bad_anchor in (123, None, "", "1bad", "bad name", "bad/name", "bad#name"):
            self.assertIn(
                "invalid schema for arguments: $anchor must be a valid anchor name",
                check({"$anchor": bad_anchor}, {}) or "",
            )
        self.assertIn(
            "invalid schema for x: $anchor must be a valid anchor name",
            check({"type": "object", "properties": {"x": {"$anchor": "bad name"}}}, {"x": 1}) or "",
        )

        # plain-name local refs resolve anchors in $defs, properties, allOf and conditionals
        defs_schema = {
            "$defs": {
                "positive": {
                    "$anchor": "positive",
                    "type": "integer",
                    "minimum": 1,
                }
            },
            "type": "object",
            "properties": {"n": {"$ref": "#positive"}},
        }
        self.assertIsNone(check(defs_schema, {"n": 2}))
        self.assertIn("n must be >= 1", check(defs_schema, {"n": 0}) or "")
        self.assertIn("n must be integer", check(defs_schema, {"n": "2"}) or "")

        nested_anchor_schema = {
            "type": "object",
            "properties": {
                "a": {"$anchor": "value_node", "type": "string"},
                "b": {"allOf": [{"$ref": "#value_node"}]},
            },
        }
        self.assertIsNone(check(nested_anchor_schema, {"a": "x", "b": "y"}))
        self.assertIn("b must be string", check(nested_anchor_schema, {"a": "x", "b": 1}) or "")

        conditional_schema = {
            "$defs": {"obj": {"$anchor": "obj", "type": "object"}},
            "if": {"$ref": "#obj"},
            "then": {"required": ["kind"]},
            "type": "object",
        }
        self.assertIn("missing required argument: kind", check(conditional_schema, {}) or "")
        self.assertIsNone(check(conditional_schema, {"kind": "x"}))

        # anchors inside data-value keywords are not schema anchors
        decoy_schema = {
            "const": {"$anchor": "decoy"},
            "type": "object",
        }
        self.assertIsNone(check(decoy_schema, {"$anchor": "decoy"}))
        self.assertIn(
            "unresolved schema reference: #decoy",
            check({"$ref": "#decoy", "const": {"$anchor": "decoy"}}, {"$anchor": "decoy"}) or "",
        )

        # missing, duplicate, cycle and invalid fragments
        self.assertIn(
            "unresolved schema reference: #missing",
            check({"$ref": "#missing"}, "x") or "",
        )
        duplicate_schema = {
            "$defs": {
                "a": {"$anchor": "dup", "type": "string"},
                "b": {"$anchor": "dup", "type": "integer"},
            },
            "$ref": "#dup",
        }
        self.assertIn("duplicate schema anchor: dup", check(duplicate_schema, "x") or "")
        cycle_schema = {"$defs": {"loop": {"$anchor": "loop", "$ref": "#loop"}}, "$ref": "#loop"}
        self.assertIn("schema reference cycle: #loop", check(cycle_schema, "x") or "")
        for bad_ref in ("#1bad", "#bad name", "#bad/name"):
            self.assertIn(
                f"unsupported schema reference: {bad_ref}",
                check({"$ref": bad_ref}, "x") or "",
            )

        # anchor shape error precedes combinators/const; ref errors still come first
        self.assertIn(
            "invalid schema for arguments: $anchor must be a valid anchor name",
            check({"$anchor": "bad name", "allOf": [{"type": "bogus"}], "const": object()}, "x") or "",
        )
        self.assertIn(
            "unresolved schema reference: #missing",
            check({"$ref": "#missing", "$anchor": "bad name"}, "x") or "",
        )

        # anchor targets participate in evaluated-key collection and sibling keywords
        eval_schema = {
            "$defs": {"base": {"$anchor": "base", "properties": {"a": {"type": "integer"}}}},
            "$ref": "#base",
            "unevaluatedProperties": False,
        }
        self.assertIsNone(check(eval_schema, {"a": 1}))
        self.assertIn("unknown argument: b", check(eval_schema, {"a": 1, "b": 2}) or "")
        sibling_schema = {
            "$defs": {"base": {"$anchor": "base", "type": "integer"}},
            "$ref": "#base",
            "maximum": 3,
        }
        self.assertIn("arguments must be <= 3", check(sibling_schema, 4) or "")

        # pointer and recursive root refs remain unchanged
        self.assertIsNone(check({"$defs": {"x": {"type": "integer"}}, "$ref": "#/$defs/x"}, 1))
        recursive_schema = {"type": "object", "properties": {"x": {"$ref": "#"}}}
        self.assertIsNone(check(recursive_schema, {}))
        self.assertIn("x must be object", check(recursive_schema, {"x": 1}) or "")
        self.assertIn(
            "schema reference cycle: #",
            check({"type": "object", "$ref": "#"}, {}) or "",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s49", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")



    def test_mcp_schema_defs_and_metadata_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s49", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # valid containers and metadata shapes are accepted (root and nested)
        valid_schema = {
            "$defs": {"n": {"type": "integer"}},
            "definitions": {"s": {"type": "string"}},
            "title": "T",
            "description": "D",
            "$comment": "C",
            "deprecated": False,
            "readOnly": True,
            "writeOnly": False,
            "examples": [1, "a", None, {"k": True}],
            "default": {"a": [1, 2]},
            "type": "object",
            "properties": {"x": {"title": "X", "description": "desc", "default": 1}},
        }
        self.assertIsNone(check(valid_schema, {"x": 1}))

        # $defs/definitions container shapes
        for bad in (None, [], "x", 1, True):
            self.assertEqual(
                check({"$defs": bad}, {}),
                "invalid schema for arguments: $defs must be an object",
            )
            self.assertEqual(
                check({"definitions": bad}, {}),
                "invalid schema for arguments: definitions must be an object",
            )
        for bad in (None, [], "x", 1, True):
            self.assertEqual(
                check({"$defs": {"a": bad}}, {}),
                "invalid schema for arguments: $defs values must be schema objects",
            )
            self.assertEqual(
                check({"definitions": {"a": bad}}, {}),
                "invalid schema for arguments: definitions values must be schema objects",
            )
        self.assertEqual(
            check({"$defs": {"ok": {"type": "integer"}, "bad": 1}}, {}),
            "invalid schema for arguments: $defs values must be schema objects",
        )
        self.assertIn(
            "invalid schema for x: definitions values must be schema objects",
            check({"type": "object", "properties": {"x": {"definitions": {"a": 1}}}}, {"x": 1}) or "",
        )

        # metadata keyword shapes report keyword and label
        for keyword in ("title", "description", "$comment"):
            for bad in (1, None, [], {}, True):
                self.assertEqual(
                    check({keyword: bad}, 1),
                    f"invalid schema for arguments: {keyword} must be a string",
                )
        for keyword in ("deprecated", "readOnly", "writeOnly"):
            for bad in (0, 1, "true", None, []):
                self.assertEqual(
                    check({keyword: bad}, 1),
                    f"invalid schema for arguments: {keyword} must be a boolean",
                )
        for bad in ({}, "x", 1, None, True):
            self.assertEqual(
                check({"examples": bad}, 1),
                "invalid schema for arguments: examples must be a list",
            )
        for bad in (object(), float("nan"), float("inf")):
            self.assertEqual(
                check({"examples": [bad]}, 1),
                "invalid schema for arguments: examples values must be JSON values",
            )
            self.assertEqual(
                check({"default": bad}, 1),
                "invalid schema for arguments: default must be a JSON value",
            )
        self.assertEqual(
            check({"examples": [1, object()]}, 1),
            "invalid schema for arguments: examples values must be JSON values",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"description": 1}}}, {"x": 1}),
            "invalid schema for x: description must be a string",
        )

        # fixed keyword order; schema-wide checks precede combinators/type
        ordered = check(
            {
                "$defs": {"bad": 1},
                "definitions": {"bad": 1},
                "title": 1,
                "description": 1,
                "$comment": 1,
                "deprecated": "x",
                "readOnly": "x",
                "writeOnly": "x",
                "examples": "x",
                "default": object(),
                "allOf": [{"type": "bogus"}],
                "type": "bogus",
            },
            1,
        )
        self.assertEqual(ordered, "invalid schema for arguments: $defs values must be schema objects")
        cases = [
            ({"definitions": [], "title": 1}, "definitions must be an object"),
            ({"title": 1, "description": 1}, "title must be a string"),
            ({"description": 1, "$comment": 1}, "description must be a string"),
            ({"$comment": 1, "deprecated": "x"}, "$comment must be a string"),
            ({"deprecated": "x", "readOnly": "x"}, "deprecated must be a boolean"),
            ({"readOnly": "x", "writeOnly": "x"}, "readOnly must be a boolean"),
            ({"writeOnly": "x", "examples": "x"}, "writeOnly must be a boolean"),
            ({"examples": "x", "default": object()}, "examples must be a list"),
            ({"default": object(), "allOf": [{"type": "bogus"}]}, "default must be a JSON value"),
        ]
        for schema, expected in cases:
            self.assertEqual(
                check(schema, 1),
                f"invalid schema for arguments: {expected}",
            )
        # applies even when value type does not match declared type
        self.assertEqual(
            check({"type": "string", "title": 1}, 5),
            "invalid schema for arguments: title must be a string",
        )
        # ref/anchor errors still precede container/metadata errors
        self.assertIn(
            "unresolved schema reference: #missing",
            check({"$ref": "#missing", "title": 1}, 1) or "",
        )
        self.assertIn(
            "invalid schema for arguments: $anchor must be a valid anchor name",
            check({"$anchor": "bad name", "title": 1}, 1) or "",
        )

        # metadata does not alter instance validation; definitions remain usable ref targets
        self.assertIn("arguments must be integer", check({"title": "T", "type": "integer"}, "x") or "")
        pointer_schema = {
            "$defs": {"n": {"type": "integer"}},
            "definitions": {"s": {"type": "string"}},
            "type": "object",
            "properties": {"a": {"$ref": "#/$defs/n"}, "b": {"$ref": "#/definitions/s"}},
        }
        self.assertIsNone(check(pointer_schema, {"a": 1, "b": "x"}))
        self.assertIn("a must be integer", check(pointer_schema, {"a": "1", "b": "x"}) or "")
        # S59: unreferenced malformed definition body is now reported by schema tree validation
        self.assertEqual(
            check({"$defs": {"bad": {"type": "bogus"}}, "type": "string"}, "x"),
            "invalid schema for bad: unknown type: bogus",
        )
        anchored = {
            "$defs": {"base": {"$anchor": "base", "properties": {"a": {"type": "integer"}}}},
            "$ref": "#base",
            "unevaluatedProperties": False,
        }
        self.assertIsNone(check(anchored, {"a": 1}))
        self.assertIn("unknown argument: b", check(anchored, {"a": 1, "b": 2}) or "")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s49", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_string_format_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s50", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        valid_cases = {
            "email": "dev@example.com",
            "uri": "https://example.com/a?b=1",
            "date": "2026-12-30",
            "date-time": "2026-12-30T12:34:56Z",
            "time": "12:34:56Z",
            "ipv4": "192.168.1.1",
            "ipv6": "2001:db8::1",
            "hostname": "example.com",
            "uuid": "123e4567-e89b-12d3-a456-426614174000",
            "regex": "^a+$",
        }
        for fmt, value in valid_cases.items():
            self.assertIsNone(check({"type": "string", "format": fmt}, value), fmt)
            self.assertIsNone(check({"format": fmt}, value), fmt)
            self.assertIsNone(check({"format": fmt}, 123), fmt)

        invalid_cases = {
            "email": ["bad", "a@b", "a b@example.com", "a@example.com "],
            "uri": ["/relative", "http://", "urn:bad space", "://missing"],
            "date": ["2026-02-30", "2026-1-1", "20261230", "2026-12-30T00:00:00"],
            "date-time": ["2026-12-30 12:34:56", "2026-12-30T25:00:00Z", "2026-12-30T12:34:56", "bad"],
            "time": ["25:00:00", "12:60:00", "12:34", "bad"],
            "ipv4": ["256.1.1.1", "1.2.3", "01.2.3.4", "abc"],
            "ipv6": ["2001:db8:::1", "127.0.0.1", "xyz", "2001:db8::1%eth0"],
            "hostname": ["-bad.com", "bad-.com", "a..b", "a_b.com", "x" * 64 + ".com", ""],
            "uuid": ["123e4567-e89b-12d3-a456-42661417400", "123e4567e89b12d3a456426614174000", "zzzzzzzz-e89b-12d3-a456-426614174000"],
            "regex": ["(", "[a-", "\\"],
        }
        for fmt, values in invalid_cases.items():
            for value in values:
                self.assertEqual(
                    check({"type": "string", "format": fmt}, value),
                    f"arguments must be a valid {fmt}",
                    (fmt, value),
                )
                self.assertEqual(
                    check({"type": "object", "properties": {"email": {"type": "string", "format": fmt}}}, {"email": value}),
                    f"email must be a valid {fmt}",
                    (fmt, value),
                )

        for bad in (None, 1, [], {}, True):
            self.assertEqual(
                check({"format": bad}, "x"),
                "invalid schema for arguments: format must be a string",
            )
        for bad in ("bogus", "Email", "date_time", ""):
            self.assertEqual(
                check({"format": bad}, "x"),
                f"invalid schema for arguments: unknown format: {bad}",
            )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"format": 1}}}, {"x": "a"}),
            "invalid schema for x: format must be a string",
        )

        # fixed order: default before format shape, format shape before combinators/type
        self.assertEqual(
            check({"default": object(), "format": 1, "allOf": [{"type": "bogus"}]}, "x"),
            "invalid schema for arguments: default must be a JSON value",
        )
        self.assertEqual(
            check({"format": 1, "allOf": [{"type": "bogus"}], "type": "bogus"}, "x"),
            "invalid schema for arguments: format must be a string",
        )
        self.assertEqual(
            check({"format": "bogus", "allOf": [{"type": "bogus"}]}, "x"),
            "invalid schema for arguments: unknown format: bogus",
        )
        # string value checks: minLength/maxLength/pattern before format
        self.assertEqual(
            check({"type": "string", "minLength": 5, "format": "email"}, "x"),
            "arguments must be at least 5 characters",
        )
        self.assertEqual(
            check({"type": "string", "maxLength": 1, "format": "email"}, "toolong"),
            "arguments must be at most 1 characters",
        )
        self.assertEqual(
            check({"type": "string", "pattern": "^a", "format": "email"}, "x"),
            "arguments must match pattern: ^a",
        )
        self.assertEqual(
            check({"type": "string", "pattern": "^x", "format": "email"}, "x"),
            "arguments must be a valid email",
        )
        # schema-wide even when instance is not a string
        self.assertEqual(
            check({"type": "integer", "format": "bogus"}, 5),
            "invalid schema for arguments: unknown format: bogus",
        )
        # ref/anchor/defs/metadata errors still take precedence over format
        self.assertIn(
            "invalid schema for arguments: $anchor must be a valid anchor name",
            check({"$anchor": "bad name", "format": 1}, "x") or "",
        )
        self.assertEqual(
            check({"default": 1, "title": 1, "format": 1}, "x"),
            "invalid schema for arguments: title must be a string",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s49", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_string_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s52", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # invalid shapes: schema-wide, no exception, exact fixed messages
        for bad in (-1, True, False, "3", 1.5, None, [], {}):
            self.assertEqual(
                check({"minLength": bad}, "x"),
                "invalid schema for arguments: minLength must be a non-negative integer",
                bad,
            )
            self.assertEqual(
                check({"maxLength": bad}, "x"),
                "invalid schema for arguments: maxLength must be a non-negative integer",
                bad,
            )
            self.assertEqual(
                check({"type": "integer", "minLength": bad}, 5),
                "invalid schema for arguments: minLength must be a non-negative integer",
                bad,
            )
        for bad in (None, 5, True, [], {}):
            self.assertEqual(
                check({"pattern": bad}, "x"),
                "invalid schema for arguments: pattern must be a string",
                bad,
            )
            self.assertEqual(
                check({"type": "integer", "pattern": bad}, 5),
                "invalid schema for arguments: pattern must be a string",
                bad,
            )
        for bad in ("[", "(", "\\", "(?P<"):
            self.assertEqual(
                check({"pattern": bad}, "x"),
                "invalid schema for arguments: pattern must be a valid regex",
                bad,
            )

        # nested label and schema-wide even when instance is not a string
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"minLength": -1}}}, {"x": "a"}),
            "invalid schema for x: minLength must be a non-negative integer",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"maxLength": "2"}}}, {"x": 5}),
            "invalid schema for x: maxLength must be a non-negative integer",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"pattern": "["}}}, {"x": 5}),
            "invalid schema for x: pattern must be a valid regex",
        )

        # valid shapes accepted, value checks unchanged
        self.assertIsNone(check({"minLength": 0, "maxLength": 1, "pattern": ""}, "x"))
        self.assertEqual(
            check({"type": "string", "minLength": 3}, "ab"),
            "arguments must be at least 3 characters",
        )
        self.assertEqual(
            check({"type": "string", "maxLength": 2}, "abc"),
            "arguments must be at most 2 characters",
        )
        self.assertEqual(
            check({"type": "string", "pattern": "^a+$"}, "bbb"),
            "arguments must match pattern: ^a+$",
        )
        self.assertIsNone(check({"pattern": "^a+$"}, "aaa"))
        self.assertIsNone(check({"minLength": 5}, 1))

        # fixed order: format shape before string keyword shapes; minLength, maxLength, pattern
        self.assertEqual(
            check({"format": 1, "minLength": -1}, "x"),
            "invalid schema for arguments: format must be a string",
        )
        self.assertEqual(
            check({"format": "bogus", "maxLength": -1}, "x"),
            "invalid schema for arguments: unknown format: bogus",
        )
        self.assertEqual(
            check({"minLength": -1, "maxLength": -1, "pattern": 5}, "x"),
            "invalid schema for arguments: minLength must be a non-negative integer",
        )
        self.assertEqual(
            check({"maxLength": -1, "pattern": 5}, "x"),
            "invalid schema for arguments: maxLength must be a non-negative integer",
        )
        self.assertEqual(
            check({"pattern": 5, "allOf": [{"type": "bogus"}], "type": "bogus"}, "x"),
            "invalid schema for arguments: pattern must be a string",
        )
        self.assertEqual(
            check({"minLength": -1, "allOf": [{"type": "bogus"}]}, "x"),
            "invalid schema for arguments: minLength must be a non-negative integer",
        )
        # existing precedence unchanged
        self.assertEqual(
            check({"title": 1, "minLength": -1}, "x"),
            "invalid schema for arguments: title must be a string",
        )
        self.assertEqual(
            check({"default": object(), "pattern": 5}, "x"),
            "invalid schema for arguments: default must be a JSON value",
        )
        self.assertIn(
            "invalid schema for arguments: $anchor must be a valid anchor name",
            check({"$anchor": "bad name", "minLength": -1}, "x") or "",
        )
        # string value order remains minLength -> maxLength -> pattern -> format
        self.assertEqual(
            check({"type": "string", "minLength": 5, "pattern": "^a", "format": "email"}, "x"),
            "arguments must be at least 5 characters",
        )
        self.assertEqual(
            check({"type": "string", "maxLength": 1, "pattern": "^a", "format": "email"}, "toolong"),
            "arguments must be at most 1 characters",
        )
        self.assertEqual(
            check({"type": "string", "pattern": "^a", "format": "email"}, "x"),
            "arguments must match pattern: ^a",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s52", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_object_structure_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s52", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # invalid properties shapes: schema-wide, exact fixed messages
        for bad in (5, True, "x", None, [], 1.5):
            for instance in ("x", {"a": "b"}, 5):
                self.assertEqual(
                    check({"properties": bad}, instance),
                    "invalid schema for arguments: properties must be an object",
                    (bad, instance),
                )
        for bad in (5, True, "x", None, [], 1.5):
            for instance in ("x", {"a": "b"}, 5):
                self.assertEqual(
                    check({"properties": {"a": bad}}, instance),
                    "invalid schema for arguments: properties values must be schema objects",
                    (bad, instance),
                )

        # invalid required shapes and duplicates: schema-wide, no exception
        for bad in (5, True, "a", None, {}, ["a", 1], ["a", None], [True]):
            for instance in ("x", {"a": 1}, 5):
                self.assertEqual(
                    check({"required": bad}, instance),
                    "invalid schema for arguments: required must be a list of strings",
                    (bad, instance),
                )
        for instance in ("x", {"a": 1}, 5):
            self.assertEqual(
                check({"required": ["a", "a"]}, instance),
                "invalid schema for arguments: required must not contain duplicate entries",
                instance,
            )

        # valid shapes accepted; existing object instance checks unchanged
        self.assertIsNone(check({"required": []}, "x"))
        self.assertIsNone(check({"required": []}, {"a": 1}))
        self.assertIsNone(check({"required": ["a"]}, {"a": 1}))
        self.assertEqual(
            check({"required": ["a"]}, {"b": 1}),
            "missing required argument: a",
        )
        self.assertIsNone(check({"properties": {"a": {"type": "string"}}}, {"a": "ok"}))
        self.assertEqual(
            check({"properties": {"a": {"type": "string"}}}, {"a": 1}),
            "a must be string",
        )
        self.assertIsNone(check({"properties": {"a": {"type": "string"}}}, "x"))

        # nested label and schema-wide even when instance is not an object
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"required": 5}}}, {"x": {}}),
            "invalid schema for x: required must be a list of strings",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"properties": {"a": 5}}}}, {"x": "not-object"}),
            "invalid schema for x: properties values must be schema objects",
        )

        # fixed order: string keyword shapes -> properties -> required -> allOf
        self.assertEqual(
            check({"pattern": 5, "properties": 5, "required": 5}, "x"),
            "invalid schema for arguments: pattern must be a string",
        )
        self.assertEqual(
            check({"properties": 5, "required": 5}, "x"),
            "invalid schema for arguments: properties must be an object",
        )
        self.assertEqual(
            check({"properties": {"a": 5}, "required": 5}, "x"),
            "invalid schema for arguments: properties values must be schema objects",
        )
        self.assertEqual(
            check({"required": 5, "allOf": [{"type": "bogus"}]}, "x"),
            "invalid schema for arguments: required must be a list of strings",
        )
        # existing precedence unchanged
        self.assertEqual(
            check({"title": 1, "properties": 5}, "x"),
            "invalid schema for arguments: title must be a string",
        )
        self.assertEqual(
            check({"default": object(), "required": 5}, "x"),
            "invalid schema for arguments: default must be a JSON value",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s52", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_string_content_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s53", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        for bad in (5, True, None, [], {}, 1.5):
            for instance in ("x", {"a": "b"}, 5):
                self.assertEqual(
                    check({"contentEncoding": bad}, instance),
                    "invalid schema for arguments: contentEncoding must be a string",
                    (bad, instance),
                )
                self.assertEqual(
                    check({"contentMediaType": bad}, instance),
                    "invalid schema for arguments: contentMediaType must be a string",
                    (bad, instance),
                )

        for bad in (5, True, None, [], "x", 1.5):
            for instance in ("x", {"a": "b"}, 5):
                self.assertEqual(
                    check({"contentSchema": bad}, instance),
                    "invalid schema for arguments: contentSchema must be a schema object",
                    (bad, instance),
                )

        for instance in ("x", {"a": "b"}, 5):
            self.assertIsNone(check({"contentEncoding": "base64"}, instance))
            self.assertIsNone(check({"contentMediaType": "application/json"}, instance))
            self.assertIsNone(check({"contentSchema": {"type": "object"}}, instance))
            self.assertIsNone(check({"contentSchema": {}}, instance))

        self.assertEqual(
            check({"type": "object", "properties": {"x": {"contentEncoding": 5}}}, {"x": "s"}),
            "invalid schema for x: contentEncoding must be a string",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"contentSchema": 5}}}, {"x": "not-object"}),
            "invalid schema for x: contentSchema must be a schema object",
        )

        # fixed order: string keyword shapes -> properties -> required -> contentEncoding -> contentMediaType -> contentSchema -> allOf
        self.assertEqual(
            check({"required": 5, "contentEncoding": 5}, "x"),
            "invalid schema for arguments: required must be a list of strings",
        )
        self.assertEqual(
            check({"contentEncoding": 5, "contentMediaType": 5}, "x"),
            "invalid schema for arguments: contentEncoding must be a string",
        )
        self.assertEqual(
            check({"contentMediaType": 5, "contentSchema": 5}, "x"),
            "invalid schema for arguments: contentMediaType must be a string",
        )
        self.assertEqual(
            check({"contentSchema": 5, "allOf": [{"type": "bogus"}]}, "x"),
            "invalid schema for arguments: contentSchema must be a schema object",
        )
        self.assertEqual(
            check({"title": 1, "contentEncoding": 5}, "x"),
            "invalid schema for arguments: title must be a string",
        )
        self.assertEqual(
            check({"default": object(), "contentMediaType": 5}, "x"),
            "invalid schema for arguments: default must be a JSON value",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s52", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_dialect_identification_and_array_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s54", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        for inst in ("x", [1, 2], {"a": "b"}, 5):
            for bad in (5, True, None, [], {}, 1.5):
                self.assertEqual(check({"$id": bad}, inst), "invalid schema for arguments: $id must be a string", (bad, inst))
                self.assertEqual(check({"$schema": bad}, inst), "invalid schema for arguments: $schema must be a string", (bad, inst))
                self.assertEqual(check({"$dynamicRef": bad}, inst), "invalid schema for arguments: $dynamicRef must be a string", (bad, inst))
                self.assertEqual(check({"$dynamicAnchor": bad}, inst), "invalid schema for arguments: $dynamicAnchor must be a valid anchor name", (bad, inst))
            for bad in (5, True, None, [], 1.5, "x"):
                self.assertEqual(check({"$vocabulary": bad}, inst), "invalid schema for arguments: $vocabulary must be an object", (bad, inst))
            for bad in (5, None, [], {}, 1.5):
                self.assertEqual(check({"$vocabulary": {"https://x": bad}}, inst), "invalid schema for arguments: $vocabulary values must be booleans", (bad, inst))
            for bad in (True, None, [], {}, 1.5, "x", -1):
                self.assertEqual(check({"minItems": bad}, inst), "invalid schema for arguments: minItems must be a non-negative integer", (bad, inst))
                self.assertEqual(check({"maxItems": bad}, inst), "invalid schema for arguments: maxItems must be a non-negative integer", (bad, inst))
            for bad in (5, None, [], {}, 1.5):
                self.assertEqual(check({"uniqueItems": bad}, inst), "invalid schema for arguments: uniqueItems must be a boolean", (bad, inst))

        for inst in ("x", [1, 2], {"a": "b"}, 5):
            self.assertIsNone(check({"$id": "https://example.test/schema"}, inst))
            self.assertIsNone(check({"$schema": "https://json-schema.org/draft/2020-12/schema"}, inst))
            self.assertIsNone(check({"$dynamicRef": "#node"}, inst))
            self.assertIsNone(check({"$dynamicAnchor": "node_1"}, inst))
            self.assertIsNone(check({"$vocabulary": {"https://json-schema.org/draft/2020-12/vocab/core": True}}, inst))
            self.assertIsNone(check({"minItems": 0, "maxItems": 2, "uniqueItems": False}, inst))

        self.assertEqual(
            check({"type": "object", "minItems": "x"}, "x"),
            "invalid schema for arguments: minItems must be a non-negative integer",
        )
        self.assertEqual(
            check({"type": "string", "uniqueItems": 5}, "x"),
            "invalid schema for arguments: uniqueItems must be a boolean",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"$id": 5}}}, {"x": "s"}),
            "invalid schema for x: $id must be a string",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"$dynamicAnchor": "bad name"}}}, {"x": "s"}),
            "invalid schema for x: $dynamicAnchor must be a valid anchor name",
        )
        self.assertEqual(check({"$id": 5, "$schema": 5}, "x"), "invalid schema for arguments: $id must be a string")
        self.assertEqual(check({"$schema": 5, "$dynamicRef": 5}, "x"), "invalid schema for arguments: $schema must be a string")
        self.assertEqual(check({"$dynamicRef": 5, "$dynamicAnchor": 5}, "x"), "invalid schema for arguments: $dynamicRef must be a string")
        self.assertEqual(check({"$dynamicAnchor": "bad name", "$vocabulary": 5}, "x"), "invalid schema for arguments: $dynamicAnchor must be a valid anchor name")
        self.assertEqual(check({"$vocabulary": {"https://x": 5}, "$defs": 5}, "x"), "invalid schema for arguments: $vocabulary values must be booleans")
        self.assertEqual(check({"minItems": 5, "properties": 5}, "x"), "invalid schema for arguments: properties must be an object")
        self.assertEqual(check({"contentSchema": 5, "minItems": 5}, "x"), "invalid schema for arguments: contentSchema must be a schema object")
        self.assertEqual(check({"minItems": "x", "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: minItems must be a non-negative integer")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s53", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_numeric_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s55", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        numeric_keywords = ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum")
        for inst in ("x", [1, 2], {"a": "b"}, 5, True, None):
            for keyword in numeric_keywords:
                for bad in (True, False, None, [], {}, "x", float("nan"), float("inf")):
                    self.assertEqual(
                        check({keyword: bad}, inst),
                        f"invalid schema for arguments: {keyword} must be a number",
                        (keyword, bad, inst),
                    )
            for bad in (True, None, [], {}, "x", 0, -1, float("nan"), float("inf")):
                self.assertEqual(
                    check({"multipleOf": bad}, inst),
                    "invalid schema for arguments: multipleOf must be a positive number",
                    (bad, inst),
                )

        for inst in ("x", [1, 2], {"a": "b"}, 5):
            self.assertIsNone(check({"minimum": -1.5, "maximum": 10, "exclusiveMinimum": 0, "exclusiveMaximum": 10.5, "multipleOf": 0.5}, inst))

        self.assertEqual(check({"minimum": 10}, 5), "arguments must be >= 10")
        self.assertEqual(check({"maximum": 3}, 5), "arguments must be <= 3")
        self.assertEqual(check({"exclusiveMinimum": 5}, 5), "arguments must be > 5")
        self.assertEqual(check({"exclusiveMaximum": 5}, 5), "arguments must be < 5")
        self.assertEqual(check({"multipleOf": 2}, 3), "arguments must be a multiple of 2")
        self.assertIsNone(check({"minimum": 0, "maximum": 10, "multipleOf": 0.5}, 5))

        self.assertEqual(
            check({"type": "object", "properties": {"x": {"minimum": "x"}}}, {"x": "s"}),
            "invalid schema for x: minimum must be a number",
        )
        self.assertEqual(
            check({"type": "number", "minimum": "x"}, "s"),
            "invalid schema for arguments: minimum must be a number",
        )
        self.assertEqual(check({"minimum": "x", "maximum": "x"}, "x"), "invalid schema for arguments: minimum must be a number")
        self.assertEqual(check({"maximum": True, "exclusiveMinimum": None}, "x"), "invalid schema for arguments: maximum must be a number")
        self.assertEqual(check({"exclusiveMinimum": [], "exclusiveMaximum": {}}, "x"), "invalid schema for arguments: exclusiveMinimum must be a number")
        self.assertEqual(check({"exclusiveMaximum": None, "multipleOf": 0}, "x"), "invalid schema for arguments: exclusiveMaximum must be a number")
        self.assertEqual(check({"minimum": "x", "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: minimum must be a number")
        self.assertEqual(check({"properties": 5, "minimum": "x"}, "x"), "invalid schema for arguments: properties must be an object")
        self.assertEqual(check({"uniqueItems": 5, "minimum": "x"}, "x"), "invalid schema for arguments: uniqueItems must be a boolean")
        self.assertEqual(check({"minimum": 5, "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: unknown type: bogus")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s54", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")


    def test_mcp_schema_array_structure_keyword_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s56", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        for inst in ("x", [1, 2], {"a": "b"}, 5, None):
            for bad in (5, True, None, "x", 1.5):
                self.assertEqual(check({"items": bad}, inst), "invalid schema for arguments: items must be a schema object", (bad, inst))
            self.assertEqual(check({"items": []}, inst), "invalid schema for arguments: items tuple must be a non-empty list of schema objects", inst)
            self.assertEqual(check({"items": [{"type": "string"}, "x"]}, inst), "invalid schema for arguments: items tuple must contain schema objects", inst)
            for bad in (5, True, None, {}, "x", 1.5, []):
                self.assertEqual(check({"prefixItems": bad}, inst), "invalid schema for arguments: prefixItems must be a non-empty list of schema objects", (bad, inst))
            for bad in (True, None, [], {}, 1.5, "x", -1):
                self.assertEqual(check({"minContains": bad}, inst), "invalid schema for arguments: minContains must be a non-negative integer", (bad, inst))
                self.assertEqual(check({"maxContains": bad}, inst), "invalid schema for arguments: maxContains must be a non-negative integer", (bad, inst))
            for bad in (5, None, [], 1.5, "x"):
                self.assertEqual(check({"contains": bad}, inst), "invalid schema for arguments: contains must be a schema object", (bad, inst))
                self.assertEqual(check({"additionalItems": bad}, inst), "invalid schema for arguments: additionalItems must be a boolean or schema object", (bad, inst))
                self.assertEqual(check({"unevaluatedItems": bad}, inst), "invalid schema for arguments: unevaluatedItems must be a boolean or schema object", (bad, inst))
            self.assertEqual(
                check({"prefixItems": [{"type": "string"}], "items": [{"type": "integer"}]}, inst),
                "invalid schema for arguments: prefixItems cannot be combined with tuple items",
                inst,
            )
            self.assertEqual(
                check({"contains": {"type": "integer"}, "minContains": 3, "maxContains": 2}, inst),
                "invalid schema for arguments: minContains must not exceed maxContains",
                inst,
            )

        for inst in ("x", ["a", 1], {"a": 1}, 5):
            self.assertIsNone(check({"items": {"type": "integer"}, "prefixItems": [{"type": "string"}]}, inst))
            self.assertIsNone(check({"items": [{"type": "string"}]}, inst))
            self.assertIsNone(check({"contains": {"type": "integer"}, "minContains": 0, "maxContains": 2}, inst))
            self.assertIsNone(check({"additionalItems": False, "unevaluatedItems": True}, inst))

        self.assertEqual(
            check({"type": "object", "properties": {"x": {"items": 5}}}, {"x": "s"}),
            "invalid schema for x: items must be a schema object",
        )
        self.assertEqual(check({"items": 5, "prefixItems": 5}, "x"), "invalid schema for arguments: items must be a schema object")
        self.assertEqual(check({"prefixItems": 5, "contains": 5}, "x"), "invalid schema for arguments: prefixItems must be a non-empty list of schema objects")
        self.assertEqual(check({"contains": 5, "minContains": "x"}, "x"), "invalid schema for arguments: contains must be a schema object")
        self.assertEqual(check({"minContains": "x", "maxContains": "x"}, "x"), "invalid schema for arguments: minContains must be a non-negative integer")
        self.assertEqual(check({"maxContains": "x", "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: maxContains must be a non-negative integer")
        self.assertEqual(check({"uniqueItems": 5, "items": 5}, "x"), "invalid schema for arguments: uniqueItems must be a boolean")
        self.assertEqual(check({"minimum": "x", "items": 5}, "x"), "invalid schema for arguments: minimum must be a number")
        self.assertEqual(check({"items": 5, "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: items must be a schema object")

        self.assertIsNone(check({"items": {"type": "integer"}}, [1, 2]))
        self.assertEqual(check({"items": {"type": "integer"}}, [1, "x"]), "arguments[1] must be integer")
        self.assertEqual(check({"additionalItems": False, "items": [{"type": "string"}]}, ["a", 1]), "arguments must not contain additional items")
        self.assertEqual(check({"contains": {"type": "integer"}, "minContains": 2}, [1, "x"]), "arguments must contain at least 2 matching items")
        self.assertEqual(check({"contains": {"type": "integer"}, "maxContains": 1}, [1, 2]), "arguments must contain at most 1 matching items")
        self.assertEqual(check({"prefixItems": [{"type": "string"}]}, [1]), "arguments[0] must be string")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s55", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")



    def test_mcp_schema_object_structure_keyword_schema_wide_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s57", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        for inst in ("x", [1, 2], {"a": "b"}, 5, None):
            for bad in (5, True, None, [], "x", 1.5):
                self.assertEqual(check({"patternProperties": bad}, inst), "invalid schema for arguments: patternProperties must be an object", (bad, inst))
            for bad_pattern in ("[", "a("):
                self.assertEqual(
                    check({"patternProperties": {bad_pattern: {"type": "string"}}}, inst),
                    "invalid schema for arguments: patternProperties pattern must be a valid regex",
                    (bad_pattern, inst),
                )
            self.assertEqual(
                check({"patternProperties": {1: {"type": "string"}}}, inst),
                "invalid schema for arguments: patternProperties pattern must be a valid regex",
                inst,
            )
            for bad in (5, True, None, [], "x", 1.5):
                self.assertEqual(check({"patternProperties": {"^a": bad}}, inst), "invalid schema for arguments: patternProperties values must be schema objects", (bad, inst))
                self.assertEqual(check({"dependentRequired": bad}, inst), "invalid schema for arguments: dependentRequired must be an object", (bad, inst))
                self.assertEqual(check({"propertyNames": bad}, inst), "invalid schema for arguments: propertyNames must be a schema object", (bad, inst))
                self.assertEqual(check({"dependentSchemas": bad}, inst), "invalid schema for arguments: dependentSchemas must be an object", (bad, inst))
                self.assertEqual(check({"dependentSchemas": {"a": bad}}, inst), "invalid schema for arguments: dependentSchemas values must be schema objects", (bad, inst))
            for bad in (5, None, [], 1.5, "x"):
                self.assertEqual(check({"additionalProperties": bad}, inst), "invalid schema for arguments: additionalProperties must be a boolean or schema object", (bad, inst))
                self.assertEqual(check({"unevaluatedProperties": bad}, inst), "invalid schema for arguments: unevaluatedProperties must be a boolean or schema object", (bad, inst))
            for bad in (True, None, [], {}, 1.5, "x", -1):
                self.assertEqual(check({"minProperties": bad}, inst), "invalid schema for arguments: minProperties must be a non-negative integer", (bad, inst))
                self.assertEqual(check({"maxProperties": bad}, inst), "invalid schema for arguments: maxProperties must be a non-negative integer", (bad, inst))
            for bad in (5, True, None, {}, "x", 1.5, []):
                self.assertEqual(check({"patternRequired": bad}, inst), "invalid schema for arguments: patternRequired must be a non-empty list of regex strings", (bad, inst))
            for bad in ("x", "a"):
                self.assertEqual(check({"dependentRequired": {"a": bad}}, inst), "invalid schema for arguments: dependentRequired values must be lists of strings", (bad, inst))
            for bad in (5, True, None):
                self.assertEqual(check({"dependentRequired": {"a": [bad]}}, inst), "invalid schema for arguments: dependentRequired values must be lists of strings", (bad, inst))
            for bad in (5, True, None):
                self.assertEqual(check({"patternRequired": [bad]}, inst), "invalid schema for arguments: patternRequired values must be regex strings", (bad, inst))
            self.assertEqual(check({"patternRequired": ["["]}, inst), "invalid schema for arguments: patternRequired pattern must be a valid regex", inst)

        for inst in ("x", [1, 2], 5, None):
            self.assertIsNone(check({
                "properties": {"b": {"type": "string"}},
                "patternProperties": {"^a": {"type": "string"}},
                "additionalProperties": False,
                "unevaluatedProperties": True,
                "dependentRequired": {"a": ["b"]},
                "propertyNames": {"minLength": 1},
                "dependentSchemas": {"a": {"required": ["b"]}},
                "minProperties": 0,
                "maxProperties": 3,
                "patternRequired": ["^a"],
            }, inst))
        self.assertIsNone(check({
            "properties": {"b": {"type": "string"}},
            "patternProperties": {"^a": {"type": "string"}},
            "additionalProperties": False,
            "unevaluatedProperties": True,
            "dependentRequired": {"a": ["b"]},
            "propertyNames": {"minLength": 1},
            "dependentSchemas": {"a": {"required": ["b"]}},
            "minProperties": 0,
            "maxProperties": 3,
            "patternRequired": ["^a"],
        }, {"a": "x", "b": "y"}))

        self.assertEqual(
            check({"type": "object", "properties": {"x": {"patternProperties": 5}}}, {"x": "s"}),
            "invalid schema for x: patternProperties must be an object",
        )
        self.assertEqual(check({"patternProperties": 5, "additionalProperties": 5}, "x"), "invalid schema for arguments: patternProperties must be an object")
        self.assertEqual(check({"additionalProperties": 5, "unevaluatedProperties": 5}, "x"), "invalid schema for arguments: additionalProperties must be a boolean or schema object")
        self.assertEqual(check({"unevaluatedProperties": 5, "dependentRequired": 5}, "x"), "invalid schema for arguments: unevaluatedProperties must be a boolean or schema object")
        self.assertEqual(check({"dependentRequired": 5, "propertyNames": 5}, "x"), "invalid schema for arguments: dependentRequired must be an object")
        self.assertEqual(check({"propertyNames": 5, "dependentSchemas": 5}, "x"), "invalid schema for arguments: propertyNames must be a schema object")
        self.assertEqual(check({"dependentSchemas": 5, "minProperties": "x"}, "x"), "invalid schema for arguments: dependentSchemas must be an object")
        self.assertEqual(check({"minProperties": "x", "maxProperties": "x"}, "x"), "invalid schema for arguments: minProperties must be a non-negative integer")
        self.assertEqual(check({"maxProperties": "x", "patternRequired": 5}, "x"), "invalid schema for arguments: maxProperties must be a non-negative integer")
        self.assertEqual(check({"patternRequired": 5, "allOf": [{"type": "bogus"}]}, "x"), "invalid schema for arguments: patternRequired must be a non-empty list of regex strings")
        self.assertEqual(check({"items": 5, "patternProperties": 5}, "x"), "invalid schema for arguments: items must be a schema object")
        self.assertEqual(check({"minimum": "x", "patternProperties": 5}, "x"), "invalid schema for arguments: minimum must be a number")

        self.assertIsNone(check({"patternProperties": {"^a": {"type": "string"}}}, {"abc": "ok"}))
        self.assertEqual(check({"patternProperties": {"^a": {"type": "string"}}}, {"abc": 1}), "abc must be string")
        self.assertEqual(check({"additionalProperties": False}, {"x": 1}), "unknown argument: x")
        self.assertEqual(check({"dependentRequired": {"a": ["b"]}}, {"a": 1}), "missing dependent required argument: b")
        self.assertEqual(check({"propertyNames": {"minLength": 2}}, {"a": 1}), "property name 'a' must be at least 2 characters")
        self.assertEqual(check({"dependentSchemas": {"a": {"required": ["b"]}}}, {"a": 1}), "missing required argument: b")
        self.assertEqual(check({"minProperties": 2}, {"a": 1}), "arguments must have at least 2 properties")
        self.assertEqual(check({"maxProperties": 1}, {"a": 1, "b": 2}), "arguments must have at most 1 properties")
        self.assertEqual(check({"patternRequired": ["^a"]}, {"b": 1}), "arguments must contain a property matching pattern: ^a")
        self.assertEqual(check({"unevaluatedProperties": False}, {"x": 1}), "unknown argument: x")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s56", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_combinator_keyword_schema_wide_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s58", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # anyOf/oneOf bad subschema elements are reported even when a valid sibling matches
        for inst in ("x", [1, 2], {"a": "b"}, 5, None):
            for bad in (5, True, None, {}, "x", 1.5):
                self.assertEqual(check({"allOf": bad}, inst), "invalid schema for arguments: allOf must be a list", (bad, inst))
                self.assertEqual(check({"anyOf": bad}, inst), "invalid schema for arguments: anyOf must be a non-empty list", (bad, inst))
                self.assertEqual(check({"oneOf": bad}, inst), "invalid schema for arguments: oneOf must be a non-empty list", (bad, inst))
            for bad in (5, True, None, [], "x", 1.5):
                self.assertEqual(check({"not": bad}, inst), "invalid schema for arguments: not must be a schema object", (bad, inst))
                self.assertEqual(check({"if": bad}, inst), "invalid schema for arguments: if must be a schema object", (bad, inst))
                self.assertEqual(check({"then": bad}, inst), "invalid schema for arguments: then must be a schema object", (bad, inst))
                self.assertEqual(check({"else": bad}, inst), "invalid schema for arguments: else must be a schema object", (bad, inst))
                for keyword in ("allOf", "anyOf", "oneOf"):
                    self.assertEqual(
                        check({keyword: [bad]}, inst),
                        f"invalid schema for arguments: {keyword} values must be schema objects",
                        (keyword, bad, inst),
                    )
            self.assertEqual(check({"anyOf": []}, inst), "invalid schema for arguments: anyOf must be a non-empty list")
            self.assertEqual(check({"oneOf": []}, inst), "invalid schema for arguments: oneOf must be a non-empty list")
            self.assertEqual(
                check({"anyOf": [{"type": "string"}, 5]}, inst),
                "invalid schema for arguments: anyOf values must be schema objects",
                inst,
            )
            self.assertEqual(
                check({"oneOf": [{"type": "string"}, 5]}, inst),
                "invalid schema for arguments: oneOf values must be schema objects",
                inst,
            )
            self.assertEqual(
                check({"allOf": [{"type": "string"}, None]}, inst),
                "invalid schema for arguments: allOf values must be schema objects",
                inst,
            )

        # fixed keyword order: allOf -> anyOf -> oneOf -> not -> if -> then -> else
        self.assertEqual(check({"allOf": 5, "anyOf": 5}, "x"), "invalid schema for arguments: allOf must be a list")
        self.assertEqual(check({"anyOf": 5, "oneOf": 5}, "x"), "invalid schema for arguments: anyOf must be a non-empty list")
        self.assertEqual(check({"oneOf": 5, "not": 5}, "x"), "invalid schema for arguments: oneOf must be a non-empty list")
        self.assertEqual(check({"not": 5, "if": 5}, "x"), "invalid schema for arguments: not must be a schema object")
        self.assertEqual(check({"if": 5, "then": 5}, "x"), "invalid schema for arguments: if must be a schema object")
        self.assertEqual(check({"then": 5, "else": 5}, "x"), "invalid schema for arguments: then must be a schema object")
        self.assertEqual(check({"else": 5, "type": "integer"}, "x"), "invalid schema for arguments: else must be a schema object")
        self.assertEqual(check({"anyOf": [{"type": "string"}, 5], "oneOf": 5}, "x"), "invalid schema for arguments: anyOf values must be schema objects")
        self.assertEqual(check({"oneOf": [{"type": "string"}, 5], "not": 5}, "x"), "invalid schema for arguments: oneOf values must be schema objects")
        self.assertEqual(check({"oneOf": [{"type": "string"}, {"type": "integer"}], "else": 5}, "x"), "invalid schema for arguments: else must be a schema object")

        # nested labels and valid shapes
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"anyOf": [{"type": "string"}, 5]}}}, {"x": "s"}),
            "invalid schema for x: anyOf values must be schema objects",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"oneOf": []}}}, {"x": "s"}),
            "invalid schema for x: oneOf must be a non-empty list",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"if": 5}}}, {"x": "s"}),
            "invalid schema for x: if must be a schema object",
        )
        for inst in ("x", [1, 2], {"a": "b"}, 5, None):
            self.assertIsNone(check({"allOf": []}, inst))
            self.assertIsNone(check({"allOf": [{"type": "string"}]}, "x"))
            self.assertIsNone(check({"anyOf": [{"type": "string"}, {"type": "integer"}]}, "x"))
            self.assertIsNone(check({"oneOf": [{"type": "string"}, {"type": "integer"}]}, "x"))
            self.assertIsNone(check({"not": {"type": "integer"}}, "x"))
            self.assertIsNone(check({"if": {"type": "string"}, "then": {"minLength": 1}, "else": {"type": "integer"}}, "x"))

        # runtime regression: value errors and schema error passthrough unchanged
        self.assertEqual(check({"allOf": [{"type": "string"}]}, 5), "arguments must be string")
        self.assertEqual(check({"anyOf": [{"type": "string"}, {"type": "integer"}]}, 1.5), "arguments must match at least one anyOf schema")
        self.assertEqual(check({"oneOf": [{"type": "string"}, {"minLength": 1}]}, "x"), "arguments must match exactly one oneOf schema")
        self.assertEqual(check({"not": {"type": "string"}}, "x"), "arguments must not match the not schema")
        self.assertEqual(check({"if": {"type": "string"}, "then": {"minLength": 2}}, "x"), "arguments must be at least 2 characters")
        self.assertEqual(check({"if": {"type": "integer"}, "else": {"type": "integer"}}, "x"), "arguments must be integer")
        self.assertEqual(check({"not": {"$ref": "https://example.com/schema.json"}}, "x"), "unsupported schema reference: https://example.com/schema.json")
        self.assertEqual(check({"if": {"$ref": "https://example.com/schema.json"}}, "x"), "unsupported schema reference: https://example.com/schema.json")

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s57", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

    def test_mcp_schema_nested_subschema_shape_validation(self):
        import importlib.util

        spec = importlib.util.spec_from_file_location("spatialai_mcp_server_s59", AGENT_DIR / "mcp" / "server.py")
        server_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(server_mod)
        validate = server_mod._validate_tool_arguments

        def check(schema, arguments):
            return validate({"name": "fixture", "inputSchema": schema}, arguments)

        # node-shape helpers remain defensive for hidden non-object / non-string $ref entries
        self.assertEqual(
            check({"properties": {"unused": {"$ref": 5}}}, {}),
            "invalid schema for unused: $ref must be a string",
        )
        self.assertEqual(
            server_mod._validate_schema_node_shape("unused", 5),
            "invalid schema for unused: schema must be an object",
        )

        # hidden nested keyword shapes are reported even when no argument reaches them
        self.assertEqual(
            check({"type": "object", "properties": {"unused": {"allOf": 5}}}, {}),
            "invalid schema for unused: allOf must be a list",
        )
        self.assertEqual(
            check({"type": "object", "properties": {"unused": {"items": {"anyOf": []}}}}, {}),
            "invalid schema for unused[]: anyOf must be a non-empty list",
        )
        self.assertEqual(
            check({"$defs": {"bad": {"patternProperties": {"[": {}}}}, "type": "object"}, {}),
            "invalid schema for bad: patternProperties pattern must be a valid regex",
        )
        self.assertEqual(
            check({"definitions": {"d": {"title": 5}}, "type": "object"}, {}),
            "invalid schema for d: title must be a string",
        )
        self.assertEqual(
            check({"patternProperties": {"^x$": {"required": ["a", "a"]}}}, {}),
            "invalid schema for ^x$: required must not contain duplicate entries",
        )
        self.assertEqual(
            check({"dependentSchemas": {"flag": {"oneOf": []}}}, {}),
            "invalid schema for flag: oneOf must be a non-empty list",
        )
        self.assertEqual(
            check({"additionalProperties": {"not": 5}}, {}),
            "invalid schema for arguments.additionalProperties: not must be a schema object",
        )
        self.assertEqual(
            check({"propertyNames": {"type": "bogus"}}, {}),
            "invalid schema for arguments.propertyNames: unknown type: bogus",
        )
        self.assertEqual(
            check({"prefixItems": [{"allOf": 5}]}, []),
            "invalid schema for arguments[0]: allOf must be a list",
        )
        self.assertEqual(
            check({"items": [{"anyOf": []}]}, []),
            "invalid schema for arguments[0]: anyOf must be a non-empty list",
        )
        self.assertEqual(
            check({"items": [{}], "additionalItems": {"if": 5}}, []),
            "invalid schema for arguments.additionalItems: if must be a schema object",
        )
        self.assertEqual(
            check({"unevaluatedItems": {"then": 5}}, []),
            "invalid schema for arguments.unevaluatedItems: then must be a schema object",
        )
        self.assertEqual(
            check({"properties": {"unused": {"contains": {"oneOf": 5}}}}, {}),
            "invalid schema for unused.contains: oneOf must be a non-empty list",
        )
        self.assertEqual(
            check({"contentSchema": {"minimum": True}}, {}),
            "invalid schema for arguments.contentSchema: minimum must be a number",
        )
        self.assertEqual(
            check({"properties": {"unused": {"allOf": [{"anyOf": [{"type": "bogus"}]}]}}}, {}),
            "invalid schema for unused.allOf[0].anyOf[0]: unknown type: bogus",
        )
        self.assertEqual(
            check({"not": {"type": "integer", "properties": {"x": {"required": "a"}}}}, {}),
            "invalid schema for x: required must be a list of strings",
        )
        self.assertEqual(
            check({"properties": {"unused": {"if": {"type": "integer", "then": 5}}}}, {}),
            "invalid schema for unused.if: then must be a schema object",
        )

        # fixed traversal order: $defs -> definitions -> properties -> patternProperties ->
        # dependentSchemas -> additionalProperties -> ... -> allOf -> anyOf -> oneOf -> not -> if -> then -> else
        self.assertEqual(
            check({"$defs": {"a": {"allOf": 5}}, "properties": {"b": {"title": 5}}}, {}),
            "invalid schema for a: allOf must be a list",
        )
        self.assertEqual(
            check({"definitions": {"d": {"title": 5}}, "$defs": {"a": {"title": 5}}}, {}),
            "invalid schema for a: title must be a string",
        )
        self.assertEqual(
            check({"properties": {"b": {"title": 5}}, "patternProperties": {"^x$": {"title": 5}}}, {}),
            "invalid schema for b: title must be a string",
        )
        self.assertEqual(
            check({"patternProperties": {"^x$": {"title": 5}}, "dependentSchemas": {"flag": {"title": 5}}}, {}),
            "invalid schema for ^x$: title must be a string",
        )
        self.assertEqual(
            check({"properties": {"unused": {"not": {"title": 5}, "allOf": [{"title": 5}]}}}, {}),
            "invalid schema for unused.allOf[0]: title must be a string",
        )

        # valid nested schemas still pass and value errors remain labelled as before
        self.assertIsNone(
            check({"type": "object", "properties": {"unused": {"allOf": [{"type": "string"}]}}}, {})
        )
        self.assertEqual(
            check({"type": "object", "properties": {"x": {"type": "integer"}}}, {"x": "s"}),
            "x must be integer",
        )
        self.assertEqual(
            check({"required": ["x"], "properties": {"x": {"type": "integer"}}}, {}),
            "missing required argument: x",
        )

        tools = {tool["name"]: tool for tool in server_mod.TOOLS}
        description = tools["run_doc_audit"]["description"]
        self.assertIn(".csiv/s59/doc_audit.py", description)
        self.assertNotIn("s58", description.lower())
        self.assertEqual(server_mod.SERVER_VERSION, "1.32.0")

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
            "check_rag_index",
            "get_benchmark_summary",
            "get_rag_eval_summary",
        ]


if __name__ == "__main__":
    unittest.main()