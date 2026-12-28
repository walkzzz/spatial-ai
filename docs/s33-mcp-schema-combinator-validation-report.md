# S33 — MCP 工具 Schema 组合关键字校验与描述漂移修复（`S33-MCP-SCHEMA-COMBINATOR-VALIDATION`）

- **日期**：2026-12-28
- **档位**：M
- **基线**：`1add8b0`（S32 收口，Agent MCP 1.6.0 / 交付测试 18 项 / RAG 测试 20 项 / 18 类负向证明）
- **范围**：仅 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s33/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。

## 1. 上游信号与问题

S32 已将 `tools/call` 的字符串参数收口到 `inputSchema` 的 `minLength`/`maxLength`/`pattern`，但校验器对 JSON Schema 组合关键字仍静默放行，且遗留一处描述漂移：

1. `_validate_tool_arguments` 忽略 `$ref`、`allOf`、`anyOf`：属性 schema 一旦使用定义复用或组合分支，长度/模式/类型约束会被跳过，外部/缺失/循环引用也不会被拒绝；
2. 当前校验器仅对 `expected == "string"` / `expected in {"integer","number"}` 应用长度/范围关键字，无 `type` 的组合子 schema（如 `{"minLength": 2}`）无法生效；
3. `run_doc_audit` 工具描述仍写 `.csiv/s31/doc_audit.py`，而处理器已指向 `.csiv/s32/doc_audit.py`，`tools/list` 暴露的契约与真实执行不一致。

## 2. 规格与设计（S33-R1..R5）

- **S33-R1**：支持同一 `inputSchema` 根内本地 `$ref`：`#`、`#/$defs/<name>`、`#/definitions/<name>` 与 JSON Pointer 数组下标，按 `~1`→`/`、`~0`→`~` 解码；`$ref` 先校验引用目标，再校验同级关键字；外部/非片段引用报 `unsupported schema reference: <ref>`，缺失指针报 `unresolved schema reference: <ref>`，循环引用报 `schema reference cycle: <ref>`。
- **S33-R2**：支持 `allOf` 数组，依次校验每个子 schema 并返回首个错误（保留具体字段错误文案，如 `value must be at least 2 characters`）；非数组报 `invalid schema for <key>: allOf must be a list`。
- **S33-R3**：支持 `anyOf` 非空数组，任一子 schema 通过即通过；全部失败报 `<key> must match at least one anyOf schema`；空或非数组报 `invalid schema for <key>: anyOf must be a non-empty list`。
- **S33-R4**：根级与属性级都支持 `$ref`/`allOf`/`anyOf`，对象校验继续执行 required/unknown/properties/additionalProperties；无显式 `type` 的字符串长度/模式与数值范围按值类型生效；现有 12 工具合法调用响应、既有错误 token 与顺序保持不变；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组 `items`/`minItems` 或新增嵌套对象约束。
- **S33-R5**：`run_doc_audit` 描述与处理器统一指向 `.csiv/s33/doc_audit.py`；`agent/mcp/server.py` 与 `agent/manifest.json` 升至 `1.7.0` / `S33-MCP-SCHEMA-COMBINATOR-VALIDATION`；交付测试 18→19 项，RAG 测试保持 20 项、benchmark 测试保持 5 项；`.csiv/s33/negative_proof.py` 由 18 类扩至 21 类（新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`）；CI `agent-delivery` 切到 `.csiv/s33/doc_audit.py`（12 个 job 定义 / 13 个运行 job 不变，`format` 仅 clang-format）；文档、Skills、Rules/KB、RAG 索引同步。

### 2.1 新增组合关键字契约

| 关键字 | 作用域 | 行为 | 失败文案 |
|---|---|---|---|
| `$ref` | 属性/根 schema（本地） | 解析 `#`、`#/$defs/...`、`#/definitions/...`、`~0`/`~1`、数组下标并校验引用目标，再校验同级关键字 | `unsupported schema reference: <ref>` / `unresolved schema reference: <ref>` / `schema reference cycle: <ref>` |
| `allOf` | 属性/根 schema | 依次校验全部子 schema，返回首错 | 子 schema 原错误；畸形时 `invalid schema for <key>: allOf must be a list` |
| `anyOf` | 属性/根 schema | 至少一个子 schema 通过 | `<key> must match at least one anyOf schema`；畸形时 `invalid schema for <key>: anyOf must be a non-empty list` |

## 3. TDD 过程

- **RED**：先在 `agent/tests/test_agent_delivery.py` 新增 `TestMcpServer.test_mcp_schema_combinator_validation`（共 19 项），断言本地 `$ref`（含链式/转义/根级）、`allOf`、`anyOf`、外部/缺失/循环引用、畸形组合关键字与 `run_doc_audit` 描述指 S33 且不含 S31；定向运行失败（`RED_RC=1`），失败点：旧校验器忽略 `$ref` 的 `maxLength` 同级约束，`"abcd"` 返回空错误而非 `name must be at most 3 characters`；证据 `.csiv/s33/evidence/red-agent.log`。
- **GREEN**：实现递归 `_validate_value_against_schema`、`_resolve_local_ref` 与 `_SchemaError` 后，定向运行 `Ran 1 test ... OK`（`GREEN_TARGETED_RC=0`）；证据 `.csiv/s33/evidence/green-agent-targeted.log`。
- **覆盖范围**：`test_mcp_schema_combinator_validation` 覆盖 `#/$defs` 引用、`a~1b` 转义、链式 `$ref`、同级 `maxLength`、根级 `$ref` 对象 required/unknown/minimum、`allOf` 三子约束及畸形、`anyOf` 字符串/整数分支/全部失败/空数组/非数组、外部/缺失/循环引用，以及 `run_doc_audit` 描述 `.csiv/s33/doc_audit.py` 与不含 `s31`。

## 4. 实现摘要

- `agent/mcp/server.py`：`SERVER_VERSION = "1.7.0"`；新增 `_SchemaError`、`_resolve_local_ref`、`_validate_value_against_schema`，`_validate_tool_arguments` 委托根 schema 递归校验；支持本地 `$ref`/`allOf`/`anyOf`，对象 required/unknown/additionalProperties 与既有字段错误保持；字符串长度/模式、数值范围按值类型生效；`run_doc_audit` 描述与路径切到 `.csiv/s33/doc_audit.py`。
- `agent/manifest.json`：版本/`server_version` 为 `1.7.0`，`task_id` 为 `S33-MCP-SCHEMA-COMBINATOR-VALIDATION`，`validation.doc_audit` 指向 `.csiv/s33/doc_audit.py`；12 工具 / 10 资源模式 / 2 提示词 / RAG 嵌入元数据保持不变。
- `agent/tests/test_agent_delivery.py`：交付测试 19 项；既有 S32 字符串约束与 S31 边界用例保持并同步 S33/1.7.0 与 `S33 DOC AUDIT OK`；新增组合关键字契约测试。
- `.csiv/s33/negative_proof.py`：21 类负向证明；新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`，全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
- `.csiv/s33/doc_audit.py`：S33 文档/清单/MCP 组合关键字/描述漂移/测试/21 类负向证明/Skills/Rules/KB/CI 审计，断言 12 个 job 定义与 13 个运行 job，并验证 `format` 仅执行 clang-format。
- `.github/workflows/ci.yml`：`agent-delivery` 作业切到 `.csiv/s33/doc_audit.py` 与 S33 步骤名；12 个 job 定义 / 13 个运行 job 保持不变。
- 文档与 Agent 资产：新增本报告，更新 `docs/design-development-process-overview.md`（§4.35）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、KB 03/05/06、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`，并重建 `agent/rag/index.json`。

## 5. 本地验证

| 检查 | 结果 |
|---|---|
| 交付测试（Windows/WSL） | 19 项通过 |
| RAG 测试（Windows/WSL） | 20 项通过 |
| benchmark 汇总测试（Windows/WSL） | 5 项通过 |
| 负向证明 | 21 类通过，`NEGATIVE_PROOF_OVERALL=0` |
| RAG 索引 | `RAG INDEX CHECK OK`，默认 `embedding enabled=false active=false backend=none` |
| 基准汇总 | `BENCHMARK SUMMARY CHECK OK suites=4 sources=4` |
| S33 文档审计 | `S33 DOC AUDIT OK checks=297 jobs=12 runtime_jobs=13` |
| C++ 基线 | `spatialai_tests 159 test(s), 0 failure(s)` |
| WSL 全链 | `VERIFY_S33_OVERALL=0` |

## 6. CI 与收口

- **CI 结构**：12 个 job 定义 / 13 个运行 job；`agent-delivery` 执行 RAG build/check、`embedding-info`、benchmark check、交付 19 项、benchmark 5 项、RAG 20 项与 `.csiv/s33/doc_audit.py`；`format` 仅 clang-format。
- **两绿证据**：见 `.csiv/s33/evidence/ci-two-green.json` 与 `.csiv/s33/执行报告.md` §6（收口时回填 run id）。
- **设计过程与复盘**：`.csiv/设计过程.jsonl` 含 S33 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 记录与 VERIFY addendum；`.csiv/复盘报告-S33-MCP-SCHEMA-COMBINATOR-VALIDATION-*.md` 记录本轮问题与沉淀；度量按 `insufficient-data` 口径，不填 0、不估造。
- **结论**：S33 在保持现有 12 工具合法行为、资源/提示词数量、默认检索行为与 C++ 基线不变的前提下，为 MCP 入参校验补齐本地 `$ref`/`allOf`/`anyOf` 组合关键字与安全引用边界，并修复 `run_doc_audit` 描述漂移，以交付测试 19 项、RAG 测试 20 项与 21 类负向证明钉住。