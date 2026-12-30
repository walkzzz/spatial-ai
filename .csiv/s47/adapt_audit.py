from pathlib import Path

p = Path(__file__).resolve().parent / "doc_audit.py"
s = p.read_text(encoding="utf-8")
repls = [
    ("S46 MCP schema unevaluatedProperties and unevaluatedItems validation documentation, manifest and CI audit.",
     "S47 MCP schema type union and null validation documentation, manifest and CI audit."),
    ("Exits 0 and prints `S46 DOC AUDIT OK` when the\nS46 implementation", "Exits 0 and prints `S47 DOC AUDIT OK` when the\nS47 implementation"),
    ("match the S45 specification.", "match the S46 specification."),
    ("# 1. Required Agent / S45 files", "# 1. Required Agent / S47 files"),
    ("docs/s46-mcp-schema-unevaluated-properties-items-report.md", "docs/s47-mcp-schema-type-union-null-report.md"),
    (".csiv/s46/", ".csiv/s47/"),
    ("S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS", "S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION"),
    ('manifest.get("version") == "1.20.0"', 'manifest.get("version") == "1.21.0"'),
    ("manifest: version must be 1.20.0", "manifest: version must be 1.21.0"),
    ('SERVER_VERSION = "1.19.0"', 'SERVER_VERSION = "1.20.0"'),
    ("mcp.server_version must be 1.19.0", "mcp.server_version must be 1.20.0"),
    ('.csiv/s46/doc_audit.py', '.csiv/s47/doc_audit.py'),
    ("S46 DOC AUDIT OK", "S47 DOC AUDIT OK"),
    ("S46", "S47"),
    ("s46-mcp-schema-unevaluated-properties-items-report.md", "s47-mcp-schema-type-union-null-report.md"),
    ("1.20.0", "1.21.0"),
    ("1.19.0", "1.20.0"),
    ("31", "32"),
    ("76", "80"),
]
for a, b in repls:
    s = s.replace(a, b)
s = s.replace("Seventy-six classes", "Eighty classes")
# Implementation tokens: add S47 type tokens after _schema_type_ok
s = s.replace(
    '    "def _schema_type_ok",\n',
    '    "def _schema_type_ok",\n'
    '    "_SCHEMA_TYPES = (",\n'
    '    "expected must be a valid JSON Schema type",\n'
    '    "type must be a string or list of strings",\n'
    '    "type must be a non-empty list of valid JSON Schema types",\n'
    '    "type list must contain strings",\n'
    '    "unknown type: ', 
)
# The above token is not literal; use actual f-string source token
s = s.replace(
    '    "unknown type: ',
    '    "unknown type: ",\n'
    '    "must be one of: {expected_types}"',
)
# Test tokens: add test name and messages
s = s.replace(
    '    "def test_mcp_schema_const_and_enum_validation",\n',
    '    "def test_mcp_schema_type_union_and_null_validation",\n'
    '    "def test_mcp_schema_const_and_enum_validation",\n',
)
s = s.replace(
    '    "const must be a JSON value",\n',
    '    "type must be a string or list of strings",\n'
    '    "type must be a non-empty list of valid JSON Schema types",\n'
    '    "type list must contain strings",\n'
    '    "unknown type: bogus",\n'
    '    "arguments must be null",\n'
    '    "arguments must be one of: string, null",\n'
    '    "const must be a JSON value",\n',
)
# Negative proof tokens
s = s.replace(
    '    "mcp_schema_const", "mcp_schema_const_guard", "mcp_schema_enum", "mcp_schema_enum_guard",\n',
    '    "mcp_schema_type_null", "mcp_schema_type_null_guard",\n'
    '    "mcp_schema_type_union", "mcp_schema_type_union_guard",\n'
    '    "mcp_schema_const", "mcp_schema_const_guard", "mcp_schema_enum", "mcp_schema_enum_guard",\n',
)
# KB / skill token updates: ensure S47 type tokens are required
s = s.replace(
    'contains("agent/knowledge/03-build-test-and-ci.md", ["S47", "unevaluatedProperties", "unevaluatedItems", "S47 DOC AUDIT OK", "32 项", "80 类"])',
    'contains("agent/knowledge/03-build-test-and-ci.md", ["S47", "unevaluatedProperties", "unevaluatedItems", "type union", "null", "S47 DOC AUDIT OK", "32 项", "80 类"])',
)
s = s.replace(
    'contains("agent/knowledge/05-csiv-workflow-and-gates.md", ["S47", "unevaluatedProperties", "unevaluatedItems", ".csiv/s47/doc_audit.py", "32 项", "80 类"])',
    'contains("agent/knowledge/05-csiv-workflow-and-gates.md", ["S47", "unevaluatedProperties", "unevaluatedItems", "type union", "null", ".csiv/s47/doc_audit.py", "32 项", "80 类"])',
)
s = s.replace(
    '    "S47", "unevaluatedProperties", "unevaluatedItems", "1.20.0",\n',
    '    "S47", "unevaluatedProperties", "unevaluatedItems", "type union", "null", "1.20.0",\n',
)
s = s.replace(
    'contains(rel, ["S47", ".csiv/s47/doc_audit.py", "32 项", "80 类", "unevaluatedProperties", "unevaluatedItems", "const", "enum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minProperties", "maxProperties"])',
    'contains(rel, ["S47", ".csiv/s47/doc_audit.py", "32 项", "80 类", "unevaluatedProperties", "unevaluatedItems", "type union", "null", "const", "enum", "exclusiveMinimum", "exclusiveMaximum", "multipleOf", "minProperties", "maxProperties"])',
)
# Docs assertions: report tokens, overview section 4.49, roadmap etc
s = s.replace(
    'contains("docs/s47-mcp-schema-type-union-null-report.md", [\n'
    '    "S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "1.18.0", "1.20.0", "1.21.0",\n'
    '    "30", "32", "5", "26", "72", "80",\n'
    '    "unevaluatedProperties", "unevaluatedItems", "_collect_evaluated",\n'
    '    "unevaluatedProperties must be a boolean or schema object",\n'
    '    "unevaluatedItems must be a boolean or schema object",\n'
    '    "arguments must not contain unevaluated items",\n'
    '    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",\n'
    '    "NEGATIVE_PROOF_OVERALL=0", "S47 DOC AUDIT OK",\n'
    '    "sources=71 chunks=1501 vocabulary=23526",\n'
    '    "12 个 job 定义/13 个运行 job",\n'
    '])',
    'contains("docs/s47-mcp-schema-type-union-null-report.md", [\n'
    '    "S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "1.19.0", "1.20.0", "1.21.0",\n'
    '    "31", "32", "5", "26", "76", "80",\n'
    '    "type union", "null", "_SCHEMA_TYPES",\n'
    '    "type must be a string or list of strings",\n'
    '    "type must be a non-empty list of valid JSON Schema types",\n'
    '    "type list must contain strings",\n'
    '    "unknown type", "must be one of: string, null",\n'
    '    "RAG EVAL OK", "0.9167", "0.5903", "0.6712",\n'
    '    "NEGATIVE_PROOF_OVERALL=0", "S47 DOC AUDIT OK",\n'
    '    "sources=71 chunks=1501 vocabulary=23526",\n'
    '    "12 个 job 定义/13 个运行 job",\n'
    '])',
)
s = s.replace('"S0–S47", "### 4.48 S47"', '"S0–S47", "### 4.49 S47"')
s = s.replace('overview.find("### 4.48 S47")', 'overview.find("### 4.49 S47")')
s = s.replace("overview: §4.48 S47 must precede §5", "overview: §4.49 S47 must precede §5")
s = s.replace(
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "S1–S47", "1.20.0", "1.21.0", "80 类", "32 项",\n'
    '    "unevaluatedProperties", "unevaluatedItems", "S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION",',
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "S1–S47", "1.20.0", "1.21.0", "80 类", "32 项",\n'
    '    "type union", "null", "S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS",',
)
s = s.replace(
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "### S47（2026-12-30", "1.20.0", "1.21.0", "32 项", "80 类",\n'
    '    "RAG EVAL OK", "0.9167", "0.5903", "0.6712", "unevaluatedProperties", "unevaluatedItems",',
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "### S47（2026-12-30", "1.20.0", "1.21.0", "32 项", "80 类",\n'
    '    "RAG EVAL OK", "0.9167", "0.5903", "0.6712", "type union", "null",',
)
s = s.replace(
    '"S47", "s47-mcp-schema-type-union-null-report.md", "1.20.0", "1.21.0", "S0–S47",\n'
    '    "unevaluatedProperties", "unevaluatedItems",',
    '"S47", "s47-mcp-schema-type-union-null-report.md", "1.20.0", "1.21.0", "S0–S47",\n'
    '    "type union", "null",',
)
s = s.replace(
    '"s47-mcp-schema-type-union-null-report.md", "1.20.0", "1.21.0", "S0–S47", "80 类",\n'
    '    "unevaluatedProperties", "unevaluatedItems",',
    '"s47-mcp-schema-type-union-null-report.md", "1.20.0", "1.21.0", "S0–S47", "80 类",\n'
    '    "type union", "null",',
)
s = s.replace(
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "1.20.0", "1.21.0", "32", "80-class",\n'
    '    "unevaluatedProperties", "unevaluatedItems",',
    '"S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION", "1.20.0", "1.21.0", "32", "80-class",\n'
    '    "type union", "null",',
)
s = s.replace(
    '"S47", "1.20.0", "1.21.0", "32 项", "80 类", "S47 DOC AUDIT OK",\n'
    '    ".csiv/s47/doc_audit.py", "unevaluatedProperties", "unevaluatedItems",',
    '"S47", "1.20.0", "1.21.0", "32 项", "80 类", "S47 DOC AUDIT OK",\n'
    '    ".csiv/s47/doc_audit.py", "unevaluatedProperties", "unevaluatedItems", "type union", "null",',
)
s = s.replace(
    'contains("AGENTS.md", [".csiv/s47/doc_audit.py", "S47", "unevaluatedProperties", "unevaluatedItems"])',
    'contains("AGENTS.md", [".csiv/s47/doc_audit.py", "S47", "unevaluatedProperties", "unevaluatedItems", "type union", "null"])',
)
s = s.replace(
    'contains(".cursor/rules/spatial-ai.mdc", ["S47", ".csiv/s47/doc_audit.py", "unevaluatedProperties", "unevaluatedItems"])',
    'contains(".cursor/rules/spatial-ai.mdc", ["S47", ".csiv/s47/doc_audit.py", "unevaluatedProperties", "unevaluatedItems", "type union", "null"])',
)
p.write_text(s, encoding="utf-8")
print("adapted")
