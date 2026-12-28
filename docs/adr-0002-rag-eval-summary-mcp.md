# ADR-0002：离线 RAG 评测摘要与 MCP 只读暴露

- 状态：Accepted
- 日期：2026-12-28
- 任务：`S35-RAG-EVAL-SUMMARY-MCP`
- 基线：`acf4fa4b1c2ec221196a2fa3372850bf08d2eceb`（S34 收口）
- 相关：`docs/adr-0001-rag-retrieval-eval-gate.md`、`docs/s34-rag-retrieval-eval-gate-report.md`

## 背景

S34 已建立固定 12 条查询的离线 RAG 检索评测（`agent/rag/eval_queries.json`，k=5，Recall@k/MRR@k/nDCG@k 阈值 0.90/0.55/0.65）与 `python agent/rag/rag.py eval` CLI。但评测结果只有 stdout/可选 JSON，既没有可提交的机器可读摘要，也没有 MCP 只读入口；客户端无法在不自行执行评测脚本的情况下读取最近一次已核对基线。S29 的 benchmark summary（`agent/benchmark_summary.py` + `agent/benchmark-summary.json` + `get_benchmark_summary` + `spatialai://benchmarks/summary.json`）已经验证“提交摘要 + 新鲜度检查 + MCP 只读暴露”的模式。S34 规格卡明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格；本 ADR 定义该扩展。

## 决策

1. **摘要文件与生成器**：新增纯标准库脚本 `agent/rag/eval_summary.py`，输出 `agent/rag/eval-summary.json`，`schema_version=1`、`sprint="S35-RAG-EVAL-SUMMARY-MCP"`、`generated_by="agent/rag/eval_summary.py"`。摘要不复刻评测算法，而是直接复用 `rag.load_eval_dataset`、`rag.build_index`、`rag.evaluate_retrieval`，记录：
   - `dataset`：仓库相对路径 `agent/rag/eval_queries.json`、文件 SHA-256、`eval_version=1`；
   - `index`：实时构建的 `sources/chunks/vocabulary`；
   - `evaluation`：S34 `evaluate_retrieval` 的完整结果（`k/query_count/thresholds/metrics/passed/failures/queries`，逐查询含 `id/query/expected_source/hit_rank/recall/mrr/ndcg/top_sources`）。
2. **新鲜度与通过门禁**：`check_saved_summary` 读取已提交摘要并用默认配置（BM25、`embedding.enabled=false/none`）实时重算，用 `rag.compare_payloads` 做字段级差异比较；只要存在差异或实时 `evaluation.passed=false` 就判定失败。退出码约定：一致且通过 rc0 输出 `RAG EVAL SUMMARY CHECK OK ...`；陈旧/漂移/评测不通过 rc1 输出 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 并逐项点名差异（如 `evaluation.metrics.mrr_at_k`、`evaluation.queries[0].hit_rank`）；摘要缺失、非法 JSON、非对象 rc2 输出 `RAG EVAL SUMMARY CHECK FAIL ... error=...`；构建时数据集不可用 rc2 输出 `RAG ERROR ...`，均不输出 traceback。
3. **MCP 只读暴露**：`agent/mcp/server.py` 新增只读工具 `get_rag_eval_summary`，可选参数 `query_id`（schema：string、minLength=1、maxLength=128、pattern `^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`）按查询 id 精确过滤；未知 query 返回 `isError=true` 且包含 `query not found`；新增资源 `spatialai://rag/eval-summary.json`（`application/json`）。`SERVER_VERSION` 升至 `1.8.0`；`run_doc_audit` 固定指向 `.csiv/s35/doc_audit.py`。
4. **契约与门禁同步**：`agent/manifest.json` 升至 `1.9.0`（task `S35-RAG-EVAL-SUMMARY-MCP`），登记新工具/资源/入口与校验；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切换 S35 文档审计；RAG/交付测试与负向证明扩展覆盖摘要与 MCP 正负路径。

## 理由

- 复用 S34 评测函数与 S29 摘要模式，避免双份算法/口径漂移；任何评测集、索引或阈值变化都会通过字段级差异暴露为陈旧。
- 提交 JSON 摘要让 Agent/CI/评审无需执行检索即可读取基线指标与逐查询明细，同时新鲜度门禁确保摘要不能被手改成“看起来通过”。
- 只读 MCP 工具与资源保持 S31–S34 的边界收紧策略：严格参数 schema、精确白名单资源、未知输入明确报错，不引入写路径。
- 保持纯标准库、离线、零新增依赖与零 C++ 变更，符合项目默认边界。

## 非目标

- 不修改评测集、指标定义、阈值、BM25 实现、索引格式（`INDEX_VERSION=2`）或嵌入后端默认值。
- 不新增写工具/提示词、不引入远程服务/模型/第三方依赖、不改 C++ 源码或项目版本号。
- 不承诺摘要代表其他语料、其他配置或未来嵌入后端的结果；摘要只对应默认 BM25 配置与当前仓库语料。
- 不改变 CI job 结构（12 个 job 定义/13 个运行 job）。

## 后果

- 新增 `agent/rag/eval-summary.json` 需在文档/Agent 资产或评测集变化后重建 RAG 索引并重新运行 `python agent/rag/eval_summary.py build`，否则 `check` 与 CI 会失败；这是预期的防陈旧反馈。
- MCP 工具总数 13、资源模式 11、资源条目 18、server 1.8.0、manifest 1.9.0；客户端可读取摘要并按 `query_id` 定位单条评测详情。
- 摘要中 `metrics.mrr_at_k/ndcg_at_k` 随入库文档语料变化可能轻微波动；以最终提交语料实测值与重新生成的摘要为准，在报告中如实记录。

## 验证

- RAG 测试 26 项（新增 `TestRagEvalSummary` 3 项）、交付测试 20 项（新增 MCP 摘要工具/资源测试）、benchmark 测试 5 项。
- 负向证明 28 类，新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`。
- `python agent/rag/eval_summary.py build/check`、`python agent/rag/rag.py build/check/eval`、`.csiv/s35/doc_audit.py`、`.csiv/s35/negative_proof.py`（28 类，全部点名失败且 `NEGATIVE_PROOF_OVERALL=0`）、`.csiv/s35/verify.sh` 与远程 CI 两绿。