# ADR-0001 — 离线 RAG 检索质量评测与门禁（S34）

- **状态**：已接受
- **日期**：2026-12-28
- **任务**：`S34-RAG-RETRIEVAL-EVAL-GATE`
- **范围**：仅默认离线 BM25 配置下的检索质量评测与 CI 门禁；不改变检索算法，不改变索引格式 `INDEX_VERSION=2`，不改变默认 `embedding.enabled=false/backend="none"`。

## 背景

S30–S33 为 Agent 交付包增加了可选嵌入插件、RAG 配置结构与索引载荷校验、MCP schema 约束与组合关键字校验，但检索质量本身没有机器可裁判据：`rag.py` 只有 `query/build/stats/check/embedding-info`，现有 RAG 测试仅断言少数查询能返回某个路径，无法量化排序退化，也无法为后续检索算法或索引演进提供回归基线。

## 决策

1. **查询集与相关性**：固定 12 条领域查询（PostGIS/空间数据、RAG 嵌入与边界、MCP schema、CSIV 流程、基准汇总），每条查询声明唯一权威来源 `expected_source`（仓库相对 `.md` 路径）。相关性采用单文档二值判定：仅 `expected_source` 视为相关；支持单答案口径下指标可手算、无多相关文档理想 DCG 歧义。
2. **指标（Recall@k / MRR@k / nDCG@k）**：对每条查询调用现有 `KnowledgeIndex.search(query, k)`（`k=5`，按路径去重保留首次出现顺序），取 `expected_source` 的排名 `rank`（未进 top-k 视为 0）：
   - `recall_at_k`：12 条查询中命中 top-k 的比例均值（单查询为 1 或 0）；
   - `mrr_at_k`：命中时 `1/rank`，否则 0，对查询取均值；
   - `ndcg_at_k`：单相关文档二值 nDCG，命中时 `1/log2(rank+1)`，否则 0，对查询取均值。
3. **阈值**：默认 BM25 基线在纳入 S34 ADR/报告/过程文档后的最终语料上实测 recall=1.0000、MRR≈0.6208、nDCG≈0.7143（立项期探针语料为 0.6278/0.7201，加入 S34 文档后排序略有变化）；门禁阈值设为 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`。阈值给基线保留小幅漂移余量，同时可拦截明显退化（如多条查询掉出 top-5 或关键权威来源排名大幅下滑）。
4. **评测集校验与指标函数**：`load_eval_dataset` 严格校验对象结构、version=1、k∈[1,20]、thresholds 三键为 [0,1] 数值、queries 数量 10..100、id 唯一非空、query 非空、expected_source 为仓库相对 `.md` 且不含 `..`；任何错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2；`evaluate_retrieval(index, dataset)` 按上述口径计算三指标与逐查询 `hit_rank/top_sources`。
5. **CLI 与退出码**：`rag.py eval [--dataset ...] [--index ...] [--json]`：全部指标 ≥ 阈值输出 `RAG EVAL OK queries=... k=... recall_at_k=... mrr_at_k=... ndcg_at_k=...` 返回 0；任一指标低于阈值输出 `RAG EVAL FAIL ... failures=N` 与逐项 `metric=actual < threshold` 返回 1；数据集/IO 错误返回 2。默认实时构建索引；传入 `--index` 时使用已保存索引。
6. **CI 门禁**：`agent-delivery` 作业执行 `python agent/rag/rag.py eval`；不新增 CI job（保持 12 个 job 定义 / 13 个运行 job），`format` 仅 clang-format。负向证明新增 3 类（缺失来源、threshold 违约、畸形数据集）共 24 类。

## 后果

- 任何改变检索结果的有意变更必须同步更新评测集/阈值或提供新的 ADR 与基线证据，不得直接放宽阈值掩盖退化。
- 启用嵌入后端时 `eval` 仍可运行，但同一阈值只对默认 BM25 基线承诺；若未来默认启用嵌入或升级索引格式，需另立 ADR 重定基线。
- 不引入第三方依赖、网络、模型或新 MCP 工具/Resource；不影响 `query/build/stats/check/embedding-info` 既有输出与 C++ 基线。

## 非目标

- 不改 BM25 公式、分块/权重/短语加分或索引格式；不新增多文档相关性/人工分级标注；不做检索延迟基准；不将评测结果暴露为 MCP 工具或 Resource。

## 参考

- 规格：`.csiv/s34/规格卡.md`
- 交付报告：`docs/s34-rag-retrieval-eval-gate-report.md`
- 评测集：`agent/rag/eval_queries.json`