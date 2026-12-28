from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
items = {
    "docs/sprints.md": ["### S33", "## 5. 回溯案例对照"],
    "docs/roadmap.md": ["S33（2026-12-28）", "S1–S33", "S0–S33", "S31 加固"],
    "docs/design-development-process-overview.md": [
        "S0–S33", "更新日期：2026-12-28", "### 4.35 S33",
        "## 5. 交付前验证与质量门禁", "## 6. 当前状态与后续（2026-12-28 S33）",
        "S25/S26/S27/S28/S29/S30/S31/S32/S33 收口", "Agent 交付包测试 19 项",
        "**S32/S33 交付与下一步候选**",
        "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s33/verify.sh",
        "s33-mcp-schema-combinator-validation-report.md",
    ],
    "README.md": ["docs/s33", "S33", "S0–S33"],
    "docs/README.zh-CN.md": ["s33-mcp-schema-combinator-validation-report.md", "S0–S33", "1.7.0"],
    "CHANGELOG.md": ["- S33:"],
    "agent/README.md": [
        "S33", "RAG 单测", "自检（19 项）", "负向门禁（21 类）",
        "### 10. MCP", "## 测试与验收", "S33 文档审计", "交付 19 项",
    ],
    "AGENTS.md": [".csiv/s33", "S33", "agent/rag/rag.py"],
    ".cursor/rules/spatial-ai.mdc": [".csiv/s33", "S33"],
    "agent/knowledge/03-build-test-and-ci.md": ["S33 DOC AUDIT OK"],
    "agent/knowledge/05-csiv-workflow-and-gates.md": ["S33"],
    "agent/knowledge/06-agent-tooling-and-mcp.md": ["S33", "21 类", "19 项", "20 项", "### MCP 工具 Schema 组合关键字"],
    "agent/skills/spatial-ai/SKILL.md": ["S33", ".csiv/s33"],
    "agent/skills/spatial-ai-release/SKILL.md": ["S33", ".csiv/s33"],
}
for rel, needles in items.items():
    t = (ROOT / rel).read_text(encoding="utf-8")
    print("\n===", rel, "===")
    for n in needles:
        print(("OK " if n in t else "MISS ") + repr(n))