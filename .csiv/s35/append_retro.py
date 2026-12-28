from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
reports = sorted((ROOT / '.csiv').glob('复盘报告-S35-RAG-EVAL-SUMMARY-MCP-*.md'))
if not reports:
    raise SystemExit('missing S35 retrospective report')
p = reports[-1]
text = p.read_text(encoding='utf-8')
marker = '\n## S35 人工复盘结论（S35-RAG-EVAL-SUMMARY-MCP）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S35 人工复盘结论（S35-RAG-EVAL-SUMMARY-MCP）

- **交付结果**：将 S34 固定 12 条离线 RAG 评测结果沉淀为 `agent/rag/eval-summary.json`（`schema_version=1`、dataset SHA-256、实时 index 统计、完整 `evaluation`），新增 `agent/rag/eval_summary.py build/check` 字段级新鲜度与实时 `evaluation.passed=true` 门禁（一致 rc0 `RAG EVAL SUMMARY CHECK OK`、陈旧/漂移/评测不通过 rc1 点名差异、缺失/损坏/构建数据错误 rc2 无 traceback）；MCP 1.8.0 新增第 13 个只读工具 `get_rag_eval_summary`（精确 `query_id` 过滤、未知 query `isError` 含 `query not found`）与资源 `spatialai://rag/eval-summary.json`；manifest 1.9.0/S35；不改评测集/阈值/BM25/分块/权重/`INDEX_VERSION=2`/默认嵌入 none/C++ 基线。
- **测试与门禁**：RAG 测试 23→26 项、交付测试 19→20 项、benchmark 测试保持 5 项；负向证明 24→28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`（最终重建索引 sources=60 chunks=1222 vocabulary=22218）；`S35 DOC AUDIT OK checks=477 jobs=12 runtime_jobs=13`；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切 S35 审计，保持 12 job 定义/13 运行 job、`format` 仅 clang-format。
- **问题闭环**：本轮 3 项（2 minor、1 nit：摘要立项基线 0.6250/0.7180 未含全部 S35 文档最终语料变为 0.6319/0.7237；doc_audit 首轮 3 项 token 未对齐；文档同步脚本首轮 3 处锚点与现状不匹配）均 strict 关闭；累计 closed 见 `.csiv/issues.json`，blocking=false。
- **验证**：Windows/WSL RAG 26/26、交付 20/20、benchmark 5/5；`RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=60 chunks=1222 vocabulary=22218`；负向证明 28/28 `NEGATIVE_PROOF_OVERALL=0`；`S35 DOC AUDIT OK checks=477 jobs=12 runtime_jobs=13`；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；`spatialai_tests 159 test(s), 0 failure(s)`；`verify.sh` 输出 `VERIFY_S35_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s35/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s35/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：摘要只对应默认 BM25 配置与当前仓库语料，启用嵌入或升级索引格式需另立 ADR；新增/修改被索引文档后必须依次 `rag.py build` → `rag.py check/eval` → `eval_summary.py build/check` → 负向/交付测试/doc_audit，且当前文档指标以最终语料实测为准，不得改写历史 Sprint 基线；doc_audit token 必须来自真实事实源，避免把检查写成理想化字面量。
'''
p.write_text(text + section, encoding='utf-8', newline='\n')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])