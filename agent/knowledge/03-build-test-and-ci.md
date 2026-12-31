# 构建、测试与 CI

## 前置条件

- CMake ≥ 3.20
- C++17 编译器（GCC ≥ 9、Clang ≥ 10、MSVC ≥ 2019）
- 可选：Ninja、ccache、vcpkg/Conan、Eigen、OpenCV、Ceres、GTSAM、
  libspatialindex、PostGIS/libpq、H3、Open3D

默认构建不需要任何第三方库。

## 推荐命令

```bash
# 最小 Release 构建与测试
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j
ctest --test-dir build --output-on-failure

# Presets
cmake --preset ci && cmake --build --preset ci -j && ctest --preset ci
cmake --preset release && cmake --build --preset release -j && ctest --preset release
```

`CMakePresets.json` 包含：`debug`、`release`、`relwithdebinfo`、`ci`、`ceres`、
`gtsam`、`spatialindex`、`asan`、`coverage`、`vcpkg`、`unix-makefiles`。

## 关键 CMake 选项

| 选项 | 默认 | 含义 |
|---|---|---|
| `SPATIALAI_BUILD_SHARED_LIBS` | OFF | 构建共享库 |
| `SPATIALAI_BUILD_APPS` | ON | 构建 `spatialai_cli` |
| `SPATIALAI_BUILD_EXAMPLES` | ON | 构建示例 |
| `SPATIALAI_BUILD_TESTS` | ON | 构建并注册单元测试 |
| `SPATIALAI_BUILD_BENCHMARKS` | OFF | 构建基准 |
| `SPATIALAI_WITH_POSTGIS` | ON | 允许发现 PostgreSQL/PostGIS（libpq） |
| `SPATIALAI_WITH_SPATIALINDEX` | ON | 允许发现 libspatialindex |
| `SPATIALAI_WARNINGS_AS_ERRORS` | OFF | `-Werror` |
| `SPATIALAI_ENABLE_SANITIZERS` | OFF | ASan + UBSan |

`SPATIALAI_WITH_*` 只允许发现；实际是否启用由 configure 时的 `SPATIALAI_HAS_*` 决定。

## 质量与格式

```bash
./scripts/format.sh                 # clang-format 就地格式化
./scripts/check.sh                  # 格式 + Release 构建 + ctest + 健康报告
./scripts/check.sh --coverage       # 额外构建 gcov 与变更覆盖率
python scripts/quality_metrics.py --self-test
python scripts/value_dashboard.py --check
```

`scripts/check.sh` 写出 `quality-report.json`；门禁配置在
`scripts/quality_gates.json`，指标计算在 `scripts/quality_metrics.py`。

## 测试分层与计数（S25 基线）

- 单元层：`tests/test_*.cpp`；零依赖/Clang/ASan 构建 **159** 项，全后端 `/WX`
  （启用 GTSAM 等）**170** 项。
- 接口层：mock 后端注入测试验证模块接缝可替换性。
- 端到端：`spatialai_cli demo` 退出码 0。
- 静态/格式：`clang-format` 零差异、`-Werror` 零告警。

具体计数随 Sprint 演进；修改测试后必须同步 `docs/testing-system.md` 与 Sprint 报告。

## CI（`.github/workflows/ci.yml`）

当前 **12 个作业定义**（`build-and-test` matrix 展开为 2 个运行作业，共 **13 个运行作业**），覆盖：GCC/Clang 零依赖构建与测试、clang-format、Agent 交付包独立检查（`agent-delivery`）、覆盖率与健康度、
Ceres/GTSAM/H3/R*-tree 可选后端、PostGIS 真库（PostgreSQL 16 + PostGIS 3.4 服务容器）、
结构化 latent、VLA/VLN、3DGS PLY 等。关键门禁包括：

- `SPATIALAI_WARNINGS_AS_ERRORS=ON`；
- 测试全部通过（JUnit 报告）；
- `agent-delivery` 独立作业：RAG `build`/`check`、`rag.py eval`（S34 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁）、`eval_summary.py check`（S35 评测摘要新鲜度/实时通过门禁）、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 34 项、benchmark 测试 5 项、RAG 测试 26 项、`S49 DOC AUDIT OK`（`.csiv/s49/doc_audit.py`）；S48 MCP schema `$anchor` 与本地 `#name` 锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，`$anchor` 形状（非法报 `invalid schema for <label>: $anchor must be a valid anchor name`）与缺失/重复（`duplicate schema anchor: <name>`）/循环/非法片段点名，锚点目标参与 `_collect_evaluated`）、S47 MCP schema `type union`/`null` 类型与合法类型集合校验、S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验（仅对象/数组值生效，布尔或 schema 对象形态，畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`；`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 的已求值键与下标；leftover 键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验；`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误、`const`/`enum` 仍在其后，不实现远程 `$ref`/`$dynamicRef`）、S45 MCP schema `const`/`enum` 校验（`const` 必须为合法 JSON 值并以 `_json_values_equal` 做 JSON 语义相等：bool 与数值区分、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关，畸形报 `invalid schema for <label>: const must be a JSON value`，违约报 `<label> must equal <const>`；`enum` 必须为非空列表且候选均为合法 JSON 值，畸形报 `enum must be a non-empty list` / `enum values must be JSON values`，值须匹配至少一候选否则 `<label> must be one of: <choices>`；`type` 先于形状、`const` 形状先于 `enum` 形状、形状先于值、既有对象/数组子校验先于值、`const` 值先于 `enum` 值且先于数值/字符串关键字，子 schema/条件/否定/引用错误透传不变，不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）、S44 MCP schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 有限数值形状校验（数值值先按固定顺序形状校验再值校验首错返回，`multipleOf` 正有限数值且 0/负整倍数放行，`math.isclose` 容差 1e-9，溢出回落取模，非数值忽略含畸形值，`type` 先于数值关键字，不新增跨关键字 min>max schema 错误，不实现 `const`/远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`）、S43 MCP schema `minProperties`/`maxProperties` 校验（仅对象值生效，非负整数且排除布尔，畸形报 `invalid schema for <label>: minProperties must be a non-negative integer` / `maxProperties must be a non-negative integer`，值违约报 `<label> must have at least N properties` / `<label> must have at most N properties`，非对象忽略含畸形值、结构畸形先于值错误、`required` 优先且先 min 后 max 返回首错）、S42 MCP schema `prefixItems`/`patternRequired` 校验（数组 `prefixItems` 非空 schema 对象列表按位置 `<label>[i]` 校验前 N 项，与 `items` schema 对象组合时仅校验尾部、与元组 `items` 互斥、无 `items` 时额外元素放行；对象 `patternRequired` 非空 regex 字符串列表按声明顺序要求至少一键匹配 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，非对象忽略）、S41 MCP schema `dependentSchemas`/`minContains`/`maxContains` 校验（对象 `dependentSchemas` 触发键存在时按触发键排序对整个对象递归执行对应子 schema 并返回首错，畸形点名且子 schema 错误透传；数组 `minContains`/`maxContains` 仅在存在 `contains` 时对数组生效，非负整数且 `min<=max`，默认 min=1，计数不足/超出分别报 `must contain at least N matching items`/`must contain at most N matching items`）、S40 MCP schema `dependentRequired`/`propertyNames`/`contains` 校验（`dependentRequired` 触发键存在时缺依赖报 `missing dependent required argument`；`propertyNames` 逐键校验并报 `property name '<key>'`；`contains` 至少一元素匹配否则报 `must contain at least one matching item`；畸形点名，子 schema 错误原样返回）、S39 MCP schema `additionalItems` 与 `additionalProperties` 校验（元组 `items` 尾部 `additionalItems` 仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素，畸形点名；对象 `additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验、`false` 保持 `unknown argument`，畸形点名，子 schema 错误原样返回）、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、S37 MCP schema `not` 与 `if/then/else` 条件校验（`_is_schema_error` 透传 schema 结构/引用错误）、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 88 类（S49 新增 `mcp_schema_defs_containers`/`mcp_schema_defs_containers_guard`/`mcp_schema_metadata_annotations`/`mcp_schema_metadata_annotations_guard`，S48 新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`，S47 新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`，S46 新增 `mcp_schema_unevaluated_properties`/`mcp_schema_unevaluated_properties_guard`/`mcp_schema_unevaluated_items`/`mcp_schema_unevaluated_items_guard`，S45 新增 `mcp_schema_const`/`mcp_schema_const_guard`/`mcp_schema_enum`/`mcp_schema_enum_guard`，S44 新增 `mcp_schema_numeric_bounds`/`mcp_schema_numeric_bounds_guard`/`mcp_schema_multiple_of`/`mcp_schema_multiple_of_guard`）；
- `format` 作业只执行 clang-format（Agent 检查已迁出，便于区分失败归因）；
- OurAirports 公开基准在两个后端作业中运行并上传 `ourairports-benchmark.txt`；
- 可选后端作业允许发现失败但显式后端测试与基准判据必须通过；
- `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` 提供只读基准汇总入口；S35 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json` 提供只读 RAG 评测摘要入口。
macOS 验证独立在工作流 `macos.yml`（手动 + 周调度），避免托管 runner 排队取消。

## 基准构建

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DSPATIALAI_BUILD_BENCHMARKS=ON
cmake --build build -j
./build/benchmarks/bench_spatial_index_airports benchmarks/data/airports.csv 100
```

公开数据集通过 `scripts/fetch_geonames_global.sh` 与
`scripts/fetch_ourairports_global.sh` 按固定 commit/SHA-256 拉取，不 vendor。

S49 MCP schema `$defs`/`definitions` 容器与元数据关键字形状校验：`$defs`/`definitions` 必须为对象且值为 schema 对象（`$defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`）；`title`/`description`/`$comment` 必须为字符串，`deprecated`/`readOnly`/`writeOnly` 必须为布尔，`examples` 必须为列表且元素为合法 JSON 值，`default` 必须为合法 JSON 值；固定顺序 `$defs`→`definitions`→`title`→`description`→`$comment`→`deprecated`→`readOnly`→`writeOnly`→`examples`→`default`，位于 `$anchor` 之后、`allOf` 之前且对所有实例类型生效，`$ref`/`$anchor` 错误先于本组；`$defs`/`definitions` 继续可作引用目标并参与 `_collect_evaluated`；`run_doc_audit` 切 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`），交付测试 34 项、RAG 测试 26 项、benchmark 测试 5 项、88 类负向证明（新增 `mcp_schema_defs_containers`/`mcp_schema_defs_containers_guard`/`mcp_schema_metadata_annotations`/`mcp_schema_metadata_annotations_guard`）；MCP 1.22.0，manifest 1.23.0/S49。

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
