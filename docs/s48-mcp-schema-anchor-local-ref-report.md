# S48 — MCP 工具 Schema `$anchor` 与本地锚点引用

- 任务编号：`S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION`
- 日期：2026-12-30
- 档位：M
- 基线：S47 收口 `1a7e4ec`

## 1. 背景与范围

S47 已补齐 `type` 联合与 `null` 类型校验，但 `_resolve_local_ref` 仅支持 `#` 与 `#/...` JSON Pointer：`$ref: "#name"` 直接报 `unsupported schema reference`，schema 中的 `$anchor` 也没有形状校验。S48 在 `agent/mcp/server.py` 中实现本地 `$anchor` 与 plain-name `$ref`：

- **`$anchor` 形状校验**：`_ANCHOR_NAME_RE = re.compile(r"[A-Za-z_][-A-Za-z0-9._]*\Z")`；非字符串或不匹配文法的 `$anchor` 报 `invalid schema for <label>: $anchor must be a valid anchor name`；`$anchor` 位于 `$ref` 块之后、组合器之前，`$ref` 错误仍优先。
- **schema 位置遍历**：`_collect_anchor_matches` 仅遍历 schema 位置——`properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions` 映射，`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表，`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not` 子 schema；不遍历 `const`/`enum`/`default`/`examples` 等数据值位置。
- **本地锚点引用**：`_resolve_local_ref` 保留 `#` 与 `#/...` 行为并新增 `#<anchor>`；未找到报 `unresolved schema reference: #<name>`，同名 `$anchor` 多于一次报 `duplicate schema anchor: <name>`（`_is_schema_error` 视为 schema 错误），非法 plain-name 片段报 `unsupported schema reference: #...`；沿用 `ref_stack` 循环检测报 `schema reference cycle: #<name>`。
- **协同与边界**：锚点目标自动参与 `_collect_evaluated`，可被 `unevaluatedProperties`/`unevaluatedItems` 识别已求值键；`$ref` 同 schema 的 sibling 关键字继续生效；不实现远程 `$ref` 与 `$dynamicRef`。范围严格限定为 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s48/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档、设计过程概要与 RAG 索引/摘要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不修改项目版本号，不改变既有 13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置/嵌入 `none`/索引格式 2；`ISpatialIndex` 维持 L2。

## 2. 规格契约

- **合法锚点名**：`a`、`_a`、`a.b-c_1`、`Node_2` 等接受；`123`、`None`、空串、数字开头、含空格/斜线/`#` 拒绝并点名 `<label>`。
- **锚点解析位置**：`$defs`、`properties`、`allOf`、`if` 等 schema 位置定义的 `$anchor` 可被 `$ref` 解析，目标校验失败标签正确；`const` 等数据值内的 `$anchor` 不被当作锚点（报 unresolved）。
- **错误路径**：`#missing` 报 `unresolved schema reference: #missing`；重复锚点报 `duplicate schema anchor: dup`；自引用循环报 `schema reference cycle: #loop`；`#1bad`/`#bad name` 报 `unsupported schema reference`；`$anchor` 形状错误先于组合器/`const` 校验，`$ref` 未解析错误先于 `$anchor` 形状错误。
- **协同**：锚点目标参与 `_collect_evaluated`，`unevaluatedProperties: false` 放行目标 `properties` 声明的键并拒绝未声明键；`#` 递归引用与 `#/...` JSON Pointer 行为不变；`$ref` sibling `maximum` 等继续生效。
- **版本与门禁**：MCP `1.20.0 → 1.21.0`；`run_doc_audit` 描述与处理器切 `.csiv/s48/doc_audit.py`；`agent/manifest.json` 升 `1.22.0 / S48`；交付测试 `32 → 33` 项（新增 `test_mcp_schema_anchor_and_local_ref_validation`），RAG 26 项、benchmark 5 项保持；负向证明 `80 → 84` 类（新增 `mcp_schema_anchor_ref`、`mcp_schema_anchor_ref_guard`、`mcp_schema_anchor_guard`、`mcp_schema_anchor_shape`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；`type union`/`null`/`_SCHEMA_TYPES` 等 S47 能力保持（`type must be a string or list of strings`、`type must be a non-empty list of valid JSON Schema types`、`type list must contain strings`、`unknown type: <name>`、`must be one of: string, null`）；CI `agent-delivery` 切 S48 审计，维持 **12 个 job 定义/13 个运行 job** 且 `format` 仅 clang-format。

## 3. TDD 与验证

- **RED**：新增 `test_mcp_schema_anchor_and_local_ref_validation` 在实现前运行失败：`AssertionError: 'invalid schema for arguments: $anchor must be a valid anchor name' not found in ''`，日志 `.csiv/s48/evidence/red-target.log`。
- **GREEN**：实现 `_ANCHOR_NAME_RE`、`_collect_anchor_matches`、`_resolve_local_ref` 锚点分支与 `$anchor` 校验后目标用例通过 `Ran 1 test OK`，日志 `.csiv/s48/evidence/green-target.log`。
- **实现要点**：`_resolve_local_ref` 对 `#`/`#/...`/`#name` 分流；`#name` 先按 `_ANCHOR_NAME_RE` 校验文法，再遍历 schema 位置收集匹配项，0 项报 unresolved、多项报 duplicate；`$anchor` 形状校验插入 `$ref` 之后；`duplicate schema anchor: ` 加入 `_is_schema_error` 前缀列表；`_collect_evaluated` 复用 `_resolve_local_ref` 自动支持锚点目标。
- **负向证明**：84 类，新增四类覆盖锚点解析与标签、缺失/重复/循环/非法片段与数据值诱饵、`$anchor` 形状与嵌套标签及顺序、锚点目标求值注记与 sibling 校验。

## 4. 文档与 Agent 资产同步

新增本报告与 `.csiv/s48/规格卡.md`、`任务卡.md`、`验证矩阵.md`、`执行报告.md`；同步 `docs/design-development-process-overview.md`（§4.50 S48）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、`agent/knowledge/03-build-test-and-ci.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`、`.github/workflows/ci.yml` 与 `agent/manifest.json`。

## 5. 本地全链

- 交付测试 **33/33 OK**、RAG 测试 **26/26 OK**、benchmark 测试 **5/5 OK**。
- 负向证明 **84/84 PASS**，`NEGATIVE_PROOF_OVERALL=0`。
- RAG 索引：`RAG INDEX CHECK OK`（实时统计由 `agent/rag/rag.py check` 输出与 `.csiv/s48/执行报告.md` 记录）。
- RAG 评测：`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`，阈值 0.90/0.55/0.65 通过；`RAG EVAL SUMMARY BUILT/CHECK OK`；`embedding enabled=false active=false backend=none`。
- 文档审计：`S48 DOC AUDIT OK`。
- benchmark 汇总：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- 本地 Git Bash `.csiv/s48/verify.sh`：`VERIFY_S48_OVERALL=0`；C++ 基线由远程 CI `build-and-test` 复核。

## 6. CSIV 与远程 CI

- 过程问题、复盘、度量（缺项 `insufficient-data`/`H=null`/rc=3 不填 0）、自我迭代提案、设计过程七阶段与 state 留痕见 `.csiv/s48/执行报告.md` 与 `.csiv/` 台账。
- S48 不新增上游发现；S46 上游发现 `SAI-1`（`walkzzz/spatial-ai#1`）已关闭。
- 两绿与最终 HEAD 证据见 `.csiv/s48/evidence/ci-two-green.json` 与 `.csiv/s48/执行报告.md` §6。
