from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
src = (ROOT / ".csiv/s32/negative_proof.py").read_text(encoding="utf-8")
text = src.replace(
    '"""S32 negative proof: mutate temp copies / fixtures and show validators name failures.\n\nEighteen classes (S31 fifteen plus three schema string-constraint classes):\n1-15. S31 skill/rule/manifest/RAG/benchmark/MCP/RAG payload boundaries\n16. MCP schema minLength violation (isError + tool + field + length message)\n17. MCP schema maxLength violation (isError + tool + field + length message)\n18. MCP schema pattern violation (isError + tool + field + pattern message)\n"""',
    '"""S33 negative proof: mutate temp copies / fixtures and show validators name failures.\n\nTwenty-one classes (S32 eighteen plus three schema combinator classes):\n1-18. S32 skill/rule/manifest/RAG/benchmark/MCP/RAG payload/schema constraints\n19. MCP schema allOf violation and malformed allOf\n20. MCP schema anyOf violation and malformed anyOf\n21. MCP schema local $ref resolution and external/missing/cycle rejection\n"""',
    1,
)
text = text.replace("S31-NEGATIVE-MUTATION", "S33-NEGATIVE-MUTATION")
text = text.replace('rag_spec = importlib.util.spec_from_file_location("rag_s32_negative"', 'rag_spec = importlib.util.spec_from_file_location("rag_s33_negative"')

marker = "ok = True\nfor name, passed, errs in checks:"
if marker not in text:
    raise SystemExit("aggregate marker not found")
new_checks = '''    # 19. MCP schema allOf must apply every subschema and reject malformed allOf
    s33_spec = importlib.util.spec_from_file_location("mcp_s33_negative", server)
    s33_server = importlib.util.module_from_spec(s33_spec)
    s33_spec.loader.exec_module(s33_server)
    s33_validate = s33_server._validate_tool_arguments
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
    }
    allof_errs = [
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "abcde"}) or "",
        s33_validate({"name": "fixture", "inputSchema": allof_schema}, {"value": "AB"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"allOf": "string"}}}},
            {"value": "abc"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_allof",
        "value must be at least 2 characters" in allof_errs[0]
        and "value must be at most 4 characters" in allof_errs[1]
        and "value must match pattern" in allof_errs[2]
        and "invalid schema for value: allOf must be a list" in allof_errs[3],
        allof_errs,
    ))

    # 20. MCP schema anyOf must accept at least one branch and reject malformed anyOf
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
    }
    anyof_ok = (
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": "abc"}) is None
        and s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": 3}) is None
    )
    anyof_errs = [
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": "xyz"}) or "",
        s33_validate({"name": "fixture", "inputSchema": anyof_schema}, {"value": 0}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"anyOf": []}}}},
            {"value": "a"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_anyof",
        anyof_ok
        and all("value must match at least one anyOf schema" in e for e in anyof_errs[:2])
        and "invalid schema for value: anyOf must be a non-empty list" in anyof_errs[2],
        anyof_errs,
    ))

    # 21. MCP schema local $ref must resolve, apply siblings, and reject external/missing/cycle
    ref_schema = {
        "type": "object",
        "$defs": {"base": {"type": "string", "minLength": 2, "pattern": "^[a-z]+$"}},
        "properties": {"value": {"$ref": "#/$defs/base", "maxLength": 3}},
        "required": ["value"],
    }
    ref_errs = [
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "a"}) or "",
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "abcd"}) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"$ref": "https://example.com/s.json"}}}},
            {"value": "x"},
        ) or "",
        s33_validate(
            {"name": "fixture", "inputSchema": {"type": "object", "properties": {"value": {"$ref": "#/$defs/missing"}}}},
            {"value": "x"},
        ) or "",
        s33_validate(
            {
                "name": "fixture",
                "inputSchema": {
                    "type": "object",
                    "$defs": {"a": {"$ref": "#/$defs/b"}, "b": {"$ref": "#/$defs/a"}},
                    "properties": {"value": {"$ref": "#/$defs/a"}},
                },
            },
            {"value": "x"},
        ) or "",
    ]
    checks.append((
        "mcp_schema_ref",
        s33_validate({"name": "fixture", "inputSchema": ref_schema}, {"value": "abc"}) is None
        and "value must be at least 2 characters" in ref_errs[0]
        and "value must be at most 3 characters" in ref_errs[1]
        and "unsupported schema reference: https://example.com/s.json" in ref_errs[2]
        and "unresolved schema reference: #/$defs/missing" in ref_errs[3]
        and "schema reference cycle" in ref_errs[4],
        ref_errs,
    ))

'''
text = text.replace(marker, new_checks + marker, 1)
out = ROOT / ".csiv/s33/negative_proof.py"
out.write_text(text, encoding="utf-8")
print("wrote", out)
for token in ["Twenty-one classes", "mcp_schema_allof", "mcp_schema_anyof", "mcp_schema_ref"]:
    if token not in text:
        raise SystemExit(f"missing token: {token}")