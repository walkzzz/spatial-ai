from pathlib import Path

ROOT = Path(r"D:\forWorkbuddy\spatial-ai")
src = (ROOT / ".csiv/s38/doc_audit.py").read_text(encoding="utf-8")

def rep(text, old, new, count=1):
    n = text.count(old)
    if n < count:
        raise SystemExit(f"missing ({n} < {count}): {old[:90]!r}")
    return text.replace(old, new, count)

t = src
# Paths first: all S38 audit paths refer to the active audit script in this template.
t = t.replace(".csiv/s38/", ".csiv/s39/")
t = t.replace("S38 DOC AUDIT OK", "S39 DOC AUDIT OK")
t = t.replace("S38 MCP schema tuple items / patternProperties validation documentation, manifest and CI audit.",
              "S39 MCP schema additionalItems / additionalProperties validation documentation, manifest and CI audit.")
t = rep(t, "S38 implementation, tests, negative proof, manifest, documentation, Skills,\nRules, KB and CI job definitions match the S38 specification.",
        "S39 implementation, tests, negative proof, manifest, documentation, Skills,\nRules, KB and CI job definitions match the S39 specification.")
t = rep(t, '    "docs/s38-mcp-schema-tuple-items-pattern-properties-report.md",\n',
        '    "docs/s38-mcp-schema-tuple-items-pattern-properties-report.md",\n    "docs/s39-mcp-schema-additional-items-properties-report.md",\n')
t = rep(t, 'manifest.get("task_id") == "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "manifest: task_id must be S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION"',
        'manifest.get("task_id") == "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION", "manifest: task_id must be S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION"')
t = rep(t, 'check(manifest.get("version") == "1.12.0", "manifest: version must be 1.12.0")',
        'check(manifest.get("version") == "1.13.0", "manifest: version must be 1.13.0")')
t = rep(t, 'check(mcp.get("server_version") == "1.11.0", "manifest: mcp.server_version must be 1.11.0")',
        'check(mcp.get("server_version") == "1.12.0", "manifest: mcp.server_version must be 1.12.0")')
t = rep(t, 'check(metrics.get("recall_at_k") == 1.0, f"eval summary: recall_at_k must be 1.0, got {metrics.get(\'recall_at_k\')}")',
        'check(isinstance(metrics.get("recall_at_k"), (int, float)) and abs(metrics["recall_at_k"] - 0.9167) < 1e-4, f"eval summary: recall_at_k must be 0.9167, got {metrics.get(\'recall_at_k\')}")')
t = rep(t, 'check(isinstance(metrics.get("mrr_at_k"), (int, float)) and metrics["mrr_at_k"] >= 0.55, "eval summary: mrr_at_k must meet threshold 0.55")',
        'check(isinstance(metrics.get("mrr_at_k"), (int, float)) and abs(metrics["mrr_at_k"] - 0.6069) < 1e-4, f"eval summary: mrr_at_k must be 0.6069, got {metrics.get(\'mrr_at_k\')}")')
t = rep(t, 'check(isinstance(metrics.get("ndcg_at_k"), (int, float)) and metrics["ndcg_at_k"] >= 0.65, "eval summary: ndcg_at_k must meet threshold 0.65")',
        'check(isinstance(metrics.get("ndcg_at_k"), (int, float)) and abs(metrics["ndcg_at_k"] - 0.6842) < 1e-4, f"eval summary: ndcg_at_k must be 0.6842, got {metrics.get(\'ndcg_at_k\')}")')
t = rep(t, '    \'SERVER_VERSION = "1.11.0"\',', '    \'SERVER_VERSION = "1.12.0"\',')
t = rep(t, '    "patternProperties values must be schema objects",\n    "sort_keys=True, separators=",',
        '    "patternProperties values must be schema objects",\n    "must not contain additional items",\n    "additionalItems must be a boolean or schema object",\n    "additionalProperties must be a boolean or schema object",\n    \'or "additionalProperties" in spec\',\n    \'if tuple_items is not None and "additionalItems" in spec\',\n    "sort_keys=True, separators=",')
t = rep(t, '"Run the fixed S38 documentation/manifest audit script (.csiv/s39/doc_audit.py)"',
        '"Run the fixed S39 documentation/manifest audit script (.csiv/s39/doc_audit.py)"')
t = rep(t, 'for stale in [".csiv/s37/doc_audit.py", ".csiv/s36/doc_audit.py", ".csiv/s35/doc_audit.py", ".csiv/s34/doc_audit.py", ".csiv/s33/doc_audit.py"]:',
        'for stale in [".csiv/s38/doc_audit.py", ".csiv/s37/doc_audit.py", ".csiv/s36/doc_audit.py", ".csiv/s35/doc_audit.py", ".csiv/s34/doc_audit.py", ".csiv/s33/doc_audit.py"]:')
t = rep(t, '    "def test_mcp_schema_tuple_items_and_pattern_properties",',
        '    "def test_mcp_schema_additional_items_and_properties",\n    "def test_mcp_schema_tuple_items_and_pattern_properties",')
t = rep(t, '    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION",\n    \'"1.12.0"\',\n    \'"1.11.0"\',',
        '    "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION",\n    \'"1.13.0"\',\n    \'"1.12.0"\',')
t = rep(t, '    "patternProperties values must be schema objects",\n])\ndelivery_tests',
        '    "patternProperties values must be schema objects",\n    "additionalItems must be a boolean or schema object",\n    "must not contain additional items",\n    "additionalProperties must be a boolean or schema object",\n])\ndelivery_tests')
t = rep(t, 'check(delivery_tests == 23, f"delivery tests: expected 23 test methods, got {delivery_tests}")',
        'check(delivery_tests == 24, f"delivery tests: expected 24 test methods, got {delivery_tests}")')
t = rep(t, '    "Forty classes", "mcp_schema_tuple_items", "mcp_schema_tuple_shape",',
        '    "Forty-four classes", "mcp_schema_additional_items", "mcp_schema_additional_items_guard",\n    "mcp_schema_additional_properties", "mcp_schema_additional_properties_guard",\n    "mcp_schema_tuple_items", "mcp_schema_tuple_shape",')
t = rep(t, '    contains(rel, ["S38", "items", "patternProperties"])\ncontains("agent/knowledge/06-agent-tooling-and-mcp.md", [\n    "23 项", "26 项", "40 类", ".csiv/s39/doc_audit.py", "S39 DOC AUDIT OK",\n])\nfor rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:\n    contains(rel, ["S38", ".csiv/s39/doc_audit.py", "23 项", "40 类", "items", "patternProperties"])',
        '    contains(rel, ["S39", "additionalItems", "additionalProperties"])\ncontains("agent/knowledge/06-agent-tooling-and-mcp.md", [\n    "24 项", "26 项", "44 类", ".csiv/s39/doc_audit.py", "S39 DOC AUDIT OK",\n])\nfor rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:\n    contains(rel, ["S39", ".csiv/s39/doc_audit.py", "24 项", "44 类", "additionalItems", "additionalProperties"])')

old_docs_start = t.index('# 7. Docs assertions')
old_docs_end = t.index('# 8. CI YAML job structure')
new_docs = '''# 7. Docs assertions
contains("docs/s39-mcp-schema-additional-items-properties-report.md", [
    "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION", "1.12.0", "1.13.0",
    "24", "26", "5", "44", "additionalItems", "additionalProperties",
    "RAG EVAL OK", "0.9167", "0.6069", "0.6842",
    "NEGATIVE_PROOF_OVERALL=0", "S39 DOC AUDIT OK",
    "sources=64 chunks=1318 vocabulary=22771",
    "12 个 job 定义/13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S39", "### 4.41 S39", "13/13", "13 个运行 job",
    "s39-mcp-schema-additional-items-properties-report.md", "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION",
    "24 项", "26 项", "5 项", "44 类", "RAG EVAL OK", "0.9167", "0.6069", "0.6842",
    "sources=64 chunks=1318 vocabulary=22771", "additionalItems", "additionalProperties",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.41 S39") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.41 S39 must precede §5")
contains("docs/roadmap.md", [
    "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION", "S1–S39", "1.13.0", "1.12.0", "44 类", "24 项",
    "additionalItems", "additionalProperties",
])
contains("docs/sprints.md", [
    "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION", "### S39（2026-12-30", "1.13.0", "24 项", "44 类",
    "RAG EVAL OK", "0.9167", "0.6069", "0.6842", "additionalItems", "additionalProperties",
])
contains("README.md", [
    "S39", "s39-mcp-schema-additional-items-properties-report.md", "1.12.0", "S0–S39", "additionalItems", "additionalProperties",
])
contains("docs/README.zh-CN.md", [
    "s39-mcp-schema-additional-items-properties-report.md", "1.12.0", "1.13.0", "S0–S39", "44 类", "additionalItems", "additionalProperties",
])
contains("CHANGELOG.md", [
    "S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION", "1.12.0", "1.13.0", "24", "26", "44-class",
    "additionalItems", "additionalProperties",
])
contains("agent/README.md", [
    "S39", "1.12.0", "1.13.0", "24 项", "26 项", "44 类", "S39 DOC AUDIT OK",
    ".csiv/s39/doc_audit.py", "additionalItems", "additionalProperties",
])
contains("AGENTS.md", [".csiv/s39/doc_audit.py", "S39", "additionalItems", "additionalProperties"])
contains(".cursor/rules/spatial-ai.mdc", ["S39", ".csiv/s39/doc_audit.py", "additionalItems", "additionalProperties"])

'''
t = t[:old_docs_start] + new_docs + t[old_docs_end:]
# CI command already converted via global .csiv/s38 -> .csiv/s39.
t = rep(t, 'python .csiv/s39/doc_audit.py",', 'python .csiv/s39/doc_audit.py",') if False else t
(ROOT / ".csiv/s39/doc_audit.py").write_text(t, encoding="utf-8", newline="\n")
print("s39-doc-audit-written")