# S40 — MCP 工具 Schema `dependentRequired`、`propertyNames` 与 `contains` 校验

> 本报告覆盖 MCP 工具 schema 对象依赖 `dependentRequired`、属性名 `propertyNames` 与数组至少一项匹配 `contains` 校验（S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION）。

- 任务编号：`S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION`
- 日期：2026-12-30
- 基线：S39 收口 `16c4c65`（[S39 报告](s39-mcp-schema-additional-items-properties-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S39 已补齐元组 `additionalItems` 与对象 `additionalProperties` schema 对象，但明确留下 `dependentRequired`、`propertyNames`、`contains` 三个本地关键字缺口：对象属性依赖无法声明、键名无法约束、数组只能约束每个元素而不能要求至少一个元素匹配。本 Sprint 在 `_validate_value_against_schema` 中补齐这三类关键字，并保持远程 `$ref`、`minContains`/`maxContains`、`dependentSchemas` 为非目标。

## 2. 实现摘要

### 2.1 对象 `dependentRequired`

- `dependentRequired` 必须为对象，否则报 `invalid schema for <label>: dependentRequired must be an object`；每个值必须为字符串列表（空列表合法），否则报 `invalid schema for <label>: dependentRequired values must be lists of strings`。
- 对象值包含触发键时，声明依赖中任一缺失即报 `missing dependent required argument: <dependency>`；触发键不存在时不检查；按排序后的触发键顺序确定性返回首错。
- 仅含 `dependentRequired` 的 schema 对对象值生效；非对象值忽略该关键字。

### 2.2 对象 `propertyNames`

- `propertyNames` 必须为 schema 对象，否则报 `invalid schema for <label>: propertyNames must be a schema object`。
- 对对象值每个键名按字符串值使用该 schema 校验，错误标签为 `property name '<key>'`（如 `property name 'Bad Key' must match pattern: ^[a-z_]+$`）；子 schema 的结构/引用错误原样返回。
- 与 `properties`/`patternProperties`/`additionalProperties` 独立，对已声明与未声明键同样生效；仅含 `propertyNames` 的 schema 对对象值生效。

### 2.3 数组 `contains`

- `contains` 必须为 schema 对象，否则报 `invalid schema for <label>: contains must be a schema object`。
- 数组至少有一个元素通过 `contains` schema 校验时通过；否则报 `<label> must contain at least one matching item`（空数组同样失败）；子 schema 的结构/引用错误透传为 schema 错误，不伪装成匹配失败。
- 仅含 `contains` 的 schema 对数组值生效；非数组值忽略该关键字。

### 2.4 兼容性

- 既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型/字符串/数值/枚举、数组 `items`/`additionalItems`/`minItems`/`maxItems`/`uniqueItems`、对象 `properties`/`required`/`patternProperties`/`additionalProperties` 行为与错误文案不变；多错误返回首错。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.12.0 → **1.13.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s40/doc_audit.py`。
- `agent/manifest.json`：1.13.0/S39 → **1.14.0 / S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION**，`mcp.server_version=1.13.0`，`validation.doc_audit="python .csiv/s40/doc_audit.py"`。
- 交付测试：24 → **25 项**（新增 `test_mcp_schema_dependent_required_property_names_contains`）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：44 → **50 类**（新增 `mcp_schema_dependent_required`、`mcp_schema_dependent_required_guard`、`mcp_schema_property_names`、`mcp_schema_property_names_guard`、`mcp_schema_contains`、`mcp_schema_contains_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S40 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.42、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：`python agent/tests/test_agent_delivery.py -v` → `Ran 25 tests`、`FAILED (failures=2)`（新测试因 `dependentRequired` 未触发 `missing dependent required argument: billing` 失败，另旧审计计数待同步）；日志 `.csiv/s40/evidence/red-delivery.log`。
- **GREEN 目标测试**：`test_mcp_schema_dependent_required_property_names_contains` 单独运行通过（`.csiv/s40/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **25/25**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`（S40 文档进入语料后的默认 BM25 实测基线，阈值 0.90/0.55/0.65 仍通过且 `passed=true`；未改检索算法、评测集与阈值，如实披露）； 
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=65 chunks=1344 vocabulary=22908`；
  - `embedding enabled=false active=false backend=none`；
  - 负向证明 **50/50** `NEGATIVE_PROOF_OVERALL=0`；
  - `S40 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **本地全链（Git Bash）**：`.csiv/s40/verify.sh` → `VERIFY_S40_OVERALL=0`（本机 `wsl.exe -l -v` 返回无已安装发行版，故改用 Git Bash 便携执行；C++ 基线未在本地重跑，由远程 CI `build-and-test` 复核）。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s40/evidence/ci-two-green.json` 与 `.csiv/s40/执行报告.md`。

## 5. 复现命令

```bash
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python agent/rag/rag.py build
python agent/rag/rag.py check
python agent/rag/rag.py eval
python agent/rag/eval_summary.py build
python agent/rag/eval_summary.py check
python agent/tests/test_benchmark_summary.py -v
python agent/benchmark_summary.py check
python .csiv/s40/negative_proof.py
python .csiv/s40/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s40/verify.sh
```
