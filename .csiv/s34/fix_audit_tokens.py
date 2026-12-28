from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def rep_file(rel, old, new):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    if old not in t:
        raise SystemExit(f"{rel}: missing {old[:100]!r}")
    p.write_text(t.replace(old, new, 1), encoding="utf-8")


# doc_audit token fixes
p = ROOT / ".csiv/s34/doc_audit.py"
t = p.read_text(encoding="utf-8")
t = t.replace('''    '"RAG EVAL OK"', '"RAG EVAL FAIL"', '"RAG ERROR"',
    "invalid RAG eval dataset JSON", "expected_source must be a repo-relative .md path",''',
'''    "RAG EVAL OK", "RAG EVAL FAIL", "RAG ERROR",
    "invalid RAG eval dataset JSON", "must be a repo-relative .md path",''')
p.write_text(t, encoding="utf-8")

# ADR add shorthand and function names
rep_file(
    "docs/adr-0001-rag-retrieval-eval-gate.md",
    "2. **指标**：对每条查询调用现有 `KnowledgeIndex.search(query, k)`",
    "2. **指标（Recall@k / MRR@k / nDCG@k）**：对每条查询调用现有 `KnowledgeIndex.search(query, k)`",
)
rep_file(
    "docs/adr-0001-rag-retrieval-eval-gate.md",
    "   否则 0，对查询取均值。\n3. **阈值**",
    "   否则 0，对查询取均值。\n   `load_eval_dataset` 校验数据集结构，`evaluate_retrieval` 计算三指标与逐查询明细。\n3. **阈值**",
)

# report: shorthand and test names
rep_file(
    "docs/s34-rag-retrieval-eval-gate-report.md",
    "以 23 项 RAG 测试、19 项交付测试与 24 类负向证明钉住。",
    "以 23 项 RAG 测试（`test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`）、19 项交付测试与 24 类负向证明钉住；三指标简称 Recall@k / MRR@k / nDCG@k。",
)
rep_file(
    "docs/s34-rag-retrieval-eval-gate-report.md",
    "definition `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`",
    "definition `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`",
) if False else None
# ensure shorthand explicitly present in report too
p = ROOT / "docs/s34-rag-retrieval-eval-gate-report.md"
t = p.read_text(encoding="utf-8")
if "Recall@k" not in t:
    t = t.replace("## 2. 规格与设计（S34-R1..R5）", "## 2. 规格与设计（S34-R1..R5；指标 Recall@k / MRR@k / nDCG@k）", 1)
p.write_text(t, encoding="utf-8")

# README bullet: include RAG EVAL OK/FAIL/ERROR
rep_file(
    "README.md",
    "`rag.py eval` CLI (OK/Fail/Error exit 0/1/2), RAG tests 23",
    "`rag.py eval` CLI (`RAG EVAL OK` / `RAG EVAL FAIL` / `RAG ERROR`, exit 0/1/2), RAG tests 23",
)

# agent README: mention manifest 1.8.0 in S34 section
rep_file(
    "agent/README.md",
    "### 11. 离线 RAG 检索质量评测与门禁（S34）\n\n- ADR-0001 固化口径：",
    "### 11. 离线 RAG 检索质量评测与门禁（S34）\n\n- `agent/manifest.json` 升 `1.8.0` / `S34-RAG-RETRIEVAL-EVAL-GATE` 并登记 `rag.eval`、`validation.rag_eval` 与 `.csiv/s34/doc_audit.py`；MCP `server_version` 保持 `1.7.0`。\n- ADR-0001 固化口径：",
)
print("patched doc audit token mismatches")