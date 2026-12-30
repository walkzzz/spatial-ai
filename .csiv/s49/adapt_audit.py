from pathlib import Path

p = Path(__file__).resolve().parent / "doc_audit.py"
s = p.read_text(encoding="utf-8")
s = s.replace("S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION")
s = s.replace("s47-mcp-schema-type-union-null-report.md", "s48-mcp-schema-anchor-local-ref-report.md")
s = s.replace("S47", "S48").replace("s47", "s48")
s = s.replace("4.49 S48", "4.50 S48").replace("§4.49 S48", "§4.50 S48")
s = s.replace("Eighty classes", "Eighty-four classes")
s = s.replace("expected 32 test methods", "expected 33 test methods")
s = s.replace("delivery_tests == 32", "delivery_tests == 33")
s = s.replace("32 项", "33 项").replace("80 类", "84 类").replace("80-class", "84-class")
s = s.replace('"82"', '"84"')
s = s.replace('"31", "32", "5", "26", "76", "80",', '"32", "33", "5", "26", "80", "84",')
# versions current vs historical
s = s.replace('manifest.get("version") == "1.21.0"', 'manifest.get("version") == "1.22.0"')
s = s.replace("manifest: version must be 1.21.0", "manifest: version must be 1.22.0")
s = s.replace('mcp.get("server_version") == "1.20.0"', 'mcp.get("server_version") == "1.21.0"')
s = s.replace("manifest: mcp.server_version must be 1.20.0", "manifest: mcp.server_version must be 1.21.0")
s = s.replace('SERVER_VERSION = "1.20.0"', 'SERVER_VERSION = "1.21.0"')
# test tokens block explicit
old_tokens = '''    "S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION",
    '"1.21.0"',
    '"1.20.0"',
    ".csiv/s48/doc_audit.py",
    "unevaluatedProperties must be a boolean or schema object",'''
new_tokens = '''    "def test_mcp_schema_anchor_and_local_ref_validation",
    "S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION",
    '"1.22.0"',
    '"1.21.0"',
    ".csiv/s48/doc_audit.py",
    "$anchor must be a valid anchor name",
    "duplicate schema anchor: ",
    "unsupported schema reference: ",
    "unresolved schema reference: ",
    "unevaluatedProperties must be a boolean or schema object",'''
if old_tokens not in s:
    # find current block after replacements and print context
    raise SystemExit("token block not found")
s = s.replace(old_tokens, new_tokens, 1)
# implementation tokens add anchors
s = s.replace(
    '    "def _validate_tool_arguments",\n',
    '    "def _validate_tool_arguments",\n'
    '    "_ANCHOR_NAME_RE = re.compile",\n'
    '    "def _collect_anchor_matches",\n'
    '    "duplicate schema anchor: ",\n'
    '    "$anchor must be a valid anchor name",\n',
    1,
)
# negative proof tokens
s = s.replace(
    '    "mcp_schema_anchor_ref", "mcp_schema_anchor_ref_guard", "mcp_schema_anchor_guard", "mcp_schema_anchor_shape",\n',
    '',
)
s = s.replace(
    '    "mcp_schema_unevaluated_properties", "mcp_schema_unevaluated_properties_guard",\n',
    '    "mcp_schema_anchor_ref", "mcp_schema_anchor_ref_guard",\n'
    '    "mcp_schema_anchor_guard", "mcp_schema_anchor_shape",\n'
    '    "mcp_schema_unevaluated_properties", "mcp_schema_unevaluated_properties_guard",\n',
    1,
)
# report/doc keyword checks: add $anchor and anchor_ref where current docs checks exist
s = s.replace('"type union", "null", "_SCHEMA_TYPES",', '"type union", "null", "_SCHEMA_TYPES", "$anchor", "anchor_ref", "_collect_anchor_matches", "duplicate schema anchor: ", "$anchor must be a valid anchor name", "unsupported schema reference: ", "unresolved schema reference: ",')
s = s.replace('"type union", "null",\n', '"type union", "null", "$anchor", "anchor_ref", "_collect_anchor_matches", "$anchor must be a valid anchor name", "duplicate schema anchor: ",\n')
s = s.replace('"unevaluatedProperties", "unevaluatedItems", "type union", "null"', '"unevaluatedProperties", "unevaluatedItems", "type union", "null", "$anchor", "anchor_ref", "$anchor must be a valid anchor name", "duplicate schema anchor: "')
s = s.replace('"type union", "null", "S48 DOC AUDIT OK", "33 项", "84 类"', '"type union", "null", "$anchor", "anchor_ref", "S48 DOC AUDIT OK", "33 项", "84 类"')
s = s.replace('"type union", "null", ".csiv/s48/doc_audit.py", "33 项", "84 类"', '"type union", "null", "$anchor", "anchor_ref", ".csiv/s48/doc_audit.py", "33 项", "84 类"')
s = s.replace('"type union", "null", "1.21.0"', '"type union", "null", "$anchor", "anchor_ref", "1.21.0"')
# report/overview version tokens historical chain
s = s.replace('"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "1.19.0", "1.20.0", "1.21.0",', '"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "1.20.0", "1.21.0", "1.22.0",')
s = s.replace('"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "S1–S48", "1.21.0", "1.22.0"', '"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "S1–S48", "1.21.0", "1.22.0"')
# stale audit list add s47
s = s.replace('for stale in [".csiv/s46/doc_audit.py",', 'for stale in [".csiv/s47/doc_audit.py", ".csiv/s46/doc_audit.py",')
# any remaining current manifest/server doc-version tokens during checks
s = s.replace('"1.20.0", "1.21.0", "80 类", "33 项"', '"1.21.0", "1.22.0", "84 类", "33 项"')
s = s.replace('"### S48（2026-12-30", "1.20.0", "1.21.0", "33 项", "84 类"', '"### S48（2026-12-30", "1.21.0", "1.22.0", "33 项", "84 类"')
s = s.replace('"s48-mcp-schema-anchor-local-ref-report.md", "1.20.0", "1.21.0", "S0–S48"', '"s48-mcp-schema-anchor-local-ref-report.md", "1.21.0", "1.22.0", "S0–S48"')
s = s.replace('"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "1.20.0", "1.21.0", "33", "84-class"', '"S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION", "1.21.0", "1.22.0", "33", "84-class"')
s = s.replace('"S48", "1.20.0", "1.21.0", "33 项", "84 类", "S48 DOC AUDIT OK"', '"S48", "1.21.0", "1.22.0", "33 项", "84 类", "S48 DOC AUDIT OK"')
p.write_text(s, encoding="utf-8")
print("audit adapted")
