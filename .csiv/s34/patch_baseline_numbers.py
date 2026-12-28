from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def patch(rel, pairs):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in t:
            raise SystemExit(f"{rel}: missing {old!r}")
        t = t.replace(old, new)
    p.write_text(t, encoding="utf-8")


patch("docs/adr-0001-rag-retrieval-eval-gate.md", [
    (
        "3. **阈值**：默认 BM25 基线实测 recall=1.0000、MRR≈0.6278、nDCG≈0.7201；门禁阈值设为 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`。",
        "3. **阈值**：默认 BM25 基线在纳入 S34 ADR/报告/过程文档后的最终语料上实测 recall=1.0000、MRR≈0.6208、nDCG≈0.7143（立项期探针语料为 0.6278/0.7201，加入 S34 文档后排序略有变化）；门禁阈值设为 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`。",
    ),
])
patch(".csiv/s34/规格卡.md", [
    (
        "默认 BM25 配置下基线为 recall 1.0、MRR≈0.628、nDCG≈0.720，阈值相对基线留出小幅漂移余量但能拦截明显退化。",
        "默认 BM25 配置下立项期探针基线为 recall 1.0、MRR≈0.628、nDCG≈0.720，纳入 S34 文档后的最终语料基线实测 recall=1.0、MRR≈0.6208、nDCG≈0.7143；阈值相对基线留出小幅漂移余量但能拦截明显退化。",
    ),
])
patch(".csiv/s34/验证矩阵.md", [
    (
        "recall_at_k=1.0、mrr_at_k≈0.6278、ndcg_at_k≈0.7201",
        "recall_at_k=1.0、mrr_at_k≈0.6208、ndcg_at_k≈0.7143（立项探针 0.6278/0.7201，S34 文档入库后实测）",
    ),
])
print("patched S34 baseline numbers")