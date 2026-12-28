# S35 — 离线 RAG 评测摘要与 MCP 只读暴露

- 任务编号：`S35-RAG-EVAL-SUMMARY-MCP`
- 日期：2026-12-28
- 档位：M
- 基线：`acf4fa4b1c2ec221196a2fa3372850bf08d2eceb`（S34 收口）
- 决策记录：[adr-0002-rag-eval-summary-mcp.md](adr-0002-rag-eval-summary-mcp.md)
- 规格/任务/矩阵：`.csiv/s35/规格卡.md`、`.csiv/s35/任务卡.md`、`.csiv/s35/验证矩阵.md`
- 执行报告：`.csiv/s35/执行报告.md`

## 1. 背景与目标

S34 已落地固定 12 条查询的离线 RAG 检索评测（`agent/rag/eval_queries.json`，k=5，Recall@k/MRR@k/nDCG@k 阈值 0.90/0.55/0.65）与 `python agent/rag/rag.py eval` CLI，但评测结果只存在命令输出中：没有可提交、可字段级核对新鲜度的机器可读摘要，也没有 MCP 只读入口；S34 规格卡明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格。本 Sprint 沿用 S29 benchmark summary 的“提交摘要 + check 新鲜度门禁 + MCP 只读工具/资源”模式，把 S34 评测基线沉淀为可审计资产。

## 2. 实现

### 2.1 摘要生成器与摘要文件

- 新增 `agent/rag/eval_summary.py`（仅 Python 标准库，复用 `rag.load_eval_dataset` / `rag.build_index` / `rag.evaluate_retrieval` / `rag.compare_payloads`），提供 `build_summary`、`write_summary`、`check_saved_summary` 与 `build`/`check` CLI。
- 生成 `agent/rag/eval-summary.json`（`schema_version=1`、`sprint="S35-RAG-EVAL-SUMMARY-MCP"`、`generated_by="agent/rag/eval_summary.py"`）：
  - `dataset`：仓库相对路径 `agent/rag/eval_queries.json`、文件 SHA-256、`eval_version=1`；
  - `index`：实时默认 BM25 构建的 `sources/chunks/vocabulary`；
  - `evaluation`：S34 `evaluate_retrieval` 完整结果（`k/query_count/thresholds/metrics/passed/failures/queries`，逐查询保留 `id/query/expected_source/hit_rank/recall/mrr/ndcg/top_sources`）。
- 默认 BM25 配置、索引格式 `INDEX_VERSION=2`、`embedding.enabled=false`/`backend="none"`、评测集 12 条与阈值 0.90/0.55/0.65 均不变。S35 文档入库后最终语料实测基线为 `queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`（S34 历史基线为 recall 1.0、MRR 0.6208、nDCG 0.7143；变化来自新增 S35 文档进入检索语料，不是算法或阈值变更，以最终重建索引与重新生成摘要为准）。

### 2.2 新鲜度与退出码

- `build` 写入摘要并输出 `RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=... mrr_at_k=... ndcg_at_k=...`，rc0。
- `check` 实时重算并与已存摘要做字段级比较：
  - 一致且实时 `evaluation.passed=true`：`RAG EVAL SUMMARY CHECK OK path=... queries=12 recall_at_k=... mrr_at_k=... ndcg_at_k=...`，rc0；
  - 差异或实时评测不通过：`RAG EVAL SUMMARY CHECK FAIL path=... mismatches=N` 并逐项点名（如 `evaluation.metrics.mrr_at_k`、`evaluation.queries[0].hit_rank`），rc1；
  - 摘要缺失/非法 JSON/非对象 JSON：`RAG EVAL SUMMARY CHECK FAIL path=... error=...`，rc2；构建时数据集错误输出 `RAG ERROR ...`，rc2；均无 traceback。

### 2.3 MCP 只读工具与资源

- `agent/mcp/server.py` 升至 `SERVER_VERSION="1.8.0"`，新增第 13 个只读工具 `get_rag_eval_summary`：
  - 可选参数 `query_id`（string、`minLength=1`、`maxLength=128`、`pattern=^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`）按查询 id 精确过滤；
  - 全量返回摘要路径、schema/sprint/generated_by、dataset、index、metrics/failures、`count` 与 `queries`；未知 query 返回 `isError=true` 且包含 `query not found`。
- 新增 Resource `spatialai://rag/eval-summary.json`（`application/json`），`rag` 命名空间白名单允许 `config.json` 与 `eval-summary.json`；资源条目 17→18、manifest 资源模式 10→11、工具 12→13、提示词保持 2。
- `run_doc_audit` 固定脚本与描述切至 `.csiv/s35/doc_audit.py`。

### 2.4 清单、测试、负向证明与 CI

- `agent/manifest.json` 升 `1.9.0` / `S35-RAG-EVAL-SUMMARY-MCP`，登记 `rag_eval_summary_cli`、`rag_eval_summary_json`、`rag_eval_summary_adr` 与 `rag.eval.summary`，更新 MCP 工具/资源与 `validation.rag_eval_summary_build/check`、`validation.doc_audit=.csiv/s35/doc_audit.py`。
- RAG 测试 23→26 项：新增 `TestRagEvalSummary` 3 项（`test_rag_eval_summary_build_and_check_match_live`、`test_rag_eval_summary_check_detects_stale_summary`、`test_rag_eval_summary_check_handles_missing_and_corrupt`）。
- 交付测试 19→20 项：新增 `test_mcp_rag_eval_summary_tool_and_resource`（全量/过滤/未知 query/非法 query_id/资源读取/工具与资源计数/版本断言）；benchmark 测试保持 5 项。
- 负向证明 24→28 类：新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`，全部点名失败且 `NEGATIVE_PROOF_OVERALL=0`。
- CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切至 `.csiv/s35/doc_audit.py`；保持 12 个 job 定义/13 个运行 job，`format` 仅 clang-format。

## 3. 文档与资产同步

- 新增 ADR-0002、本报告、`.csiv/s35/` 规格/任务/矩阵/审计/负向证明/验证/执行报告。
- 更新 `docs/design-development-process-overview.md`（§4.37、S0–S35）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`agent/README.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、知识库 03/05/06 与项目 Skills；重建 `agent/rag/index.json` 并重新生成 `agent/rag/eval-summary.json`。

## 4. 验证摘要

- `python agent/rag/eval_summary.py build` / `check`：一致且 `evaluation.passed=true`；
- `python agent/rag/rag.py build` / `check` / `eval`：`RAG INDEX CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；
- `python agent/rag/tests/test_rag.py -v`：26/26；`python agent/tests/test_agent_delivery.py -v`：20/20；`python agent/tests/test_benchmark_summary.py -v`：5/5；
- `python .csiv/s35/negative_proof.py`：28/28 PASS，`NEGATIVE_PROOF_OVERALL=0`；
- `python .csiv/s35/doc_audit.py`：`S35 DOC AUDIT OK`；`python agent/benchmark_summary.py check`：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；`embedding-info` 默认 `enabled=false active=false backend=none`；
- `.csiv/s35/verify.sh`（WSL）与 Windows 侧日志输出 `VERIFY_S35_OVERALL=0`，C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`；远程 CI 两绿证据见 `.csiv/s35/evidence/ci-two-green.json` 与 `.csiv/s35/执行报告.md`。

## 5. 非目标与边界

- 不修改评测集、指标口径/阈值、BM25/分块/权重、索引格式 `INDEX_VERSION=2` 或默认嵌入 `none`；
- 不新增写工具/提示词、不引入第三方依赖/网络/模型、不改 C++ 源码/项目版本号、不提升成熟度等级（`ISpatialIndex` 维持 L2）；
- 不改变 CI job 结构（12 个 job 定义/13 个运行 job）。