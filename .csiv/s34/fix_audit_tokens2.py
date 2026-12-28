from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
missing = []


def rep(rel, old, new):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    if old not in t:
        missing.append((rel, old[:80]))
        return
    p.write_text(t.replace(old, new, 1), encoding="utf-8")


rep(
    "docs/adr-0001-rag-retrieval-eval-gate.md",
    "4. **评测集校验**：`load_eval_dataset` 严格校验对象结构",
    "4. **评测集校验与指标函数**：`load_eval_dataset` 严格校验对象结构",
)
rep(
    "docs/adr-0001-rag-retrieval-eval-gate.md",
    "任何错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2。",
    "任何错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2；`evaluate_retrieval(index, dataset)` 按上述口径计算三指标与逐查询 `hit_rank/top_sources`。",
)
rep(
    "docs/s34-rag-retrieval-eval-gate-report.md",
    "- **覆盖范围**：新增 3 项覆盖合法评测集与 CLI JSON、缺失来源/阈值违约失败与 CLI 返回 1、11 组数据集结构错误（非法 JSON、非对象、version、k、thresholds 缺键/越界、查询数不足、重复 id、空 query、`..` 来源、非 `.md` 来源）与缺失文件/CLI 返回 2 且无 traceback。",
    "- **覆盖范围**：新增 3 项（`test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`）覆盖合法评测集与 CLI JSON、缺失来源/阈值违约失败与 CLI 返回 1、11 组数据集结构错误（非法 JSON、非对象、version、k、thresholds 缺键/越界、查询数不足、重复 id、空 query、`..` 来源、非 `.md` 来源）与缺失文件/CLI 返回 2 且无 traceback；三指标简称 Recall@k / MRR@k / nDCG@k。",
)
rep(
    "docs/s34-rag-retrieval-eval-gate-report.md",
    "定义相关性为「命中该查询唯一权威 `expected_source`」、`k=5`、按返回顺序取唯一 `path` 并定位 `expected_source`；指标 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`",
    "定义相关性为「命中该查询唯一权威 `expected_source`」、`k=5`、按返回顺序定位 `expected_source`；指标 Recall@k / MRR@k / nDCG@k 即 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`",
)
rep(
    "README.md",
    "`rag.py eval` CLI (OK/Fail/Error exit 0/1/2)",
    "`rag.py eval` CLI (`RAG EVAL OK` / `RAG EVAL FAIL` / `RAG ERROR`, exit 0/1/2)",
)
rep(
    "agent/README.md",
    "### 11. 离线 RAG 检索质量评测与门禁（S34）\n\n- ADR-0001 固化口径：",
    "### 11. 离线 RAG 检索质量评测与门禁（S34）\n\n- `agent/manifest.json` 升 `1.8.0` / `S34-RAG-RETRIEVAL-EVAL-GATE`，登记 `rag.eval`、`validation.rag_eval` 与 `.csiv/s34/doc_audit.py`；MCP `server_version` 保持 `1.7.0`。\n- ADR-0001 固化口径：",
)
if missing:
    for rel, old in missing:
        print("MISSING", rel, repr(old))
    raise SystemExit(1)
print("patched remaining docs")