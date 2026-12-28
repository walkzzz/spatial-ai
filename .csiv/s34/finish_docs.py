from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def save(rel, text):
    (ROOT / rel).write_text(text, encoding="utf-8")


def rep(text, old, new, count=1, label=""):
    if old not in text:
        raise SystemExit(f"missing replacement anchor [{label or old[:60]}]: {old[:120]!r}")
    return text.replace(old, new, count)


# --- Skills ---
p = "agent/skills/spatial-ai/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s33/doc_audit.py", "python .csiv/s34/doc_audit.py").replace("python .csiv/s33/negative_proof.py", "python .csiv/s34/negative_proof.py")
t = rep(
    t,
    "   python agent/benchmark_summary.py check\n   python .csiv/s34/doc_audit.py",
    "   python agent/benchmark_summary.py check\n   python agent/rag/rag.py eval\n   python .csiv/s34/doc_audit.py",
    label="skill spatial eval command",
)
t = rep(t, "- `run_doc_audit`：执行固定 S33 文档/清单/CI 审计脚本并返回退出码与输出尾部。", "- `run_doc_audit`：执行固定 S34 文档/清单/CI 审计脚本并返回退出码与输出尾部。", label="skill spatial doc audit")
t = rep(
    t,
    "- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。",
    "- RAG 检索评测（S34）：`rag.py eval [--dataset ...] [--index ...] [--json]` 读取固定 12 条评测集，输出 Recall@k/MRR@k/nDCG@k 并按阈值（0.90/0.55/0.65）返回 0/1，数据集错误 `RAG ERROR` 返回 2；不改 BM25/索引格式与默认嵌入配置。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。",
    label="skill spatial eval contract",
)
save(p, t)

p = "agent/skills/spatial-ai-release/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s33/negative_proof.py", "python .csiv/s34/negative_proof.py").replace("python .csiv/s33/doc_audit.py", "python .csiv/s34/doc_audit.py")
t = rep(
    t,
    "交付 19 项/benchmark 5 项/RAG 20 项测试与 S33 文档审计（含 `hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 21 类负向证明）",
    "交付 19 项/benchmark 5 项/RAG 23 项测试与 S34 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 24 类负向证明）",
    label="skill release CI line",
)
t = rep(
    t,
    "python agent/benchmark_summary.py check`、`python .csiv/s34/negative_proof.py`、`python .csiv/s34/doc_audit.py` 与相关 C++ 测试。",
    "python agent/benchmark_summary.py check`、`python agent/rag/rag.py eval`、`python .csiv/s34/negative_proof.py`、`python .csiv/s34/doc_audit.py` 与相关 C++ 测试。",
    label="skill release precheck",
)
save(p, t)

# --- AGENTS.md ---
p = "AGENTS.md"
t = load(p)
t = t.replace(".csiv/s33/doc_audit.py", ".csiv/s34/doc_audit.py")
t = rep(
    t,
    "python agent/benchmark_summary.py check\npython agent/rag/rag.py query",
    "python agent/benchmark_summary.py check\npython agent/rag/rag.py eval\npython agent/rag/rag.py query",
    label="AGENTS commands eval",
)
t = rep(
    t,
    "   `python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`\n   与 `python .csiv/s34/doc_audit.py`（刷新 `agent/rag/index.json`）。",
    "   `python agent/rag/rag.py embedding-info`、`python agent/rag/rag.py eval`、\n   `python agent/benchmark_summary.py check` 与 `python .csiv/s34/doc_audit.py`（刷新 `agent/rag/index.json`）。",
    label="AGENTS hard rule 9",
)
t = rep(
    t,
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。",
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S34 固定审计脚本切 `.csiv/s34/doc_audit.py`，S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。\n- `agent/rag/eval_queries.json`：S34 固定 12 条检索评测集（k=5、单权威来源，阈值 0.90/0.55/0.65），由 `python agent/rag/rag.py eval` 执行。",
    label="AGENTS mcp/rag map",
)
save(p, t)

# --- Cursor ---
p = ".cursor/rules/spatial-ai.mdc"
t = load(p)
t = t.replace(".csiv/s33/doc_audit.py", ".csiv/s34/doc_audit.py")
t = rep(
    t,
    "run `python agent/benchmark_summary.py check`, and run `python .csiv/s34/doc_audit.py` (S33 doc audit, MCP 1.7.0; schema validation covers local `$ref`/`allOf`/`anyOf`, string `minLength`/`maxLength`/`pattern`, prompts/resources boundaries and RAG config/index payload; delivery tests 19, negative proof 21).",
    "run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, and run `python .csiv/s34/doc_audit.py` (S34 doc audit, ADR-0001 RAG retrieval eval gate: 12 queries, Recall@k/MRR@k/nDCG@k thresholds 0.90/0.55/0.65; MCP 1.7.0 schema validation; RAG tests 23, delivery tests 19, negative proof 24).",
    label="cursor S34",
)
save(p, t)

print("finished S34 skills, AGENTS and Cursor updates")