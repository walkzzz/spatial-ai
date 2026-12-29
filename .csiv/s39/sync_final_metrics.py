from pathlib import Path

ROOT = Path(r"D:\forWorkbuddy\spatial-ai")
OLD_EVAL = "recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237"
NEW_EVAL = "recall_at_k=0.9167 mrr_at_k=0.6069 ndcg_at_k=0.6842"
OLD_STATS = "sources=63 chunks=1290 vocabulary=22650"
NEW_STATS = "sources=64 chunks=1318 vocabulary=22771"
DISCLOSE = "（S39 文档进入语料后默认 BM25 评测基线较 S38 的 1.0000/0.6319/0.7237 变为 0.9167/0.6069/0.6842，仍满足阈值 0.90/0.55/0.65 且 `passed=true`；未改检索算法、评测集与阈值，如实披露并重建索引与摘要）"

def replace(path, old, new, count=1):
    p = ROOT / path
    text = p.read_text(encoding="utf-8")
    actual = text.count(old)
    if actual < count:
        raise SystemExit(f"{path}: expected >= {count}, got {actual}: {old[:80]!r}")
    text = text.replace(old, new, count if count else -1)
    p.write_text(text, encoding="utf-8", newline="\n")

# report: targeted S39-only replacement (report contains only S39 metrics)
p = "docs/s39-mcp-schema-additional-items-properties-report.md"
replace(p, f"`RAG EVAL OK queries=12 k=5 {OLD_EVAL}`", f"`RAG EVAL OK queries=12 k=5 {NEW_EVAL}`" + DISCLOSE)
replace(p, f"`RAG INDEX CHECK OK index=agent/rag/index.json {OLD_STATS}`", f"`RAG INDEX CHECK OK index=agent/rag/index.json {NEW_STATS}`")

# overview S39 section unique context with 负向证明 44/44
p = "docs/design-development-process-overview.md"
replace(p, f"`RAG EVAL OK queries=12 k=5 {OLD_EVAL}`、负向证明 44/44", f"`RAG EVAL OK queries=12 k=5 {NEW_EVAL}`、负向证明 44/44")
replace(p, f"`RAG INDEX CHECK OK index=agent/rag/index.json {OLD_STATS}`、`embedding enabled=false", f"`RAG INDEX CHECK OK index=agent/rag/index.json {NEW_STATS}`、`embedding enabled=false")

# sprints S39 DoD unique with 44 类负向证明
p = "docs/sprints.md"
replace(p, f"`RAG EVAL OK queries=12 k=5 {OLD_EVAL}`、44 类负向证明", f"`RAG EVAL OK queries=12 k=5 {NEW_EVAL}`、44 类负向证明")

# KB05 S39 clause unique prefix
p = "agent/knowledge/05-csiv-workflow-and-gates.md"
replace(p, "由 S39 审计、交付测试 24 项与 44 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。",
           "由 S39 审计、交付测试 24 项与 44 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.6069/0.6842，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。")

print("final-metrics-synced")