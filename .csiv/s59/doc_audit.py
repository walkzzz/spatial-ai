#!/usr/bin/env python3
"""S59 MCP schema nested subschema shape validation documentation, manifest and CI audit.

Deterministic, stdlib-only. Exits 0 and prints `S59 DOC AUDIT OK` when the
S59 implementation, tests, negative proof, manifest, documentation, Skills,
Rules, KB and CI job definitions match the S48 specification.
"""
from __future__ import annotations

import json
import re
import subprocess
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


# 1. Required Agent / S58 files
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
    "agent/rag/eval_summary.py",
    "agent/rag/eval-summary.json",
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
    "docs/adr-0002-rag-eval-summary-mcp.md",
    "docs/s35-rag-eval-summary-mcp-report.md",
    "docs/s36-mcp-schema-oneof-array-report.md",
    "docs/s37-mcp-schema-conditional-negation-report.md",
    "docs/s38-mcp-schema-tuple-items-pattern-properties-report.md",
    "docs/s40-mcp-schema-dependent-required-property-names-contains-report.md",
    "docs/s41-mcp-schema-dependent-schemas-min-max-contains-report.md",
    "docs/s42-mcp-schema-prefix-items-pattern-required-report.md",
    "docs/s48-mcp-schema-anchor-local-ref-report.md",
    "docs/s49-mcp-schema-defs-metadata-report.md",
    "docs/s57-mcp-schema-object-structure-keyword-shape-report.md",
    "docs/s58-mcp-schema-combinator-keyword-shape-report.md",
    "docs/s45-mcp-schema-const-and-enum-report.md",
    "docs/s44-mcp-schema-numeric-constraints-report.md",
    "docs/s43-mcp-schema-min-max-properties-report.md",
    "docs/design-development-process-overview.md",
    "docs/roadmap.md",
    "docs/sprints.md",
    "docs/README.zh-CN.md",
    "README.md",
    "CHANGELOG.md",
    ".csiv/s48/规格卡.md",
    ".csiv/s48/任务卡.md",
    ".csiv/s48/验证矩阵.md",
    ".csiv/s48/doc_audit.py",
    ".csiv/s48/negative_proof.py",
    ".csiv/s48/verify.sh",
    ".csiv/s48/执行报告.md",
    ".csiv/s49/规格卡.md",
    ".csiv/s49/任务卡.md",
    ".csiv/s49/验证矩阵.md",
    ".csiv/s57/doc_audit.py",
    ".csiv/s57/negative_proof.py",
    ".csiv/s49/verify.sh",
    ".csiv/s49/执行报告.md",
    ".csiv/s57/规格卡.md",
    ".csiv/s57/任务卡.md",
    ".csiv/s57/验证矩阵.md",
    ".csiv/s57/doc_audit.py",
    ".csiv/s57/negative_proof.py",
    ".csiv/s57/verify.sh",
    ".csiv/s57/执行报告.md",
    ".csiv/s58/规格卡.md",
    ".csiv/s58/任务卡.md",
    ".csiv/s58/验证矩阵.md",
    ".csiv/s58/doc_audit.py",
    ".csiv/s58/negative_proof.py",
    ".csiv/s58/verify.sh",
    ".csiv/s58/执行报告.md",
    ".csiv/s59/规格卡.md",
    ".csiv/s59/任务卡.md",
    ".csiv/s59/验证矩阵.md",
    ".csiv/s59/doc_audit.py",
    ".csiv/s59/negative_proof.py",
    ".csiv/s59/verify.sh",
    ".csiv/s59/执行报告.md",
]:
    check((ROOT / rel).is_file(), f"missing required file: {rel}")

# 2. Manifest assertions
try:
    manifest = json.loads((ROOT / "agent/manifest.json").read_text(encoding="utf-8"))
except Exception as exc:  # pragma: no cover - defensive
    manifest = {}
    errors.append(f"agent/manifest.json: invalid JSON: {exc}")

check(manifest.get("task_id") == "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "manifest: task_id must be S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION")
check(manifest.get("version") == "1.33.0", "manifest: version must be 1.33.0")
mcp = manifest.get("mcp") or {}
check(mcp.get("server_version") == "1.32.0", "manifest: mcp.server_version must be 1.32.0")
tools = mcp.get("tools") or []
check(len(tools) == 13, f"manifest: expected 13 tools, got {len(tools)}")
for tool in [
    "search_knowledge", "get_document", "list_modules", "get_project_status",
    "list_skills", "get_skill", "git_status", "run_project_check",
    "get_value_ledger", "run_doc_audit", "check_rag_index",
    "get_benchmark_summary", "get_rag_eval_summary",
]:
    check(tool in tools, f"manifest: missing tool {tool}")
resources = mcp.get("resources") or []
check(len(resources) == 11, f"manifest: expected 11 resource patterns, got {len(resources)}")
for res in [
    "spatialai://knowledge/<file>", "spatialai://knowledge/manifest.json",
    "spatialai://skill/<name>", "spatialai://rules/README.md",
    "spatialai://rules/rules.json", "spatialai://ledger/value-ledger.json",
    "spatialai://agent/manifest.json", "spatialai://agent/README.md",
    "spatialai://rag/config.json", "spatialai://benchmarks/summary.json",
    "spatialai://rag/eval-summary.json",
]:
    check(res in resources, f"manifest: missing resource {res}")
check(mcp.get("prompts") == ["project-onboarding", "gis-change-checklist"], "manifest: prompts must remain the 2 declared prompts")
validation = manifest.get("validation") or {}
check(validation.get("benchmark_summary_check") == "python agent/benchmark_summary.py check", "manifest: validation.benchmark_summary_check mismatch")
check(validation.get("rag_check") == "python agent/rag/rag.py check", "manifest: validation.rag_check mismatch")
check(validation.get("rag_embedding_info") == "python agent/rag/rag.py embedding-info", "manifest: validation.rag_embedding_info mismatch")
check(validation.get("rag_eval") == "python agent/rag/rag.py eval", "manifest: validation.rag_eval must be python agent/rag/rag.py eval")
check(validation.get("doc_audit") == "python .csiv/s59/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s59/doc_audit.py")
check(validation.get("rag_eval_summary_build") == "python agent/rag/eval_summary.py build", "manifest: validation.rag_eval_summary_build mismatch")
check(validation.get("rag_eval_summary_check") == "python agent/rag/eval_summary.py check", "manifest: validation.rag_eval_summary_check mismatch")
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
summary_manifest = eval_manifest.get("summary") or {}
check(summary_manifest.get("path") == "agent/rag/eval-summary.json", "manifest: rag.eval.summary.path mismatch")
check(summary_manifest.get("adr") == "docs/adr-0002-rag-eval-summary-mcp.md", "manifest: rag.eval.summary.adr mismatch")
check(summary_manifest.get("schema_version") == 1, "manifest: rag.eval.summary.schema_version must be 1")
check(summary_manifest.get("sprint") == "S35-RAG-EVAL-SUMMARY-MCP", "manifest: rag.eval.summary.sprint must remain S35-RAG-EVAL-SUMMARY-MCP")
check(summary_manifest.get("command") == "python agent/rag/eval_summary.py check", "manifest: rag.eval.summary.command mismatch")
check(summary_manifest.get("builder") == "python agent/rag/eval_summary.py build", "manifest: rag.eval.summary.builder mismatch")
entrypoints = manifest.get("entrypoints") or {}
for key, rel in entrypoints.items():
    check((ROOT / rel).is_file(), f"manifest entrypoint {key} -> {rel} does not exist")
for key in ["rag_eval_summary_cli", "rag_eval_summary_json", "rag_eval_summary_adr", "rag_eval_dataset", "rag_eval_adr", "mcp_server"]:
    check(key in entrypoints, f"manifest: missing {key} entrypoint")

# 3. RAG config / index / eval dataset / eval summary assertions (S35 summary kept)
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
        isinstance(src, str) and src.endswith(".md") and not src.startswith("/")
        and ":" not in src and "\\" not in src and ".." not in src.split("/")
    )
    check(ok_src, f"eval dataset: queries[{idx}].expected_source must be a repo-relative .md path without '..'")
    check(isinstance(src, str) and (ROOT / src).is_file(), f"eval dataset: expected_source does not exist: {src}")

try:
    eval_summary = json.loads((ROOT / "agent/rag/eval-summary.json").read_text(encoding="utf-8"))
except Exception as exc:
    eval_summary = {}
    errors.append(f"agent/rag/eval-summary.json: invalid JSON: {exc}")
check(eval_summary.get("schema_version") == 1, "eval summary: schema_version must be 1")
check(eval_summary.get("sprint") == "S35-RAG-EVAL-SUMMARY-MCP", "eval summary: sprint must remain S35-RAG-EVAL-SUMMARY-MCP")
check(eval_summary.get("generated_by") == "agent/rag/eval_summary.py", "eval summary: generated_by mismatch")
ds = eval_summary.get("dataset") or {}
check(ds.get("path") == "agent/rag/eval_queries.json", "eval summary: dataset.path mismatch")
check(isinstance(ds.get("sha256"), str) and bool(re.fullmatch(r"[0-9a-f]{64}", ds["sha256"] or "")), "eval summary: dataset.sha256 must be 64 lowercase hex")
check(ds.get("eval_version") == 1, "eval summary: dataset.eval_version must be 1")
idx_summary = eval_summary.get("index") or {}
saved_stats = saved_index.get("stats") or {}
for key in ["sources", "chunks", "vocabulary"]:
    check(isinstance(idx_summary.get(key), int) and idx_summary.get(key) == saved_stats.get(key), f"eval summary: index.{key} must match saved index stats ({idx_summary.get(key)} != {saved_stats.get(key)})")
ev = eval_summary.get("evaluation") or {}
check(ev.get("k") == 5, "eval summary: evaluation.k must be 5")
check(ev.get("query_count") == 12, "eval summary: evaluation.query_count must be 12")
check(ev.get("thresholds") == {"recall_at_k": 0.9, "mrr_at_k": 0.55, "ndcg_at_k": 0.65}, "eval summary: evaluation.thresholds mismatch")
metrics = ev.get("metrics") or {}
check(isinstance(metrics.get("recall_at_k"), (int, float)) and abs(metrics["recall_at_k"] - 0.9167) < 1e-4, f"eval summary: recall_at_k must be 0.9167, got {metrics.get('recall_at_k')}")
check(isinstance(metrics.get("mrr_at_k"), (int, float)) and abs(metrics["mrr_at_k"] - 0.5903) < 1e-4, f"eval summary: mrr_at_k must be 0.5903, got {metrics.get('mrr_at_k')}")
check(isinstance(metrics.get("ndcg_at_k"), (int, float)) and abs(metrics["ndcg_at_k"] - 0.6712) < 1e-4, f"eval summary: ndcg_at_k must be 0.6712, got {metrics.get('ndcg_at_k')}")
check(ev.get("passed") is True, "eval summary: evaluation.passed must be true")
check(isinstance(ev.get("queries"), list) and len(ev["queries"]) == 12, "eval summary: evaluation.queries must have 12 rows")
check(ev.get("failures") == [], "eval summary: evaluation.failures must be empty")

# 4. Implementation tokens
contains("agent/mcp/server.py", [
    'SERVER_VERSION = "1.32.0"',
    'if "properties" in spec:',
    'properties must be an object',
    'properties values must be schema objects',
    'if "required" in spec:',
    'required must be a list of strings',
    'required must not contain duplicate entries',
    'if "contentEncoding" in spec and not isinstance(spec["contentEncoding"], str):',
    'contentEncoding must be a string',
    'if "contentMediaType" in spec and not isinstance(spec["contentMediaType"], str):',
    'contentMediaType must be a string',
    'if "contentSchema" in spec and not isinstance(spec["contentSchema"], dict):',
    'contentSchema must be a schema object',
    'if "$id" in spec and not isinstance(spec["$id"], str):',
    '$id must be a string', '$schema must be a string', '$dynamicRef must be a string',
    '$dynamicAnchor must be a valid anchor name', '$vocabulary must be an object', '$vocabulary values must be booleans',
    'if "minItems" in spec:',
    'minItems must be a non-negative integer', 'maxItems must be a non-negative integer', 'uniqueItems must be a boolean',
    "def _collect_evaluated",
    'def _collect_evaluated(',
    ') -> tuple[set[str], set[int]]:',
    'unevaluatedProperties must be a boolean or schema object',
    'unevaluatedItems must be a boolean or schema object',
    'return f"unknown argument: {key}"',
    'return f"{label} must not contain unevaluated items"',
    '".csiv" / "s59" / "doc_audit.py"',
    "def _is_json_value",
    "def _json_values_equal",
    'if "const" in spec and not _is_json_value(spec["const"]):',
    'return f"invalid schema for {label}: const must be a JSON value"',
    'return f"invalid schema for {label}: enum must be a non-empty list"',
    'return f"invalid schema for {label}: enum values must be JSON values"',
    'if "const" in spec and not _json_values_equal(value, spec["const"]):',
    "return f\"{label} must equal {spec['const']}\"",
    'if enum_values is not None and not any(_json_values_equal(value, choice) for choice in enum_values):',
    'return f"{label} must be one of: {choices}"',
    "import math",
    'if isinstance(value, (int, float)) and not isinstance(value, bool):',
    'for keyword in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):',
    'return f"invalid schema for {label}: {keyword} must be a number"',
    'if "multipleOf" in spec:',
    'return f"invalid schema for {label}: multipleOf must be a positive number"',
    "def _validate_combinator_keyword_shapes",
    "def _validate_combinator_keyword_shapes(label: str, spec: dict[str, Any]) -> str | None:",
    "allOf must be a list",
    "allOf values must be schema objects",
    "anyOf must be a non-empty list",
    "anyOf values must be schema objects",
    "oneOf must be a non-empty list",
    "oneOf values must be schema objects",
    "not must be a schema object",
    "if must be a schema object",
    "then must be a schema object",
    "else must be a schema object",
    "combinator_error = _validate_combinator_keyword_shapes(label, spec)",
    "def _validate_array_structure_keyword_shapes",
    "items tuple must be a non-empty list of schema objects",
    "items tuple must contain schema objects",
    "prefixItems must be a non-empty list of schema objects",
    "prefixItems must contain schema objects",
    "prefixItems cannot be combined with tuple items",
    "additionalItems must be a boolean or schema object",
    "unevaluatedItems must be a boolean or schema object",
    "contains must be a schema object",
    "minContains must be a non-negative integer",
    "maxContains must be a non-negative integer",
    "minContains must not exceed maxContains",
    "array_structure_error = _validate_array_structure_keyword_shapes(label, spec)",
    "def _validate_object_structure_keyword_shapes",
    "patternProperties must be an object",
    "patternProperties pattern must be a valid regex",
    "patternProperties values must be schema objects",
    "additionalProperties must be a boolean or schema object",
    "unevaluatedProperties must be a boolean or schema object",
    "dependentRequired must be an object",
    "dependentRequired values must be lists of strings",
    "propertyNames must be a schema object",
    "dependentSchemas must be an object",
    "dependentSchemas values must be schema objects",
    "minProperties must be a non-negative integer",
    "maxProperties must be a non-negative integer",
    "patternRequired must be a non-empty list of regex strings",
    "patternRequired values must be regex strings",
    "patternRequired pattern must be a valid regex",
    "object_structure_error = _validate_object_structure_keyword_shapes(label, spec)",
    'if "minimum" in numeric_bounds and value < numeric_bounds["minimum"]:',
    'if "maximum" in numeric_bounds and value > numeric_bounds["maximum"]:',
    'if "exclusiveMinimum" in numeric_bounds and value <= numeric_bounds["exclusiveMinimum"]:',
    'if "exclusiveMaximum" in numeric_bounds and value >= numeric_bounds["exclusiveMaximum"]:',
    'must be > {numeric_bounds[\'exclusiveMinimum\']}',
    'must be < {numeric_bounds[\'exclusiveMaximum\']}',
    'must be a multiple of {multiple_of}',
    'math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)',
    'except OverflowError:',
    'value % multiple_of == 0',
    'or "minProperties" in spec',
    'or "maxProperties" in spec',
    'minProperties must be a non-negative integer',
    'maxProperties must be a non-negative integer',
    'if "minProperties" in spec and len(value) < min_properties:',
    'if "maxProperties" in spec and len(value) > max_properties:',
    'must have at least {min_properties} properties',
    'must have at most {max_properties} properties',
    '".csiv" / "s59" / "doc_audit.py"',

    'or "patternRequired" in spec',
    "prefixItems must be a non-empty list of schema objects",
    "prefixItems must contain schema objects",
    "prefixItems cannot be combined with tuple items",
    'if "prefixItems" in spec and isinstance(spec.get("items"), list):',
    "if prefix_items is not None:",
    "for index in range(len(prefix_items), len(value)):",
    "patternRequired must be a non-empty list of regex strings",
    "patternRequired values must be regex strings",
    "patternRequired pattern must be a valid regex",
    "must contain a property matching pattern: ",
    'or "dependentSchemas" in spec',
    "dependentSchemas must be an object",
    "dependentSchemas values must be schema objects",
    "minContains must be a non-negative integer",
    "maxContains must be a non-negative integer",
    "minContains must not exceed maxContains",
    "must contain at least {min_contains} matching items",
    "must contain at most {max_contains} matching items",
    'or "dependentRequired" in spec',
    'or "propertyNames" in spec',
    'if "contains" in spec',
    "dependentRequired must be an object",
    "dependentRequired values must be lists of strings",
    "missing dependent required argument: ",
    "propertyNames must be a schema object",
    "property name ",
    "contains must be a schema object",
    "must contain at least one matching item",
    "def _is_schema_error",
    'if "not" in spec',
    'if "if" in spec',
    "not must be a schema object",
    "must not match the not schema",
    "if must be a schema object",
    "then must be a schema object",
    "else must be a schema object",
    "def _schema_type_ok",
    "_SCHEMA_TYPES = (",
    "if expected not in _SCHEMA_TYPES:",
    "type must be a string or list of strings",
    "type must be a non-empty list of valid JSON Schema types",
    "type list must contain strings",
    "unknown type: ",
    "must be one of: {', '.join(expected_types)}",
    "def _validate_tool_arguments",
    "_ANCHOR_NAME_RE = re.compile",
    "def _collect_anchor_matches",
    "duplicate schema anchor: ",
    "$anchor must be a valid anchor name",
    "def _resolve_local_ref",
    "def _validate_value_against_schema",
    'if "$ref" in spec',
    'if "allOf" in spec',
    'if "anyOf" in spec',
    'if "oneOf" in spec',
    "oneOf must be a non-empty list",
    "must match exactly one oneOf schema",
    "items must be a schema object",
    "minItems must be a non-negative integer",
    "maxItems must be a non-negative integer",
    "uniqueItems must be a boolean",
    "must have at least",
    "must have at most",
    "must contain unique items",
    "items tuple must be a non-empty list of schema objects",
    "items tuple must contain schema objects",
    "patternProperties must be an object",
    "patternProperties pattern must be a valid regex",
    "patternProperties values must be schema objects",
    "must not contain additional items",
    "additionalItems must be a boolean or schema object",
    "additionalProperties must be a boolean or schema object",
    'or "additionalProperties" in spec',
    'if tuple_items is not None and "additionalItems" in spec',
    "sort_keys=True, separators=",
    "get_benchmark_summary",
    "get_rag_eval_summary",
    "spatialai://rag/eval-summary.json",
    "query not found",
    "def _validate_schema_keyword_shapes",
    "def _validate_schema_type_shape",
    "def _validate_schema_const_shape",
    "def _validate_schema_enum_shape",
    "def _validate_schema_node_shape",
    "def _validate_schema_shape_tree",
    "schema must be an object",
    "$ref must be a string",
    'return _validate_schema_shape_tree("arguments", schema)',
    'return f"invalid schema for {label}: schema must be an object"',
    'return f"invalid schema for {label}: $ref must be a string"',
])
server_text = read("agent/mcp/server.py")
check(
    "Run the fixed S59 documentation/manifest audit script (.csiv/s59/doc_audit.py)" in server_text,
    "agent/mcp/server.py: run_doc_audit description must point to .csiv/s59/doc_audit.py",
)
for stale in [".csiv/s58/doc_audit.py", ".csiv/s57/doc_audit.py", ".csiv/s52/doc_audit.py", ".csiv/s51/doc_audit.py", ".csiv/s49/doc_audit.py", ".csiv/s48/doc_audit.py", ".csiv/s47/doc_audit.py", ".csiv/s46/doc_audit.py", ".csiv/s45/doc_audit.py", ".csiv/s44/doc_audit.py", ".csiv/s43/doc_audit.py", ".csiv/s42/doc_audit.py", ".csiv/s41/doc_audit.py", ".csiv/s40/doc_audit.py", ".csiv/s39/doc_audit.py", ".csiv/s38/doc_audit.py", ".csiv/s37/doc_audit.py", ".csiv/s36/doc_audit.py", ".csiv/s35/doc_audit.py", ".csiv/s34/doc_audit.py", ".csiv/s33/doc_audit.py"]:
    check(stale not in server_text, f"agent/mcp/server.py: stale audit path drift must be removed: {stale}")
contains("agent/tests/test_agent_delivery.py", [
    "def test_mcp_schema_unevaluated_properties_and_items_validation",
    "def test_mcp_schema_type_union_and_null_validation",
    "def test_mcp_schema_const_and_enum_validation",
    "def test_mcp_schema_numeric_constraints_validation",
    "def test_mcp_schema_min_max_properties",
    "def test_mcp_schema_prefix_items_and_pattern_required",
    "def test_mcp_schema_dependent_required_property_names_contains",
    "def test_mcp_schema_dependent_schemas_min_max_contains",
    "def test_mcp_schema_additional_items_and_properties",
    "def test_mcp_schema_tuple_items_and_pattern_properties",
    "def test_mcp_schema_not_and_conditional_validation",
    "def test_mcp_schema_oneof_and_array_validation",
    "def test_mcp_schema_combinator_validation",
    "def test_mcp_schema_constraint_extension",
    "def test_mcp_schema_anchor_and_local_ref_validation",
    "def test_mcp_schema_defs_and_metadata_validation",
    "def test_mcp_schema_string_format_validation",
    "def test_mcp_schema_object_structure_keyword_shape_validation",
    "properties values must be schema objects",
    "required must be a list of strings",
    "required must not contain duplicate entries",
    "def test_mcp_schema_array_structure_keyword_shape_validation",
    "def test_mcp_schema_object_structure_keyword_schema_wide_validation",
    "def test_mcp_schema_combinator_keyword_schema_wide_validation",
    "allOf values must be schema objects",
    "anyOf values must be schema objects",
    "oneOf values must be schema objects",
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION",
    '"1.33.0"',
    '"1.32.0"',
    ".csiv/s59/doc_audit.py",
    "$defs must be an object",
    "$defs values must be schema objects",
    "definitions must be an object",
    "definitions values must be schema objects",
    "title must be a string",
    "description must be a string",
    "$comment must be a string",
    "deprecated must be a boolean",
    "readOnly must be a boolean",
    "writeOnly must be a boolean",
    "examples must be a list",
    "examples values must be JSON values",
    "default must be a JSON value",
    "pattern must be a string",
    "pattern must be a valid regex",
    "must be a valid email",
    "$anchor must be a valid anchor name",
    "duplicate schema anchor: ",
    "unsupported schema reference: ",
    "unresolved schema reference: ",
    "unevaluatedProperties must be a boolean or schema object",
    "unevaluatedItems must be a boolean or schema object",
    "arguments must not contain unevaluated items",
    "type must be a string or list of strings",
    "type must be a non-empty list of valid JSON Schema types",
    "type list must contain strings",
    "unknown type: bogus",
    "arguments must be null",
    "arguments must be one of: string, null",
    "const must be a JSON value",
    "enum must be a non-empty list",
    "enum values must be JSON values",
    "arguments must equal free",
    "arguments must be one of: a, b",
    "arguments must be one of: [2]",
    "minimum must be a number",
    "maximum must be a number",
    "exclusiveMinimum must be a number",
    "exclusiveMaximum must be a number",
    "multipleOf must be a positive number",
    "arguments must be >= 1",
    "arguments must be <= 10",
    "arguments must be > 1",
    "arguments must be < 9",
    "arguments must be a multiple of 2",
    "minProperties must be a non-negative integer",
    "maxProperties must be a non-negative integer",
    "arguments must have at least 2 properties",
    "arguments must have at most 2 properties",
    "payload must have at least 2 properties",
    "payload must have at most 1 properties",
    "oneOf must be a non-empty list",
    "must match exactly one oneOf schema",
    "must contain unique items",
    "not must be a schema object",
    "must not match the not schema",
    "if must be a schema object",
    "then must be a schema object",
    "else must be a schema object",
    "items tuple must be a non-empty list of schema objects",
    "items tuple must contain schema objects",
    "patternProperties must be an object",
    "patternProperties pattern must be a valid regex",
    "patternProperties values must be schema objects",
    "additionalItems must be a boolean or schema object",
    "must not contain additional items",
    "additionalProperties must be a boolean or schema object",
    "dependentRequired must be an object",
    "dependentRequired values must be lists of strings",
    "missing dependent required argument: billing",
    "propertyNames must be a schema object",
    "contains must be a schema object",
    "must contain at least one matching item",
    "dependentSchemas must be an object",
    "dependentSchemas values must be schema objects",
    "minContains must be a non-negative integer",
    "maxContains must be a non-negative integer",
    "minContains must not exceed maxContains",
    "must contain at least 2 matching items",
    "must contain at most 2 matching items",
    "prefixItems must be a non-empty list of schema objects",
    "prefixItems must contain schema objects",
    "prefixItems cannot be combined with tuple items",
    "patternRequired must be a non-empty list of regex strings",
    "patternRequired values must be regex strings",
    "patternRequired pattern must be a valid regex",
    "must contain a property matching pattern: ",
    "def test_mcp_schema_nested_subschema_shape_validation",
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION",
    '"1.33.0"',
    '"1.32.0"',
    ".csiv/s59/doc_audit.py",
    "schema must be an object",
    "$ref must be a string",
    "invalid schema for bad: unknown type: bogus",
])
delivery_tests = len(re.findall(r"^\s+def test_", read("agent/tests/test_agent_delivery.py"), re.M))
check(delivery_tests == 44, f"delivery tests: expected 44 test methods, got {delivery_tests}")
rag_test_text = contains("agent/rag/tests/test_rag.py", [
    "class TestRagRetrievalEval",
    "class TestRagEvalSummary",
    "def test_rag_eval_summary_build_and_check_match_live",
    "load_eval_dataset", "evaluate_retrieval", '"eval", "--json"',
])
rag_tests = len(re.findall(r"^\s+def test_", rag_test_text, re.M))
check(rag_tests == 26, f"rag tests: expected 26 test methods, got {rag_tests}")
benchmark_tests = len(re.findall(r"^\s+def test_", read("agent/tests/test_benchmark_summary.py"), re.M))
check(benchmark_tests == 5, f"benchmark tests: expected 5 test methods, got {benchmark_tests}")
contains(".csiv/s59/negative_proof.py", [
    "One hundred and thirty classes",
    "mcp_schema_nested_subschema_shape", "mcp_schema_nested_subschema_shape_guard",
    "mcp_schema_nested_subschema_values", "mcp_schema_nested_subschema_existing_guard",
    "mcp_schema_combinator_keyword_shape", "mcp_schema_combinator_keyword_shape_guard",
    "mcp_schema_combinator_keyword_values", "mcp_schema_combinator_keyword_existing_guard",
    "mcp_schema_object_structure_keyword_shape", "mcp_schema_object_structure_keyword_shape_guard",
    "mcp_schema_object_structure_keyword_values", "mcp_schema_object_structure_keyword_existing_guard",
    "mcp_schema_array_structure_keyword_shape", "mcp_schema_array_structure_keyword_shape_guard",
    "mcp_schema_array_structure_keyword_values", "mcp_schema_array_structure_keyword_existing_guard",
    "mcp_schema_object_properties_shape", "mcp_schema_object_properties_shape_guard",
    "mcp_schema_object_required_shape", "mcp_schema_object_required_shape_guard",
    "mcp_schema_string_content_shape", "mcp_schema_string_content_shape_guard",
    "mcp_schema_string_content_values", "mcp_schema_string_content_existing_guard", "mcp_schema_identification_shape", "mcp_schema_identification_shape_guard", "mcp_schema_vocabulary_shape", "mcp_schema_array_keyword_shape", "mcp_schema_array_keyword_shape_guard", "mcp_schema_dialect_array_values",
    "mcp_schema_format_strings", "mcp_schema_format_strings_guard",
    "mcp_schema_format_values", "mcp_schema_format_values_guard",
    "mcp_schema_defs_containers", "mcp_schema_defs_containers_guard",
    "mcp_schema_metadata_annotations", "mcp_schema_metadata_annotations_guard",
    "mcp_schema_anchor_ref", "mcp_schema_anchor_ref_guard",
    "mcp_schema_anchor_guard", "mcp_schema_anchor_shape",
    "mcp_schema_unevaluated_properties", "mcp_schema_unevaluated_properties_guard",
    "mcp_schema_unevaluated_items", "mcp_schema_unevaluated_items_guard",
    "mcp_schema_type_null", "mcp_schema_type_null_guard",
    "mcp_schema_type_union", "mcp_schema_type_union_guard",
    "mcp_schema_const", "mcp_schema_const_guard", "mcp_schema_enum", "mcp_schema_enum_guard",
    "mcp_schema_numeric_bounds", "mcp_schema_numeric_bounds_guard",
    "mcp_schema_multiple_of", "mcp_schema_multiple_of_guard",
    "mcp_schema_min_properties", "mcp_schema_min_properties_guard",
    "mcp_schema_max_properties", "mcp_schema_max_properties_guard",
    "mcp_schema_prefix_items", "mcp_schema_prefix_items_guard",
    "mcp_schema_pattern_required", "mcp_schema_pattern_required_guard",
    "mcp_schema_dependent_schemas", "mcp_schema_dependent_schemas_guard",
    "mcp_schema_contains_min", "mcp_schema_contains_min_guard",
    "mcp_schema_contains_max", "mcp_schema_contains_max_guard",
    "mcp_schema_dependent_required", "mcp_schema_dependent_required_guard",
    "mcp_schema_property_names", "mcp_schema_property_names_guard",
    "mcp_schema_contains", "mcp_schema_contains_guard",
    "mcp_schema_additional_items", "mcp_schema_additional_items_guard",
    "mcp_schema_additional_properties", "mcp_schema_additional_properties_guard",
    "mcp_schema_tuple_items", "mcp_schema_tuple_shape",
    "mcp_schema_pattern_properties", "mcp_schema_pattern_guard",
    "mcp_schema_not", "mcp_schema_if_then",
    "mcp_schema_if_else", "mcp_schema_conditional_guard",
    "mcp_schema_oneof", "mcp_schema_array_items",
    "mcp_schema_array_length", "mcp_schema_array_unique",
    "rag_eval_summary_stale_metrics", "rag_eval_summary_missing",
    "rag_eval_summary_corrupt", "mcp_eval_summary_unknown_query",
    "mcp_schema_allof", "mcp_schema_anyof", "mcp_schema_ref",
    "mcp_tool_schema_violation", "rag_malformed_index_payload",
    "NEGATIVE_PROOF_OVERALL",
])

# 5. Live eval summary freshness (field-level check + passed gate) and index check
try:
    proc = subprocess.run(
        [sys.executable, "agent/rag/eval_summary.py", "check"],
        cwd=str(ROOT), text=True, capture_output=True, timeout=120,
    )
    output = (proc.stdout + proc.stderr).strip()
    check(proc.returncode == 0, f"eval summary live check failed rc={proc.returncode}: {output[:400]}")
    check("RAG EVAL SUMMARY CHECK OK" in output, "eval summary live check must print RAG EVAL SUMMARY CHECK OK")
except Exception as exc:  # pragma: no cover - defensive
    check(False, f"eval summary live check error: {exc}")
try:
    proc = subprocess.run(
        [sys.executable, "agent/rag/rag.py", "check"],
        cwd=str(ROOT), text=True, capture_output=True, timeout=120,
    )
    output = (proc.stdout + proc.stderr).strip()
    check(proc.returncode == 0, f"rag index live check failed rc={proc.returncode}: {output[:400]}")
    check("RAG INDEX CHECK OK" in output, "rag index live check must print RAG INDEX CHECK OK")
except Exception as exc:  # pragma: no cover - defensive
    check(False, f"rag index live check error: {exc}")

# 6. Skills front matter and Rules/KB integrity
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
    contains(rel, ["S43", "minProperties", "maxProperties", "S44", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "S45", "const", "enum"])
for rel in ["agent/knowledge/03-build-test-and-ci.md", "agent/knowledge/05-csiv-workflow-and-gates.md", "agent/knowledge/06-agent-tooling-and-mcp.md"]:
    contains(rel, ["S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "S58", "1.31.0", "1.32.0", "43 项", "126 类", "allOf", "anyOf", "oneOf", "not", "if", "then", "else", ".csiv/s58/doc_audit.py", "S58 DOC AUDIT OK", "s58-mcp-schema-combinator-keyword-shape-report.md"])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "S58", "1.31.0", "1.32.0", "43 项", "126 类", "allOf", "anyOf", "oneOf", "not", "if", "then", "else", ".csiv/s58/doc_audit.py", "S58 DOC AUDIT OK", "s58-mcp-schema-combinator-keyword-shape-report.md"])
for rel in ["agent/knowledge/03-build-test-and-ci.md", "agent/knowledge/05-csiv-workflow-and-gates.md", "agent/knowledge/06-agent-tooling-and-mcp.md"]:
    contains(rel, ["S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0", "44 项", "130 类", "_validate_schema_shape_tree", "_validate_schema_keyword_shapes", "schema must be an object", "$ref must be a string", ".csiv/s59/doc_audit.py", "S59 DOC AUDIT OK", "s59-mcp-schema-nested-subschema-shape-report.md"])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0", "44 项", "130 类", "_validate_schema_shape_tree", "_validate_schema_keyword_shapes", "schema must be an object", "$ref must be a string", ".csiv/s59/doc_audit.py", "S59 DOC AUDIT OK", "s59-mcp-schema-nested-subschema-shape-report.md"])
# 7. Docs assertions
contains("docs/s48-mcp-schema-anchor-local-ref-report.md", [
    "S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "1.20.0", "1.21.0", "1.22.0",
    "32", "33", "5", "26", "80", "84",
    "type union", "null", "_SCHEMA_TYPES", "$anchor", "anchor_ref", "_collect_anchor_matches", "duplicate schema anchor: ", "$anchor must be a valid anchor name", "unsupported schema reference: ", "unresolved schema reference: ",
    "type must be a string or list of strings",
    "type must be a non-empty list of valid JSON Schema types",
    "type list must contain strings",
    "unknown type", "must be one of: string, null",
    "RAG EVAL OK", "0.9167", "0.5972", "0.6769",
    "NEGATIVE_PROOF_OVERALL=0", "S48 DOC AUDIT OK",
    "RAG INDEX CHECK OK",
    "12 个 job 定义/13 个运行 job",
])
contains("docs/s49-mcp-schema-defs-metadata-report.md", [
    "S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION", "1.21.0", "1.22.0", "1.23.0",
    "33", "34", "5", "26", "84", "88",
    "$defs must be an object", "$defs values must be schema objects",
    "definitions must be an object", "definitions values must be schema objects",
    "title must be a string", "description must be a string", "$comment must be a string",
    "deprecated must be a boolean", "readOnly must be a boolean", "writeOnly must be a boolean",
    "examples must be a list", "examples values must be JSON values", "default must be a JSON value",
    "RAG EVAL OK", "0.9167", "0.5972", "0.6769",
    "NEGATIVE_PROOF_OVERALL=0", "S49 DOC AUDIT OK", "RAG INDEX CHECK OK",
    "12 job 定义/13 运行 job",
])
contains("docs/s57-mcp-schema-object-structure-keyword-shape-report.md", [
    "S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION", "1.30.0", "1.31.0",
    "42", "26", "5", "122", "patternProperties", "additionalProperties", "unevaluatedProperties", "dependentRequired", "propertyNames", "dependentSchemas", "minProperties", "maxProperties", "patternRequired",
    "patternProperties must be an object", "patternProperties pattern must be a valid regex", "patternProperties values must be schema objects",
    "additionalProperties must be a boolean or schema object", "unevaluatedProperties must be a boolean or schema object",
    "dependentRequired must be an object", "dependentRequired values must be lists of strings", "propertyNames must be a schema object",
    "dependentSchemas must be an object", "dependentSchemas values must be schema objects",
    "minProperties must be a non-negative integer", "maxProperties must be a non-negative integer",
    "patternRequired must be a non-empty list of regex strings", "patternRequired values must be regex strings", "patternRequired pattern must be a valid regex",
    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",
    "NEGATIVE_PROOF_OVERALL=0", "S57 DOC AUDIT OK", "RAG INDEX CHECK OK",
    "12 job 定义/13 运行 job",
])
contains("docs/s58-mcp-schema-combinator-keyword-shape-report.md", [
    "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "1.31.0", "1.32.0",
    "43", "26", "5", "126", "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
    "allOf must be a list", "allOf values must be schema objects",
    "anyOf must be a non-empty list", "anyOf values must be schema objects",
    "oneOf must be a non-empty list", "oneOf values must be schema objects",
    "not must be a schema object", "if must be a schema object", "then must be a schema object", "else must be a schema object",
    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",
    "NEGATIVE_PROOF_OVERALL=0", "S58 DOC AUDIT OK", "RAG INDEX CHECK OK",
    "12 job 定义/13 运行 job",
])
contains("docs/s59-mcp-schema-nested-subschema-shape-report.md", [
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0",
    "44", "26", "5", "130", "_validate_schema_shape_tree", "_validate_schema_keyword_shapes",
    "schema must be an object", "$ref must be a string",
    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",
    "NEGATIVE_PROOF_OVERALL=0", "S59 DOC AUDIT OK", "RAG INDEX CHECK OK",
    "12 job 定义/13 运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S59", "### 4.54 S52", "### 4.55 S53", "### 4.56 S54", "### 4.58 S56", "### 4.59 S57", "### 4.60 S58", "### 4.61 S59", "13/13", "13 个运行 job",
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "_validate_schema_shape_tree", "_validate_schema_keyword_shapes", "schema must be an object", "$ref must be a string",
    "s58-mcp-schema-combinator-keyword-shape-report.md", "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION",
    "43 项", "126 类", "RAG EVAL OK", "0.9167", "0.5903", "0.6712", "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
    "properties", "required", "items", "prefixItems", "additionalItems", "unevaluatedItems", "contains", "patternProperties", "dependentRequired", "propertyNames", "dependentSchemas", "minProperties", "maxProperties", "patternRequired",
    "RAG INDEX CHECK OK", "unevaluatedProperties", "unevaluatedItems",
    "S45", "const", "enum", "S44", "exclusiveMinimum", "multipleOf", "S43", "minProperties", "maxProperties",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.50 S48") < overview.find("### 4.51 S49") < overview.find("### 4.52 S50") < overview.find("### 4.53 S51") < overview.find("### 4.54 S52") < overview.find("### 4.55 S53") < overview.find("### 4.56 S54") < overview.find("### 4.57 S55") < overview.find("### 4.58 S56") < overview.find("### 4.59 S57") < overview.find("### 4.60 S58") < overview.find("### 4.61 S59") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.50 S48, §4.51 S49, §4.52 S50, §4.53 S51, §4.54 S52, §4.55 S53, §4.56 S54, §4.57 S55, §4.58 S56, §4.59 S57 §4.60 S58 and §4.61 S59 must precede §5")
contains("docs/roadmap.md", [
    "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "S1–S59", "1.31.0", "1.32.0", "126 类", "43 项",
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
])
contains("docs/sprints.md", [
    "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "1.31.0", "1.32.0", "43 项", "126 类",
    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",
])
contains("README.md", [
    "S58", "s58-mcp-schema-combinator-keyword-shape-report.md", "1.31.0", "1.32.0", "S0–S59",
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
])
contains("docs/README.zh-CN.md", [
    "s58-mcp-schema-combinator-keyword-shape-report.md", "1.31.0", "1.32.0", "S0–S59", "126 类",
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
])
contains("CHANGELOG.md", [
    "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "1.31.0", "1.32.0", "43", "126 类",
    "allOf", "anyOf", "oneOf", "not", "if", "then", "else",
])
contains("agent/README.md", [
    "S58", "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "allOf", "anyOf", "oneOf", "not", "if", "then", "else", "1.31.0", "1.32.0", "43 项", "126 类", "S58 DOC AUDIT OK",
    ".csiv/s58/doc_audit.py",
])
contains("AGENTS.md", [".csiv/s58/doc_audit.py", "S58", "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "allOf", "anyOf", "oneOf", "not", "if", "then", "else"])
contains(".cursor/rules/spatial-ai.mdc", ["S58", "S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION", "allOf", "anyOf", "oneOf", "not", "if", "then", "else", ".csiv/s58/doc_audit.py"])

contains("docs/roadmap.md", [
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0", "44 项", "130 类",
    "_validate_schema_shape_tree", "_validate_schema_keyword_shapes",
])
contains("docs/sprints.md", [
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0", "44 项", "130 类",
    "_validate_schema_shape_tree", "_validate_schema_keyword_shapes",
])
contains("README.md", [
    "S59", "s59-mcp-schema-nested-subschema-shape-report.md", "1.32.0", "1.33.0", "S0–S59",
    "_validate_schema_shape_tree",
])
contains("docs/README.zh-CN.md", [
    "s59-mcp-schema-nested-subschema-shape-report.md", "1.32.0", "1.33.0", "S0–S59", "130 类",
    "_validate_schema_shape_tree",
])
contains("CHANGELOG.md", [
    "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "1.32.0", "1.33.0", "44", "130 类",
    "_validate_schema_shape_tree",
])
contains("agent/README.md", [
    "S59", "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "_validate_schema_shape_tree", "1.32.0", "1.33.0", "44 项", "130 类", "S59 DOC AUDIT OK",
    ".csiv/s59/doc_audit.py",
])
contains("AGENTS.md", [".csiv/s59/doc_audit.py", "S59", "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "_validate_schema_shape_tree", "_validate_schema_keyword_shapes"])
contains(".cursor/rules/spatial-ai.mdc", ["S59", "S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION", "_validate_schema_shape_tree", ".csiv/s59/doc_audit.py"])

# 8. CI YAML job structure (stdlib-only parser, no PyYAML dependency)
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
    "python agent/rag/eval_summary.py check",
    "python agent/rag/rag.py embedding-info",
    "python agent/benchmark_summary.py check",
    "python agent/tests/test_agent_delivery.py -v",
    "python agent/tests/test_benchmark_summary.py -v",
    "python agent/rag/tests/test_rag.py -v",
    "python .csiv/s59/doc_audit.py",
    "actions/setup-python",
]:
    check(cmd in ad, f"CI agent-delivery: missing {cmd!r}")
fmt = "\n".join(jobs.get("format", []))
check("clang-format" in fmt, "CI format: missing clang-format")
for forbidden in ["setup-python", "test_agent_delivery", "rag.py", "eval_summary.py", "doc_audit", "benchmark_summary"]:
    check(forbidden not in fmt, f"CI format: must not run {forbidden!r}")

if errors:
    for err in errors:
        print(f"FAIL: {err}")
    print(f"DOC AUDIT FAILED: {len(errors)} error(s)")
    sys.exit(1)

print(f"S59 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")
