# S34 — 离线 RAG 检索质量评测与门禁（`S34-RAG-RETRIEVAL-EVAL-GATE`）

- **日期**：2026-12-28
- **档位**：M
- **基线**：`7d854aa`（S33 收口，MCP 1.7.0 / 交付测试 19 项 / RAG 测试 20 项 / 负向证明 21 类）
- **范围**：仅 `agent/rag/rag.py`、`agent/rag/eval_queries.json`、`agent/rag/tests/test_rag.py`、`agent/rag/index.json`、`agent/mcp/server.py`（仅 `run_doc_audit` 固定脚本切 S34，`SERVER_VERSION` 保持 1.7.0）、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`（仅版本/审计断言）、`.csiv/s34/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型/不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。

## 1. 上游信号与问题

S30–S33 为 Agent 交付包增加了可选嵌入插件、RAG 配置结构与索引载荷校验、MCP schema 字符串与组合关键字校验，但检索质量本身没有机器可裁判据：

1. `rag.py` 只有 `query/build/stats/check/embedding-info`，无法量化固定查询集的排序质量；
2. 现有 RAG 测试只断言少量查询返回某个路径，不能拦截多条查询掉出 top-k 或权威来源排名大幅下滑；
3. 检索算法/分块/权重/文档演进缺少回归基线，也无法在 CI 中形成质量门禁。

## 2. 规格与设计（S34-R1..R5）

- **S34-R1（ADR 与口径）**：新增 `docs/adr-0001-rag-retrieval-eval-gate.md`，定义相关性为「命中该查询唯一权威 `expected_source`」、`k=5`、按返回顺序定位 `expected_source`；指标 Recall@k / MRR@k / nDCG@k 即 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`；默认 BM25 配置下首轮基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143；阈值 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`。
- **S34-R2（评测集与校验）**：新增 `agent/rag/eval_queries.json`（version 1、k 5、thresholds 三指标、12 条查询，覆盖 PostGIS/空间数据、RAG 嵌入与边界、MCP schema、CSIV 与基准汇总）；`load_eval_dataset(path)` 严格校验 JSON 对象、version==1、k∈[1,20]、thresholds 三键为 [0,1] 数值、queries 数量 10..100、id 唯一非空、query 非空、expected_source 为仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
- **S34-R3（指标与阈值）**：`evaluate_retrieval(index, dataset)` 对每条查询调用现有 `index.search(query, k)`，按返回顺序定位 `expected_source` 的 chunk rank：命中则 `recall=1`、`mrr=1/rank`、`ndcg=1/log2(rank+1)`，否则均 0；聚合均值并输出 `passed`、`failures`（形如 `recall_at_k=0.9167 < 0.9500`）与逐查询 `hit_rank`/`top_sources`（按路径去重保留首次出现顺序）；全部指标 ≥ 阈值才通过。
- **S34-R4（CLI 与 CI）**：`rag.py eval [--dataset ...] [--index ...] [--json]`：通过输出 `RAG EVAL OK queries=12 k=5 recall_at_k=... mrr_at_k=... ndcg_at_k=...` 返回 0；阈值失败输出 `RAG EVAL FAIL ... failures=N` 与逐项失败返回 1；数据集错误返回 2。CI `agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 `.csiv/s34/doc_audit.py`，保持 12 个 job 定义 / 13 个运行 job，`format` 仅 clang-format。
- **S34-R5（测试/负向/清单/文档/CSIV）**：RAG 测试 20→23 项（新增评测通过+CLI JSON、缺失来源/阈值违约失败+CLI 返回 1、数据集结构校验错误+CLI 返回 2）；交付测试保持 19 项、benchmark 测试保持 5 项；`.csiv/s34/negative_proof.py` 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）；`agent/manifest.json` 升至 `1.8.0` / `S34-RAG-RETRIEVAL-EVAL-GATE` 并登记 `rag.eval` 数据集/指标/阈值、`validation.rag_eval` 与 `validation.doc_audit=.csiv/s34/doc_audit.py`；MCP `server_version` 保持 `1.7.0`；更新 S34 报告、overview §4.36、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills，重建 `agent/rag/index.json`，完成 CSIV 复盘/度量/两绿收口。

### 2.1 指标口径

| 指标 | 单查询定义 | 聚合 | 门禁阈值 |
|---|---|---|---|
| `recall_at_k` | 命中 top-k 为 1，否则 0 | 均值 | `0.90` |
| `mrr_at_k` | 命中为 `1/rank`，否则 0 | 均值 | `0.55` |
| `ndcg_at_k` | 命中为 `1/log2(rank+1)`，否则 0 | 均值 | `0.65` |

## 3. TDD 过程

- **RED**：先在 `agent/rag/tests/test_rag.py` 新增 `TestRagRetrievalEval` 3 项（共 23 项），实现前定向运行 `python agent/rag/tests/test_rag.py TestRagRetrievalEval -v` 得 `RED_RC=1`，3 项均因 `load_eval_dataset`/`evaluate_retrieval` 尚未实现而 `ImportError` 失败；证据 `.csiv/s34/evidence/red-rag.log`。
- **GREEN**：实现 `EVAL_VERSION=1`、`DEFAULT_EVAL`、`load_eval_dataset`、`evaluate_retrieval` 与 `eval` CLI 后，定向运行 `Ran 3 tests ... OK`（`TARGET_RC=0`），`python agent/rag/rag.py eval` 输出 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`；证据 `.csiv/s34/evidence/green-rag-eval-targeted.log`。
- **覆盖范围**：新增 3 项（`test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`）覆盖合法评测集与 CLI JSON、缺失来源/阈值违约失败与 CLI 返回 1、11 组数据集结构错误（非法 JSON、非对象、version、k、thresholds 缺键/越界、查询数不足、重复 id、空 query、`..` 来源、非 `.md` 来源）与缺失文件/CLI 返回 2 且无 traceback；三指标简称 Recall@k / MRR@k / nDCG@k。

## 4. 实现摘要

- `agent/rag/rag.py`：新增 `EVAL_VERSION = 1`、`DEFAULT_EVAL`、`load_eval_dataset(path, repo_root)`、`evaluate_retrieval(index, dataset)` 与 `eval` 子命令；不改变 `search()`/BM25/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`，原有 `query/build/stats/check/embedding-info` 输出兼容。
- `agent/rag/eval_queries.json`：version 1、k=5、三阈值与 12 条唯一权威来源查询；`docs/adr-0001-rag-retrieval-eval-gate.md` 固化口径、阈值、校验、CLI、CI 与非目标。
- `agent/rag/tests/test_rag.py` 23 项（既有 20 项回归保持）；`agent/tests/test_agent_delivery.py` 保持 19 项（仅同步 manifest 1.8.0/S34 与 `S34 DOC AUDIT OK`/`.csiv/s34/doc_audit.py` 断言）；benchmark 测试保持 5 项。
- `.csiv/s34/negative_proof.py`：S33 21 类 + `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset` 共 24 类，全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
- `agent/manifest.json`：`version=1.8.0`、`task_id=S34-RAG-RETRIEVAL-EVAL-GATE`、`rag.eval` 元数据、`validation.rag_eval=python agent/rag/rag.py eval`、`validation.doc_audit=python .csiv/s34/doc_audit.py`；`mcp.server_version=1.7.0`、12 工具/10 资源模式/2 提示词保持不变。
- `agent/mcp/server.py`：仅将 `run_doc_audit` 固定脚本/描述切到 `.csiv/s34/doc_audit.py`，`SERVER_VERSION="1.7.0"` 不变。
- `.github/workflows/ci.yml`：`agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 `.csiv/s34/doc_audit.py`；12 个 job 定义 / 13 个运行 job，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告与 ADR-0001，更新 `docs/design-development-process-overview.md`（§4.36）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、KB 03/05/06、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`，并重建 `agent/rag/index.json`。

## 5. 本地验证

| 检查 | 结果 |
|---|---|
| 交付测试（Windows/WSL） | 19 项通过 |
| RAG 测试（Windows/WSL） | 23 项通过 |
| benchmark 汇总测试（Windows/WSL） | 5 项通过 |
| RAG 检索评测 | `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143` |
| 负向证明 | 24 类通过，`NEGATIVE_PROOF_OVERALL=0` |
| RAG 索引 | `RAG INDEX CHECK OK`，默认 `embedding enabled=false active=false backend=none` |
| 基准汇总 | `BENCHMARK SUMMARY CHECK OK suites=4 sources=4` |
| S34 文档审计 | `S34 DOC AUDIT OK checks=404 jobs=12 runtime_jobs=13` |
| C++ 基线 | `spatialai_tests 159 test(s), 0 failure(s)` |
| WSL 全链 | `VERIFY_S34_OVERALL=0` |

## 6. CI 与收口

- **CI 结构**：12 个 job 定义 / 13 个运行 job；`agent-delivery` 执行 RAG build/check、`rag.py eval`、`embedding-info`、benchmark check、交付 19 项、benchmark 5 项、RAG 23 项与 `.csiv/s34/doc_audit.py`；`format` 仅 clang-format。
- **两绿证据**：见 `.csiv/s34/evidence/ci-two-green.json` 与 `.csiv/s34/执行报告.md` §6（收口时回填 run id）。
- **设计过程与复盘**：`.csiv/设计过程.jsonl` 含 S34 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 记录与 VERIFY addendum；复盘报告与度量按 `insufficient-data` 口径，不填 0、不估造。
- **结论**：S34 在不改变检索算法、索引格式、默认嵌入配置、MCP 工具/资源/提示词与 C++ 基线的前提下，为离线 RAG 建立可复现评测集、指标、阈值、CLI 与 CI 门禁，以 23 项 RAG 测试、19 项交付测试与 24 类负向证明钉住。
