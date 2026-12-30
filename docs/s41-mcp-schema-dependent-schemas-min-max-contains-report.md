# S41 — MCP 工具 Schema `dependentSchemas`、`minContains` 与 `maxContains` 校验

> 本报告覆盖 MCP 工具 schema 对象条件子 schema `dependentSchemas` 与数组 `contains` 计数边界 `minContains`/`maxContains` 校验（S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION）。

- 任务编号：`S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION`
- 日期：2026-12-30
- 基线：S40 收口 `39ac8a8`（[S40 报告](s40-mcp-schema-dependent-required-property-names-contains-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S40 已补齐对象 `dependentRequired`/`propertyNames` 与数组 `contains`，但留下两个本地关键字缺口：对象的条件子 schema（`dependentSchemas`）无法声明，数组 `contains` 的匹配数量下界/上界（`minContains`/`maxContains`）无法约束。本 Sprint 在 `_validate_value_against_schema` 中补齐这三类关键字，并保持远程 `$ref`、`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`、`patternRequired` 为非目标。

## 2. 实现摘要

### 2.1 对象 `dependentSchemas`

- `dependentSchemas` 必须为对象，否则报 `invalid schema for <label>: dependentSchemas must be an object`；每个值必须为 schema 对象，否则报 `invalid schema for <label>: dependentSchemas values must be schema objects`。
- 对象值包含触发键时，按触发键排序对每个命中的子 schema 递归校验整个对象（标签保持原 `<label>`），首个错误立即返回；子 schema 的结构/引用错误透传为 schema 错误。
- 仅含 `dependentSchemas` 的 schema 对对象值生效；非对象值忽略该关键字。

### 2.2 数组 `minContains`/`maxContains`

- 仅在 schema 含 `contains` 且值为数组时生效；无 `contains` 时 `minContains`/`maxContains`（含畸形值）被忽略，非数组值忽略。
- 两者均须为非负整数且排除布尔，否则报 `invalid schema for <label>: minContains must be a non-negative integer` / `maxContains must be a non-negative integer`；两者同时出现且 `min > max` 时报 `invalid schema for <label>: minContains must not exceed maxContains`。
- 默认 `min=1`：匹配数少于 min 时，`min==1` 保持旧文案 `<label> must contain at least one matching item`，`min>1` 报 `<label> must contain at least {min} matching items`；匹配数超过 max 时报 `<label> must contain at most {max} matching items`。
- `minContains=0` 允许空数组与零匹配；`maxContains=0` 时任一匹配元素失败；元素校验返回 schema 错误时透传。

### 2.3 兼容性

- 既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型/字符串/数值/枚举、数组 `items`/`additionalItems`/`minItems`/`maxItems`/`uniqueItems`、对象 `properties`/`required`/`dependentRequired`/`propertyNames`/`patternProperties`/`additionalProperties` 行为与错误文案不变；多错误返回首错。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.13.0 → **1.14.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s41/doc_audit.py`。
- `agent/manifest.json`：1.14.0/S40 → **1.15.0 / S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION**，`mcp.server_version=1.14.0`，`validation.doc_audit="python .csiv/s41/doc_audit.py"`。
- 交付测试：25 → **26 项**（新增 `test_mcp_schema_dependent_schemas_min_max_contains`）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：50 → **56 类**（新增 `mcp_schema_dependent_schemas`、`mcp_schema_dependent_schemas_guard`、`mcp_schema_contains_min`、`mcp_schema_contains_min_guard`、`mcp_schema_contains_max`、`mcp_schema_contains_max_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S41 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.43、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：新测试首次单独运行失败：`AssertionError: 'missing required argument: billing' not found in ''`（`dependentSchemas` 尚未实现），日志 `.csiv/s41/evidence/red-target.log`。
- **GREEN 目标测试**：实现后单独运行 `test_mcp_schema_dependent_schemas_min_max_contains` 通过（`.csiv/s41/evidence/green-target.log`）；期间修正了该测试自身一处错误期望（`minContains=0,maxContains=0` 对 `[1]` 应为失败，改为不匹配元素 `["x"]` 验证通过），并在问题台账/复盘如实记录。
- **本地全链（Windows）**：
  - 交付测试 **26/26**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`（S41 文档进入语料后的默认 BM25 实测基线，阈值 0.90/0.55/0.65 通过且 `passed=true`；未改检索算法、评测集与阈值）；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=66 chunks=1369 vocabulary=23004`；
  - `embedding enabled=false active=false backend=none`；
  - 负向证明 **56/56** `NEGATIVE_PROOF_OVERALL=0`；
  - `S41 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **本地全链（Git Bash）**：`.csiv/s41/verify.sh` → `VERIFY_S41_OVERALL=0`（本机 `wsl.exe -l -v` 返回无已安装发行版，故改用 Git Bash 便携执行；C++ 基线未在本地重跑，由远程 CI `build-and-test` 复核）。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s41/evidence/ci-two-green.json` 与 `.csiv/s41/执行报告.md`。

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
python .csiv/s41/negative_proof.py
python .csiv/s41/doc_audit.py
bash .csiv/s41/verify.sh
```