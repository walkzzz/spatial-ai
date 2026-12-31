---
name: spatial-ai
description: SpatialAI C++17 空间智能框架的项目工作流 Skill。用于理解模块架构、构建与测试仓库、定位文档/知识库、选择项目内 Agent 工具，以及在保持零依赖基线的约束下完成代码或文档修改。
---

# SpatialAI 项目工作流

## 何时使用

- 需要在 SpatialAI 仓库中定位模块、接口、测试或文档。
- 需要执行配置、构建、测试、格式或质量门禁。
- 需要为 SpatialAI 实现变更并给出可复现验证证据。
- 需要调用项目 MCP 服务或离线 RAG 搜索项目知识。

## 项目核心事实

- C++17 + CMake ≥ 3.20；默认构建**零第三方依赖**。
- 九个模块：`core`、`geometry`、`perception`、`reasoning`、`generation`、
  `reconstruction`、`slam`、`embodied`、`gis`。
- 公开头文件位于 `modules/<name>/include/spatialai/<name>/`；目标名
  `SpatialAI::<name>`。
- 单元测试在 `tests/test_*.cpp`；CLI 在 `apps/spatialai_cli`；基准在 `benchmarks/`。
- 可选后端：Eigen、OpenCV、Ceres、GTSAM、libspatialindex、PostGIS/libpq、H3、
  Open3D。所有 `SPATIALAI_WITH_*` 都必须允许未安装时优雅降级。

## 首选工作流

1. **检索事实**：调用 MCP `search_knowledge(query)`，或运行：
   ```bash
   python agent/rag/rag.py query "<问题或 API 名>" --top-k 5
   ```
2. **读规则与契约**：阅读 `AGENTS.md`、`agent/rules/README.md`，以及目标模块头文件与
   `docs/modules.md` / `docs/architecture.md`。
3. **最小构建验证**：
   ```bash
   cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
   cmake --build build -j
   ctest --test-dir build --output-on-failure
   ```
4. **项目门禁**（改动较大或提交前）：
   ```bash
   ./scripts/format.sh
   ./scripts/check.sh
   ```
   或 `cmake --preset ci && cmake --build --preset ci -j && ctest --preset ci`。
5. **Agent 资产自检**（修改 `agent/`、`AGENTS.md`、`.cursor/` 后必须运行）：
   ```bash
   python agent/tests/test_agent_delivery.py
   python agent/rag/rag.py build
   python agent/rag/rag.py check
   python agent/rag/rag.py embedding-info
   python agent/benchmark_summary.py check
   python agent/rag/rag.py eval
   python agent/rag/eval_summary.py build
   python agent/rag/eval_summary.py check
   python .csiv/s46/doc_audit.py
   python .csiv/s46/negative_proof.py
   ```

## 架构分层速记

`core` ← `geometry` / `reasoning` / `generation` / `embodied` / `gis`；
`perception`、`reconstruction`、`slam` 依赖 `core` + `geometry`；
`apps`、`examples`、`benchmarks` 是唯一可链接全部模块的顶层。
领域模块互为兄弟，不应互相依赖；模块边界是后端替换缝。

## 编码约定

- 公共 API 不跨边界抛异常，返回 `Status`/`StatusOr`；错误分支写单测。
- 新增公共 API 必须在 `tests/` 中补测试，并同步 `docs/testing-system.md` 等文档。
- 保留零依赖构建：可选库代码用 `SPATIALAI_HAS_*` / `SPATIALAI_USE_*` 守卫。
- 提交信息使用 `feat:`、`fix:`、`docs:`、`build:`、`test:`、`refactor:`。
- 只显式暂存本次文件，禁止 `git add -A`（仓库有大量历史未跟踪文件）。

## MCP 工具映射

- `search_knowledge`：检索 `agent/knowledge`、`agent/skills`、`agent/rules`、`docs/` 与根文档；默认 BM25，可选嵌入后端开启时融合稀疏哈希余弦并返回 `embedding_score`。
- `get_document`：读取允许范围内的文档（禁止路径穿越）。
- `list_modules` / `get_project_status`：获取模块与当前 Sprint 状态事实。
- `list_skills` / `get_skill`：发现并读取项目 Skills。
- `git_status`：只读查看工作区状态。
- `run_project_check`：运行白名单检查（`agent-tests` 或指定 `build*` 目录的 `ctest`）。
- `get_value_ledger`：读取价值台账接缝等级/判据/实测/缺口/下一步，可按 `seam` 过滤。
- `run_doc_audit`：执行固定 S49 文档/清单/CI 审计脚本并返回退出码与输出尾部。
- 边界契约（S32/S33/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern`、本地 `$ref`/`allOf`/`anyOf`/`oneOf`/数组约束（含元组 `items` 按位置校验 `<label>[i]`，`additionalItems` 仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素）、对象 `patternProperties` 与 `additionalProperties` schema 对象（合法正则键与 schema 对象值，`re.search` 匹配按声明顺序叠加校验，匹配模式不判未知；未匹配 `properties`/`patternProperties` 的键按 `additionalProperties` schema 以 `<key>` 校验，`false` 保持 `unknown argument`）及 `not`/`if/then/else` 条件约束（拒绝外部/缺失/循环引用与畸形组合/条件关键字，`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传，无 `type` 子 schema 的长度/模式/范围按值类型生效；对象 `dependentRequired` 触发键存在时缺依赖报 `missing dependent required argument: <dep>`，`propertyNames` 逐键按 schema 校验并报 `property name '<key>'`，数组 `contains` 至少一元素匹配否则报 `must contain at least one matching item`；对象 `dependentSchemas` 触发键存在时按触发键排序对整个对象递归校验，畸形点名、子 schema 错误透传；数组 `minContains`/`maxContains` 仅在 `contains` 存在时对数组生效，非负整数且 `min<=max`，默认 min=1，min==1 保持旧文案、min>1 报 `must contain at least N matching items`、超出 max 报 `must contain at most N matching items`，`minContains=0` 允许空数组/0 匹配；数组 `prefixItems` 非空 schema 对象列表按位置 `<label>[i]` 校验前 N 项，与 schema 对象 `items` 组合时仅校验尾部、与元组 `items` 互斥、无 `items` 时额外元素放行；对象 `patternRequired` 非空 regex 字符串列表按声明顺序要求至少一键匹配 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，非对象忽略；对象 `minProperties`/`maxProperties` 仅对对象生效，非负整数且排除布尔，值违约报 `<label> must have at least N properties` / `<label> must have at most N properties`，`minProperties=0`/`maxProperties=0` 为合法边界，结构畸形先于值错误、`required` 优先、先 min 后 max 返回首错，非对象含畸形值忽略；数值 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值且排除 bool，`multipleOf` 必须为正有限数值，非数值值忽略含畸形值，数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 形状校验再同序值校验首错返回，`multipleOf` 容差 1e-9 且 0/负整倍数放行、溢出回落取模；`const` 必须为合法 JSON 值并以 `_json_values_equal` 做 JSON 语义相等（bool 与数值区分、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关），畸形报 `invalid schema for <label>: const must be a JSON value`，违约报 `<label> must equal <const>`；`enum` 必须为非空列表且候选均为合法 JSON 值，畸形报 `enum must be a non-empty list` / `enum values must be JSON values`，违约报 `<label> must be one of: <choices>`；`type` 先于形状、`const` 形状先于 `enum` 形状、形状先于值、既有对象/数组子校验先于值、`const` 值先于 `enum` 值且先于数值/字符串关键字；对象/数组 `unevaluatedProperties`/`unevaluatedItems` 仅对对象/数组值生效、必须为布尔或 schema 对象（畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`），`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 已求值键与下标，leftover 对象键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 数组下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验，`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误）并以 `isError=true` 点名；`prompts/get` 拒绝未知参数与非字符串 `goal`；`resources/read` 拒绝 query/fragment/参数/百分号/非规范路径；RAG 配置结构与索引载荷错误点名 `chunks[i].field` 且 CLI 退 2 无 traceback。
- RAG 检索评测（S34）：`rag.py eval [--dataset ...] [--index ...] [--json]` 读取固定 12 条评测集，输出 Recall@k/MRR@k/nDCG@k 并按阈值（0.90/0.55/0.65）返回 0/1，数据集错误 `RAG ERROR` 返回 2；不改 BM25/索引格式与默认嵌入配置。
- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。
- `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`（可按 `suite` 精确过滤，未知 suite `isError`）。
- `get_rag_eval_summary`：只读读取 `agent/rag/eval-summary.json`（可按 `query_id` 精确过滤，未知 query `isError`）。
- RAG 评测摘要（S35）：`eval_summary.py build` 生成 `agent/rag/eval-summary.json`，`check` 字段级比对实时评测并强制 `evaluation.passed=true`；摘要/ADR-0002 与 `spatialai://rag/eval-summary.json` 资源同步；RAG 测试 26 项、交付测试 34 项、负向证明 88 类。
- MCP `oneOf`/数组约束（S36）：`oneOf` 恰好匹配 1 个子 schema；数组 `items` 递归校验 `<label>[i]`，`minItems`/`maxItems` 非负整数边界（bool 拒绝），`uniqueItems` 为布尔且 `true` 按 JSON 规范序列化判重（`true`/`1` 不混淆）；畸形 schema 报 `invalid schema for <label>:`，值违约点名 `<label>[i]` 或 `<label>`。
- MCP `not`/条件约束（S37）：`not` 必须为 schema 对象，命中报 `<label> must not match the not schema`；`if/then/else` 形状错误点名，命中走 `then`/未命中走 `else`、缺失分支放行、分支错误保留子字段错误、无 `if` 时合法分支忽略；子 schema 的 schema 结构/引用错误透传，仅本地 `$ref`。
- MCP 元组 `items`/对象 `patternProperties`（S38）：元组 `items` 须为非空 schema 对象列表（空列表/含非对象元素点名，标量畸形保持旧文案），数组按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受约束；`patternProperties` 须为对象、键为合法正则、值为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回。
- MCP `dependentRequired`/`propertyNames`/`contains`（S40）：`dependentRequired` 必须为对象且值为字符串列表，触发键存在时校验依赖缺失报 `missing dependent required argument: <dep>`，畸形点名，仅含该关键字对对象生效；`propertyNames` 必须为 schema 对象，逐键按字符串值校验并报 `property name '<key>'`，子 schema 错误透传；`contains` 必须为 schema 对象，至少一元素匹配否则报 `must contain at least one matching item`（空数组失败），子 schema 错误透传；不实现远程 `$ref`、`minContains`/`maxContains`、`dependentSchemas`。
- MCP `dependentSchemas`/`minContains`/`maxContains`（S41）：`dependentSchemas` 必须为对象且值为 schema 对象，对象含触发键时按触发键排序对整个对象递归执行子 schema，错误标签保持原 `<label>`，畸形点名，子 schema 错误透传，非对象忽略；`minContains`/`maxContains` 仅在 `contains` 存在时生效于数组，非负整数且排除布尔，min>max 报 `minContains must not exceed maxContains`，默认 min=1，`minContains=0` 允许空数组/0 匹配，错误文案按 min==1/min>1/max 区分；不实现远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired`。
- MCP `prefixItems`/`patternRequired`（S42）：数组 `prefixItems` 必须为非空 schema 对象列表，按位置校验前 N 项为 `<label>[i]`，与 schema 对象 `items` 组合时仅校验尾部额外元素，与元组 `items` 互斥，无 `items` 时额外元素放行，畸形点名且子 schema 错误透传；对象 `patternRequired` 必须为非空 regex 字符串列表，按声明顺序要求每个模式至少一键满足 `re.search`，缺失报 `<label> must contain a property matching pattern: <pattern>`，既有逐键校验优先、结构畸形先于值错误，非对象忽略；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。
- MCP `minProperties`/`maxProperties`（S43）：两者仅对对象值生效，非对象忽略含畸形值；必须为非负整数且排除布尔，否则分别报 `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`；`len(value) < minProperties` 报 `<label> must have at least {minProperties} properties`，`len(value) > maxProperties` 报 `<label> must have at most {maxProperties} properties`；`minProperties=0` 任意对象通过、`maxProperties=0` 仅空对象通过；同时声明分别做形状校验、不新增 min>max schema 错误，结构畸形先于值错误，`required` 优先，先 min 后 max 返回首错；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。
- MCP `additionalItems`/`additionalProperties`（S39）：元组 `additionalItems` 仅元组 `items` 生效（`false` 拒绝额外元素并报 `<label> must not contain additional items`，`true`/缺省放行，schema 按 `<label>[i]` 校验额外元素，非布尔/非对象点名，非元组忽略）；对象 `additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象点名，仅含该关键字的 schema 对对象生效。

- MCP 数值约束（S44）：`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值且排除 bool，`multipleOf` 必须为正有限数值，否则分别报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number` / `exclusiveMinimum must be a number` / `exclusiveMaximum must be a number` / `multipleOf must be a positive number`；五个关键字仅对 JSON 数值值生效，非数值忽略含畸形值；值违约报 `must be >= X`、`must be <= X`、`must be > X`、`must be < X`、`must be a multiple of X`；`multipleOf` 容差 1e-9，0 与负整倍数放行，超大整数溢出回落取模；数值值先形状后值、固定顺序首错，`type` 先于数值关键字，不新增跨关键字 min>max schema 错误；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。

- MCP `const`/`enum`（S45）：`const` 必须为合法 JSON 值（`None`/bool/有限数值/str/JSON 列表/字符串键 JSON 对象），否则报 `invalid schema for <label>: const must be a JSON value`，值按 `_json_values_equal` 比较（bool 只匹配同值 bool、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关），违约报 `<label> must equal <const>`；`enum` 必须为非空列表且候选均为合法 JSON 值，否则报 `enum must be a non-empty list` / `enum values must be JSON values`，值须匹配至少一候选否则报 `<label> must be one of: <choices>`；顺序为 `type` 先于形状、`const` 形状先于 `enum` 形状、形状先于值、既有对象/数组子校验先于值、`const` 值先于 `enum` 值且先于数值/字符串关键字；不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。

- MCP `unevaluatedProperties`/`unevaluatedItems`（S46）：两者仅对对象/数组值生效，必须为布尔或 schema 对象，否则分别报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`；`_collect_evaluated` 收集已求值键与下标（对象：`$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas`/`properties`/`patternProperties`/显式 `additionalProperties`/显式 `unevaluatedProperties`；数组：`$ref`/组合器/条件/`dependentSchemas`/`prefixItems` 前 N 项/`items`/`additionalItems`/`contains` 匹配下标/显式 `unevaluatedItems`）；leftover 对象键按排序，schema 按 `<key>` 校验，`false` 报 `unknown argument: <key>`，`true` 放行；leftover 数组下标按顺序，schema 按 `<label>[i]` 校验，`false` 报 `<label> must not contain unevaluated items`，`true` 放行；`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误、`unevaluatedProperties` 在既有对象键校验之后、`unevaluatedItems` 在 `uniqueItems` 之后、`const`/`enum` 仍在其后；不实现远程 `$ref` 与 `$dynamicRef`。

## 完成前检查

- [ ] 已运行相关测试且记录真实退出码/摘要。
- [ ] 文档与代码事实一致，没有引入未授权版本号/能力宣称。
- [ ] `git status --short` 只包含本次改动；未覆盖历史存档。
- [ ] 若修改 Agent 资产，`python agent/tests/test_agent_delivery.py` 通过且 RAG 索引已刷新。
- MCP `type union`/`null`（S47）：合法类型集合为 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`）；`type` 必须为字符串或非空字符串列表，否则分别报 `invalid schema for <label>: type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`；联合类型按声明顺序匹配任一类型，失败报 `<label> must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`，不实现远程 `$ref`/`$dynamicRef`。

- MCP `$anchor`/`anchor_ref`（S48）：`_resolve_local_ref` 支持 `#<anchor>` 并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；`_collect_anchor_matches` 仅遍历 schema 位置不扫描数据值；未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`，循环报 `schema reference cycle: #<name>`，非法片段报 `unsupported schema reference: #...`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`，不实现远程 `$ref`/`$dynamicRef`。

- MCP `$defs`/元数据（S49）：`$defs`/`definitions` 必须为对象且值为 schema 对象；`title`/`description`/`$comment` 字符串、`deprecated`/`readOnly`/`writeOnly` 布尔、`examples` 列表 JSON 值、`default` JSON 值；固定顺序 `$defs`→`definitions`→`title`→`description`→`$comment`→`deprecated`→`readOnly`→`writeOnly`→`examples`→`default`，`$anchor` 之后、`allOf` 之前对所有实例类型生效；`run_doc_audit` 切 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）；交付测试 34 项、负向证明 88 类。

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
