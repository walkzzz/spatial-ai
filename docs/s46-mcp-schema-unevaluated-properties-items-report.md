# S46 — MCP Schema `unevaluatedProperties` 与 `unevaluatedItems` 校验

- 任务编号：`S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS`
- 日期：2026-12-30
- 档位：M
- 基线：S45 收口 `2b59982`

## 1. 背景与范围

S45 已补齐 MCP 工具 schema 的 `const`/`enum` 与 JSON 值相等语义，但 `_validate_value_against_schema` 仍忽略 JSON Schema 的 `unevaluatedProperties` 与 `unevaluatedItems`，且没有收集各关键字产生的「已求值」属性键/数组下标注记，导致声明这两个关键字的工具 schema 既不检查形状也不约束剩余属性或元素。S46 在 `agent/mcp/server.py` 中补齐：

- `unevaluatedProperties`：布尔或 schema 对象形态；对未被兄弟关键字及组合器/`$ref` 求值的对象属性键，`false` 报 `unknown argument: <key>`，schema 对象按 `<key>` 标签校验；
- `unevaluatedItems`：布尔或 schema 对象形态；对未被 `prefixItems`/`items`/`additionalItems`/`contains` 及组合器求值的数组下标，`false` 报 `<label> must not contain unevaluated items`（顶层工具参数标签为 `arguments` 时即 `arguments must not contain unevaluated items`），schema 对象按 `<label>[i]` 标签校验；
- 求值注记收集：`_collect_evaluated` 递归合并同 schema 的 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/`anyOf`/`oneOf`/`if`-`then`-`else`/`dependentSchemas`，其中 `anyOf`/`oneOf`/`if`/`dependentSchemas` 只收集验证成功的分支；`additionalProperties`/`unevaluatedProperties`/`unevaluatedItems` 一旦声明则把对应剩余键/下标记为已求值；
- 顺序与边界：`type` 错误先于形状错误；既有对象/数组关键字错误先于 `unevaluatedProperties`/`unevaluatedItems` 值错误；形状错误先于值错误；`unevaluatedProperties` 在对象既有键校验之后执行，`unevaluatedItems` 在 `uniqueItems` 之后执行；结构/引用错误继续透传。

范围严格限定为 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s46/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档、设计过程概要与 RAG 索引/摘要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不修改项目版本号，不改变既有 13 工具/11 资源模式/18 资源条目/2 提示词与默认 RAG 配置/嵌入 `none`/索引格式 2；`ISpatialIndex` 维持 L2。非目标：远程 `$ref`、`$dynamicRef`。

## 2. 规格契约

- **`unevaluatedProperties`**：必须为布尔或 schema 对象，否则报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object`。仅对对象值生效；以 `_collect_evaluated` 收集当前 schema（不含当前 `unevaluatedProperties` 自身）从 `$ref`、`allOf`、成功匹配的 `anyOf`/`oneOf`、`if`/`then`/`else`、触发的 `dependentSchemas`、`properties`、`patternProperties` 与显式 `additionalProperties` 得到的已求值键集合；剩余键按排序逐个处理：schema 对象按 `<key>` 校验并透传其错误，`false` 报 `unknown argument: <key>`，`true` 放行。
- **`unevaluatedItems`**：必须为布尔或 schema 对象，否则报 `invalid schema for <label>: unevaluatedItems must be a boolean or schema object`。仅对数组值生效；以 `_collect_evaluated` 收集 `$ref`、组合器/条件、`dependentSchemas`、`prefixItems` 前 N 项、`items`（schema 对象覆盖尾部、元组覆盖对应下标）、`additionalItems` 尾部与 `contains` 中匹配成功的下标；剩余下标按顺序处理：schema 对象按 `<label>[i]` 校验，`false` 报 `<label> must not contain unevaluated items`，`true` 放行。
- **形状与顺序**：`unevaluatedProperties` 的形状在对象分支起始处校验，`unevaluatedItems` 的形状在数组分支起始处校验；`type` 错误先于形状错误；既有 `required`/`properties`/`patternProperties`/`additionalProperties`/`patternRequired` 错误先于 `unevaluatedProperties` 值错误，`minItems`/`maxItems`/`uniqueItems`/`prefixItems`/`items`/`additionalItems`/`contains`/`minContains`/`maxContains` 错误先于 `unevaluatedItems` 值错误；`const`/`enum` 仍在其后校验。
- **版本与门禁**：MCP `1.18.0 → 1.19.0`；`run_doc_audit` 描述与处理器切 `.csiv/s46/doc_audit.py`；`agent/manifest.json` 升 `1.20.0 / S46`；交付测试 `30 → 31` 项（新增 `test_mcp_schema_unevaluated_properties_and_items_validation`），RAG 测试 26 项、benchmark 测试 5 项保持；负向证明 `72 → 76` 类（新增 `mcp_schema_unevaluated_properties`、`mcp_schema_unevaluated_properties_guard`、`mcp_schema_unevaluated_items`、`mcp_schema_unevaluated_items_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S46 审计，维持 **12 个 job 定义/13 个运行 job** 且 `format` 仅 clang-format。

## 3. TDD 与验证

- **RED**：新增 `test_mcp_schema_unevaluated_properties_and_items_validation` 在实现前运行失败：`AssertionError: 'unknown argument: b' not found in ''`，日志 `.csiv/s46/evidence/red-target.log`。
- **GREEN**：实现 `_collect_evaluated`、对象/数组形态解析与值校验后目标用例通过 `Ran 1 test OK`，日志 `.csiv/s46/evidence/green-target.log`。
- **实现要点**：对象分支解析 `unevaluatedProperties` 为布尔/`dict` 并保留畸形错误；`_collect_evaluated` 从同级关键字与成功分支收集键/下标注记，应用时排除当前关键字自身；数组分支同样处理 `unevaluatedItems`；`unknown argument: <key>` 与既有 `additionalProperties: false` 文案保持一致，数组 `false` 使用独立文案区分两种来源。
- **负向证明**：76 类，新增四类覆盖 `unevaluatedProperties`/`unevaluatedItems` 值约束、形状错误、顺序与组合器/`$ref`/`contains` 注记。

## 4. 文档与 Agent 资产同步

新增本报告与 `.csiv/s46/规格卡.md`、`任务卡.md`、`验证矩阵.md`、`执行报告.md`；同步 `docs/design-development-process-overview.md`（§4.48 S46）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、`agent/knowledge/03-build-test-and-ci.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`、`.github/workflows/ci.yml` 与 `agent/manifest.json`。

## 5. 本地全链

- 交付测试 **31/31 OK**、RAG 测试 **26/26 OK**、benchmark 测试 **5/5 OK**。
- 负向证明 **76/76 PASS**，`NEGATIVE_PROOF_OVERALL=0`。
- RAG 索引：`RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526`。
- RAG 评测：`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`，阈值 0.90/0.55/0.65 通过；`RAG EVAL SUMMARY BUILT/CHECK OK`；`embedding enabled=false active=false backend=none`。
- 文档审计：`S46 DOC AUDIT OK checks=736 jobs=12 runtime_jobs=13`。
- benchmark 汇总：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- 本地 Git Bash `.csiv/s46/verify.sh`：`VERIFY_S46_OVERALL=0`；C++ 基线由远程 CI `build-and-test` 复核。

## 6. CSIV 与远程 CI

- 过程问题、复盘、度量（缺项 `insufficient-data`/`H=null`/rc=3 不填 0）、自我迭代提案、设计过程七阶段与 state 留痕见 `.csiv/s46/执行报告.md` 与 `.csiv/` 台账。
- 上游发现 `SAI-1` 已通过 `csiv-runtime upstream report --submit` 提交至 `walkzzz/spatial-ai#1` 并回填 `.csiv/upstream/ledger.jsonl`。
- 两绿与最终 HEAD 证据见 `.csiv/s46/evidence/ci-two-green.json` 与 `.csiv/s46/执行报告.md` §6。