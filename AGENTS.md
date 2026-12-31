# AGENTS.md — SpatialAI 项目 Agent 规则入口

本文件是 SpatialAI 仓库的根级 agent 指南；完整规则目录见
`agent/rules/README.md`（机器可读版本：`agent/rules/rules.json`），
交付包入口见 `agent/README.md`。

## 项目事实

- 语言与构建：C++17 + CMake ≥ 3.20；默认构建**零第三方依赖**。
- 模块：`core`、`geometry`、`perception`、`reasoning`、`generation`、
  `reconstruction`、`slam`、`embodied`、`gis`，目标名 `SpatialAI::<module>`。
- 公开头文件：`modules/<name>/include/spatialai/<name>/`。
- 单元测试：`tests/test_*.cpp`；CLI：`apps/spatialai_cli`。
- 可选后端：Eigen、OpenCV、Ceres、GTSAM、libspatialindex、PostGIS/libpq、H3、
  Open3D；必须保持未安装时默认零依赖构建可通过。

## 常用命令

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure
cmake --preset ci && cmake --build --preset ci -j && ctest --preset ci

# Agent 交付包自检
python agent/tests/test_agent_delivery.py
python agent/rag/rag.py check
python agent/rag/rag.py embedding-info
python agent/benchmark_summary.py check
python agent/rag/rag.py eval
python agent/rag/eval_summary.py check
python agent/rag/eval_summary.py build
python agent/rag/rag.py query "PostGIS 连接池 临时表隔离" --top-k 5
```

## 硬规则（与 agent/rules/README.md 同步）

1. 先读事实与契约，再修改；不要把猜测写成现状。
2. 保持零依赖构建、`-Werror` 与格式检查通过；新增公开 API 必须带测试。
3. 公共 API 不抛异常，使用 `Status`/`StatusOr`；错误分支需覆盖。
4. 不擅自扩大能力宣称、提升成熟度等级或修改版本号。
5. 不 vendor 大数据集；公开数据用固定 commit/SHA-256 脚本拉取。
6. 只提交本次任务相关文件；该仓库历史未跟踪文件较多，禁止 `git add -A`。
7. 修改文档后运行对应审计（如 `.csiv/s49/doc_audit.py`、`scripts/value_dashboard.py --check`）。
8. 收口需有真实命令、退出码/摘要与证据；不把未采集指标填 0。
9. Agent 资产修改后运行 `python agent/tests/test_agent_delivery.py`、
   `python agent/rag/rag.py build`、`python agent/rag/rag.py check`、
   `python agent/rag/rag.py embedding-info`、`python agent/rag/rag.py eval`、
   `python agent/rag/eval_summary.py build`、`python agent/rag/eval_summary.py check`、
   `python agent/benchmark_summary.py check` 与 `python .csiv/s49/doc_audit.py`（刷新 `agent/rag/index.json` 与 `agent/rag/eval-summary.json`）。

## Agent 资产地图

- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`、S35 只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`；`search_knowledge` 支持可选嵌入混合检索；S49 固定审计脚本切 `.csiv/s49/doc_audit.py`，S49 工具 schema `$defs`/`definitions` 容器与元数据关键字形状校验（固定顺序、schema-wide 作用域），S48 工具 schema `$anchor` 形状与 `#name` 本地锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，缺失/重复（`duplicate schema anchor: <name>`）/循环/非法片段点名，`$anchor must be a valid anchor name`，锚点目标参与 `_collect_evaluated`），S47 工具 schema `type` 联合/`null` 类型与合法类型集合校验（`type union`），S46 工具 schema `unevaluatedProperties`/`unevaluatedItems` 校验（收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`contains` 及 `$ref`/`allOf`/`anyOf`/`oneOf`/`if-then-else`/`dependentSchemas` 已求值注记，布尔或 schema 对象形态，未求值键/下标按规则拒绝或校验，错误标签化），S45 工具 schema `const`/`enum` 校验（合法 JSON 值形状 + `_json_values_equal` 语义相等，bool 与数值区分、`1 == 1.0`、NaN 永不相等，形状先于值且 `const` 先于 `enum`，错误标签化），S44 数值 schema `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 有限数值形状校验（S44 数值约束：数值值先形状后值、固定顺序首错、`multipleOf` 正数且容差 1e-9）、S43 工具 schema `minProperties`/`maxProperties` 校验、S42 工具 schema `prefixItems`/`patternRequired` 校验、S41 工具 schema `dependentSchemas`/`minContains`/`maxContains` 校验、S40 工具 schema `dependentRequired`/`propertyNames`/`contains` 校验、S39 工具 schema `additionalItems` 与 `additionalProperties` 校验、S38 工具 schema 元组 `items` 与 `patternProperties` 校验、S37 工具 schema `not` 与 `if/then/else` 条件校验（schema 结构/引用错误透传）、S36 工具 schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.22.0）。
- `agent/rag/eval_queries.json`：S34 固定 12 条检索评测集（k=5、单权威来源，阈值 0.90/0.55/0.65），由 `python agent/rag/rag.py eval` 执行。
- `agent/rag/eval_summary.py` / `agent/rag/eval-summary.json`：S35 离线 RAG 评测摘要与新鲜度门禁（`build`/`check`，实时复用 S34 评测函数）；ADR-0002。
- `agent/benchmark_summary.py` / `agent/benchmark-summary.json`：公开基准证据的机器可读汇总与新鲜度检查（S29）。
- `agent/rag/embeddings/`：可选嵌入后端插件（默认 `none`；内置确定性特征哈希 `hashed_ngram`，S30）。
- `agent/skills/`：`spatial-ai`、`spatial-ai-gis`、`spatial-ai-release`。
- `agent/rag/rag.py`：离线 BM25 RAG（可选 `embedding` 混合打分；S31 配置结构与索引载荷校验）；配置 `agent/rag/config.json`；索引 `agent/rag/index.json`。
- `agent/knowledge/`：结构化知识库（manifest 见 `agent/knowledge/manifest.json`）。
- `agent/rules/`：规则目录与机器可读规则。
- `.cursor/rules/spatial-ai.mdc`：Cursor 规则入口。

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
