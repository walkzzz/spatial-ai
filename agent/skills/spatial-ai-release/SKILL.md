---
name: spatial-ai-release
description: SpatialAI 的受控工程收口与发布 Skill。用于按 CSIV 流程把变更从规格/任务/验证矩阵推进到 RED→GREEN→VERIFY→文档同步→问题与复盘→提交推送→CI 两绿与最终交付。
---

# SpatialAI 受控工程收口（CSIV）

## 何时使用

- 完成一个 Sprint / 迭代并需要提交、推送、CI 取证。
- 需要同步规格卡、任务卡、验证矩阵、执行报告、复盘与设计过程台账。
- 需要把文档、价值台账、看板与状态文件收口到同一事实。

## 标准收口流程

1. **规格与预登记**（实现前）
   - `.csiv/s<NN>/{规格卡.md,任务卡.md,验证矩阵.md}` 写清目标、非目标、可验证判据。
   - 先记录 RED 证据（旧二进制/旧输出对新 token 或新测试失败），红灯期间不改生产代码。
2. **GREEN 与验证**
   - 实现最小改动，运行最小充分测试，再跑四套/项目矩阵。
   - 记录命令、退出码、测试计数、基准 token、ASan/格式结果到 `.csiv/s<NN>/evidence/`。
3. **问题与设计过程**
   - 每发现一个流程/工具/门禁问题，立即追加 `.csiv/issues.jsonl`；修复后用
     `关闭问题.py --strict` 关闭（resolution 需含用例/规则/门禁/阈值关键词）。
   - 每个影响结构/判据/接口/流程的决定即时写入 `.csiv/设计过程.jsonl`：
     `设计过程.py <root> --add --task-id <ID> --phase <PHASE> --decision ... --alternatives ... --evidence ... --revisit-if ...`。
4. **文档与台账**
   - 更新 `docs/s<NN>-*-report.md`、`docs/decisions.md`、`docs/environment-matrix.md`、
     `docs/build.md`、`docs/modules.md`、`docs/roadmap.md`、`docs/sprints.md`、
     `docs/testing-system.md`、`docs/design-development-process-overview.md`、
     `README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`。
   - 若涉及价值台账：更新 `docs/value-ledger.json`，运行
     `python scripts/value_dashboard.py` 重新生成 `docs/value-dashboard.md`，再
     `--check`。
   - 运行该 Sprint 的 `doc_audit.py` / `verify.sh`，确认全链 rc=0。
5. **CSIV 复盘与度量**
   - `事后复盘.py <root> --skill <skill-root> --task-id <ID> --level <M|L>`。
   - `度量.py <root> --input <observation.json> --write`：缺项保持 `insufficient-data`，禁止填 0。
   - `自我迭代.py <root> --skill <skill-root>` 仅提案；不要擅自 `--apply`。
6. **提交、推送、CI 两绿**
   - 先 `git status --short`，只显式 `git add <本次文件>`，禁止 `git add -A`。
   - PowerShell 执行 `git commit` / `git push origin main`（WSL 直接 push 在本环境可能挂起）。
   - 用 `gh run view <id> --json ...` 与 `gh run download <id> -n <artifact>` 收集证据；
     记录两条连续 13/13 jobs success 的 run id、artifact 抽取与 token 校验。
   - 回填 `.csiv/state.json`、执行报告 CI 段与设计过程 `RELEASE` 条目，再提交收口。
7. **交付**
   - 用 `present_files` 交付最终报告/执行报告/过程概要等文档；确认工作树没有本次遗漏文件。

## 本仓库注意事项

- 历史未跟踪文件很多（`.csiv/s18..s24`、`.csiv/复盘报告-S*.md`、`benchmarks/data/airports.csv`、
  `.csiv/issues.jsonl.bak` 等），**绝不能** `git add -A`。
- `.csiv/tools/.../关闭问题.py --strict` 的 resolution 必须提到用例/规则/门禁/阈值。
- `度量.py` 缺少 c/d/e/τ/tfb/f 时输出 `status=insufficient-data`、`H=null`，rc=3 是预期口径。
- 设计过程台账只改 `.csiv/设计过程.jsonl`（单一持有），渲染用
  `设计过程.py <root> --render --out .csiv/设计过程.md`，不要手改 md 作为事实源。
- CI 当前 12 个作业定义（`build-and-test` matrix 展开为 13 个运行作业），其中
  `agent-delivery` 独立执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、`benchmark_summary.py check`、交付 34 项/benchmark 5 项/RAG 26 项测试与 S49 文档审计（含 S48 MCP schema `$anchor` 与本地 `#name` 锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，`$anchor` 形状（`$anchor must be a valid anchor name`）与缺失/重复（`duplicate schema anchor: <name>`）/循环/非法片段点名，锚点目标参与 `_collect_evaluated`）、S47 MCP schema `type union`/`null` 类型与合法类型集合校验、S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验（仅对象/数组值生效，布尔或 schema 对象，畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`，`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 已求值键与下标，leftover 对象键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 数组下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验，`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误，不实现远程 `$ref`/`$dynamicRef`）、S45 MCP schema `const`/`enum` 校验（`const` 合法 JSON 值形状 + `_json_values_equal` 语义相等，bool 与数值区分、`1 == 1.0`、NaN 永不相等，畸形报 `const must be a JSON value`、违约报 `<label> must equal <const>`；`enum` 非空列表且候选均为合法 JSON 值，畸形报 `enum must be a non-empty list` / `enum values must be JSON values`、违约报 `<label> must be one of: <choices>`；形状先于值且 `const` 先于 `enum`，不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`；S44 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固保持）、S43 MCP schema `minProperties`/`maxProperties` 校验（两者仅对象值生效、非负整数且排除布尔，值违约报 `<label> must have at least N properties`/`<label> must have at most N properties`，`minProperties=0`/`maxProperties=0` 合法边界，结构畸形先于值错误、`required` 优先、先 min 后 max 返回首错，非对象含畸形值忽略，不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）、S42 MCP schema `prefixItems`/`patternRequired` 校验（数组 `prefixItems` 须为非空 schema 对象列表并按位置 `<label>[i]` 校验前 N 项，与 schema 对象 `items` 组合时仅校验尾部，与元组 `items` 互斥，无 `items` 时额外元素放行；对象 `patternRequired` 须为非空 regex 字符串列表并按声明顺序要求每个模式至少一键满足 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，非对象忽略）、S41 MCP schema `dependentSchemas`/`minContains`/`maxContains` 校验（`dependentSchemas` 触发键排序整对象递归校验，数组 `minContains`/`maxContains` 默认 min=1、非负整数且 `min<=max`、`minContains=0` 允许零匹配，畸形与子 schema 错误点名/透传）、S40 MCP schema `dependentRequired`/`propertyNames`/`contains` 校验、S39 MCP schema `additionalItems` 与 `additionalProperties` 校验、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、S37 MCP schema `not` 与 `if/then/else` 条件校验、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S33 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 88 类负向证明），`format`
  只做 clang-format；改动 GitHub workflow 后核对作业数与断言行，避免破坏
  `ourairports-benchmark.txt` artifact 的上传/提取。
- 若不涉及 Git/CI，至少在交付前运行：`python agent/tests/test_agent_delivery.py`、
  `python agent/rag/rag.py build`、`python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`、`python agent/rag/rag.py eval`、`python agent/rag/eval_summary.py build`、`python agent/rag/eval_summary.py check`、`python .csiv/s49/negative_proof.py`、`python .csiv/s49/doc_audit.py` 与相关 C++ 测试。
S49 扩展 MCP schema `$defs`/`definitions` 容器与元数据关键字形状校验（固定顺序、schema-wide、`$anchor` 后 `allOf` 前），由 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）、交付测试 34 项、RAG 测试 26 项与 88 类负向证明门禁。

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
