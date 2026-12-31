# Agent 工具链：MCP、Skills、RAG、Rules 与知识库

## 交付包结构

| 组件 | 路径 | 说明 |
|---|---|---|
| MCP server | `agent/mcp/server.py` | stdio JSON-RPC 2.0，支持 tools/resources/prompts |
| Skills | `agent/skills/*/SKILL.md` | 项目工作流、GIS、发布收口 Skills |
| RAG | `agent/rag/rag.py` | 离线 BM25 检索，可选嵌入后端混合打分，支持 CLI 与 Python API |
| RAG 评测摘要 | `agent/rag/eval_summary.py` / `eval-summary.json` | S35 固定评测摘要、build/check 新鲜度门禁与 MCP 只读暴露 |
| RAG 嵌入插件 | `agent/rag/embeddings/` | 默认 `none`；内置确定性特征哈希 `hashed_ngram`（S30） |
| RAG 配置/索引 | `agent/rag/config.json` / `index.json` | 语料来源权重、切块参数、`embedding` 块与预构建索引 |
| Knowledge Base | `agent/knowledge/*.md` + `manifest.json` | 结构化项目知识 |
| Rules | `agent/rules/README.md` + `rules.json` | 完整规则目录与机器可读清单 |
| 根入口 | `AGENTS.md` | 根级 Agent 指令 |
| Cursor 入口 | `.cursor/rules/spatial-ai.mdc` | Cursor alwaysApply 规则 |
| 测试 | `agent/tests/test_agent_delivery.py` | 22 项自检：RAG、MCP 协议/资源/参数/schema 字符串/组合、`oneOf`/数组与 `not`/`if/then/else` 边界、评测摘要工具/资源、Skills/Rules/KB 与负向突变 |

## MCP 启动与配置

服务器只需要 Python 3 标准库，无需安装 `mcp` 包：

```bash
python agent/mcp/server.py
```

MCP 客户端（Claude Desktop / Cursor / 其他 stdio 客户端）配置示例：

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

Windows 可使用 `python`；WSL/Linux 使用 `python3` 与 `/mnt/d/...` 路径。

### MCP Tools

- `search_knowledge(query, top_k=5)`：RAG 检索项目知识/文档/Skills/Rules；默认纯 BM25，配置开启可选嵌入后端时融合稀疏哈希余弦并返回 `embedding_score`。
- `get_document(path, max_chars=8000)`：读取允许范围内文档，拒绝路径穿越与越权后缀。
- `list_modules()`：列出模块、`SpatialAI::<name>` 目标与公开头文件。
- `get_project_status()`：读取 git 分支/HEAD、模块/文档计数与 `.csiv/state.json` 摘要。
- `list_skills()` / `get_skill(name)`：读取项目 Skills。
- `git_status()`：只读 git 状态。
- `run_project_check(check, build_dir="build")`：运行白名单检查（`agent-tests` 或 `ctest`）。
- `get_value_ledger(seam=None)`：读取 `docs/value-ledger.json`，返回接缝等级、判据登记、
  实测摘要、缺口与下一步；传 `seam` 时只返回匹配接缝，未知接缝返回 `isError`。
- `run_doc_audit()`：执行仓库固定脚本 `.csiv/s45/doc_audit.py`，返回 `returncode` /`passed` / `output_tail`；不接受用户命令或路径参数。
- `check_rag_index()`：将已保存 `agent/rag/index.json` 与实时离线构建逐字段比较（含 `config.embedding` 配置），
  只读返回 `{check:"rag-index", passed, stats, mismatches, error}`；索引缺失/损坏返回 `isError`。
- `get_rag_eval_summary(query_id=None)`：只读读取 `agent/rag/eval-summary.json`；`query_id` 1..128 且匹配 `^[a-z0-9][a-z0-9_-]*$`，未知 query 返回 `isError` 含 `query not found`。

### MCP Resources / Prompts

- Resources：`spatialai://knowledge/<file>`、`spatialai://knowledge/manifest.json`、
  `spatialai://skill/<name>`、`spatialai://rules/README.md`、
  `spatialai://rules/rules.json`、`spatialai://ledger/value-ledger.json`、
  `spatialai://agent/manifest.json`、`spatialai://agent/README.md`、
  `spatialai://rag/config.json`、`spatialai://rag/eval-summary.json`（S35，只读 RAG 评测摘要）、`spatialai://benchmarks/summary.json`（S29，只读基准汇总）。
  未知资源、非法 URI/参数类型与越权路径返回 JSON-RPC `-32602`；工具级非法参数返回 `isError`。
- Prompts：`project-onboarding`、`gis-change-checklist`。

### 基准汇总（S29）

- `agent/benchmark_summary.py` 从已提交的 S14/S15/S25 公开基准证据日志生成 `agent/benchmark-summary.json`（4 suites/4 sources，带 SHA-256）。
- `python agent/benchmark_summary.py check`：一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名字段，缺失/损坏退 2。
- MCP 工具 `get_benchmark_summary(suite?)` 与 `spatialai://benchmarks/summary.json` 提供只读访问；未知 suite 返回 `isError`。

### MCP / RAG 边界加固（S31）

- `tools/call` 入口按 `TOOLS[*].inputSchema` 校验 `required`、未知字段（`additionalProperties: false`）、`type`（bool 不算 integer/number）、`enum`、`minimum`/`maximum`；违约返回 `isError=true` 并点名工具与字段（`invalid arguments for <tool>: ...`），协议层参数错误仍为 `-32602`。
- `prompts/get`：`name` 非空字符串；按 `PROMPTS` 声明拒绝未知参数；`goal` 出现时必须为字符串，否则 `-32602` 点名；`resources/read` 拒绝 query/fragment/`;` 路径参数/百分号转义/双斜杠/尾斜杠/无前导斜杠/反斜杠/控制字符。
- RAG `validate_rag_config` 校验 `chunk_chars/chunk_overlap/bm25/sources` 并点名字段；`validate_index_payload` 校验顶层对象、`chunks` 列表、字段集合/类型/行号关系/weight，错误含 `chunks[i]` 与字段名；CLI 经 `RAG ERROR:` 退 2 无 traceback。
- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；S34 阶段 RAG 23 项、交付 19 项、负向证明 24 类；S35 阶段 RAG 26 项、交付 20 项、负向证明 28 类；S36 阶段交付 21 项、RAG 26 项、负向证明 32 类；S37 阶段交付 22 项、RAG 26 项、负向证明 36 类；S38 阶段交付 23 项、RAG 26 项、负向证明 40 类；S39 阶段交付 24 项、RAG 26 项、负向证明 44 类；S40 阶段交付 25 项、RAG 26 项、负向证明 50 类；S41 阶段交付 26 项、RAG 26 项、负向证明 56 类；S42 阶段交付 27 项、RAG 26 项、负向证明 60 类；S43 阶段交付 28 项、RAG 26 项、负向证明 64 类；S44 阶段交付 29 项、RAG 26 项、负向证明 68 类；S45 阶段交付 30 项、RAG 26 项、负向证明 72 类；当前审计 `.csiv/s45/doc_audit.py`。

### 离线 RAG 检索质量评测与门禁（S34）

- 固定评测集 `agent/rag/eval_queries.json`（version 1、k=5、阈值 `recall_at_k=0.90` / `mrr_at_k=0.55` / `ndcg_at_k=0.65`、12 条单权威来源查询）；`load_eval_dataset` 严格校验结构并在错误时抛 `ValueError`（CLI `RAG ERROR` 返回 2）。
- `evaluate_retrieval` 按现有 `KnowledgeIndex.search(query, k)` 返回顺序定位 `expected_source` chunk rank，计算 `recall_at_k`、`mrr_at_k=1/rank`、`ndcg_at_k=1/log2(rank+1)` 并输出 `passed/failures/queries(hit_rank, top_sources)`；默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
- `rag.py eval [--dataset ...] [--index ...] [--json]`：通过 `RAG EVAL OK` rc0、阈值失败 `RAG EVAL FAIL ... failures=N` rc1、数据集/IO 错误 `RAG ERROR` rc2；不改 BM25/索引格式 2/默认嵌入 none/MCP 工具面。
- RAG 测试 23 项（新增 3 项评测门禁用例）、交付测试 19 项、benchmark 测试 5 项；负向证明 24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）。

### 离线 RAG 评测摘要与 MCP 只读暴露（S35）

- `agent/rag/eval_summary.py` 仅用标准库并复用 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`；生成 `agent/rag/eval-summary.json`（`schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`dataset.path/sha256/eval_version`、实时 `index.sources/chunks/vocabulary`、完整 `evaluation`）。
- `python agent/rag/eval_summary.py build` 输出 `RAG EVAL SUMMARY BUILT ...`；`check` 一致且实时 `evaluation.passed=true` 退 0 `RAG EVAL SUMMARY CHECK OK ...`，陈旧/字段漂移/评测不通过退 1 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 点名 `evaluation.metrics.*`/`evaluation.queries[*].*`，缺失/非法 JSON/非对象退 2、构建数据集错误 `RAG ERROR` 退 2，均无 traceback。
- MCP 1.8.0 新增第 13 个只读工具 `get_rag_eval_summary`（可选精确 `query_id`，1..128、`^[a-z0-9][a-z0-9_-]*$`，未知 query `isError`）与资源 `spatialai://rag/eval-summary.json`（资源模式 11/资源条目 18/提示词 2）；`run_doc_audit` 切 `.csiv/s35/doc_audit.py`；manifest 1.9.0/S35 登记 `rag.eval.summary`。
- 最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；RAG 测试 26 项、交付测试 20 项、benchmark 测试 5 项、负向证明 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）。


### MCP 工具 Schema `oneOf` 与数组约束（S36）

- `_validate_value_against_schema` 新增 `oneOf`：必须为非空列表且恰好匹配 1 个子 schema；畸形 schema 报 `invalid schema for <label>: oneOf must be a non-empty list`，值违约报 `<label> must match exactly one oneOf schema`。
- 数组 `items` 必须为 schema 对象（否则 `invalid schema for <label>: items must be a schema object`），逐元素以 `<label>[i]` 递归校验；`minItems`/`maxItems` 必须为非负整数（bool 拒绝），长度违约报 `<label> must have at least N items` / `<label> must have at most N items`；`uniqueItems` 必须为布尔，`true` 以 JSON 规范序列化判重并报 `<label> must contain unique items`，`false` 允许重复，`true`/`1` 不混淆。
- `run_doc_audit` 切 `.csiv/s36/doc_audit.py`；交付测试 21 项、RAG 26 项、benchmark 5 项、负向证明 32 类（新增 `mcp_schema_oneof`/`mcp_schema_array_items`/`mcp_schema_array_length`/`mcp_schema_array_unique`）。

### MCP 工具 Schema `not` 与 `if/then/else` 条件约束（S37）

- `_validate_value_against_schema` 新增 `not` 否定：`not` 必须为 schema 对象（否则 `invalid schema for <label>: not must be a schema object`），子 schema 通过时报 `<label> must not match the not schema`，仅值不匹配时放行。
- 新增 `if`/`then`/`else` 条件校验：`if`/`then`/`else` 存在时必须为 schema 对象（`invalid schema for <label>: if/then/else must be a schema object`）；`if` 命中时执行 `then`，未命中时执行 `else`，缺失分支放行；分支错误保留子字段错误（如 `count must be >= 10`、`missing required argument: note`）；无 `if` 时合法 `then`/`else` 忽略。
- `_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误原样透传，不吞掉畸形或远程 `$ref`；`run_doc_audit` 切 `.csiv/s37/doc_audit.py`；交付测试 22 项、RAG 26 项、benchmark 5 项、负向证明 36 类（新增 `mcp_schema_not`/`mcp_schema_if_then`/`mcp_schema_if_else`/`mcp_schema_conditional_guard`）。

### MCP 工具 Schema `prefixItems` 与 `patternRequired` 约束（S42）
- `_validate_value_against_schema` 新增数组 `prefixItems`（仅数组值生效；必须为非空 schema 对象列表，否则 `invalid schema for <label>: prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；按位置校验前 N 个元素，错误标签 `<label>[i]`，首错返回；同时声明 schema 对象 `items` 时仅校验尾部额外元素，与元组 `items` 同时声明报 `prefixItems cannot be combined with tuple items`；无 `items` 时额外元素放行；子 schema 错误透传）。
- 对象 `patternRequired`（仅对象值生效；必须为非空 regex 字符串列表，否则 `patternRequired must be a non-empty list of regex strings` / `patternRequired values must be regex strings` / `patternRequired pattern must be a valid regex`；按声明顺序要求每个模式至少一个键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`；既有逐键校验优先返回，结构畸形先于值错误；非对象忽略）。
- `run_doc_audit` 切 `.csiv/s42/doc_audit.py`；交付测试 27 项、RAG 26 项、benchmark 5 项、负向证明 60 类（新增 `mcp_schema_prefix_items`/`mcp_schema_prefix_items_guard`/`mcp_schema_pattern_required`/`mcp_schema_pattern_required_guard`）；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。

### MCP 工具 Schema `const` 与 `enum` 校验（S45）
- `_validate_value_against_schema` 实现 `const`：必须为合法 JSON 值（`None`/bool/有限 `int`/`float`/str/JSON 列表/字符串键 JSON 对象），否则报 `invalid schema for <label>: const must be a JSON value`；值按 `_json_values_equal` 做 JSON 语义相等（bool 只匹配同值 bool、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关），违约报 `<label> must equal <const>`。
- `enum`：必须为非空列表且候选均为合法 JSON 值，否则报 `invalid schema for <label>: enum must be a non-empty list` / `enum values must be JSON values`；值须匹配至少一候选（同一 `_json_values_equal`），否则报 `<label> must be one of: <choices>`（按声明顺序 `", ".join(str(...))`）。
- 顺序：`type` 先于形状；形状按 `const` → `enum` 且先于所有值错误；既有对象/数组子校验先于值错误；值按 `const` → `enum` 且先于数值/字符串关键字；条件/否定/本地 `$ref`/组合器与子 schema 错误透传不变；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 切 `.csiv/s45/doc_audit.py`；交付测试 34 项、RAG 26 项、benchmark 5 项、负向证明 72 类（新增 `mcp_schema_const`/`mcp_schema_const_guard`/`mcp_schema_enum`/`mcp_schema_enum_guard`）。

### MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固（S44）
- `_validate_value_against_schema` 数值分支要求 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 为有限数值且排除 `bool`（排除 `NaN`/`Inf`），否则报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number` / `exclusiveMinimum must be a number` / `exclusiveMaximum must be a number`；`multipleOf` 必须为有限数值、排除 `bool` 且 >0，否则报 `invalid schema for <label>: multipleOf must be a positive number`。
- 五个关键字仅对 JSON 数值值（`int`/`float` 且排除 `bool`）生效，非数值值（含 `bool`/字符串/字典/列表/None）忽略全部数值关键字及畸形值；值违约分别报 `<label> must be >= X`、`<label> must be <= X`、`<label> must be > X`、`<label> must be < X`、`<label> must be a multiple of X`；`multipleOf` 用 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)` 判定，0 与负整倍数放行，超大整数溢出回落取模。
- 数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 校验形状再按同序做值校验并返回首错；`type` 错误先于数值关键字；不新增 min>max 等跨关键字 schema 错误；子 schema 错误透传；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 切 `.csiv/s44/doc_audit.py`；交付测试 29 项、RAG 26 项、benchmark 5 项、负向证明 68 类（新增 `mcp_schema_numeric_bounds`/`mcp_schema_numeric_bounds_guard`/`mcp_schema_multiple_of`/`mcp_schema_multiple_of_guard`）。

### MCP 工具 Schema `minProperties` 与 `maxProperties` 约束（S43）
- `_validate_value_against_schema` 新增对象 `minProperties`（仅对象值生效，非对象忽略含畸形值；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: minProperties must be a non-negative integer`；`len(value) < minProperties` 报 `<label> must have at least {minProperties} properties`，`minProperties=0` 任意对象通过）与对象 `maxProperties`（仅对象值生效，非对象忽略含畸形值；必须为非负整数且排除布尔，否则报 `invalid schema for <label>: maxProperties must be a non-negative integer`；`len(value) > maxProperties` 报 `<label> must have at most {maxProperties} properties`，`maxProperties=0` 仅空对象通过）。
- 两者同时声明分别做形状校验，不新增 min>max schema 错误（与 `minItems`/`maxItems` 口径一致）；结构畸形先于任何值错误，值校验保持 `required` 优先，先 `minProperties` 后 `maxProperties` 返回首错；子 schema 错误透传；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties` 与 `$dynamicRef`。
- `run_doc_audit` 切 `.csiv/s43/doc_audit.py`；交付测试 28 项、RAG 26 项、benchmark 5 项、负向证明 64 类（新增 `mcp_schema_min_properties`/`mcp_schema_min_properties_guard`/`mcp_schema_max_properties`/`mcp_schema_max_properties_guard`）。

### MCP 工具 Schema `dependentSchemas`、`minContains` 与 `maxContains` 约束（S41）

- `_validate_value_against_schema` 新增对象 `dependentSchemas`（必须为对象且值为 schema 对象，否则 `dependentSchemas must be an object` / `dependentSchemas values must be schema objects`；对象值含触发键时按触发键排序对整个对象递归执行对应子 schema，错误标签保持原 `<label>`，子 schema 结构/引用错误透传；仅含该关键字对对象值生效，非对象忽略）与数组 `minContains`/`maxContains`（仅在含 `contains` 时生效并仅对数组值；必须为非负整数且排除布尔，否则 `minContains must be a non-negative integer` / `maxContains must be a non-negative integer`；两者同时且 min>max 报 `minContains must not exceed maxContains`；默认 min=1，min==1 保持 `<label> must contain at least one matching item`，min>1 报 `<label> must contain at least {min} matching items`，超过 max 报 `<label> must contain at most {max} matching items`；`minContains=0` 允许空数组或 0 匹配；无 `contains` 时畸形值忽略）。
- 不实现远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired`。
- `run_doc_audit` 切 `.csiv/s42/doc_audit.py`；交付测试 26 项、RAG 26 项、benchmark 5 项、负向证明 56 类（新增 `mcp_schema_dependent_schemas`/`mcp_schema_dependent_schemas_guard`/`mcp_schema_contains_min`/`mcp_schema_contains_min_guard`/`mcp_schema_contains_max`/`mcp_schema_contains_max_guard`）。

### MCP 工具 Schema `dependentRequired`、`propertyNames` 与 `contains` 约束（S40）

- `_validate_value_against_schema` 新增对象 `dependentRequired`（必须为对象且值为字符串列表；触发键存在时按排序顺序检查依赖，缺失报 `missing dependent required argument: <dep>`；畸形报 `dependentRequired must be an object` / `dependentRequired values must be lists of strings`；仅含该关键字对对象值生效）、对象 `propertyNames`（必须为 schema 对象；逐键按字符串值校验，错误标签 `property name '<key>'`，子 schema 错误透传）与数组 `contains`（必须为 schema 对象；至少一元素匹配否则报 `<label> must contain at least one matching item`，空数组失败，子 schema 错误透传）；不实现远程 `$ref`、`minContains`/`maxContains`、`dependentSchemas`。
- `run_doc_audit` 切 `.csiv/s42/doc_audit.py`；交付测试 25 项、RAG 26 项、benchmark 5 项、负向证明 50 类（新增 `mcp_schema_dependent_required`/`mcp_schema_dependent_required_guard`/`mcp_schema_property_names`/`mcp_schema_property_names_guard`/`mcp_schema_contains`/`mcp_schema_contains_guard`）。

### MCP 工具 Schema `additionalItems` 与 `additionalProperties` 约束（S39）

- `_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`：仅元组 `items` 生效；`true`/缺省放行额外元素；`false` 在额外元素存在时报 `<label> must not contain additional items`；schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 结构/引用错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时整体忽略（畸形也不报错）。
- 对象 `additionalProperties` 可为布尔或 schema 对象（否则 `invalid schema for <label>: additionalProperties must be a boolean or schema object`）；命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 结构/引用错误；仅含 `additionalProperties` 的 schema 对对象值生效。
- `run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项、RAG 26 项、benchmark 5 项、负向证明 44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）。

### MCP 工具 Schema 元组 `items` 与 `patternProperties` 约束（S38）

- `_validate_value_against_schema` 支持数组元组 `items`：列表必须为非空列表且每项为 schema 对象；空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `invalid schema for <label>: items must be a schema object`；数组索引 `i < len(tuple)` 按 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束（不实现 `additionalItems`）。
- 对象 `patternProperties` 必须为对象（否则 `invalid schema for <label>: patternProperties must be an object`），键须为合法正则（否则 `...: patternProperties pattern must be a valid regex`），值须为 schema 对象（否则 `...: patternProperties values must be schema objects`）；属性先按 `properties[key]` 校验，再按所有 `re.search` 匹配模式声明顺序叠加校验（label `<key>`）；匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配任何 `properties` 与模式的键报 `unknown argument: <key>`；`additionalProperties` 仅保持布尔语义；元组/模式子 schema 的 schema 结构/引用错误原样透传。
- `run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项、RAG 26 项、benchmark 5 项、负向证明 40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）。

### MCP 工具 Schema 字符串约束扩展（S32）

- `tools/call` 对字符串参数在 `inputSchema` 显式声明并执行 `minLength`/`maxLength`/`pattern`（`re.search`）校验；错误文本为 `<key> must be at least N characters`、`<key> must be at most N characters`、`<key> must match pattern: <pattern>`，统一包在 `invalid arguments for <tool>:` 并返回 `isError=true`。
- 6 个字符串入参约束：`query`（1..2000，`\S`）、`path`（1..512，`^[A-Za-z0-9._/-]+$`）、技能 `name`（1..64，`^[a-z0-9][a-z0-9-]*$`）、`build_dir`（1..128，`^[A-Za-z0-9][A-Za-z0-9._/-]*$`）、`seam`（1..128，`^[A-Za-z][A-Za-z0-9_]*$`）、`suite`（1..128，`^[a-z0-9][a-z0-9-]*$`）；处理器只保留路径/后缀/`..`/仓库内/`build*` 语义检查。
- 交付测试 18 项（新增 `test_mcp_schema_constraint_extension`）；负向证明 15→18 类（新增 `mcp_schema_min_length`、`mcp_schema_max_length`、`mcp_schema_pattern`）；默认检索、工具/资源/提示词数量不变。

### MCP 工具 Schema 组合关键字与描述漂移修复（S33）

- `tools/call` 校验器递归支持同一 `inputSchema` 根内本地 `$ref`（`#`、`#/$defs/...`、`#/definitions/...`、JSON Pointer 数组下标、`~0`/`~1` 解码）、`allOf`（全部子 schema，返回首错）与 `anyOf`（至少一个子 schema 通过）；外部/缺失/循环引用分别报 `unsupported schema reference` / `unresolved schema reference` / `schema reference cycle`；畸形组合关键字报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`。
- `$ref` 先校验引用目标再校验同级关键字；无显式 `type` 的子 schema 中字符串长度/模式与数值范围按值类型生效；根级与属性级组合均支持，对象 required/unknown/properties/additionalProperties 与既有字段文案保持；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组约束与新增嵌套对象约束。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`（修复 S32 遗留的 S31 描述漂移）；交付测试 19 项（新增 `test_mcp_schema_combinator_validation`）、负向证明 21 类（新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`）；工具 12/资源模式 10/提示词 2 与默认检索不变。

### RAG 可选嵌入后端插件（S30）

- `agent/rag/embeddings/` 提供插件接缝：`none`（默认）与 `hashed_ngram`（`hashlib.blake2b` 确定性特征哈希、稀疏 L2 归一化、ASCII 字符 n-gram + CJK bigram/trigram；是词面子特征嵌入，不是学习型语义模型）。
- `config.json` 的 `embedding` 块默认 `enabled=false`、`backend="none"`；开启且 `weight>0` 时 `score = bm25 + weight * cosine * 10 * chunk.weight`，纯嵌入候选需达到 `min_similarity`；`INDEX_VERSION=2` 使配置漂移被 `rag.py check` 点名字段。
- `python agent/rag/rag.py embedding-info [--json]` 查看后端/权重/可用插件；非法配置输出 `RAG ERROR` / `invalid RAG config` 并退 2；`check` 会点名 `config.embedding.*` 漂移。
- 嵌入插件仅使用 Python 标准库，不联网、不下载模型；未知 backend 抛 `unknown embedding backend: <name>`。

## RAG 使用

```bash
python agent/rag/rag.py stats
python agent/rag/rag.py query "PostGIS 连接池 临时表隔离" --top-k 5
python agent/rag/rag.py query "OurAirports airports.csv" --top-k 3 --json
python agent/rag/rag.py build
python agent/rag/rag.py check
python agent/rag/rag.py embedding-info
python agent/rag/rag.py eval
python agent/rag/eval_summary.py build
python agent/rag/eval_summary.py check
```

RAG 默认语料：`agent/knowledge/*.md`、`agent/skills/*/SKILL.md`、
`agent/rules/*.md`、`docs/*.md` 与根级 `README.md` / `CHANGELOG.md` /
`CONTRIBUTING.md` / `AGENTS.md`。默认实时构建（无需外部服务）；`build` 生成
`agent/rag/index.json` 供检查或加载；`check` 将该索引与实时构建逐字段比较
（一致退 0、陈旧退 1 并点名差异字段、缺失/损坏退 2）。

检索实现：Markdown 标题分节 + 段落切块 + BM25（k1=1.5, b=0.75）+ 标题/路径/短语加权。
ASCII 标识符保留下划线与子词，中文使用 bigram，支持中英文混合查询。它是确定性离线
检索，不包含生成式大模型调用；大模型由 MCP 客户端侧提供。

## Skills 与 Rules 使用

- 将 `agent/skills/<name>/SKILL.md` 复制或挂载到 Agent 的 Skills 目录即可被识别；
  Skills 使用 YAML front matter（`name`、`description`）。
- Agent 启动时先读取 `AGENTS.md` 与 `agent/rules/README.md`；Cursor 自动加载
  `.cursor/rules/spatial-ai.mdc`。
- Agent 资产修改后运行 `python agent/tests/test_agent_delivery.py`、刷新 RAG 索引
  `python agent/rag/rag.py build`、再运行 `python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/rag/eval_summary.py check`、`python agent/benchmark_summary.py check` 与
  `python .csiv/s45/doc_audit.py`；负向测试通过临时副本突变 Skills/Rules/知识库/Manifest、
  RAG 索引陈旧、benchmark 汇总陈旧/缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词/schema/URI 边界、RAG config/index payload 断言校验器点名失败，不修改真实资产。
- CI 的 `agent-delivery` 独立作业执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、交付测试 34 项、benchmark 测试 5 项、RAG 测试 26 项与
  `S49 DOC AUDIT OK`；`format` 作业只做 clang-format。

## 常见问题

- **MCP 无响应**：确认客户端用换行分隔 JSON 的 stdio 传输，并查看 stderr；服务器
  不向 stdout 打印日志。
- **RAG 检索不到新文档**：确认文件在 `agent/rag/config.json` 的 sources 范围内；
  重新运行 `python agent/rag/rag.py build` 或直接实时查询。
- **Windows 中文乱码**：使用 UTF-8 终端；MCP 内部以 UTF-8 字节读写。
- **测试失败**：先运行 `python agent/tests/test_agent_delivery.py -v` 查看具体断言。

S46 起 MCP `SERVER_VERSION` 为 `1.19.0`，`_validate_value_against_schema` 支持 `unevaluatedProperties` 与 `unevaluatedItems`：仅对象/数组值生效，必须为布尔或 schema 对象（畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`）；`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 已求值键与下标；leftover 对象键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 数组下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验；`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误，`const`/`enum` 仍在其后，不实现远程 `$ref`/`$dynamicRef`。`run_doc_audit` 调用 `.csiv/s46/doc_audit.py`（成功时输出 `S46 DOC AUDIT OK`）；交付测试 31 项、RAG 测试 26 项、负向证明 76 类。

S47 起 MCP `SERVER_VERSION` 为 `1.20.0`，`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状错误分别点名 `type must be a string or list of strings`、`type must be a non-empty list of valid JSON Schema types`、`type list must contain strings`、`unknown type: <name>`；`type union` 按声明顺序匹配任一类型，失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验，不实现远程 `$ref`/`$dynamicRef`。`run_doc_audit` 调用 `.csiv/s49/doc_audit.py`（成功时输出 `S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、负向证明 80 类。

S48 起 MCP `SERVER_VERSION` 为 `1.21.0`，`_resolve_local_ref` 支持 `#<anchor>` 本地锚点引用（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；`_collect_anchor_matches` 只遍历 schema 位置（跳过 `const`/`enum`/`default`/`examples` 数据值）；未找到报 `unresolved schema reference: #<name>`、重复报 `duplicate schema anchor: <name>`（schema 错误）、非法片段报 `unsupported schema reference`、循环报 `schema reference cycle: #<name>`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`。`run_doc_audit` 调用 `.csiv/s49/doc_audit.py`（成功时输出 `S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、负向证明 84 类。

S49 起 MCP `SERVER_VERSION` 为 `1.22.0`，`_validate_value_against_schema` 在 `$anchor` 后、`allOf` 前校验 `$defs`/`definitions` 容器与元数据关键字形状（`title`/`description`/`$comment` 字符串、`deprecated`/`readOnly`/`writeOnly` 布尔、`examples` 列表 JSON 值、`default` JSON 值；固定顺序首错且 schema-wide 生效）；`run_doc_audit` 调用 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）；交付测试 34 项、RAG 测试 26 项、负向证明 88 类。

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
