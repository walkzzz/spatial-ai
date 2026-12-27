from pathlib import Path

R = Path("/mnt/d/forWorkbuddy/spatial-ai")


def rep(rel, old, new):
    p = R / rel
    t = p.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"MISSING {rel}: {old[:80]!r}")
    p.write_text(t.replace(old, new, 1), encoding="utf-8")


rep("agent/knowledge/06-agent-tooling-and-mcp.md", "`.csiv/s28/doc_audit.py`", "`.csiv/s29/doc_audit.py`")
rep("agent/knowledge/06-agent-tooling-and-mcp.md", "`python agent/rag/rag.py check` 与\n  `python .csiv/s28/doc_audit.py`；负向测试通过临时副本突变 Skills/Rules/知识库/Manifest、\n  RAG 索引陈旧/缺失与 MCP 非法参数/越权资源", "`python agent/rag/rag.py check`、`python agent/benchmark_summary.py check` 与\n  `python .csiv/s29/doc_audit.py`；负向测试通过临时副本突变 Skills/Rules/知识库/Manifest、\n  RAG 索引陈旧、benchmark 汇总陈旧/缺失与 MCP 非法参数/越权资源")
rep("agent/knowledge/06-agent-tooling-and-mcp.md", "交付测试 14 项、RAG 测试 11 项与\n  `S28 DOC AUDIT OK`", "交付测试 15 项、benchmark 测试 5 项、RAG 测试 11 项与\n  `S29 DOC AUDIT OK`")

rep("agent/skills/spatial-ai/SKILL.md", "python agent/rag/rag.py check\npython .csiv/s28/doc_audit.py", "python agent/rag/rag.py check\npython agent/benchmark_summary.py check\npython .csiv/s29/doc_audit.py")
rep("agent/skills/spatial-ai/SKILL.md", "- `run_doc_audit`：执行固定 S28 文档/清单/CI 审计脚本并返回退出码与输出尾部。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。", "- `run_doc_audit`：执行固定 S29 文档/清单/CI 审计脚本并返回退出码与输出尾部。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。\n- `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`（可按 `suite` 精确过滤，未知 suite `isError`）。")

rep("agent/skills/spatial-ai-release/SKILL.md", "  `agent-delivery` 独立执行 RAG build/check、交付/RAG 测试与 S28 文档审计，`format`", "  `agent-delivery` 独立执行 RAG build/check、`benchmark_summary.py check`、交付 15 项/benchmark 5 项/RAG 11 项测试与 S29 文档审计（含 `get_benchmark_summary` 工具），`format`")
rep("agent/skills/spatial-ai-release/SKILL.md", "python agent/rag/rag.py check 与相关 C++ 测试。", "python agent/rag/rag.py check、`python agent/benchmark_summary.py check` 与相关 C++ 测试。")
print("TAIL_OK")