from pathlib import Path
ROOT = Path(r"D:\forWorkbuddy\spatial-ai")

def edit(rel, fn):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    t2 = fn(t)
    if t2 == t:
        raise SystemExit(f"no change: {rel}")
    p.write_text(t2, encoding="utf-8", newline="\n")

# S38 report: final metrics/index stats
def fix_report(t):
    t = t.replace("mrr_at_k=0.6278 ndcg_at_k=0.7201", "mrr_at_k=0.6319 ndcg_at_k=0.7237")
    t = t.replace("`RAG INDEX CHECK OK`（最终语料统计见 `.csiv/s38/evidence/rag-check.log`）",
                  "`RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=22648`")
    return t
edit("docs/s38-mcp-schema-tuple-items-pattern-properties-report.md", fix_report)

# Overview: only S38 block metrics and index stats
def fix_overview(t):
    old = "`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、负向证明 40/40 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、"
    new = "`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、负向证明 40/40 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=22648`、"
    if old not in t:
        raise SystemExit("overview s38 validation line not found")
    return t.replace(old, new, 1)
edit("docs/design-development-process-overview.md", fix_overview)

# Sprints: S38 DoD line only
def fix_sprints(t):
    old = "`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、40 类负向证明"
    if old not in t:
        raise SystemExit("sprints S38 DoD metrics not found")
    return t.replace(old, "`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、40 类负向证明")
edit("docs/sprints.md", fix_sprints)

# KB05 S38 sentence only
def fix_kb05(t):
    old = "（最终语料默认 BM25 基线 1.0000/0.6278/0.7201，索引与摘要刷新后"
    if old not in t:
        raise SystemExit("kb05 S38 metrics not found")
    return t.replace(old, "（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后")
edit("agent/knowledge/05-csiv-workflow-and-gates.md", fix_kb05)

# doc_audit assertions: final metrics + index stats
def fix_audit(t):
    t = t.replace('"RAG EVAL OK", "0.6278", "0.7201",', '"RAG EVAL OK", "0.6319", "0.7237",')
    t = t.replace('"RAG EVAL OK", "0.6278", "0.7201", "patternProperties", "items",', '"RAG EVAL OK", "0.6319", "0.7237", "patternProperties", "items",')
    t = t.replace('"RAG EVAL OK", "0.6278", "0.7201",', '"RAG EVAL OK", "0.6319", "0.7237",')
    t = t.replace('"NEGATIVE_PROOF_OVERALL=0", "S38 DOC AUDIT OK",\n    "12 个 job 定义/13 个运行 job",',
                  '"NEGATIVE_PROOF_OVERALL=0", "S38 DOC AUDIT OK",\n    "sources=63 chunks=1290 vocabulary=22648",\n    "12 个 job 定义/13 个运行 job",')
    return t
edit(".csiv/s38/doc_audit.py", fix_audit)
print("metrics-docs-sync-ok")