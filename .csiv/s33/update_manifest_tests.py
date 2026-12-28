from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

manifest_path = ROOT / "agent/manifest.json"
text = manifest_path.read_text(encoding="utf-8")
text = text.replace('"version": "1.6.0"', '"version": "1.7.0"', 1)
text = text.replace('"task_id": "S32-MCP-SCHEMA-CONSTRAINT-EXTENSION"', '"task_id": "S33-MCP-SCHEMA-COMBINATOR-VALIDATION"', 1)
text = text.replace(
    '"description": "SpatialAI 项目 Agent 交付包：MCP 服务、项目 Skills、离线 RAG、Rules 与知识库（S32 MCP 工具 schema 字符串 minLength/maxLength/pattern 约束校验与显式声明、负向证明扩展至 18 类）。"',
    '"description": "SpatialAI 项目 Agent 交付包：MCP 服务、项目 Skills、离线 RAG、Rules 与知识库（S33 MCP 工具 schema 本地 $ref/allOf/anyOf 组合关键字校验、安全引用边界与 run_doc_audit 描述漂移修复，负向证明扩展至 21 类）。"',
    1,
)
text = text.replace('"server_version": "1.6.0"', '"server_version": "1.7.0"', 1)
text = text.replace('"doc_audit": "python .csiv/s32/doc_audit.py"', '"doc_audit": "python .csiv/s33/doc_audit.py"', 1)
manifest_path.write_text(text, encoding="utf-8")

test_path = ROOT / "agent/tests/test_agent_delivery.py"
t = test_path.read_text(encoding="utf-8")
t = t.replace("S32-MCP-SCHEMA-CONSTRAINT-EXTENSION", "S33-MCP-SCHEMA-COMBINATOR-VALIDATION")
t = t.replace('"1.6.0"', '"1.7.0"')
t = t.replace("S32 DOC AUDIT OK", "S33 DOC AUDIT OK")
test_path.write_text(t, encoding="utf-8")
print("updated manifest and test version assertions")