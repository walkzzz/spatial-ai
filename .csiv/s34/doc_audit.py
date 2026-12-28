#!/usr/bin/env python3
"""S34 documentation / RAG retrieval eval gate / CI configuration audit.

Deterministic, stdlib-only. Exits 0 and prints `S34 DOC AUDIT OK` when all S34
ADR/dataset/eval CLI/tests/negative proof/Agent manifest/documentation/Skills/
Rules/KB and CI job definitions match the S34 specification.
"""
from __future__ import annotations

import json
import math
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


# 1. Required Agent / S34 files
for rel in [
    "agent/README.md",
    "agent/manifest.json",
    "agent/benchmark_summary.py",
    "agent/benchmark-summary.json",
    "agent/mcp/server.py",
    "agent/rag/rag.py",
    "agent/rag/config.json",
    "agent/rag/index.json",
    "agent/rag/eval_queries.json",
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
    "docs/adr-0001-rag-retrieval-eval-gate.md",
    "docs/s34-rag-retrieval-eval-gate-report.md",
    "docs/design-development-process-overview.md",
    "docs/roadmap.md",
    "docs/sprints.md",
    "docs/README.zh-CN.md",
    "README.md",
    "CHANGELOG.md",
    ".csiv/s34/规格卡.md",
    ".csiv/s34/任务卡.md",
    ".csiv/s34/验证矩阵.md",
    ".csiv/s34/doc_audit.py",
    ".csiv/s34/negative_proof.py",
    ".csiv/s34/verify.sh",
]:
    check((ROOT / rel).is_file(), f"missing required file: {rel}")

# 2. Manifest assertions
try:
    manifest = json.loads((ROOT / "agent/manifest.json").read_text(encoding="utf-8"))
except Exception as exc:  # pragma: no cover - defensive
    manifest = {}
    errors.append(f"agent/manifest.json: invalid JSON: {exc}")

check(manifest.get("task_id") == "S34-RAG-RETRIEVAL-EVAL-GATE", "manifest: task_id must be S34-RAG-RETRIEVAL-EVAL-GATE")
check(manifest.get("version") == "1.8.0", "manifest: version must be 1.8.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.7.0", "manifest: mcp.server_version must remain 1.7.0")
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
check(validation.get("rag_eval") == "python agent/rag/rag.py eval", "manifest: validation.rag_eval must be python agent/rag/rag.py eval")
check(validation.get("doc_audit") == "python .csiv/s34/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s34/doc_audit.py")
rag_manifest = manifest.get("rag") or {}
check(rag_manifest.get("engine") == "offline-bm25+optional-hybrid-embedding", "manifest: rag.engine mismatch")
embedding_manifest = rag_manifest.get("embedding") or {}
check(embedding_manifest.get("default") == "none", "manifest: rag.embedding.default must be none")
check(embedding_manifest.get("enabled_by_default") is False, "manifest: rag.embedding.enabled_by_default must be false")
check("hashed_ngram" in (embedding_manifest.get("backends") or []), "manifest: rag.embedding.backends must include hashed_ngram")
check(embedding_manifest.get("index_version") == 2, "manifest: rag.embedding.index_version must be 2")
eval_manifest = rag_manifest.get("eval") or {}
check(eval_manifest.get("dataset") == "agent/rag/eval_queries.json", "manifest: rag.eval.dataset mismatch")
check(eval_manifest.get("adr") == "docs/adr-0001-rag-retrieval-eval-gate.md", "manifest: rag.eval.adr mismatch")
check(eval_manifest.get("version") == 1, "manifest: rag.eval.version must be 1")
check(eval_manifest.get("k") == 5, "manifest: rag.eval.k must be 5")
check(eval_manifest.get("metrics") == ["recall_at_k", "mrr_at_k", "ndcg_at_k"], "manifest: rag.eval.metrics mismatch")
check(eval_manifest.get("thresholds") == {"recall_at_k": 0.9, "mrr_at_k": 0.55, "ndcg_at_k": 0.65}, "manifest: rag.eval.thresholds mismatch")
check(eval_manifest.get("command") == "python agent/rag/rag.py eval", "manifest: rag.eval.command mismatch")
for key, rel in (manifest.get("entrypoints") or {}).items():
    check((ROOT / rel).is_file(), f"manifest entrypoint {key} -> {rel} does not exist")
check("rag_eval_dataset" in (manifest.get("entrypoints") or {}), "manifest: missing rag_eval_dataset entrypoint")
check("rag_eval_adr" in (manifest.get("entrypoints") or {}), "manifest: missing rag_eval_adr entrypoint")

# 3. RAG config / index / eval dataset assertions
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

try:
    eval_dataset = json.loads((ROOT / "agent/rag/eval_queries.json").read_text(encoding="utf-8"))
except Exception as exc:
    eval_dataset = {}
    errors.append(f"agent/rag/eval_queries.json: invalid JSON: {exc}")
check(eval_dataset.get("version") == 1, "eval dataset: version must be 1")
check(eval_dataset.get("k") == 5, "eval dataset: k must be 5")
check(eval_dataset.get("thresholds") == {"recall_at_k": 0.9, "mrr_at_k": 0.55, "ndcg_at_k": 0.65}, "eval dataset: thresholds mismatch")
queries = eval_dataset.get("queries") if isinstance(eval_dataset.get("queries"), list) else []
check(len(queries) == 12, f"eval dataset: expected 12 queries, got {len(queries)}")
q_ids = [q.get("id") for q in queries if isinstance(q, dict)]
check(len(q_ids) == len(queries) and len(set(q_ids)) == len(q_ids), "eval dataset: query ids must be unique strings")
for idx, q in enumerate(queries):
    if not isinstance(q, dict):
        check(False, f"eval dataset: queries[{idx}] must be an object")
        continue
    check(isinstance(q.get("query"), str) and bool(q["query"].strip()), f"eval dataset: queries[{idx}].query must be non-empty")
    src = q.get("expected_source")
    ok_src = (
        isinstance(src, str)
        and src.endswith(".md")
        and not src.startswith("/")
        and ":" not in src
        and "\\" not in src
        and ".." not in src.split("/")
    )
    check(ok_src, f"eval dataset: queries[{idx}].expected_source must be a repo-relative .md path without '..'")
    check(isinstance(src, str) and (ROOT / src).is_file(), f"eval dataset: expected_source does not exist: {src}")

# 4. Implementation tokens
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.7.0"',
    "def _schema_type_ok",
    "def _validate_tool_arguments",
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
    '".csiv" / "s34" / "doc_audit.py"',
    "get_benchmark_summary",
])
server_text = read("agent/mcp/server.py")
check(
    "Run the fixed S34 documentation/manifest audit script (.csiv/s34/doc_audit.py)" in server_text,
    "agent/mcp/server.py: run_doc_audit description must point to .csiv/s34/doc_audit.py",
)
check(
    ".csiv/s33/doc_audit.py" not in server_text,
    "agent/mcp/server.py: stale S33 run_doc_audit description/path drift must be removed",
)
contains("agent/rag/rag.py", [
    "INDEX_VERSION = 2", "EVAL_VERSION = 1", "DEFAULT_EVAL",
    "def validate_rag_config", "def validate_index_payload",
    "def load_eval_dataset", "def evaluate_retrieval",
    "RAG EVAL OK", "RAG EVAL FAIL", "RAG ERROR",
    "invalid RAG eval dataset JSON", "must be a repo-relative .md path",
    "recall_at_k", "mrr_at_k", "ndcg_at_k", "math.log2(hit_rank + 1)",
    'sub.add_parser("eval"',
])
contains("agent/tests/test_agent_delivery.py", [
    "def test_mcp_schema_combinator_validation",
    "def test_mcp_schema_constraint_extension",
    "def test_mcp_boundary_validation_hardening",
    "S34-RAG-RETRIEVAL-EVAL-GATE",
    '"1.8.0"',
    '"1.7.0"',
    "S34 DOC AUDIT OK",
    "query must be at least 1 characters",
    "query must be at most 2000 characters",
    "query must match pattern",
    "unsupported schema reference",
    "unresolved schema reference",
    "schema reference cycle",
    "allOf must be a list",
    "anyOf must be a non-empty list",
    ".csiv/s34/doc_audit.py",
])
delivery_tests = len(re.findall(r"^\s+def test_", read("agent/tests/test_agent_delivery.py"), re.M))
check(delivery_tests == 19, f"delivery tests: expected 19 test methods, got {delivery_tests}")
rag_test_text = contains("agent/rag/tests/test_rag.py", [
    "def test_rag_config_structure_validation",
    "def test_rag_index_payload_validation_and_cli",
    "class TestRagRetrievalEval",
    "def test_rag_eval_dataset_passes_and_cli_reports_metrics",
    "def test_rag_eval_fails_on_missing_source_and_threshold_breach",
    "def test_rag_eval_dataset_validation_errors",
    "load_eval_dataset", "evaluate_retrieval", '"eval", "--json"',
])
rag_tests = len(re.findall(r"^\s+def test_", rag_test_text, re.M))
check(rag_tests == 23, f"rag tests: expected 23 test methods, got {rag_tests}")
benchmark_tests = len(re.findall(r"^\s+def test_", read("agent/tests/test_benchmark_summary.py"), re.M))
check(benchmark_tests == 5, f"benchmark tests: expected 5 test methods, got {benchmark_tests}")
contains(".csiv/s34/negative_proof.py", [
    "Twenty-four classes", "rag_eval_missing_source", "rag_eval_threshold_breach",
    "rag_eval_malformed_dataset", "mcp_schema_allof", "mcp_schema_anyof", "mcp_schema_ref",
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
    contains(rel, ["S34", "rag.py eval"])
contains("agent/knowledge/06-agent-tooling-and-mcp.md", [
    "23 项", "19 项", "24 类", ".csiv/s34/doc_audit.py", "RAG EVAL OK",
])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S34", ".csiv/s34/doc_audit.py", "rag.py eval"])

# 6. Docs assertions
contains("docs/adr-0001-rag-retrieval-eval-gate.md", [
    "S34-RAG-RETRIEVAL-EVAL-GATE", "0.90", "0.55", "0.65",
    "0.6208", "0.7143", "Recall@k", "MRR@k", "nDCG@k", "1/log2(rank+1)",
    "load_eval_dataset", "evaluate_retrieval", "RAG EVAL OK", "RAG EVAL FAIL",
    "RAG ERROR", "INDEX_VERSION=2", "embedding.enabled=false/backend=\"none\"",
])
contains("docs/s34-rag-retrieval-eval-gate-report.md", [
    "S34-RAG-RETRIEVAL-EVAL-GATE", "1.8.0", "adr-0001-rag-retrieval-eval-gate.md",
    "eval_queries.json", "Recall@k", "MRR@k", "nDCG@k", "0.90", "0.55", "0.65",
    "0.6208", "0.7143", "23 项", "19 项", "24 类",
    "test_rag_eval_dataset_passes_and_cli_reports_metrics",
    "test_rag_eval_fails_on_missing_source_and_threshold_breach",
    "test_rag_eval_dataset_validation_errors",
    "RAG EVAL OK", "RAG EVAL FAIL", "NEGATIVE_PROOF_OVERALL=0",
    "S34 DOC AUDIT OK", "12 个 job 定义", "13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S34", "### 4.36 S34", "13/13", "13 个运行 job",
    "s34-rag-retrieval-eval-gate-report.md", "S34-RAG-RETRIEVAL-EVAL-GATE",
    "23 项", "19 项", "24 类", "RAG EVAL OK", "0.6208", "0.7143",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.36 S34") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.36 S34 must precede §5")
contains("docs/roadmap.md", [
    "S34-RAG-RETRIEVAL-EVAL-GATE", "S1–S34", "1.8.0", "24 类", "RAG EVAL OK",
    "adr-0001-rag-retrieval-eval-gate.md",
])
contains("docs/sprints.md", [
    "S34-RAG-RETRIEVAL-EVAL-GATE", "### S34（2026-12-28", "1.8.0", "24 类", "RAG EVAL OK",
])
contains("README.md", [
    "S34", "s34-rag-retrieval-eval-gate-report.md", "1.8.0", "S0–S34", "RAG EVAL",
])
contains("docs/README.zh-CN.md", [
    "s34-rag-retrieval-eval-gate-report.md", "1.8.0", "S0–S34", "24 类",
])
contains("CHANGELOG.md", [
    "S34-RAG-RETRIEVAL-EVAL-GATE", "1.8.0", "24 类", "RAG EVAL OK",
])
contains("agent/README.md", [
    "S34", "1.8.0", "19 项", "23 项", "24 类", "RAG EVAL OK",
    ".csiv/s34/doc_audit.py", "eval_queries.json",
])
contains("AGENTS.md", [
    ".csiv/s34/doc_audit.py", "agent/rag/rag.py eval", "S34", "eval_queries.json",
])
contains(".cursor/rules/spatial-ai.mdc", [
    "S34", ".csiv/s34/doc_audit.py", "rag.py eval", "ADR-0001",
])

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
    "python agent/rag/rag.py eval",
    "python agent/rag/rag.py embedding-info",
    "python agent/benchmark_summary.py check",
    "python agent/tests/test_agent_delivery.py -v",
    "python agent/tests/test_benchmark_summary.py -v",
    "python agent/rag/tests/test_rag.py -v",
    "python .csiv/s34/doc_audit.py",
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

print(f"S34 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")