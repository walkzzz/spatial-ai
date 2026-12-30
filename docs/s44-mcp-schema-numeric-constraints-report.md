# S44 — MCP 工具 Schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 与 `minimum`/`maximum` 形状加固

> 本报告覆盖 MCP 工具 schema 数值约束 `exclusiveMinimum`、`exclusiveMaximum`、`multipleOf`，以及既有 `minimum`/`maximum` 的有限数值形状校验与固定首错顺序（S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION）。

- 任务编号：`S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION`
- 日期：2026-12-30
- 基线：S43 收口 `2912080`（[S43 报告](s43-mcp-schema-min-max-properties-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 数值校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S43 已补齐对象属性数量上下界，但数值约束仅有 `minimum`/`maximum` 且缺少 schema 形状校验：畸形上下界在数值比较时可能抛异常，`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 则被忽略。本 Sprint 在 `_validate_value_against_schema` 数值分支补齐三个关键字，并对 `minimum`/`maximum` 做有限数值形状校验；不实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。

## 2. 实现摘要

### 2.1 形状加固与数值适用域

- 五个数值关键字（`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`）仅对 JSON 数值（`int`/`float` 且排除 `bool`）生效；非数值值忽略全部数值关键字及其畸形值。
- `minimum`/`maximum` 必须为有限数值（排除 `bool`、`NaN`、`Inf`），否则报 `invalid schema for <label>: minimum must be a number` / `maximum must be a number`。

### 2.2 `exclusiveMinimum`/`exclusiveMaximum`

- 必须为有限数值（排除 `bool`、`NaN`、`Inf`），否则报 `invalid schema for <label>: exclusiveMinimum must be a number` / `exclusiveMaximum must be a number`。
- `value <= exclusiveMinimum` 报 `<label> must be > {exclusiveMinimum}`；`value >= exclusiveMaximum` 报 `<label> must be < {exclusiveMaximum}`；严格不等放行。
- 不新增 `minimum >= maximum` 或 `exclusiveMinimum >= exclusiveMaximum` 等跨关键字 schema 错误（与既有 `minItems`/`maxItems`、`minProperties`/`maxProperties` 口径一致）。

### 2.3 `multipleOf`

- 必须为有限数值、排除 `bool` 且严格大于 0，否则报 `invalid schema for <label>: multipleOf must be a positive number`。
- 违约报 `<label> must be a multiple of {multipleOf}`；判定使用 `quotient = value / multipleOf` 与最近整数 `math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9)`；0 与负整倍数放行；超大整数除法溢出时回落到整数取模判定。

### 2.4 结构与值校验顺序

- 对数值值先按固定顺序校验五个关键字形状：`minimum` → `maximum` → `exclusiveMinimum` → `exclusiveMaximum` → `multipleOf`；任一结构畸形立即返回其 `invalid schema for <label>: ...` 错误，先于任何值违约。
- 形状合法后按固定顺序做值校验并返回首错：`minimum` → `maximum` → `exclusiveMinimum` → `exclusiveMaximum` → `multipleOf`。
- `type` 错误先于数值关键字；子 schema 错误透传；其余组合/对象/数组/字符串/枚举关键字行为不变。

### 2.5 兼容性

- 既有工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变；不改变现有生产工具 `inputSchema`。
- 未实现 `const`、远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`；未改变 `enum` 行为。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.16.0 → **1.17.0**；`run_doc_audit` 描述与执行路径统一切至 `.csiv/s44/doc_audit.py`。
- `agent/manifest.json`：1.17.0/S43 → **1.18.0 / S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION**，`mcp.server_version=1.17.0`，`validation.doc_audit="python .csiv/s44/doc_audit.py"`。
- 交付测试：28 → **29 项**（新增 `test_mcp_schema_numeric_constraints_validation`）；RAG **26 项**、benchmark **5 项**保持。
- 负向证明：64 → **68 类**（新增 `mcp_schema_numeric_bounds`、`mcp_schema_numeric_bounds_guard`、`mcp_schema_multiple_of`、`mcp_schema_multiple_of_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S44 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.46、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：新测试首次单独运行失败：`AssertionError: 'arguments must be > 1' not found in ''`（`exclusiveMinimum` 尚未实现），日志 `.csiv/s44/evidence/red-target.log`。
- **GREEN 目标测试**：实现后单独运行 `test_mcp_schema_numeric_constraints_validation` 通过（`.csiv/s44/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **29/29**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769`（S44 文档进入语料后的默认 BM25 实测基线，阈值 0.90/0.55/0.65 通过且 `passed=true`；未改检索算法、评测集与阈值）；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=69 chunks=1449 vocabulary=23252`；
  - `embedding enabled=false active=false backend=none`；
  - 负向证明 **68/68** `NEGATIVE_PROOF_OVERALL=0`；
  - `S44 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **本地全链（Git Bash）**：`.csiv/s44/verify.sh` → `VERIFY_S44_OVERALL=0`（C++ 基线未在本地重跑，由远程 CI `build-and-test` 复核）。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s44/evidence/ci-two-green.json` 与 `.csiv/s44/执行报告.md`。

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
python .csiv/s44/negative_proof.py
python .csiv/s44/doc_audit.py
bash .csiv/s44/verify.sh
```