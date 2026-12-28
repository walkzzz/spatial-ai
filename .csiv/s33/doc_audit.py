#!/usr/bin/env python3
"""S33 documentation / MCP schema constraint / CI configuration audit.

Deterministic, stdlib-only. Exits 0 and prints `S33 DOC AUDIT OK` when all S33
documentation, Agent manifest, MCP schema string constraints, tests, Skills/
Rules/KB files and CI job definitions match the S33 specification.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []
check_count = 0


def check(cond: bool, msg: str) -> None:
    global check_count
    check_count += 1
    if not cond:
        errors.append(msg)


def read(rel: str) -> str:
    path = ROOT / rel
    check(path.is_file(), f"missing required file: {rel}")
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def contains(rel: str, tokens: list[str]) -> str:
    text = read(rel)
    for token in tokens:
        check(token in text, f"{rel}: missing token: {token!r}")
    return text


# 1. Required Agent / S33 files
for rel in [
    "agent/README.md",
    "agent/manifest.json",
    "agent/benchmark_summary.py",
    "agent/benchmark-summary.json",
    "agent/mcp/server.py",
    "agent/rag/rag.py",
    "agent/rag/config.json",
    "agent/rag/index.json",
    "agent/rag/embeddings/__init__.py",
    "agent/rag/embeddings/none.py",
    "agent/rag/embeddings/hashed_ngram.py",
    "agent/rag/tests/test_rag.py",
    "agent/tests/test_agent_delivery.py",
    "agent/tests/test_benchmark_summary.py",
    "agent/tests/run_agent_delivery_tests.sh",
    "agent/skills/spatial-ai/SKILL.md",
    "agent/skills/spatial-ai-gis/SKILL.md",
    "agent/skills/spatial-ai-release/SKILL.md",
    "agent/rules/README.md",
    "agent/rules/rules.json",
    "agent/knowledge/manifest.json",
    "AGENTS.md",
    ".cursor/rules/spatial-ai.mdc",
    ".github/workflows/ci.yml",
    ".csiv/s33/规格卡.md",
    ".csiv/s33/任务卡.md",
    ".csiv/s33/验证矩阵.md",
    ".csiv/s33/doc_audit.py",
    ".csiv/s33/negative_proof.py",
    ".csiv/s33/verify.sh",
    "docs/s33-mcp-schema-combinator-validation-report.md",
    "docs/design-development-process-overview.md",
    "docs/roadmap.md",
    "docs/sprints.md",
    "docs/README.zh-CN.md",
    "README.md",
    "CHANGELOG.md",
]:
    check((ROOT / rel).is_file(), f"missing required file: {rel}")

# 2. Manifest assertions
try:
    manifest = json.loads((ROOT / "agent/manifest.json").read_text(encoding="utf-8"))
except Exception as exc:  # pragma: no cover - defensive
    manifest = {}
    errors.append(f"agent/manifest.json: invalid JSON: {exc}")

check(manifest.get("task_id") == "S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "manifest: task_id must be S33-MCP-SCHEMA-COMBINATOR-VALIDATION")
check(manifest.get("version") == "1.7.0", "manifest: version must be 1.7.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.7.0", "manifest: mcp.server_version must be 1.7.0")
tools = mcp.get("tools") or []
check(len(tools) == 12, f"manifest: expected 12 tools, got {len(tools)}")
for tool in [
    "search_knowledge", "get_document", "list_modules", "get_project_status",
    "list_skills", "get_skill", "git_status", "run_project_check",
    "get_value_ledger", "run_doc_audit", "check_rag_index", "get_benchmark_summary",
]:
    check(tool in tools, f"manifest: missing tool {tool}")
resources = mcp.get("resources") or []
check(len(resources) == 10, f"manifest: expected 10 resource patterns, got {len(resources)}")
for res in [
    "spatialai://knowledge/<file>", "spatialai://knowledge/manifest.json",
    "spatialai://skill/<name>", "spatialai://rules/README.md",
    "spatialai://rules/rules.json", "spatialai://ledger/value-ledger.json",
    "spatialai://agent/manifest.json", "spatialai://agent/README.md",
    "spatialai://rag/config.json", "spatialai://benchmarks/summary.json",
]:
    check(res in resources, f"manifest: missing resource {res}")
check(mcp.get("prompts") == ["project-onboarding", "gis-change-checklist"], "manifest: prompts must remain the 2 declared prompts")
validation = manifest.get("validation") or {}
check(validation.get("benchmark_summary_check") == "python agent/benchmark_summary.py check", "manifest: validation.benchmark_summary_check mismatch")
check(validation.get("rag_check") == "python agent/rag/rag.py check", "manifest: validation.rag_check mismatch")
check(validation.get("rag_embedding_info") == "python agent/rag/rag.py embedding-info", "manifest: validation.rag_embedding_info mismatch")
check(validation.get("doc_audit") == "python .csiv/s33/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s33/doc_audit.py")
rag_manifest = manifest.get("rag") or {}
check(rag_manifest.get("engine") == "offline-bm25+optional-hybrid-embedding", "manifest: rag.engine mismatch")
embedding_manifest = rag_manifest.get("embedding") or {}
check(embedding_manifest.get("default") == "none", "manifest: rag.embedding.default must be none")
check(embedding_manifest.get("enabled_by_default") is False, "manifest: rag.embedding.enabled_by_default must be false")
check("hashed_ngram" in (embedding_manifest.get("backends") or []), "manifest: rag.embedding.backends must include hashed_ngram")
check(embedding_manifest.get("index_version") == 2, "manifest: rag.embedding.index_version must be 2")
for key, rel in (manifest.get("entrypoints") or {}).items():
    check((ROOT / rel).is_file(), f"manifest entrypoint {key} -> {rel} does not exist")

# 3. RAG config / index assertions
try:
    rag_config = json.loads((ROOT / "agent/rag/config.json").read_text(encoding="utf-8"))
except Exception as exc:
    rag_config = {}
    errors.append(f"agent/rag/config.json: invalid JSON: {exc}")
embedding = rag_config.get("embedding") or {}
check(embedding.get("enabled") is False, "rag config: embedding.enabled must be false by default")
check(embedding.get("backend") == "none", "rag config: embedding.backend must be none by default")
check(embedding.get("weight") == 0.5, "rag config: embedding.weight must be 0.5")
check(embedding.get("min_similarity") == 0.15, "rag config: embedding.min_similarity must be 0.15")
check(embedding.get("dimensions") == 256, "rag config: embedding.dimensions must be 256")
check(embedding.get("ngram_min") == 3 and embedding.get("ngram_max") == 4, "rag config: ngram range must be 3..4")
check(embedding.get("include_tokens") is True, "rag config: embedding.include_tokens must be true")
try:
    saved_index = json.loads((ROOT / "agent/rag/index.json").read_text(encoding="utf-8"))
except Exception as exc:
    saved_index = {}
    errors.append(f"agent/rag/index.json: invalid JSON: {exc}")
check(saved_index.get("version") == 2, "rag index: version must be 2")
check((saved_index.get("config") or {}).get("embedding") == embedding, "rag index: saved config.embedding must match config.json")
check(isinstance(saved_index.get("chunks"), list) and len(saved_index.get("chunks") or []) > 0, "rag index: chunks must be non-empty")

# 4. Implementation tokens
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.7.0"',
    "def _schema_type_ok",
    "def _validate_tool_arguments",
    '"minLength": 1', '"maxLength": 2000', '"pattern": "\\\\S"',
    '"pattern": "^[a-z0-9][a-z0-9-]*$"',
    '"minLength" in spec', '"maxLength" in spec',
    "must be at least {spec['minLength']} characters",
    "must be at most {spec['maxLength']} characters",
    "must match pattern: {pattern}",
    "re.search(pattern, value)",
    "def _resolve_local_ref",
    "def _validate_value_against_schema",
    'if "$ref" in spec',
    'if "allOf" in spec',
    'if "anyOf" in spec',
    "unsupported schema reference:",
    "unresolved schema reference:",
    "schema reference cycle:",
    "allOf must be a list",
    "anyOf must be a non-empty list",
    ".csiv\" / \"s33\" / \"doc_audit.py\"",
    "get_benchmark_summary",
])
server_text = read("agent/mcp/server.py")
check(
    "Run the fixed S33 documentation/manifest audit script (.csiv/s33/doc_audit.py)" in server_text,
    "agent/mcp/server.py: run_doc_audit description must point to .csiv/s33/doc_audit.py",
)
check(
    "S31 documentation/manifest audit script" not in server_text,
    "agent/mcp/server.py: stale S31 run_doc_audit description drift must be removed",
)
contains("agent/rag/rag.py", [
    "INDEX_VERSION = 2", "def validate_rag_config", "def validate_index_payload",
    "RAG ERROR", "embedding_score",
])
contains("agent/tests/test_agent_delivery.py", [
    "def test_mcp_schema_combinator_validation",
    "def test_mcp_schema_constraint_extension",
    "def test_mcp_boundary_validation_hardening",
    "S33-MCP-SCHEMA-COMBINATOR-VALIDATION",
    "1.7.0",
    "query must be at least 1 characters",
    "query must be at most 2000 characters",
    "query must match pattern",
    "unsupported schema reference",
    "unresolved schema reference",
    "schema reference cycle",
    "allOf must be a list",
    "anyOf must be a non-empty list",
    ".csiv/s33/doc_audit.py",
])
contains("agent/rag/tests/test_rag.py", [
    "def test_rag_config_structure_validation",
    "def test_rag_index_payload_validation_and_cli",
])
contains(".csiv/s33/negative_proof.py", [
    "Twenty-one classes", "mcp_schema_min_length", "mcp_schema_max_length",
    "mcp_schema_pattern", "mcp_schema_allof", "mcp_schema_anyof", "mcp_schema_ref",
    "mcp_tool_schema_violation", "rag_malformed_index_payload", "NEGATIVE_PROOF_OVERALL",
])

# 5. Skills front matter and Rules/KB integrity
for rel in [
    "agent/skills/spatial-ai/SKILL.md",
    "agent/skills/spatial-ai-gis/SKILL.md",
    "agent/skills/spatial-ai-release/SKILL.md",
]:
    text = read(rel)
    check(text.startswith("---\n"), f"{rel}: missing YAML front matter")
    head = text.split("---", 2)[1] if text.count("---") >= 2 else ""
    check("name:" in head and "description:" in head, f"{rel}: front matter missing name/description")

rules_json = read("agent/rules/rules.json")
check("R12" in rules_json and "R12" in read("agent/rules/README.md"), "rules: R12 missing from rules catalog")
try:
    kb = json.loads((ROOT / "agent/knowledge/manifest.json").read_text(encoding="utf-8"))
    docs = kb.get("documents") or []
    check(len(docs) == 6, f"knowledge manifest: expected 6 documents, got {len(docs)}")
    for item in docs:
        rel = "agent/knowledge/" + item.get("file", "")
        check((ROOT / rel).is_file(), f"knowledge manifest references missing file: {rel}")
except Exception as exc:
    errors.append(f"agent/knowledge/manifest.json: invalid JSON: {exc}")
for rel in [
    "agent/knowledge/03-build-test-and-ci.md",
    "agent/knowledge/05-csiv-workflow-and-gates.md",
    "agent/knowledge/06-agent-tooling-and-mcp.md",
]:
    contains(rel, ["S33", "minLength", "pattern"])
contains("agent/knowledge/06-agent-tooling-and-mcp.md", [
    "19 项", "20 项", "21 类", ".csiv/s33/doc_audit.py", "hashed_ngram",
])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S33", ".csiv/s33/doc_audit.py"])

# 6. Docs assertions
contains("docs/s33-mcp-schema-combinator-validation-report.md", [
    "S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "1.7.0", "$ref", "allOf", "anyOf",
    "unsupported schema reference", "schema reference cycle",
    "minLength", "maxLength", "pattern",
    "19 项", "20 项", "21 类",
    "test_mcp_schema_combinator_validation",
    "NEGATIVE_PROOF_OVERALL=0", "S33 DOC AUDIT OK", "12 个 job 定义", "13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S33", "### 4.35 S33", "13/13", "13 个运行 job",
    "s33-mcp-schema-combinator-validation-report.md", "S33-MCP-SCHEMA-COMBINATOR-VALIDATION",
    "19 项", "20 项", "21 类",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.35 S33") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.35 S33 must precede §5")
contains("docs/roadmap.md", ["S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "S1–S33", "1.7.0", "21 类"])
contains("docs/sprints.md", ["S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "### S33（2026-12-28", "1.7.0", "21 类"])
contains("README.md", ["S33", "s33-mcp-schema-combinator-validation-report.md", "1.7.0", "S0–S33"])
contains("docs/README.zh-CN.md", ["s33-mcp-schema-combinator-validation-report.md", "1.7.0", "S0–S33"])
contains("CHANGELOG.md", ["S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "1.7.0", "21 类"])
contains("agent/README.md", [
    "S33", "1.7.0", "19 项", "20 项", "21 类", "minLength",
    ".csiv/s33/doc_audit.py",
])
contains("AGENTS.md", [".csiv/s33/doc_audit.py", "agent/rag/rag.py embedding-info", "S33"])
contains(".cursor/rules/spatial-ai.mdc", ["S33", ".csiv/s33/doc_audit.py", "embedding-info"])

# 7. CI YAML job structure (stdlib-only parser, no PyYAML dependency)
ci = read(".github/workflows/ci.yml")
lines = ci.splitlines()
jobs_start = None
for idx, line in enumerate(lines):
    if line.strip() == "jobs:" and not line.startswith(" "):
        jobs_start = idx
        break
check(jobs_start is not None, "CI: missing top-level jobs:")
jobs: dict[str, list[str]] = {}
current = None
if jobs_start is not None:
    for line in lines[jobs_start + 1:]:
        if line and not line.startswith(" "):
            break
        m = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
        if m:
            current = m.group(1)
            jobs[current] = []
        elif current is not None:
            jobs[current].append(line)
check(len(jobs) == 12, f"CI: expected 12 job definitions, got {len(jobs)}: {sorted(jobs)}")
matrix_includes = len(re.findall(r"^\s+- os:", "\n".join(jobs.get("build-and-test", [])), re.M)) if "build-and-test" in jobs else 0
runtime_jobs = len(jobs) - 1 + max(matrix_includes, 1) if "build-and-test" in jobs else len(jobs)
check(runtime_jobs == 13, f"CI: expected 13 runtime jobs after matrix expansion, got {runtime_jobs}")
ad = "\n".join(jobs.get("agent-delivery", []))
for cmd in [
    "python agent/rag/rag.py build --out /tmp/rag-index.json",
    "python agent/rag/rag.py check",
    "python agent/rag/rag.py embedding-info",
    "python agent/benchmark_summary.py check",
    "python agent/tests/test_agent_delivery.py -v",
    "python agent/tests/test_benchmark_summary.py -v",
    "python agent/rag/tests/test_rag.py -v",
    "python .csiv/s33/doc_audit.py",
    "actions/setup-python",
]:
    check(cmd in ad, f"CI agent-delivery: missing {cmd!r}")
fmt = "\n".join(jobs.get("format", []))
check("clang-format" in fmt, "CI format: missing clang-format")
for forbidden in ["setup-python", "test_agent_delivery", "rag.py", "doc_audit", "benchmark_summary"]:
    check(forbidden not in fmt, f"CI format: must not run {forbidden!r}")

if errors:
    for err in errors:
        print(f"FAIL: {err}")
    print(f"DOC AUDIT FAILED: {len(errors)} error(s)")
    sys.exit(1)

print(f"S33 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")