# S45 — MCP Schema `const` 与 `enum` 校验

- 任务编号：`S45-MCP-SCHEMA-CONST-AND-ENUM-VALIDATION`
- 日期：2026-12-30
- 档位：M
- 基线：S44 收口 `9f4f43d`

## 1. 背景与范围

S44 已补齐 MCP 工具 schema 数值约束，但 `const` 尚未实现，`enum` 仅有值匹配且没有 schema 形状校验，并且 Python `==` 会把 `True` 等同 `1`、`False` 等同 `0`，不符合 JSON Schema 的 JSON 值相等语义。S45 在 `agent/mcp/server.py::_validate_value_against_schema` 中补齐：

- `const`：合法 JSON 字面量、JSON 值相等与标签化错误；
- `enum`：非空列表 + 候选 JSON 值形状校验 + JSON 值相等、标签化候选错误；
- 统一顺序：`type` 先于形状；`const` 形状先于 `enum` 形状；形状先于值；既有对象/数组子校验先于 `const`/`enum` 值错误；`const` 值错误先于 `enum` 值错误；`const`/`enum` 值错误先于数值/字符串关键字。

范围严格限定为 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s45/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档、设计过程概要和 RAG 索引/摘要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不修改项目版本号，不改变既有 13 工具/11 资源模式/18 资源条目/2 提示词与默认 RAG 配置/嵌入 `none`/索引格式 2；`ISpatialIndex` 维持 L2。非目标：远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。

## 2. 规格契约

- **`const`**：必须为合法 JSON 值（`None`/布尔/有限 `int`/`float`/字符串/JSON 列表/字符串键 JSON 对象），否则报 `invalid schema for <label>: const must be a JSON value`；相等采用 JSON 语义（布尔只匹配同值布尔、`int` 与 `float` 按数值相等如 `1 == 1.0`、`NaN` 永不相等、`None` 只匹配 `None`、字符串精确、列表逐元素、对象键顺序无关且逐值），违约报 `<label> must equal <const>`。
- **`enum`**：必须为非空列表且候选均为合法 JSON 值，畸形分别报 `invalid schema for <label>: enum must be a non-empty list` 与 `invalid schema for <label>: enum values must be JSON values`；值必须匹配至少一个候选（使用与 `const` 相同的 `_json_values_equal`），违约报 `<label> must be one of: <choices>`（候选按声明顺序以 `str` 并用 `", "` 拼接）。
- **顺序与边界**：对任意值先做 `type` 检查；`type` 通过后立即按 `const` → `enum` 做形状校验（两者均畸形时 `const` 错误优先，且形状错误先于所有值错误）；既有对象/数组校验先于 `const`/`enum` 值错误，随后 `const` → `enum` 值校验先于数值/字符串关键字；`type` 错误先于形状错误；子 schema、`if/then/else`、`not`、`$ref` 错误透传行为不变。
- **版本与门禁**：MCP `1.17.0 → 1.18.0`；`run_doc_audit` 描述与处理器切 `.csiv/s45/doc_audit.py`；`agent/manifest.json` 升 `1.19.0 / S45`；交付测试 `29 → 30` 项（新增 `test_mcp_schema_const_and_enum_validation`），RAG 测试 26 项、benchmark 测试 5 项保持；负向证明 `68 → 72` 类（新增 `mcp_schema_const`、`mcp_schema_const_guard`、`mcp_schema_enum`、`mcp_schema_enum_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S45 审计，维持 **12 个 job 定义/13 个运行 job** 且 `format` 仅 clang-format。

## 3. TDD 与验证

- **RED**：新增 `test_mcp_schema_const_and_enum_validation` 在实现前运行失败：`AssertionError: 'arguments must equal free' not found in ''`，日志 `.csiv/s45/evidence/red-target.log`。
- **GREEN**：实现 `_is_json_value`、`_json_values_equal` 与 `const`/`enum` 形状/值校验后目标用例通过 `Ran 1 test OK`，日志 `.csiv/s45/evidence/green-target.log`。
- **实现要点**：`_is_json_value` 递归检查合法 JSON 值（排除 `NaN`/`Inf`、非字符串键、元组与任意对象）；`_json_values_equal` 区分布尔与数值、容忍 `1 == 1.0`、拒绝 `NaN`、列表逐元素、对象键集合与逐值相等；shape 检查紧随 `type`，值检查在对象/数组校验之后的既有 enum 位置。
- **负向证明**：72 类，每类均触发失败并点名目标符号/文案，新增四类覆盖 `const`/`enum` 值、形状、顺序与远程 `$ref` 透传。

## 4. 文档与 Agent 资产同步

新增本报告与 `.csiv/s45/规格卡.md`、`任务卡.md`、`验证矩阵.md`、`执行报告.md`；同步 `docs/design-development-process-overview.md`（§4.47 S45）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、`agent/knowledge/03-build-test-and-ci.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`、`.github/workflows/ci.yml` 与 `agent/manifest.json`。

## 5. 本地全链

- 交付测试 **30/30 OK**、RAG 测试 **26/26 OK**、benchmark 测试 **5/5 OK**。
- 负向证明 **72/72 PASS**，`NEGATIVE_PROOF_OVERALL=0`。
- RAG 索引：`RAG INDEX CHECK OK index=agent/rag/index.json sources=70 chunks=1473 vocabulary=23372`。
- RAG 评测：`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`，阈值 0.90/0.55/0.65 通过；`RAG EVAL SUMMARY BUILT/CHECK OK`；`embedding enabled=false active=false backend=none`。
- 文档审计：`S45 DOC AUDIT OK checks=702 jobs=12 runtime_jobs=13`。
- benchmark 汇总：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- 本地 Git Bash `.csiv/s45/verify.sh`：`VERIFY_S45_OVERALL=0`；C++ 基线由远程 CI `build-and-test` 复核。

## 6. CSIV 与远程 CI

- 过程问题、复盘、度量（缺项 `insufficient-data`/`H=null`/rc=3 不填 0）、自我迭代提案、设计过程七阶段与 state 留痕见 `.csiv/s45/执行报告.md` 与 `.csiv/` 台账。
- 两绿与最终 HEAD 证据见 `.csiv/s45/evidence/ci-two-green.json` 与 `.csiv/s45/执行报告.md` §6（5 次 run 均 13/13 success）。
