# S30 收口报告 — Agent RAG 可选嵌入后端插件

- **任务号**：`S30-AGENT-RAG-EMBEDDING-PLUGIN`
- **日期**：2026-12-27
- **档位**：M
- **基线**：`51fbce2`（S29 收口）
- **结论**：已完成并验证（连续两绿 run `52125388552` / `caa91ea` 与 `52125983838` / `1619c38` 均 13/13；最终 HEAD run 见 `.csiv/s30/执行报告.md` §6）。

## 1. 目标与范围

S29 收口候选首项为「RAG 增加可选 embedding 后端插件（默认仍离线零依赖）」。本 Sprint 在不改变默认纯 BM25 排序/分数、不引入第三方 Python 依赖、不联网、不下载模型的前提下，为离线 RAG 增加可配置嵌入后端插件接缝与零依赖确定性 `hashed_ngram` 特征哈希后端，并补齐配置校验、CLI、索引漂移门禁、MCP/清单、测试、负向证明、CI 与文档。

范围限定：仅修改 `agent/**`、`.csiv/s30/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义 / 13 个运行 job**，`format` 仍仅 clang-format。

## 2. 设计与实现

- **插件接缝**：`agent/rag/embeddings/` 提供 `list_embedding_backends()`、`get_embedding_backend(name, options)`；插件名白名单 `^[a-z][a-z0-9_]*$`，未知 backend 抛 `unknown embedding backend: <name>`，非法名称抛 `invalid embedding backend name`。内置 `none`（默认空后端）与 `hashed_ngram`。
- **确定性特征哈希（不冒充语义模型）**：`hashed_ngram` 使用 `hashlib.blake2b`（不依赖进程随机化 `hash()`）对 ASCII 标识符字符 n-gram（含 token 与下划线子词）及 CJK bigram/trigram 做带符号稀疏哈希，输出 L2 归一化向量并提供余弦；`info()` 暴露 `kind="feature-hash"` 与维度/ngram 配置，明确为词面子特征嵌入而非学习型语义模型。
- **配置与混合打分**：`agent/rag/config.json` 增加 `embedding` 块，默认 `enabled=false`、`backend="none"`、`weight=0.5`、`min_similarity=0.15`、`dimensions=256`、`ngram_min=3`、`ngram_max=4`、`include_tokens=true`。`rag.py` 升级 `INDEX_VERSION=2`，`build_embedding_runtime()` 点名字段校验；启用且 `weight>0` 时 `score = bm25 + weight * cosine * 10 * chunk.weight`，纯嵌入候选需达到 `min_similarity`，`SearchHit.embedding_score` 记录余弦；默认关闭时搜索排序/分数逐项与 S29 一致（`embedding_score=0.0`）。
- **CLI 与漂移门禁**：新增 `python agent/rag/rag.py embedding-info [--json]`；非法配置在 `build/query/stats/embedding-info` 输出 `RAG ERROR: ...` 并退 2，`check` 返回 2 `invalid RAG config: ...`；`rag.py check` 以 `config.embedding.enabled/backend` 等字段路径点名配置漂移。
- **MCP/清单**：`agent/mcp/server.py` 升级 `1.4.0`，`search_knowledge` 说明包含可选嵌入与 `embedding_score`，`run_doc_audit` 指向 `.csiv/s30/doc_audit.py`；工具 12 / manifest 资源模式 10 / 资源条目 17 保持不变。`agent/manifest.json` 同步 S30/1.4.0/`offline-bm25+optional-hybrid-embedding` 与 `embedding` 元数据、嵌入入口。
- **CI**：`agent-delivery` 作业追加 `python agent/rag/rag.py embedding-info` 并切到 `.csiv/s30/doc_audit.py`，保持 12 个 job 定义/13 个运行 job，`format` 仅 clang-format。
- **负向证明**：`.csiv/s30/negative_proof.py` 9 类突变：原 7 类（Skills front matter、Rules 缺 R12、知识库缺文件、manifest 缺入口、RAG 索引 `chunks[0].text` 陈旧、benchmark `suites[0].dataset.records` 陈旧、benchmark 缺失路径）+ 未知 embedding backend 点名 + embedding 配置漂移点名字段；输出 9 个 `[PASS]` 与 `NEGATIVE_PROOF_OVERALL=0`。

## 3. 测试与门禁

| 项目 | 结果 |
|---|---|
| `agent/rag/tests/test_rag.py` | 18 项（Windows/WSL 均通过；新增 7 项：注册表/未知后端、确定性/归一化/相似度、拼写容错召回、默认关闭零回归、weight/min_similarity、配置校验与 CLI、配置漂移） |
| `agent/tests/test_agent_delivery.py` | 16 项（Windows/WSL 均通过；新增默认关闭与 manifest 断言；更新 1.4.0/S30 审计/RAG config 资源断言） |
| `agent/tests/test_benchmark_summary.py` | 5 项（S29 不改） |
| 负向证明 | 9 类 `NEGATIVE_PROOF_OVERALL=0` |
| RAG 索引 / 配置 | `RAG INDEX CHECK OK index=agent/rag/index.json sources=53`（chunks/vocabulary/avg_tokens 以 `agent/rag/index.json` 为准）；`embedding-info` 默认 `enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`；可用插件 `hashed_ngram,none` |
| 文档审计 | `S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13` |
| C++ 基线 | `ctest` 1/1；`spatialai_tests 159 test(s), 0 failure(s)`（无 C++ 改动） |
| 全链验证 | `wsl.exe -e bash .csiv/s30/verify.sh` → `VERIFY_S30_OVERALL=0`（日志见 `.csiv/s30/evidence/verify*.log`：RAG 18/18、交付 16/16、benchmark 5/5、负向 9/9、`RAG INDEX CHECK OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`S30 DOC AUDIT OK checks=277`、C++ 基线 159/0） |

关键行为证据：

- 默认关闭时与去掉 `embedding` 块的旧配置逐项对比，排序、分数与 `embedding_score=0.0` 完全一致。
- 开启 `hashed_ngram`（`min_similarity=0.05`）时拼写变体查询 `ourairport` 可召回 `OurAirports` 文档，默认 BM25 无结果；`weight=0` 或 `min_similarity=0.999` 时不召回。
- 临时配置 `backend="missing_backend"` 触发 `unknown embedding backend: missing_backend`，`check` 错误含 `invalid RAG config` 且退 2。
- 临时索引漂移触发 `config.embedding.backend: 'none' != 'hashed_ngram'` 与 `config.embedding.enabled: False != True`。

## 4. 远程 CI

- 首绿：run `52125388552`（head `caa91ea`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志含 `RAG INDEX CHECK OK index=agent/rag/index.json sources=53 chunks=1095 vocabulary=20821`、`embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 16 tests`、`Ran 5 tests`、`Ran 18 tests`、`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；证据 `.csiv/s30/evidence/ci-run-52125388552.json`、`ci-jobs-summary-run52125388552.txt`、`ci-run-52125388552-agent-delivery.log`、`ci-run-52125388552-format.log`。
- 第二绿：run `52125983838`（head `1619c38`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志含 `RAG INDEX CHECK OK index=agent/rag/index.json sources=53 chunks=1095 vocabulary=20827`、`embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 16 tests`、`Ran 5 tests`、`Ran 18 tests`、`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；证据 `.csiv/s30/evidence/ci-run-52125983838.json`、`ci-jobs-summary-run52125983838.txt`、`ci-run-52125983838-agent-delivery.log`、`ci-run-52125983838-format.log`；汇总 `.csiv/s30/evidence/ci-two-green.json`（`two_green=true`）。
- 最终 HEAD run 与收口证据见 `.csiv/s30/执行报告.md` §6。

## 5. 后续候选

- Agent 检查扩展到其他 CI 作业（需保持 `format` 纯 clang-format 与既有 job 数断言）。
- 负向测试扩展到 RAG 配置/资源/提示词更多边界（可复用 S30 的配置校验与临时副本模式）。
- 将嵌入插件接入真实但可离线运行的向量后端（需先完成依赖/索引格式/延迟基准 ADR，保持默认关闭与零依赖构建）。
- 将 benchmark 汇总扩展到更多公开基准或字段版本升级（需同步测试/文档与 `benchmark_summary.py check`）。
- S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。