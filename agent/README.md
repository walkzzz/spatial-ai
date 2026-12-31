# SpatialAI Agent 智能体交付包

本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、
Rules 与知识库**（S46 扩展 MCP 工具 schema `unevaluatedProperties` 与 `unevaluatedItems` 校验至 MCP 1.19.0；S45 扩展 MCP 工具 schema `const` 与 `enum` 校验至 MCP 1.18.0；S44 扩展 MCP 工具 schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 并加固 `minimum`/`maximum` 形状校验至 MCP 1.17.0；S43 扩展 MCP 工具 schema `minProperties` 与 `maxProperties` 校验至 MCP 1.16.0；S42 扩展 MCP 工具 schema `prefixItems` 与 `patternRequired` 校验至 MCP 1.15.0；S41 扩展 MCP 工具 schema `dependentSchemas`、`minContains` 与 `maxContains` 校验至 MCP 1.14.0；S40 扩展 MCP 工具 schema `dependentRequired`、`propertyNames` 与 `contains` 校验至 MCP 1.13.0；S39 扩展 MCP 工具 schema `additionalItems` 与 `additionalProperties` 校验至 MCP 1.12.0；S38 扩展元组 `items` 与 `patternProperties` 校验至 MCP 1.11.0；S37 扩展 `not` 与 `if/then/else` 条件校验至 MCP 1.10.0；S36 扩展 `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验至 MCP 1.9.0；S34 为离线 RAG 增加固定评测集、Recall@k/MRR@k/nDCG@k 指标、阈值门禁与 `rag.py eval` CLI；S35 增加 `agent/rag/eval-summary.json` + `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`）。全部组件仅依赖 Python 3 标准库 / C++ 项目现有工具，可离线运行、
可重复测试。

## 目录结构

```
AGENTS.md                        # 根级 Agent 指令入口
.cursor/rules/spatial-ai.mdc     # Cursor alwaysApply 规则
agent/
├── README.md                    # 本文件
├── manifest.json                # 机器可读交付清单
├── benchmark_summary.py         # 公开基准证据汇总/核对 CLI（S29）
├── benchmark-summary.json       # 机器可读权威基准汇总（S29）
├── mcp/
│   └── server.py                # stdio MCP 服务（JSON-RPC 2.0）
├── skills/
│   ├── spatial-ai/SKILL.md      # 项目工作流 Skill
│   ├── spatial-ai-gis/SKILL.md  # GIS/PostGIS/基准 Skill
│   └── spatial-ai-release/SKILL.md  # CSIV 收口/发布 Skill
├── rag/
│   ├── rag.py                   # 离线 BM25 RAG 核心 + 可选嵌入混合 + CLI
│   ├── eval_summary.py          # RAG 评测摘要 build/check（S35）
│   ├── eval-summary.json        # 机器可读 RAG 评测摘要（S35）
│   ├── config.json              # 语料来源、权重、切块参数与 embedding 配置
│   ├── index.json               # 预构建索引（由 build 生成）
│   ├── embeddings/              # 可选嵌入后端插件（none / hashed_ngram，S30）
│   └── tests/test_rag.py        # RAG 单测（26 项，含检索评测门禁、评测摘要、配置结构与索引载荷边界）
├── rules/
│   ├── README.md                # 规则目录（R1–R12）
│   └── rules.json               # 机器可读规则
├── knowledge/
│   ├── manifest.json            # 知识库清单
│   └── 01..06-*.md              # 六篇结构化知识
└── tests/
    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB/边界、组合、oneOf/数组与 not/条件校验自检（22 项，含评测摘要工具/资源）
    ├── test_benchmark_summary.py # 基准汇总提取/新鲜度/CLI 自检（5 项）
    └── run_agent_delivery_tests.sh
```

## 快速开始

```bash
# 1. 运行交付包自检
python agent/tests/test_agent_delivery.py

# 2. RAG 检索、索引构建与新鲜度检查
python agent/rag/rag.py stats
python agent/rag/rag.py query "PostGIS 连接池 临时表隔离" --top-k 5
python agent/rag/rag.py query "OurAirports airports.csv" --top-k 3 --json
python agent/rag/rag.py build
python agent/rag/rag.py check
python agent/rag/rag.py embedding-info

# 3. 基准汇总检查（S29）
python agent/benchmark_summary.py check

# 4. 启动 MCP stdio 服务（供 MCP 客户端连接）
python agent/mcp/server.py
```

MCP 客户端配置示例（把 `<REPO_ROOT>` 替换为本仓库绝对路径）：

```json
{
  "mcpServers": {
    "spatial-ai": {
      "command": "python",
      "args": ["<REPO_ROOT>/agent/mcp/server.py"]
    }
  }
}
```

Windows 使用 `python`，WSL/Linux 使用 `python3` 与对应路径（如
`/mnt/d/forWorkbuddy/spatial-ai/agent/mcp/server.py`）。

## 组件说明

### 1. MCP 服务（`agent/mcp/server.py`）

零第三方依赖的 stdio JSON-RPC 2.0 服务，支持 `initialize`、`tools/list`、
`tools/call`、`resources/list`、`resources/read`、`prompts/list`、`prompts/get`、`ping`。

| Tool | 用途 |
|---|---|
| `search_knowledge` | 离线 BM25 RAG 检索文档/知识库/Skills/Rules；配置启用可选嵌入后端时融合稀疏哈希余弦并返回 `embedding_score` |
| `get_document` | 在允许范围内读取 Markdown/JSON/TXT，拒绝路径穿越 |
| `list_modules` | 扫描 `modules/*`，返回 `SpatialAI::<name>` 与公开头文件 |
| `get_project_status` | 返回 git 状态与 `.csiv/state.json` 摘要 |
| `list_skills` / `get_skill` | 发现/读取 `agent/skills` |
| `git_status` | 只读 git 分支/HEAD/变更列表 |
| `run_project_check` | 运行白名单检查：`agent-tests` 或 `ctest`（`build*` 目录） |
| `get_value_ledger` | 读取 `docs/value-ledger.json`：接缝等级/判据/实测/缺口/下一步，可按 `seam` 过滤 |
| `run_doc_audit` | 执行固定 S35 文档/清单/CI 审计脚本 `.csiv/s35/doc_audit.py` |
| `check_rag_index` | 将 `agent/rag/index.json` 与实时离线构建逐字段比较（含 `config.embedding` 配置），只读返回 `passed/stats/mismatches` |
| `get_benchmark_summary` | 只读返回 `agent/benchmark-summary.json`（可选 `suite` 精确过滤；未知 suite `isError`），13 个工具之一 |
| `get_rag_eval_summary` | 只读返回 `agent/rag/eval-summary.json`（可选 `query_id` 精确过滤；未知 query `isError`），13 个工具之一 |

Resources：`spatialai://knowledge/<file>`、`spatialai://knowledge/manifest.json`、
`spatialai://skill/<name>`、`spatialai://rules/README.md`、`spatialai://rules/rules.json`、
`spatialai://ledger/value-ledger.json`、`spatialai://agent/manifest.json`、
`spatialai://agent/README.md`、`spatialai://rag/config.json`、`spatialai://rag/eval-summary.json`、`spatialai://benchmarks/summary.json`；
Prompts：`project-onboarding`、`gis-change-checklist`。

### 2. Skills（`agent/skills/`）

- `spatial-ai`：项目地图、构建/测试命令、MCP/RAG 工具路由、完成前检查。
- `spatial-ai-gis`：GIS/PostGIS/公开数据集与基准判据、已知坑位。
- `spatial-ai-release`：CSIV 规格→RED→GREEN→VERIFY→RELEASE→RETRO→CI 两绿收口。

每个 Skill 使用标准 YAML front matter（`name`、`description`），可直接安装到支持
`SKILL.md` 的 Agent 技能目录。

### 3. 离线 RAG（`agent/rag/rag.py`）

- 语料：`agent/knowledge`、`agent/skills`、`agent/rules`、`docs` 与根级文档（见 `config.json`）。
- 切块：Markdown 标题分节 + 段落切块（默认 1200 字符 / 120 overlap）。
- 打分：默认 BM25（k1=1.5, b=0.75）+ 标题加权 + 路径加权 + 短语命中加权；可选嵌入后端启用时叠加 `weight * cosine * 10 * chunk.weight`，保留零依赖默认纯 BM25 行为。
- 分词：ASCII 标识符保留完整词与下划线子词；中文 bigram；中英文混合。
- 接口：CLI（`query` / `build` / `check` / `stats` / `embedding-info` / `eval`）与 Python `KnowledgeIndex`；MCP 共用同一实现。
- 评测摘要（S35）：`agent/rag/eval_summary.py build` 生成 `agent/rag/eval-summary.json`，`check` 字段级比对实时评测并强制 `evaluation.passed=true`；缺失/损坏/构建数据集错误退 2 无 traceback。
- `check`：将已保存索引与实时构建逐字段比较（`version/config/stats/chunks`，版本 2 且含 `config.embedding`），一致退 0、陈旧退 1 并点名字段、缺失/损坏/非法配置退 2。
- 无网络请求、无外部向量库、无 API Key；嵌入后端为可选插件，默认 `enabled=false/backend=none`，内置 `hashed_ngram` 是确定性词面特征哈希（非学习型语义模型）；生成式回答由 MCP 客户端侧模型完成。

### 4. Rules（`agent/rules/` + 根入口）

- `AGENTS.md`：根级指令摘要与命令。
- `agent/rules/README.md`：完整规则 R1–R12 与使用顺序。
- `agent/rules/rules.json`：机器可读规则清单。
- `.cursor/rules/spatial-ai.mdc`：Cursor `alwaysApply` 入口。

### 5. 知识库（`agent/knowledge/`）

六篇结构化知识：项目概览、架构与模块、构建测试与 CI、GIS/PostGIS/数据集、
CSIV 流程与门禁、Agent 工具链与 MCP；清单见 `manifest.json`。RAG 默认索引这些文档，
也可通过 MCP Resources 直接读取。

### 6. 基准汇总（`agent/benchmark_summary.py` / `agent/benchmark-summary.json`，S29）

- 仅从既有 S14/S15/S25 公开基准证据日志提取 4 个 suite（GeoNames H3、GeoNames flat/R*Tree、OurAirports R*Tree/Bulk、OurAirports PostGIS），记录来源路径与 SHA-256。
- `build` 生成汇总；`check` 与实时证据逐字段比较：一致退 0 输出 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名差异字段，缺失/损坏/非对象退 2。
- MCP `get_benchmark_summary` 与 Resource `spatialai://benchmarks/summary.json` 提供只读访问；`agent-delivery` CI 作业执行 `python agent/benchmark_summary.py check`。

### 7. RAG 嵌入后端插件（`agent/rag/embeddings/`，S30）

- `config.json` 默认 `embedding.enabled=false`、`backend="none"`；插件注册表列出 `none` 与 `hashed_ngram`，插件名白名单 `^[a-z][a-z0-9_]*$`，未知 backend 抛 `unknown embedding backend: <name>`。
- `hashed_ngram` 用 `hashlib.blake2b` 稳定哈希把 ASCII 字符 n-gram 与 CJK bigram/trigram 映射为稀疏 L2 归一化向量；零第三方依赖、离线、跨进程确定，属于词面子特征嵌入，不宣称学习型语义模型。
- 启用后 `KnowledgeIndex.search()` 融合 `weight * cosine * 10 * chunk.weight`，纯嵌入候选需达到 `min_similarity`；默认关闭时 BM25 排序/分数不变，`embedding_score=0.0`。
- `python agent/rag/rag.py embedding-info [--json]` 查看配置与插件；非法配置/未知后端点名字段并退 2；`rag.py check` 点名 `config.embedding.enabled/backend` 漂移。
- `INDEX_VERSION=2` 记录索引配置嵌入口；RAG 测试 20 项覆盖注册表、确定性/归一化/相似度、拼写容错召回、默认零回归、weight/min_similarity、配置校验/CLI、配置漂移，以及 S32 配置结构与损坏索引载荷边界；S33 补齐 schema 组合关键字契约；S34 增加固定 12 条评测集与 `rag.py eval` 检索质量门禁（Recall@k/MRR@k/nDCG@k，阈值 0.90/0.55/0.65）；S35 增加 `TestRagEvalSummary` 3 项摘要构建/检查/缺失损坏测试（RAG 测试 26 项）。

### 8. MCP / RAG 边界加固（S31）

- MCP `1.5.0`：`tools/call` 在分派前按 `TOOLS[*].inputSchema` 校验必填、未知字段（`additionalProperties: false`）、类型（bool 不算 integer/number）、`enum` 与最小/最大值；违约返回 `isError=true` 工具结果并点名工具与字段；`arguments` 非对象与未知工具仍为 `-32602`。
- `prompts/get`：`name` 必须为非空字符串；按 `PROMPTS` 声明拒绝未知参数（`project-onboarding` 无参数，`gis-change-checklist` 仅可选 `goal`）；`goal` 出现时必须是字符串，否则 `-32602` 点名 `prompt argument goal must be a string`。
- `resources/read`：拒绝 query/fragment/路径分号参数、路径百分号转义、双斜杠、尾斜杠、无前导斜杠、反斜杠与控制字符，返回 `-32602` 命名原因；既有资源白名单与越权拒绝不变。
- RAG 配置：`validate_rag_config` 校验 `chunk_chars`（1..100000 非 bool 整数）、`chunk_overlap`（非负且小于 `chunk_chars`）、`bm25`（`k1` 有限 ≥0、`b` 有限 0..1）与 `sources`（`root` 字符串、`patterns` 非空字符串列表、`weight` 有限正数），错误点名字段。
- RAG 索引载荷：`validate_index_payload` 校验顶层对象、`chunks` 列表、每项对象且只含已知字段、必填字段与类型、行号关系与 `weight` 有限正数；错误含 `chunks[i]` 与字段名，CLI 经 `RAG ERROR:` 退 2 且无 traceback。
- 负向证明在 S32 阶段扩至 18 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 + S32 字符串 `minLength`/`maxLength`/`pattern` 三类）；S33 再扩至 21 类；S34 增至 24 类（新增 RAG eval 缺来源/阈值违约/畸形数据集）；S35 增至 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）。

### 9. MCP 工具 Schema 字符串约束扩展（S32）

- MCP `1.6.0`：`_validate_tool_arguments` 在类型检查后按 `expected == "string"` 依次执行 `minLength`、`maxLength`、`pattern`（`re.search`）；违约返回 `isError=true` 的工具结果并统一使用 `invalid arguments for <tool>:` 前缀，错误文本为 `<key> must be at least N characters`、`<key> must be at most N characters`、`<key> must match pattern: <pattern>`。
- 6 个字符串入参显式声明约束：`search_knowledge.query`（1..2000，`\S`）、`get_document.path`（1..512，`^[A-Za-z0-9._/-]+$`）、`get_skill.name`（1..64，`^[a-z0-9][a-z0-9-]*$`）、`run_project_check.build_dir`（1..128，`^[A-Za-z0-9][A-Za-z0-9._/-]*$`）、`get_value_ledger.seam`（1..128，`^[A-Za-z][A-Za-z0-9_]*$`）、`get_benchmark_summary.suite`（1..128，`^[a-z0-9][a-z0-9-]*$`）；处理器移除重复的非空/名称正则/字符集/反斜杠归一检查，仅保留路径/后缀/`..`/仓库内/`build*` 语义安全检查。
- `run_doc_audit` 切到 `.csiv/s32/doc_audit.py`；交付测试 17→18 项（新增 `test_mcp_schema_constraint_extension`），RAG 测试 20 项、benchmark 测试 5 项保持；负向证明新增 `mcp_schema_min_length`、`mcp_schema_max_length`、`mcp_schema_pattern` 三类共 18 类；不实现 `allOf`/`anyOf`/`$ref`，不新增数组/嵌套对象校验，工具/资源/提示词数量与默认检索行为不变。

### 10. MCP 工具 Schema 组合关键字与描述漂移修复（S33）

- MCP `1.7.0`：`_validate_tool_arguments` 递归支持同一 `inputSchema` 根内本地 `$ref`（`#`、`#/$defs/<name>`、`#/definitions/<name>`、JSON Pointer 数组下标与 `~0`/`~1` 解码）、`allOf`（依次校验全部子 schema 并返回首错）与 `anyOf`（至少一个子 schema 通过）；外部/非片段引用报 `unsupported schema reference: <ref>`，缺失指针报 `unresolved schema reference: <ref>`，循环引用报 `schema reference cycle: <ref>`，畸形组合关键字报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`。
- `$ref` 先校验引用目标再校验同级关键字；字符串 `minLength`/`maxLength`/`pattern` 与数值 `minimum`/`maximum` 在子 schema 未显式写 `type` 时按值类型生效；根级与属性级组合均支持，对象 required/unknown/properties/additionalProperties 与既有字段错误保持；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组 `items` 或新增嵌套对象约束。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`（修复 S32 遗留的描述仍写 S31 漂移）；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持；负向证明 18→21 类（新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；工具 12/资源模式 10/提示词 2 与默认检索行为不变。

### 11. 离线 RAG 检索质量评测与门禁（S34）

- `agent/manifest.json` 升 `1.8.0` / `S34-RAG-RETRIEVAL-EVAL-GATE`，登记 `rag.eval`、`validation.rag_eval` 与 `.csiv/s34/doc_audit.py`；MCP `server_version` 保持 `1.7.0`。
- ADR-0001 固化口径：固定 12 条评测查询（`agent/rag/eval_queries.json`，version 1、k=5、单权威 `expected_source`），`evaluate_retrieval` 按 `index.search(query, 5)` 的 chunk rank 计算 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`；阈值 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`，默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
- `load_eval_dataset` 严格校验 JSON 对象、version==1、k 1..20、thresholds 三键 [0,1] 数值、queries 10..100、id 唯一非空、query 非空、expected_source 仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
- `rag.py eval [--dataset ...] [--index ...] [--json]`：通过输出 `RAG EVAL OK ...` 返回 0；阈值失败输出 `RAG EVAL FAIL ... failures=N` 与逐项 `metric=actual < threshold` 返回 1；数据集/IO 错误返回 2。默认实时构建索引，`--index` 使用已保存索引。
- RAG 测试 20→23 项（新增 `test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`），交付测试 19 项、benchmark 测试 5 项保持；负向证明 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；不改 BM25/分块/权重/索引格式 2/默认嵌入 none，MCP 12 工具/10 资源模式/2 提示词与 `SERVER_VERSION=1.7.0` 不变。

### 12. 离线 RAG 评测摘要与 MCP 只读暴露（S35）

- ADR-0002（`docs/adr-0002-rag-eval-summary-mcp.md`）固定摘要 schema 与门禁：`agent/rag/eval_summary.py` 仅用标准库并复用 S34 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`；`agent/rag/eval-summary.json` 记录 `schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`generated_by=agent/rag/eval_summary.py`、`dataset.path/sha256/eval_version`、实时 `index.sources/chunks/vocabulary` 与完整 `evaluation`。
- `python agent/rag/eval_summary.py build` 输出 `RAG EVAL SUMMARY BUILT ...` 并写摘要；`check` 一致且实时 `evaluation.passed=true` 输出 `RAG EVAL SUMMARY CHECK OK ...` 退 0；陈旧/字段漂移/实时评测失败输出 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 并点名 `evaluation.metrics.*`/`evaluation.queries[*].*` 退 1；缺失/非法 JSON/非对象 JSON 输出 `... error=...` 退 2；构建时数据集错误 `RAG ERROR` 退 2，均无 traceback。
- MCP `1.8.0` 新增第 13 个只读工具 `get_rag_eval_summary`（可选 `query_id`：1..128、`^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`；未知 query 返回 `isError=true` 含 `query not found`）与资源 `spatialai://rag/eval-summary.json`（`rag` 资源白名单扩为 `config.json`/`eval-summary.json`）；`run_doc_audit` 描述与处理器切 `.csiv/s35/doc_audit.py`；资源模式 11/资源条目 18/提示词 2。
- `agent/manifest.json` 升 `1.9.0` / `S35-RAG-EVAL-SUMMARY-MCP`，登记 `rag.eval.summary`、`rag_eval_summary_cli/json/adr` 与 `rag_eval_summary_build/check`；RAG 测试 26 项、交付测试 20 项、benchmark 测试 5 项；负向证明 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；不改 BM25/分块/权重/评测集/阈值/索引格式 2/默认嵌入 none。


### 13. MCP 工具 Schema `oneOf` 与数组约束（S36）

- MCP `1.9.0`：`_validate_value_against_schema` 新增 `oneOf`（非空列表，必须恰好匹配 1 个子 schema；畸形 schema 报 `invalid schema for <label>: oneOf must be a non-empty list`，值报 `<label> must match exactly one oneOf schema`）。
- 数组校验：`items` 必须为 schema 对象（否则 `invalid schema for <label>: items must be a schema object`），逐元素按 `<label>[i]` 递归；`minItems`/`maxItems` 必须为非负整数（bool 拒绝），长度违约报 `<label> must have at least N items` / `<label> must have at most N items`；`uniqueItems` 必须为布尔，`true` 用 `json.dumps(sort_keys=True, separators=(",", ":"))` 判重并报 `<label> must contain unique items`，`false` 允许重复，`true`/`1` 不误判重复。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s36/doc_audit.py`；`agent/manifest.json` 升 `1.10.0` / `S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION`；交付测试 20→21 项（新增 `test_mcp_schema_oneof_and_array_validation`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 28→32 类（新增 `mcp_schema_oneof`、`mcp_schema_array_items`、`mcp_schema_array_length`、`mcp_schema_array_unique`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 14. MCP 工具 Schema `not` 与 `if/then/else` 条件校验（S37）

- MCP `1.10.0`：`_validate_value_against_schema` 新增 `not` 否定（非 schema 对象报 `invalid schema for <label>: not must be a schema object`，命中报 `<label> must not match the not schema`，仅值不匹配时放行）；新增 `if/then/else` 条件校验（关键字形状错误点名，`if` 命中执行 `then`、未命中执行 `else`，缺失分支放行，分支错误保留子字段错误如 `count must be >= 10`/`missing required argument: note`；无 `if` 时合法 `then`/`else` 忽略）。
- `_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误（`invalid schema for `、`unsupported schema reference: `、`unresolved schema reference: `、`schema reference cycle: `）原样透传，不吞掉畸形或远程 `$ref`；仅本地 `$ref`，不实现元组 `items`/`patternProperties`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s37/doc_audit.py`；`agent/manifest.json` 升 `1.11.0` / `S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION`；交付测试 21→22 项（新增 `test_mcp_schema_not_and_conditional_validation`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 32→36 类（新增 `mcp_schema_not`、`mcp_schema_if_then`、`mcp_schema_if_else`、`mcp_schema_conditional_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 15. MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（S38）

- MCP `1.11.0`：`_validate_value_against_schema` 支持数组元组 `items`：列表必须非空且每项为 schema 对象（空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `invalid schema for <label>: items must be a schema object`）；数组索引 `i < len(tuple)` 用 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束（不实现 `additionalItems`）。
- 对象 `patternProperties` 必须为对象（否则 `...: patternProperties must be an object`），键须编译为合法正则（否则 `...: patternProperties pattern must be a valid regex`），值须为 schema 对象（否则 `...: patternProperties values must be schema objects`）；属性值先按 `properties[key]` 校验，再按所有 `re.search` 匹配模式声明顺序叠加校验（label `<key>`）；匹配模式的键不判未知，`additionalProperties=false` 仅对未同时命中 `properties` 与任何模式的键报 `unknown argument: <key>`；`additionalProperties` 保持布尔语义，不扩展为 schema 对象；元组/模式子 schema 的结构/引用错误原样返回。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 `1.12.0` / `S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 36→40 类（新增 `mcp_schema_tuple_items`、`mcp_schema_tuple_shape`、`mcp_schema_pattern_properties`、`mcp_schema_pattern_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 16. MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（S39）

- MCP `1.12.0`：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`：仅当 `items` 为元组列表时生效；`true`/缺省放行额外元素；`false` 在存在额外元素时报 `<label> must not contain additional items`；schema 对象对索引 `i >= len(tuple)` 的额外元素按 `<label>[i]` 校验并透传子 schema 结构/引用错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时整体忽略该关键字（即使值畸形）。
- 对象 `additionalProperties` 可为布尔或 schema 对象（否则 `invalid schema for <label>: additionalProperties must be a boolean or schema object`）；命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 结构/引用错误；仅含 `additionalProperties` 的 schema 对对象值同样生效。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 `1.13.0` / `S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 40→44 类（新增 `mcp_schema_additional_items`、`mcp_schema_additional_items_guard`、`mcp_schema_additional_properties`、`mcp_schema_additional_properties_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。
### 18. MCP 工具 Schema `dependentSchemas`、`minContains` 与 `maxContains` 校验（S41）

- MCP `1.14.0`：`_validate_value_against_schema` 新增对象 `dependentSchemas`（必须为对象且值为 schema 对象，否则 `invalid schema for <label>: dependentSchemas must be an object` / `dependentSchemas values must be schema objects`；对象值含触发键时按触发键排序对整个对象递归执行对应子 schema，错误标签保持原 `<label>`，子 schema 结构/引用错误透传；仅含该关键字的 schema 对对象值生效，非对象忽略）。
- 数组 `minContains`/`maxContains` 仅在 schema 含 `contains` 时生效并仅对数组值：必须为非负整数（排除布尔），否则 `invalid schema for <label>: minContains must be a non-negative integer` / `maxContains must be a non-negative integer`；两者同时且 min>max 报 `minContains must not exceed maxContains`；默认 min=1，min==1 保持 `<label> must contain at least one matching item`，min>1 报 `<label> must contain at least {min} matching items`，超过 max 报 `<label> must contain at most {max} matching items`；`minContains=0` 允许空数组或 0 匹配，`maxContains=0` 时任一匹配元素失败；子 schema 结构/引用错误透传；无 `contains` 时 `minContains`/`maxContains`（含畸形值）被忽略。
- 不实现远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s41/doc_audit.py`；`agent/manifest.json` 升 `1.15.0` / `S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION`；交付测试 25→26 项（新增 `test_mcp_schema_dependent_schemas_min_max_contains`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 50→56 类（新增 `mcp_schema_dependent_schemas`、`mcp_schema_dependent_schemas_guard`、`mcp_schema_contains_min`、`mcp_schema_contains_min_guard`、`mcp_schema_contains_max`、`mcp_schema_contains_max_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。
### 19. MCP 工具 Schema `prefixItems` 与 `patternRequired` 校验（S42）

- MCP `1.15.0`：`_validate_value_against_schema` 新增数组 `prefixItems`（仅数组值生效；必须为非空 schema 对象列表，否则报 `invalid schema for <label>: prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；按位置校验前 N 个元素，错误标签 `<label>[i]`，首错返回；同时声明 `items` schema 对象时 `items` 仅校验 `prefixItems` 之后的额外元素，与元组 `items` 同时声明报 `prefixItems cannot be combined with tuple items`；无 `items` 时额外元素放行；子 schema 结构/引用错误透传）。
- 对象 `patternRequired`：仅对象值生效；必须为非空 regex 字符串列表，否则报 `invalid schema for <label>: patternRequired must be a non-empty list of regex strings` / `patternRequired values must be regex strings` / `patternRequired pattern must be a valid regex`；按声明顺序对每个模式要求至少一个键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`；既有逐键校验优先返回，结构畸形先于值错误；非对象忽略；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s42/doc_audit.py`；`agent/manifest.json` 升 `1.16.0` / `S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION`；交付测试 26→27 项（新增 `test_mcp_schema_prefix_items_and_pattern_required`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 56→60 类（新增 `mcp_schema_prefix_items`、`mcp_schema_prefix_items_guard`、`mcp_schema_pattern_required`、`mcp_schema_pattern_required_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 23. MCP 工具 Schema `unevaluatedProperties` 与 `unevaluatedItems` 校验（S46）

- MCP `1.19.0`：`_validate_value_against_schema` 新增 `unevaluatedProperties` 与 `unevaluatedItems`，均仅对对象/数组值生效，且必须为布尔或 schema 对象，畸形分别报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`。
- `_collect_evaluated(spec, value, root, ref_stack)` 收集已求值属性键与数组下标注记：对象侧合并 `$ref`、`allOf`、成功匹配的 `anyOf`/`oneOf`、`if`/`then`/`else`、触发的 `dependentSchemas`、`properties` 命中键、`patternProperties` 命中键、显式 `additionalProperties` 剩余键与显式 `unevaluatedProperties` 剩余键；数组侧合并 `prefixItems` 前 N 项、`items`（schema 对象覆盖尾部、元组覆盖对应位置）、`additionalItems` 尾部、`contains` 匹配成功下标与显式 `unevaluatedItems` 剩余下标。
- 对象剩余键按排序处理：schema 对象按 `<key>` 校验并透传错误，`false` 报 `unknown argument: <key>`，`true` 放行；数组剩余下标按顺序处理：schema 对象按 `<label>[i]` 校验，`false` 报 `<label> must not contain unevaluated items`，`true` 放行。
- 顺序：`type` 错误先于形状错误；既有对象/数组关键字错误先于 unevaluated 值错误；`unevaluatedProperties` 在既有对象键校验之后执行，`unevaluatedItems` 在 `uniqueItems` 之后执行；`const`/`enum` 仍在其后；子 schema 结构/引用错误透传不变；不实现远程 `$ref` 与 `$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s49/doc_audit.py`；`agent/manifest.json` 升 `1.20.0` / `S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS`；交付测试 30→31 项（新增 `test_mcp_schema_unevaluated_properties_and_items_validation`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 72→76 类（新增 `mcp_schema_unevaluated_properties`、`mcp_schema_unevaluated_properties_guard`、`mcp_schema_unevaluated_items`、`mcp_schema_unevaluated_items_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 22. MCP 工具 Schema `const` 与 `enum` 校验（S45）

- MCP `1.18.0`：`_validate_value_against_schema` 实现 `const` 与完整 `enum` 形状/值校验。
- `const`：必须为合法 JSON 值（`None`/布尔/有限 `int`/`float`/字符串/JSON 列表/字符串键 JSON 对象），否则报 `invalid schema for <label>: const must be a JSON value`；值按 `_json_values_equal` 做 JSON 语义相等比较（布尔只匹配同值布尔、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关逐值），违约报 `<label> must equal <const>`。
- `enum`：必须为非空列表且候选均为合法 JSON 值，否则报 `invalid schema for <label>: enum must be a non-empty list` / `enum values must be JSON values`；值须匹配至少一个候选（同一 `_json_values_equal`），违约报 `<label> must be one of: <choices>`（按声明顺序 `", ".join(str(...))`）。
- 顺序：`type` 先于形状；形状按 `const` → `enum` 且先于所有值错误；既有对象/数组子校验先于 `const`/`enum` 值错误；值错误按 `const` → `enum` 且先于数值/字符串关键字；`if/then/else`、`not`、`$ref`、组合器与子 schema 错误透传不变；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s45/doc_audit.py`；`agent/manifest.json` 升 `1.19.0` / `S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION`；交付测试 29→30 项（新增 `test_mcp_schema_const_and_enum_validation`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 68→72 类（新增 `mcp_schema_const`、`mcp_schema_const_guard`、`mcp_schema_enum`、`mcp_schema_enum_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 21. MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固（S44）

- MCP `1.17.0`：`_validate_value_against_schema` 数值分支要求 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 为有限数值且排除 `bool`（排除 `NaN`/`Inf`），否则报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number` / `exclusiveMinimum must be a number` / `exclusiveMaximum must be a number`；`multipleOf` 必须为有限数值、排除 `bool` 且 >0，否则报 `invalid schema for <label>: multipleOf must be a positive number`。
- 五个数值关键字仅对 JSON 数值值（`int`/`float` 且排除 `bool`）生效，非数值值（含 `bool`/字符串/字典/列表/None）忽略全部数值关键字及畸形值；`value < minimum` 报 `must be >= X`、`value > maximum` 报 `must be <= X`、`value <= exclusiveMinimum` 报 `<label> must be > X`、`value >= exclusiveMaximum` 报 `<label> must be < X`；`multipleOf` 用 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` 判定，0 与负整倍数放行，超大整数溢出回落取模，违约报 `<label> must be a multiple of X`。
- 数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 校验形状再按同序做值校验并返回首错；`type` 错误先于数值关键字；不新增 min>max 等跨关键字 schema 错误；子 schema 错误透传；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s44/doc_audit.py`；`agent/manifest.json` 升 `1.18.0` / `S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION`；交付测试 28→29 项（新增 `test_mcp_schema_numeric_constraints_validation`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 64→68 类（新增 `mcp_schema_numeric_bounds`、`mcp_schema_numeric_bounds_guard`、`mcp_schema_multiple_of`、`mcp_schema_multiple_of_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

### 20. MCP 工具 Schema `minProperties` 与 `maxProperties` 校验（S43）

- MCP `1.16.0`：`_validate_value_against_schema` 新增对象 `minProperties` 与 `maxProperties`（仅对象值生效；非对象值忽略该关键字及其畸形值）。
- `minProperties` 必须为非负整数且排除布尔，否则报 `invalid schema for <label>: minProperties must be a non-negative integer`；`len(value) < minProperties` 时报 `<label> must have at least {minProperties} properties`（`minProperties=0` 任意对象通过）。
- `maxProperties` 必须为非负整数且排除布尔，否则报 `invalid schema for <label>: maxProperties must be a non-negative integer`；`len(value) > maxProperties` 时报 `<label> must have at most {maxProperties} properties`（`maxProperties=0` 仅空对象通过）。
- 两者同时声明分别做形状校验，不新增 min>max schema 错误（与 `minItems`/`maxItems` 口径一致）；结构畸形先于任何值错误，值校验保持 `required` 优先，先 `minProperties` 后 `maxProperties` 返回首错；子 schema 错误透传；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s43/doc_audit.py`；`agent/manifest.json` 升 `1.17.0` / `S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION`；交付测试 27→28 项（新增 `test_mcp_schema_min_max_properties`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 60→64 类（新增 `mcp_schema_min_properties`、`mcp_schema_min_properties_guard`、`mcp_schema_max_properties`、`mcp_schema_max_properties_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。
### 17. MCP 工具 Schema `dependentRequired`、`propertyNames` 与 `contains` 校验（S40）

- MCP `1.13.0`：`_validate_value_against_schema` 新增对象 `dependentRequired`（必须为对象且值为字符串列表，空列表合法；触发键存在时按排序顺序检查声明的依赖键，缺失报 `missing dependent required argument: <dep>`；畸形报 `invalid schema for <label>: dependentRequired must be an object` / `dependentRequired values must be lists of strings`；仅含 `dependentRequired` 的 schema 对对象值生效，非对象忽略）。
- 对象 `propertyNames` 必须为 schema 对象（否则 `invalid schema for <label>: propertyNames must be a schema object`）；对每个键名按字符串值校验，错误标签 `property name '<key>'`（如 `property name 'Bad Key' must match pattern: ^[a-z_]+$`），子 schema 结构/引用错误透传；仅含 `propertyNames` 的 schema 对对象值生效。
- 数组 `contains` 必须为 schema 对象（否则 `invalid schema for <label>: contains must be a schema object`）；至少一个元素匹配才通过，否则报 `<label> must contain at least one matching item`（空数组失败），子 schema 结构/引用错误透传；仅含 `contains` 的 schema 对数组值生效；不实现远程 `$ref`、`minContains`/`maxContains`、`dependentSchemas`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s40/doc_audit.py`；`agent/manifest.json` 升 `1.14.0` / `S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION`；交付测试 24→25 项（新增 `test_mcp_schema_dependent_required_property_names_contains`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 44→50 类（新增 `mcp_schema_dependent_required`、`mcp_schema_dependent_required_guard`、`mcp_schema_property_names`、`mcp_schema_property_names_guard`、`mcp_schema_contains`、`mcp_schema_contains_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。


## S47 MCP 工具 Schema `type` 联合与 `null` 校验

- MCP `1.20.0`（manifest `1.21.0` / S47）：`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`，`number`/`integer` 保持排除 bool），并新增 `type union` 按声明顺序匹配（失败报 `arguments must be one of: ...`）。
- `type` 形状错误：非字符串/非列表报 `invalid schema for <label>: type must be a string or list of strings`，空列表报 `type must be a non-empty list of valid JSON Schema types`，列表含非字符串报 `type list must contain strings`，未知类型名报 `unknown type: <name>`；`type` 形状/值校验先于 `const`/`enum` 形状校验。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、benchmark 测试 5 项、负向证明 80 类（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）；不实现远程 `$ref`/`$dynamicRef`。


## S48 MCP 工具 Schema `$anchor` 与本地锚点引用

- MCP `1.21.0`（manifest `1.22.0` / S48）：`_resolve_local_ref` 支持 `#<anchor>` plain-name 本地引用（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`。
- `_collect_anchor_matches` 仅遍历 schema 位置（`properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions`、`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表、`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not`），不扫描 `const`/`enum`/`default`/`examples` 数据值；未找到报 `unresolved schema reference: #<name>`、重复报 `duplicate schema anchor: <name>`（schema 错误）、非法片段报 `unsupported schema reference: #...`、循环报 `schema reference cycle: #<name>`。
- 锚点目标参与 `_collect_evaluated`（`unevaluatedProperties`/`unevaluatedItems`）与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、benchmark 测试 5 项、负向证明 84 类（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）。


## S49 MCP 工具 Schema `$defs` 容器与元数据形状

- MCP `1.22.0`（manifest `1.23.0` / S49）：`$defs`/`definitions` 必须为对象且值为 schema 对象；`title`/`description`/`$comment` 必须为字符串，`deprecated`/`readOnly`/`writeOnly` 必须为布尔，`examples` 必须为列表且元素为合法 JSON 值，`default` 必须为合法 JSON 值。
- 校验位于 `$anchor` 之后、`allOf` 之前，固定顺序 `$defs`→`definitions`→`title`→`description`→`$comment`→`deprecated`→`readOnly`→`writeOnly`→`examples`→`default`，对所有实例值类型生效；`$ref`/`$anchor` 错误先于本组；`$defs`/`definitions` 继续作为 `#/...` 与 `#name` 引用目标并参与 `_collect_evaluated`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、benchmark 测试 5 项、负向证明 88 类。

## 测试与验收

```bash
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python agent/rag/rag.py check
python agent/rag/rag.py embedding-info
python agent/rag/rag.py eval
python agent/rag/eval_summary.py check
python agent/benchmark_summary.py check
python agent/tests/test_benchmark_summary.py -v
python .csiv/s49/doc_audit.py
bash agent/tests/run_agent_delivery_tests.sh
```

测试覆盖（交付测试 34 项、benchmark 测试 5 项、RAG 测试 26 项）：

- MCP：`initialize`、`tools/list`（13 个工具）、`tools/call`（RAG/读文档/模块/状态/越权拒绝/
  价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤/RAG 评测摘要全量与 `query_id` 过滤/未知 query 与非法 query_id `isError`，以及 schema 违约 `isError` 点名）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源，`rag/config.json` 含默认关闭的 embedding 块、`rag/eval-summary.json` 可读；严格 URI 校验）、`prompts/get`（合法与未知参数/非字符串 `goal` 负向）、`ping`、
  未知方法 `-32601`、未知资源/工具/提示词与非法 `params`/`arguments`/`uri` `-32602`。
- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、索引 `check` 一致/陈旧/缺失/损坏、路径边界、嵌入插件/混合召回/默认零回归/配置漂移、配置结构非法与索引载荷损坏（CLI 退 2 无 traceback）、固定评测集通过/阈值失败/数据错误、评测摘要构建/新鲜度字段点名/缺失损坏/CLI。
- 交付一致性：Skills front matter、Rules 数量与入口文件、知识库 manifest 完整性、
  Agent manifest 路径存在性、RAG 索引与实时语料一致、`manifest.rag.embedding` 与默认 `embedding.enabled=false`。
- 负向门禁（88 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、
  manifest 缺入口、RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词未知参数、MCP 提示词非字符串 `goal`、MCP 资源 URI query/fragment/百分号/非规范路径、MCP 工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引 index payload、RAG 评测缺来源/阈值违约/畸形数据集、RAG 评测摘要陈旧指标/缺失/损坏、MCP 摘要未知 query、MCP schema `oneOf`、数组 `items`、数组长度与 `uniqueItems`、`not` 否定、`if/then`、`if/else` 与条件关键字畸形、schema 元组 `items`、元组形状与 `patternProperties` 合法/非法模式及值、schema `additionalItems` 尾部与 `additionalProperties` 未匹配键的合法/非法/忽略/远程引用、schema `dependentRequired` 依赖与畸形形状、`propertyNames` 键名校验与畸形/远程引用、`contains` 至少一元素匹配与畸形/空数组/远程引用、schema `dependentSchemas` 触发/排序/畸形/远程引用、`minContains`/`maxContains` 计数/边界/畸形/忽略规则、schema `prefixItems` 位置校验与 `items` 尾部语义/畸形/互斥/远程引用、`patternRequired` 多模式匹配顺序/畸形/非法正则/非对象忽略/远程引用、`minProperties`/`maxProperties` 计数上下界与畸形/忽略/顺序、数值约束 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 的形状/值/顺序/忽略/溢出、`const`/`enum` 形状与 JSON 值相等（含 bool 与数值区分、`1 == 1.0`、NaN 拒绝、嵌套对象/列表相等与远程 `$ref` 透传）、`unevaluatedProperties`/`unevaluatedItems` 的布尔/schema 对象值约束、形状错误、顺序与 `$ref`/组合器/`contains` 注记、`type` 形状/null/type union（`type union` 声明顺序匹配与 `null` 仅匹配 `None`），校验器均须点名失败（不改动真实仓库资产）。
- CI：独立 `agent-delivery` 作业执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、benchmark check、交付 34 项 + benchmark 5 项 + RAG 26 项测试、S49 文档审计（`S49 DOC AUDIT OK`）；`format` 作业只做 clang-format。

## 维护约定

1. 新增/修改文档后运行 `python agent/rag/rag.py build` 刷新 `index.json`，再运行 `python agent/rag/rag.py check` 确认一致。
2. 修改 Skills/Rules/KB/MCP 后运行 `python agent/tests/test_agent_delivery.py`。
3. CI 的 `agent-delivery` 独立作业执行上述检查；`format` 作业仅执行 clang-format。
4. 不引入第三方 Python 依赖；保持离线可运行。
5. 遵守 `AGENTS.md` 与 `agent/rules/README.md`；提交时只暂存本次相关文件。

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。

S50（S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION）：MCP 1.23.0 / manifest 1.24.0；字符串 `format` 形状与 10 种格式校验（`_SUPPORTED_FORMATS`：email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex），错误文案 `format must be a string`、`unknown format: <format>`、`<label> must be a valid <format>`；交付测试 35 项、负向证明 92 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s50/doc_audit.py`，报告 [s50-mcp-schema-string-format-report.md](docs/s50-mcp-schema-string-format-report.md)，`S50 DOC AUDIT OK`。

S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）：MCP 1.24.0 / manifest 1.25.0；为字符串长度上下界与正则关键字补齐 schema-wide 形状校验（非负整数、必须为字符串且可编译正则），固定顺序位于 format 之后、allOf 之前；值校验顺序不变；交付测试 36 项、负向证明 96 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`，报告 [s51-mcp-schema-string-keyword-shape-report.md](docs/s51-mcp-schema-string-keyword-shape-report.md)，`S51 DOC AUDIT OK`。

S52（S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.25.0 / manifest 1.26.0；对象结构关键字 `properties`/`required` 的 schema-wide 形状校验位于字符串关键字形状校验之后、allOf 之前，固定顺序 `properties`→`required`（`properties` 必须对象且值为 schema 对象，`required` 必须为唯一字符串列表，空列表合法），既有对象实例校验与错误优先级不变；交付测试 37 项、负向证明 100 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s52/doc_audit.py`，报告 [s52-mcp-schema-object-structure-keyword-shape-report.md](docs/s52-mcp-schema-object-structure-keyword-shape-report.md)，`S52 DOC AUDIT OK`。

S53（S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION）：MCP 1.26.0 / manifest 1.27.0；字符串内容注解关键字 `contentEncoding`/`contentMediaType` 必须为字符串、`contentSchema` 必须为 schema 对象，schema-wide 形状校验位于对象结构关键字（`properties`/`required`）之后、`allOf` 之前，固定顺序 contentEncoding→contentMediaType→contentSchema，错误文案 `invalid schema for <label>: contentEncoding must be a string`、`contentMediaType must be a string`、`contentSchema must be a schema object`；交付测试 38 项、负向证明 104 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s53/doc_audit.py`，报告 [s53-mcp-schema-string-content-keyword-shape-report.md](docs/s53-mcp-schema-string-content-keyword-shape-report.md)，`S53 DOC AUDIT OK`。

S54（S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION）：MCP 1.27.0 / manifest 1.28.0；方言/标识关键字 `$id`/`$schema`/`$dynamicRef` 必须为字符串、`$dynamicAnchor` 必须为合法锚点名、`$vocabulary` 必须为字符串到布尔的映射对象；数组关键字 `minItems`/`maxItems` 必须为非负整数、`uniqueItems` 必须为布尔；均为 schema-wide 形状校验，`$anchor` 之后按 `$id`→`$schema`→`$dynamicRef`→`$dynamicAnchor`→`$vocabulary` 顺序、数组关键字在 `contentSchema` 之后、`allOf` 之前按 `minItems`→`maxItems`→`uniqueItems` 顺序；交付测试 39 项、负向证明 110 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s54/doc_audit.py`，报告 [s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md](docs/s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md)，`S54 DOC AUDIT OK`。

S55（S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION）：MCP 1.28.0 / manifest 1.29.0；数值关键字 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（非布尔、非 NaN/Inf）、`multipleOf` 必须为有限正数；均为 schema-wide 形状校验，位于数组关键字 `minItems`/`maxItems`/`uniqueItems` 之后、`allOf` 之前，固定顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`；错误文案 `minimum must be a number`、`maximum must be a number`、`exclusiveMinimum must be a number`、`exclusiveMaximum must be a number`、`multipleOf must be a positive number`；交付测试 40 项、负向证明 114 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s55/doc_audit.py`，报告 [s55-mcp-schema-numeric-keyword-shape-report.md](docs/s55-mcp-schema-numeric-keyword-shape-report.md)，`S55 DOC AUDIT OK`。
S56（S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.29.0 / manifest 1.30.0；数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 形状校验 schema-wide（`items` 必须 schema 对象或非空元组；`prefixItems` 必须非空 schema 对象列表且不得与元组 `items` 组合；`additionalItems`/`unevaluatedItems` 必须布尔或 schema 对象；`contains` 必须 schema 对象；`minContains`/`maxContains` 必须非负整数且 `minContains` 不得大于 `maxContains`），位于数值关键字（`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`）之后、`allOf` 之前，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`；错误文案 `items must be a schema object`、`items tuple must be a non-empty list of schema objects`、`items tuple must contain schema objects`、`prefixItems must be a non-empty list of schema objects`、`prefixItems must contain schema objects`、`prefixItems cannot be combined with tuple items`、`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`、`contains must be a schema object`、`minContains must be a non-negative integer`、`maxContains must be a non-negative integer`、`minContains must not exceed maxContains`；交付测试 41 项、负向证明 118 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s56/doc_audit.py`，报告 [s56-mcp-schema-array-structure-keyword-shape-report.md](docs/s56-mcp-schema-array-structure-keyword-shape-report.md)，`S56 DOC AUDIT OK`。
S57（S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.30.0 / manifest 1.31.0；对象结构关键字 `patternProperties`/`additionalProperties`/`unevaluatedProperties`/`dependentRequired`/`propertyNames`/`dependentSchemas`/`minProperties`/`maxProperties`/`patternRequired` 形状校验 schema-wide（`patternProperties` 必须对象且 pattern 为合法正则字符串、values 为 schema 对象；`additionalProperties`/`unevaluatedProperties` 必须布尔或 schema 对象；`dependentRequired` 必须对象且值为字符串列表；`propertyNames` 必须 schema 对象；`dependentSchemas` 必须对象且值为 schema 对象；`minProperties`/`maxProperties` 必须非负整数；`patternRequired` 必须非空正则字符串列表），位于数组结构关键字之后、`allOf` 之前，固定顺序 `patternProperties`→`additionalProperties`→`unevaluatedProperties`→`dependentRequired`→`propertyNames`→`dependentSchemas`→`minProperties`→`maxProperties`→`patternRequired`；错误文案 `patternProperties must be an object`、`patternProperties pattern must be a valid regex`、`patternProperties values must be schema objects`、`additionalProperties must be a boolean or schema object`、`unevaluatedProperties must be a boolean or schema object`、`dependentRequired must be an object`、`dependentRequired values must be lists of strings`、`propertyNames must be a schema object`、`dependentSchemas must be an object`、`dependentSchemas values must be schema objects`、`minProperties must be a non-negative integer`、`maxProperties must be a non-negative integer`、`patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`；交付测试 42 项、负向证明 122 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s57/doc_audit.py`，报告 [s57-mcp-schema-object-structure-keyword-shape-report.md](docs/s57-mcp-schema-object-structure-keyword-shape-report.md)，`S57 DOC AUDIT OK`。
S58（S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION）：MCP 1.31.0 / manifest 1.32.0；组合器关键字 `allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else` 形状校验 schema-wide（`allOf` 必须为列表（空列表合法）且元素为 schema 对象；`anyOf`/`oneOf` 必须为非空列表且元素为 schema 对象；`not`/`if`/`then`/`else` 必须为 schema 对象），位于对象结构关键字之后、`allOf` 执行之前，固定顺序 `allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；错误文案 `allOf must be a list`、`allOf values must be schema objects`、`anyOf must be a non-empty list`、`anyOf values must be schema objects`、`oneOf must be a non-empty list`、`oneOf values must be schema objects`、`not must be a schema object`、`if must be a schema object`、`then must be a schema object`、`else must be a schema object`；交付测试 43 项、负向证明 126 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s58/doc_audit.py`，报告 [s58-mcp-schema-combinator-keyword-shape-report.md](docs/s58-mcp-schema-combinator-keyword-shape-report.md)，`S58 DOC AUDIT OK`。
S59（S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION）：MCP 1.32.0 / manifest 1.33.0；为 MCP 工具 `inputSchema` 校验器补齐嵌套子 schema 全树形状校验（`_validate_schema_shape_tree` 在值校验通过后递归遍历 `$defs`/`definitions`/`properties`/`patternProperties`/`dependentSchemas`/`additionalProperties`/`unevaluatedProperties`/`propertyNames`/`items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`contentSchema`/`allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else`，未触达的隐藏坏子 schema 也能检出；`_validate_schema_keyword_shapes` 成为单一形状 owner，`_validate_schema_type_shape`/`_validate_schema_const_shape`/`_validate_schema_enum_shape`/`_validate_schema_node_shape` 复用；固定顺序 `$defs`→`definitions`→`properties`→`patternProperties`→`dependentSchemas`→`additionalProperties`→`unevaluatedProperties`→`propertyNames`→`items`→`prefixItems`→`additionalItems`→`unevaluatedItems`→`contains`→`contentSchema`→`allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`；值校验错误与文案优先级不变）；错误文案 `schema must be an object`、`$ref must be a string`；交付测试 44 项、负向证明 130 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s59/doc_audit.py`，报告 [s59-mcp-schema-nested-subschema-shape-report.md](docs/s59-mcp-schema-nested-subschema-shape-report.md)，`S59 DOC AUDIT OK`。
