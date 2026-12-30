# S43 — MCP 工具 Schema `minProperties` 与 `maxProperties` 校验

> 本报告覆盖 MCP 工具 schema 对象属性数量上下界 `minProperties` 与 `maxProperties` 校验（S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION）。

- 任务编号：`S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION`
- 日期：2026-12-30
- 基线：S42 收口 `d40f95d`（[S42 报告](s42-mcp-schema-prefix-items-pattern-required-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S42 已补齐数组前导位置 `prefixItems` 与对象键模式 `patternRequired`，但对象属性数量上下界仍缺失：无法声明“至少 N 个键”或“至多 N 个键”的本地 schema 约束。本 Sprint 在 `_validate_value_against_schema` 中补齐 `minProperties` 与 `maxProperties`，并保持远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef` 为非目标。

## 2. 实现摘要

### 2.1 对象 `minProperties`

- 仅对对象值生效；非对象值忽略该关键字及其畸形值。
- `minProperties` 必须为非负整数且排除布尔（`bool` 是 `int` 子类），否则报 `invalid schema for <label>: minProperties must be a non-negative integer`。
- `len(value) < minProperties` 时报 `<label> must have at least {minProperties} properties`（`minProperties=0` 时任意对象均通过）。
- 结构畸形校验先于任何值错误（包括 `required`、`dependentRequired` 与属性子 schema 错误）；值校验顺序保持 `required` 优先。

### 2.2 对象 `maxProperties`

- 仅对对象值生效；非对象值忽略该关键字及其畸形值。
- `maxProperties` 必须为非负整数且排除布尔，否则报 `invalid schema for <label>: maxProperties must be a non-negative integer`。
- `len(value) > maxProperties` 时报 `<label> must have at most {maxProperties} properties`（`maxProperties=0` 时仅空对象通过）。
- 与 `minProperties` 同时声明时分别做形状校验，不新增 `minProperties > maxProperties` 的 schema 错误（与 `minItems`/`maxItems` 口径一致）；值校验先 `minProperties` 后 `maxProperties`，返回首错；结构畸形先于值错误。

### 2.3 兼容性

- 既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型/字符串/数值/枚举、数组关键字（`items`/`prefixItems`/`additionalItems`/`minItems`/`maxItems`/`uniqueItems`/`contains`/`minContains`/`maxContains`）与对象关键字（`properties`/`required`/`dependentRequired`/`dependentSchemas`/`propertyNames`/`patternProperties`/`additionalProperties`/`patternRequired`）行为与错误文案不变；多错误返回首错。
- 不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.15.0 → **1.16.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s43/doc_audit.py`。
- `agent/manifest.json`：1.16.0/S42 → **1.17.0 / S43-MCP-SCHEMA-MIN-MAX-PROPERTIES-VALIDATION**，`mcp.server_version=1.16.0`，`validation.doc_audit="python .csiv/s43/doc_audit.py"`。
- 交付测试：27 → **28 项**（新增 `test_mcp_schema_min_max_properties`）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：60 → **64 类**（新增 `mcp_schema_min_properties`、`mcp_schema_min_properties_guard`、`mcp_schema_max_properties`、`mcp_schema_max_properties_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S43 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.45、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：新测试首次单独运行失败：`AssertionError: 'arguments must have at least 2 properties' not found in ''`（`minProperties` 尚未实现），日志 `.csiv/s43/evidence/red-target.log`。
- **GREEN 目标测试**：实现后单独运行 `test_mcp_schema_min_max_properties` 通过（`.csiv/s43/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **28/28**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`（S43 文档进入语料后的默认 BM25 实测基线，阈值 0.90/0.55/0.65 通过且 `passed=true`；未改检索算法、评测集与阈值）；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=68 chunks=1419 vocabulary=23141`；
  - `embedding enabled=false active=false backend=none`；
  - 负向证明 **64/64** `NEGATIVE_PROOF_OVERALL=0`；
  - `S43 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **本地全链（Git Bash）**：`.csiv/s43/verify.sh` → `VERIFY_S43_OVERALL=0`（C++ 基线未在本地重跑，由远程 CI `build-and-test` 复核）。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s43/evidence/ci-two-green.json` 与 `.csiv/s43/执行报告.md`。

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
python .csiv/s43/negative_proof.py
python .csiv/s43/doc_audit.py
bash .csiv/s43/verify.sh
```
