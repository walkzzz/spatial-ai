from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / ".csiv/s32/doc_audit.py").read_text(encoding="utf-8")
t = src
t = t.replace("S32", "S33").replace("s32", "s33")
t = t.replace("S33-MCP-SCHEMA-CONSTRAINT-EXTENSION", "S33-MCP-SCHEMA-COMBINATOR-VALIDATION")
t = t.replace("s33-mcp-schema-constraint-extension-report.md", "s33-mcp-schema-combinator-validation-report.md")
t = t.replace("1.6.0", "1.7.0")
t = t.replace("Eighteen classes", "Twenty-one classes")
t = t.replace("18 项", "19 项").replace("18 类", "21 类")
t = t.replace("### 4.34 S33", "### 4.35 S33")
t = t.replace("§4.34", "§4.35")

# Expand implementation token checks
old_impl_tail = '''    "re.search(pattern, value)",
    ".csiv\\" / \\"s33\\" / \\"doc_audit.py\\"",
    "get_benchmark_summary",
])'''
new_impl_tail = '''    "re.search(pattern, value)",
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
    ".csiv\\" / \\"s33\\" / \\"doc_audit.py\\"",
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
)'''
if old_impl_tail not in t:
    raise SystemExit("impl tail anchor not found")
t = t.replace(old_impl_tail, new_impl_tail, 1)

old_test_tokens = '''contains("agent/tests/test_agent_delivery.py", [
    "def test_mcp_schema_constraint_extension",
    "def test_mcp_boundary_validation_hardening",
    "S33-MCP-SCHEMA-COMBINATOR-VALIDATION",
    "1.7.0",
    "query must be at least 1 characters",
    "query must be at most 2000 characters",
    "query must match pattern",
])'''
new_test_tokens = '''contains("agent/tests/test_agent_delivery.py", [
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
])'''
if old_test_tokens not in t:
    raise SystemExit("test tokens anchor not found")
t = t.replace(old_test_tokens, new_test_tokens, 1)

old_neg_tokens = '''contains(".csiv/s33/negative_proof.py", [
    "Twenty-one classes", "mcp_schema_min_length", "mcp_schema_max_length",
    "mcp_schema_pattern", "mcp_tool_schema_violation",
    "rag_malformed_index_payload", "NEGATIVE_PROOF_OVERALL",
])'''
new_neg_tokens = '''contains(".csiv/s33/negative_proof.py", [
    "Twenty-one classes", "mcp_schema_min_length", "mcp_schema_max_length",
    "mcp_schema_pattern", "mcp_schema_allof", "mcp_schema_anyof", "mcp_schema_ref",
    "mcp_tool_schema_violation", "rag_malformed_index_payload", "NEGATIVE_PROOF_OVERALL",
])'''
if old_neg_tokens not in t:
    raise SystemExit("neg tokens anchor not found")
t = t.replace(old_neg_tokens, new_neg_tokens, 1)

old_report_tokens = '''contains("docs/s33-mcp-schema-combinator-validation-report.md", [
    "S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "1.7.0", "minLength", "maxLength", "pattern",
    "19 项", "20 项", "21 类",
    "NEGATIVE_PROOF_OVERALL=0", "S33 DOC AUDIT OK", "12 个 job 定义", "13 个运行 job",
])'''
new_report_tokens = '''contains("docs/s33-mcp-schema-combinator-validation-report.md", [
    "S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "1.7.0", "$ref", "allOf", "anyOf",
    "unsupported schema reference", "schema reference cycle",
    "minLength", "maxLength", "pattern",
    "19 项", "20 项", "21 类",
    "test_mcp_schema_combinator_validation",
    "NEGATIVE_PROOF_OVERALL=0", "S33 DOC AUDIT OK", "12 个 job 定义", "13 个运行 job",
])'''
if old_report_tokens not in t:
    raise SystemExit("report tokens anchor not found")
t = t.replace(old_report_tokens, new_report_tokens, 1)

out = ROOT / ".csiv/s33/doc_audit.py"
out.write_text(t, encoding="utf-8")
print("wrote", out)
for token in ["S33-MCP-SCHEMA-COMBINATOR-VALIDATION", "mcp_schema_allof", "unsupported schema reference", "S33 DOC AUDIT OK"]:
    if token not in t:
        raise SystemExit(f"missing token after generation: {token}")