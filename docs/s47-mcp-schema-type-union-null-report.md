# S47 — MCP 工具 Schema `type` 联合与 `null` 类型校验

- 任务编号：`S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION`
- 日期：2026-12-30
- 档位：M
- 基线：S46 收口 `096fced`

## 1. 背景与范围

S46 已收口 MCP 工具 schema 的 `unevaluatedProperties`/`unevaluatedItems` 与求值注记收集，但 `_schema_type_ok` 仅识别 `string`/`integer`/`number`/`boolean`/`object`/`array` 六种类型：`"type": "null"` 与未知类型名称（如 `"bogus"`）因兜底返回 `True` 而被静默放行，`type` 数组联合（如 `["string", "null"]`）也不被支持，非法 `type` 形状同样无错误提示。S47 在 `agent/mcp/server.py` 中补齐：

- **合法类型集合**：`_SCHEMA_TYPES = ("string", "integer", "number", "boolean", "object", "array", "null")`；`null` 仅匹配 `None`，`number` 保持排除 `bool` 且接受有限 int/float，`integer` 保持 Python `int`（排除 `bool`）语义不变；
- **`type` 形状校验**：`type` 必须为字符串或非空字符串列表；非字符串/非列表报 `invalid schema for <label>: type must be a string or list of strings`，空列表报 `invalid schema for <label>: type must be a non-empty list of valid JSON Schema types`，列表含非字符串报 `invalid schema for <label>: type list must contain strings`，未知类型名单值或列表元素报 `invalid schema for <label>: unknown type: <name>`；
- **联合类型值校验**：单类型保持既有 `<label> must be <type>` 文案；联合类型按声明顺序匹配，任一类型匹配放行，全部不匹配报 `<label> must be one of: <t1>, <t2>, ...`；
- **顺序与边界**：`type` 形状与值校验位于组合器/条件块之后、`const`/`enum` 形状校验之前；非法 `type` 即使值不匹配也先报 schema 错误；`type` 值错误先于 `const`/`enum` 形状错误；对象/数组关键字仍按既有值类型分支执行，嵌套标签保持 `<key>` 与 `<label>[i]`。

英文摘要：S47 type union and null validation（`type` 联合与 `null` 类型校验）。

范围严格限定为 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s47/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档、设计过程概要与 RAG 索引/摘要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不修改项目版本号，不改变既有 13 工具/11 资源模式/18 资源条目/2 提示词与默认 RAG 配置/嵌入 `none`/索引格式 2；`ISpatialIndex` 维持 L2。非目标：远程 `$ref`、`$dynamicRef`。

## 2. 规格契约

- **`null` 类型**：`{"type": "null"}` 仅接受 `None`，其他值报 `<label> must be null`。
- **类型联合**：`{"type": ["string", "null"]}` 对字符串与 `None` 放行，其他值报 `<label> must be one of: string, null`；`["integer", "number"]` 按声明顺序联合校验，`bool` 不匹配任一类型；联合类型可继续与 `properties`/`items` 等对象/数组关键字共同使用。
- **形状与首错**：`type` 为非字符串非列表、空列表、含非字符串列表元素、单值未知类型、列表含未知类型时，分别使用规格文案并在 `const`/`enum` 形状校验之前返回；嵌套属性与数组元素错误标签分别为 `x` 与 `arguments[0]`。
- **版本与门禁**：MCP `1.19.0 → 1.20.0`；`run_doc_audit` 描述与处理器切 `.csiv/s47/doc_audit.py`；`agent/manifest.json` 升 `1.21.0 / S47`；交付测试 `31 → 32` 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 测试 26 项、benchmark 测试 5 项保持；负向证明 `76 → 80` 类（新增 `mcp_schema_type_null`、`mcp_schema_type_null_guard`、`mcp_schema_type_union`、`mcp_schema_type_union_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S47 审计，维持 **12 个 job 定义/13 个运行 job** 且 `format` 仅 clang-format。

## 3. TDD 与验证

- **RED**：新增 `test_mcp_schema_type_union_and_null_validation` 在实现前运行失败：`AssertionError: 'arguments must be null' not found in ''`，日志 `.csiv/s47/evidence/red-target.log`。
- **GREEN**：实现 `_SCHEMA_TYPES`、`_schema_type_ok` 的 `null` 分支与 `type` 形状/联合值校验后目标用例通过 `Ran 1 test OK`，日志 `.csiv/s47/evidence/green-target.log`。
- **实现要点**：`type` 形状在单值/列表分支分别检查空列表、非字符串元素与未知类型名；联合值失败文案使用 `', '.join(expected_types)` 保留声明顺序；`_schema_type_ok` 未知类型返回 `False`，但正常路径已先被形状校验拦截；对象/数组分支不新增激活条件，依赖既有 `properties`/`items` 等关键字触发，联合类型仅约束值类型。
- **负向证明**：80 类，新增四类覆盖 `null` 值约束、形状错误与嵌套标签、联合类型匹配/拒绝/对象数组协同、形状/值/`const`/`enum` 顺序。

## 4. 文档与 Agent 资产同步

新增本报告与 `.csiv/s47/规格卡.md`、`任务卡.md`、`验证矩阵.md`、`执行报告.md`；同步 `docs/design-development-process-overview.md`（§4.49 S47）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、`agent/knowledge/03-build-test-and-ci.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`、`.github/workflows/ci.yml` 与 `agent/manifest.json`。

## 5. 本地全链

- 交付测试 **32/32 OK**、RAG 测试 **26/26 OK**、benchmark 测试 **5/5 OK**。
- 负向证明 **80/80 PASS**，`NEGATIVE_PROOF_OVERALL=0`。
- RAG 索引：`RAG INDEX CHECK OK`（实时统计由 `agent/rag/rag.py check` 输出与 `.csiv/s47/执行报告.md` 记录）。
- RAG 评测：`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`，阈值 0.90/0.55/0.65 通过；`RAG EVAL SUMMARY BUILT/CHECK OK`；`embedding enabled=false active=false backend=none`。
- 文档审计：`S47 DOC AUDIT OK checks=736 jobs=12 runtime_jobs=13`。
- benchmark 汇总：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- 本地 Git Bash `.csiv/s47/verify.sh`：`VERIFY_S47_OVERALL=0`；C++ 基线由远程 CI `build-and-test` 复核。

## 6. CSIV 与远程 CI

- 过程问题、复盘、度量（缺项 `insufficient-data`/`H=null`/rc=3 不填 0）、自我迭代提案、设计过程七阶段与 state 留痕见 `.csiv/s47/执行报告.md` 与 `.csiv/` 台账。
- S46 上游发现 `SAI-1` 已提交 `walkzzz/spatial-ai#1` 并关闭；S47 不再新增上游发现。
- 两绿与最终 HEAD 证据见 `.csiv/s47/evidence/ci-two-green.json` 与 `.csiv/s47/执行报告.md` §6。
