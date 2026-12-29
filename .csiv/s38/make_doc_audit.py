from pathlib import Path

p = Path(r"D:\forWorkbuddy\spatial-ai\.csiv\s38\doc_audit.py")
text = p.read_text(encoding="utf-8")

def rep(old, new):
    global text
    if old not in text:
        raise SystemExit(f"missing: {old[:120]!r}")
    text = text.replace(old, new, 1)

rep('''"""S37 MCP schema `not`/conditional validation documentation, manifest and CI audit.

Deterministic, stdlib-only. Exits 0 and prints `S37 DOC AUDIT OK` when the
S37 implementation, tests, negative proof, manifest, documentation, Skills,
Rules, KB and CI job definitions match the S37 specification.
"""''', '''"""S38 MCP schema tuple items / patternProperties validation documentation, manifest and CI audit.

Deterministic, stdlib-only. Exits 0 and prints `S38 DOC AUDIT OK` when the
S38 implementation, tests, negative proof, manifest, documentation, Skills,
Rules, KB and CI job definitions match the S38 specification.
"""''')

rep('    "docs/s37-mcp-schema-conditional-negation-report.md",\n',
    '    "docs/s37-mcp-schema-conditional-negation-report.md",\n    "docs/s38-mcp-schema-tuple-items-pattern-properties-report.md",\n')
for old, new in [
    (".csiv/s37/规格卡.md", ".csiv/s38/规格卡.md"),
    (".csiv/s37/任务卡.md", ".csiv/s38/任务卡.md"),
    (".csiv/s37/验证矩阵.md", ".csiv/s38/验证矩阵.md"),
    (".csiv/s37/doc_audit.py", ".csiv/s38/doc_audit.py"),
    (".csiv/s37/negative_proof.py", ".csiv/s38/negative_proof.py"),
    (".csiv/s37/verify.sh", ".csiv/s38/verify.sh"),
    (".csiv/s37/执行报告.md", ".csiv/s38/执行报告.md"),
]:
    rep(f'    "{old}",', f'    "{new}",')

rep('check(manifest.get("task_id") == "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION", "manifest: task_id must be S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION")',
    'check(manifest.get("task_id") == "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "manifest: task_id must be S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION")')
rep('check(manifest.get("version") == "1.11.0", "manifest: version must be 1.11.0")',
    'check(manifest.get("version") == "1.12.0", "manifest: version must be 1.12.0")')
rep('check(mcp.get("server_version") == "1.10.0", "manifest: mcp.server_version must be 1.10.0")',
    'check(mcp.get("server_version") == "1.11.0", "manifest: mcp.server_version must be 1.11.0")')
rep('check(validation.get("doc_audit") == "python .csiv/s37/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s37/doc_audit.py")',
    'check(validation.get("doc_audit") == "python .csiv/s38/doc_audit.py", "manifest: validation.doc_audit must point to .csiv/s38/doc_audit.py")')

rep('    \'SERVER_VERSION = "1.10.0"\',', '    \'SERVER_VERSION = "1.11.0"\',')
rep('    "must contain unique items",\n',
    '    "must contain unique items",\n    "items tuple must be a non-empty list of schema objects",\n    "items tuple must contain schema objects",\n    "patternProperties must be an object",\n    "patternProperties pattern must be a valid regex",\n    "patternProperties values must be schema objects",\n')
rep('    \'".csiv" / "s37" / "doc_audit.py"\',', '    \'".csiv" / "s38" / "doc_audit.py"\',')
rep('"Run the fixed S37 documentation/manifest audit script (.csiv/s37/doc_audit.py)" in server_text,\n    "agent/mcp/server.py: run_doc_audit description must point to .csiv/s37/doc_audit.py",',
    '"Run the fixed S38 documentation/manifest audit script (.csiv/s38/doc_audit.py)" in server_text,\n    "agent/mcp/server.py: run_doc_audit description must point to .csiv/s38/doc_audit.py",')
rep('for stale in [".csiv/s36/doc_audit.py", ".csiv/s35/doc_audit.py", ".csiv/s34/doc_audit.py", ".csiv/s33/doc_audit.py"]:',
    'for stale in [".csiv/s37/doc_audit.py", ".csiv/s36/doc_audit.py", ".csiv/s35/doc_audit.py", ".csiv/s34/doc_audit.py", ".csiv/s33/doc_audit.py"]:')

rep('''    "def test_mcp_schema_not_and_conditional_validation",
    "def test_mcp_schema_oneof_and_array_validation",
    "def test_mcp_schema_combinator_validation",
    "def test_mcp_schema_constraint_extension",
    "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION",
    '"1.11.0"',
    '"1.10.0"',
    "S37 DOC AUDIT OK",
    ".csiv/s37/doc_audit.py",
    "oneOf must be a non-empty list",
    "must match exactly one oneOf schema",
    "must contain unique items",
    "not must be a schema object",
    "must not match the not schema",
    "if must be a schema object",
    "then must be a schema object",
    "else must be a schema object",
])''', '''    "def test_mcp_schema_tuple_items_and_pattern_properties",
    "def test_mcp_schema_not_and_conditional_validation",
    "def test_mcp_schema_oneof_and_array_validation",
    "def test_mcp_schema_combinator_validation",
    "def test_mcp_schema_constraint_extension",
    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION",
    '"1.12.0"',
    '"1.11.0"',
    ".csiv/s38/doc_audit.py",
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
])''')
rep('check(delivery_tests == 22, f"delivery tests: expected 22 test methods, got {delivery_tests}")',
    'check(delivery_tests == 23, f"delivery tests: expected 23 test methods, got {delivery_tests}")')

rep('contains(".csiv/s37/negative_proof.py", [\n    "Thirty-six classes", "mcp_schema_not", "mcp_schema_if_then",',
    'contains(".csiv/s38/negative_proof.py", [\n    "Forty classes", "mcp_schema_tuple_items", "mcp_schema_tuple_shape",\n    "mcp_schema_pattern_properties", "mcp_schema_pattern_guard",\n    "mcp_schema_not", "mcp_schema_if_then",')

rep('''    contains(rel, ["S37", "not", "if/then/else"])
contains("agent/knowledge/06-agent-tooling-and-mcp.md", [
    "22 项", "26 项", "36 类", ".csiv/s37/doc_audit.py", "S37 DOC AUDIT OK",
])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S37", ".csiv/s37/doc_audit.py", "22 项", "not", "if/then/else"])''',
'''    contains(rel, ["S38", "items", "patternProperties"])
contains("agent/knowledge/06-agent-tooling-and-mcp.md", [
    "23 项", "26 项", "40 类", ".csiv/s38/doc_audit.py", "S38 DOC AUDIT OK",
])
for rel in ["agent/skills/spatial-ai/SKILL.md", "agent/skills/spatial-ai-release/SKILL.md"]:
    contains(rel, ["S38", ".csiv/s38/doc_audit.py", "23 项", "40 类", "items", "patternProperties"])''')

rep('''contains("docs/s37-mcp-schema-conditional-negation-report.md", [
    "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION", "1.10.0", "1.11.0",
    "22", "26", "5", "36", "not", "if/then/else", "if", "then", "else",
    "RAG EVAL OK", "0.6278", "0.7201",
    "NEGATIVE_PROOF_OVERALL=0", "S37 DOC AUDIT OK",
    "12 个 job 定义/13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S37", "### 4.39 S37", "13/13", "13 个运行 job",
    "s37-mcp-schema-conditional-negation-report.md", "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION",
    "22 项", "26 项", "5 项", "36 类", "RAG EVAL OK", "0.6278", "0.7201",
    "not", "if/then/else",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.39 S37") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.39 S37 must precede §5")
contains("docs/roadmap.md", [
    "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION", "S1–S37", "1.11.0", "36 类", "RAG EVAL OK",
    "0.6278", "not", "if/then/else",
])
contains("docs/sprints.md", [
    "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION", "### S37（2026-12-28", "1.11.0", "22 项", "36 类",
    "RAG EVAL OK", "0.6278", "not", "if/then/else",
])
contains("README.md", [
    "S37", "s37-mcp-schema-conditional-negation-report.md", "1.10.0", "S0–S37", "not", "if/then/else",
])
contains("docs/README.zh-CN.md", [
    "s37-mcp-schema-conditional-negation-report.md", "1.11.0", "1.10.0", "S0–S37", "36 类", "not", "if/then/else",
])
contains("CHANGELOG.md", [
    "S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION", "1.11.0", "1.10.0", "22", "26", "36-class",
    "RAG EVAL OK", "not", "if/then/else",
])
contains("agent/README.md", [
    "S37", "1.11.0", "1.10.0", "22 项", "26 项", "36 类", "S37 DOC AUDIT OK",
    ".csiv/s37/doc_audit.py", "not", "if/then/else",
])
contains("AGENTS.md", [".csiv/s37/doc_audit.py", "S37", "not", "if/then/else"])
contains(".cursor/rules/spatial-ai.mdc", ["S37", ".csiv/s37/doc_audit.py", "not", "if/then/else"])''',
'''contains("docs/s38-mcp-schema-tuple-items-pattern-properties-report.md", [
    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "1.11.0", "1.12.0",
    "23", "26", "5", "40", "tuple", "patternProperties", "items",
    "RAG EVAL OK", "0.6278", "0.7201",
    "NEGATIVE_PROOF_OVERALL=0", "S38 DOC AUDIT OK",
    "12 个 job 定义/13 个运行 job",
])
contains("docs/design-development-process-overview.md", [
    "S0–S38", "### 4.40 S38", "13/13", "13 个运行 job",
    "s38-mcp-schema-tuple-items-pattern-properties-report.md", "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION",
    "23 项", "26 项", "5 项", "40 类", "RAG EVAL OK", "0.6278", "0.7201",
    "patternProperties", "items",
])
overview = read("docs/design-development-process-overview.md")
check(overview.find("### 4.40 S38") < overview.find("## 5. 交付前验证与质量门禁"), "overview: §4.40 S38 must precede §5")
contains("docs/roadmap.md", [
    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "S1–S38", "1.12.0", "1.11.0", "40 类",
    "patternProperties", "items",
])
contains("docs/sprints.md", [
    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "### S38（2026-12-30", "1.12.0", "23 项", "40 类",
    "RAG EVAL OK", "0.6278", "0.7201", "patternProperties", "items",
])
contains("README.md", [
    "S38", "s38-mcp-schema-tuple-items-pattern-properties-report.md", "1.11.0", "S0–S38", "patternProperties", "items",
])
contains("docs/README.zh-CN.md", [
    "s38-mcp-schema-tuple-items-pattern-properties-report.md", "1.11.0", "1.12.0", "S0–S38", "40 类", "patternProperties", "items",
])
contains("CHANGELOG.md", [
    "S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION", "1.11.0", "1.12.0", "23", "26", "40-class",
    "patternProperties", "items",
])
contains("agent/README.md", [
    "S38", "1.11.0", "1.12.0", "23 项", "26 项", "40 类", "S38 DOC AUDIT OK",
    ".csiv/s38/doc_audit.py", "patternProperties", "items",
])
contains("AGENTS.md", [".csiv/s38/doc_audit.py", "S38", "patternProperties", "items"])
contains(".cursor/rules/spatial-ai.mdc", ["S38", ".csiv/s38/doc_audit.py", "patternProperties", "items"])''')

rep('    "python .csiv/s37/doc_audit.py",\n    "actions/setup-python",',
    '    "python .csiv/s38/doc_audit.py",\n    "actions/setup-python",')
rep('print(f"S37 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")',
    'print(f"S38 DOC AUDIT OK checks={check_count} jobs={len(jobs)} runtime_jobs={runtime_jobs}")')

p.write_text(text, encoding="utf-8", newline="\n")
print("doc_audit_s38_rewritten")