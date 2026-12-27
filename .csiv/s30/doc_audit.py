#!/usr/bin/env python3
"""S30 documentation / Agent RAG embedding plugin / CI configuration audit.

Deterministic, stdlib-only. Exits 0 and prints `S30 DOC AUDIT OK` when all S30
documentation, Agent manifest, RAG embedding plugin, tests, Skills/Rules/KB
files and CI job definitions match the S30 specification.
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


# 1. Required Agent / S30 files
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
    ".csiv/s30/规格卡.md",
    ".csiv/s30/任务卡.md",
    ".csiv/s30/验证矩阵.md",
    ".csiv/s30/doc_audit.py",
    ".csiv/s30/negative_proof.py",
    ".csiv/s30/verify.sh",
    "docs/s30-agent-rag-embedding-plugin-report.md",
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

check(manifest.get("task_id") == "S30-AGENT-RAG-EMBEDDING-PLUGIN", "manifest: task_id must be S30-AGENT-RAG-EMBEDDING-PLUGIN")
check(manifest.get("version") == "1.4.0", "manifest: version must be 1.4.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.4.0", "manifest: mcp.server_version must be 1.4.0")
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
validation = manifest.get("validation") or {}
check(validation.get("benchmark_summary_check") == "python agent/benchmark_summary.py check", "manifest: validation.benchmark_summary_check mismatch")
check(validation.get("rag_check") == "python agent/rag/rag.py check", "manifest: validation.rag_check mismatch")
check(validation.get("rag_embedding_info") == "python agent/rag/rag.py embedding-info", "manifest: validation.rag_embedding_info mismatch")
check(validation.get("doc_audit") == "python .csiv/s30/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s30/doc_audit.py")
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
contains("agent/rag/embeddings/__init__.py", [
    "BACKEND_NAME_RE", "def list_embedding_backends", "def get_embedding_backend",
    "unknown embedding backend", "invalid embedding backend name",
])
contains("agent/rag/embeddings/none.py", [
    "NAME = \"none\"", "class NoneEmbeddingBackend", "def build",
])
contains("agent/rag/embeddings/hashed_ngram.py", [
    "hashlib.blake2b", "class HashedNgramEmbeddingBackend", "feature-hash",
    "not a learned semantic model", "def embed", "def cosine",
    "embedding.dimensions", "embedding.ngram_min", "embedding.include_tokens",
])
contains("agent/rag/rag.py", [
    "INDEX_VERSION = 2", "def build_embedding_runtime", "def embedding_info",
    "embedding-info", "RAG ERROR", "invalid RAG config", "embedding_score",
    "embedding.backend must not be none", "embedding.weight must be a number",
    "embedding.min_similarity must be a number", "def search", "embedding",
])
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.4.0"', "optional embedding backend", "embedding_score",
    '.csiv" / "s30" / "doc_audit.py"', "get_benchmark_summary",
])
contains("agent/rag/tests/test_rag.py", [
    "def test_embedding_registry_and_unknown_backend",
    "def test_hashed_ngram_deterministic_normalized_and_similar",
    "def test_hybrid_embedding_recalls_typo_query",
    "def test_embedding_disabled_keeps_bm25_ranking",
    "def test_embedding_weight_and_min_similarity",
    "def test_embedding_config_validation_and_cli_info",
    "def test_embedding_config_drift_detected_by_check",
])
contains("agent/tests/test_agent_delivery.py", [
    "def test_rag_embedding_default_and_manifest",
    "S30-AGENT-RAG-EMBEDDING-PLUGIN",
    "get_benchmark_summary",
    "hashed_ngram",
])
contains(".csiv/s30/negative_proof.py", [
    "Nine classes", "missing_skill_frontmatter", "embedding_unknown_backend",
    "rag_embedding_config_drift", "NEGATIVE_PROOF_OVERALL",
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
    contains(rel, ["S30", "embedding"])
contains("agent/knowledge/06-agent-tooling-and-mcp.md", [
    "hashed_ngram", "embedding-info", "embedding_score", "embeddings/",
])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S30", "embedding-info"])

# 6. Docs assertions
contains("docs/s30-agent-rag-embedding-plugin-report.md", [
    "S30-AGENT-RAG-EMBEDDING-PLUGIN", "agent/rag/embeddings/", "hashed_ngram",
    "embedding-info", "INDEX_VERSION=2", "16 项", "18 项", "9 类",
    "NEGATIVE_PROOF_OVERALL=0", "S30 DOC AUDIT OK", "12 个 job 定义", "13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S30", "### 4.32 S30", "13/13", "13 个运行 job",
    "s30-agent-rag-embedding-plugin-report.md", "S30-AGENT-RAG-EMBEDDING-PLUGIN",
    "hashed_ngram",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.32 S30") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.32 S30 must precede §5")
contains("docs/roadmap.md", ["S30-AGENT-RAG-EMBEDDING-PLUGIN", "S1–S30", "hashed_ngram", "embedding-info"])
contains("docs/sprints.md", ["S30-AGENT-RAG-EMBEDDING-PLUGIN", "### S30（2026-12-27", "hashed_ngram", "embedding-info"])
contains("README.md", ["S30", "s30-agent-rag-embedding-plugin-report.md", "hashed_ngram", "S0–S30"])
contains("docs/README.zh-CN.md", ["s30-agent-rag-embedding-plugin-report.md", "hashed_ngram", "S0–S30"])
contains("CHANGELOG.md", ["S30-AGENT-RAG-EMBEDDING-PLUGIN", "hashed_ngram"])
contains("agent/README.md", ["S30", "hashed_ngram", "embedding-info", "16 项", "18 项", "9 类", "embedding_score"])
contains("AGENTS.md", [".csiv/s30/doc_audit.py", "agent/rag/rag.py embedding-info", "agent/rag/embeddings/"])
contains(".cursor/rules/spatial-ai.mdc", ["S30", ".csiv/s30/doc_audit.py", "embedding-info"])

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
    "python .csiv/s30/doc_audit.py",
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

print(f"S30 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")