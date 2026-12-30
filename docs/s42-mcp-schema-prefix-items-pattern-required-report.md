# S42 — MCP 工具 Schema `prefixItems` 与 `patternRequired` 校验

> 本报告覆盖 MCP 工具 schema 数组前导位置 `prefixItems` 与对象键模式 `patternRequired` 校验（S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION）。

- 任务编号：`S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION`
- 日期：2026-12-30
- 基线：S41 收口 `41f2ac8`（[S41 报告](s41-mcp-schema-dependent-schemas-min-max-contains-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S41 已补齐对象 `dependentSchemas` 与数组 `contains` 计数边界 `minContains`/`maxContains`，但仍留下两个本地关键字缺口：数组前导元素无法按位置声明 schema（`prefixItems`），对象键名无法按正则声明“至少一个键匹配”的覆盖约束（`patternRequired`）。本 Sprint 在 `_validate_value_against_schema` 中补齐这两个关键字，并保持远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef` 为非目标。

## 2. 实现摘要

### 2.1 数组 `prefixItems`

- 仅对数组值生效；非数组值忽略该关键字及其畸形值。
- `prefixItems` 必须为非空列表，且每项为 schema 对象（dict），否则报 `invalid schema for <label>: prefixItems must be a non-empty list of schema objects` / `invalid schema for <label>: prefixItems must contain schema objects`。
- 按位置校验数组前 `min(len(value), len(prefixItems))` 个元素，错误标签为 `<label>[i]`，首错返回；元素子 schema 的结构/引用错误原样透传。
- 同时声明 `prefixItems` 与 schema 对象 `items` 时，`items` 仅作用于 `prefixItems` 长度之后的额外元素（2020-12 语义），标签仍为 `<label>[i]`；同时声明 `prefixItems` 与元组列表 `items` 时报 `invalid schema for <label>: prefixItems cannot be combined with tuple items`。
- 未声明 `prefixItems` 时保持既有 `items` 语义（单一 schema 校验全部元素，元组 `items` 按位置 + `additionalItems`）；`prefixItems` 存在且无 `items` 时额外元素放行，旧 `additionalItems` 不作用于该尾部。

### 2.2 对象 `patternRequired`

- 仅对对象值生效；非对象值忽略该关键字及其畸形值。
- `patternRequired` 必须为非空列表，所有元素为字符串且可 `re.compile`，否则分别报 `invalid schema for <label>: patternRequired must be a non-empty list of regex strings`、`patternRequired values must be regex strings`、`patternRequired pattern must be a valid regex`。
- 按声明顺序对每个模式要求对象至少有一个键满足 `re.search(pattern, key)`；任一模式无匹配键时报 `<label> must contain a property matching pattern: <pattern>`，按声明顺序返回首个未满足模式。
- 既有对象关键字（`properties`/`patternProperties`/`additionalProperties`/`dependentRequired`/`dependentSchemas`/`propertyNames`/`required`）的错误文案与顺序不变；结构畸形校验先于值错误，`patternRequired` 缺失模式检查放在既有逐键校验之后（属性值错误优先返回）。

### 2.3 兼容性

- 既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型/字符串/数值/枚举、数组 `items`/`additionalItems`/`minItems`/`maxItems`/`uniqueItems`/`contains`/`minContains`/`maxContains`、对象 `properties`/`required`/`dependentRequired`/`dependentSchemas`/`propertyNames`/`patternProperties`/`additionalProperties` 行为与错误文案不变；多错误返回首错。
- 不实现远程 `$ref`、`unevaluatedItems`/`unevaluatedProperties`、`$dynamicRef`。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.14.0 → **1.15.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s42/doc_audit.py`。
- `agent/manifest.json`：1.15.0/S41 → **1.16.0 / S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION**，`mcp.server_version=1.15.0`，`validation.doc_audit="python .csiv/s42/doc_audit.py"`。
- 交付测试：26 → **27 项**（新增 `test_mcp_schema_prefix_items_and_pattern_required`）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：56 → **60 类**（新增 `mcp_schema_prefix_items`、`mcp_schema_prefix_items_guard`、`mcp_schema_pattern_required`、`mcp_schema_pattern_required_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S42 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.44、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：新测试首次单独运行失败：`AssertionError: 'arguments[0] must be string' not found in ''`（`prefixItems` 尚未实现），日志 `.csiv/s42/evidence/red-target.log`。
- **GREEN 目标测试**：实现后单独运行 `test_mcp_schema_prefix_items_and_pattern_required` 通过（`.csiv/s42/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **27/27**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`（S42 文档进入语料后的默认 BM25 实测基线，阈值 0.90/0.55/0.65 通过且 `passed=true`；未改检索算法、评测集与阈值）；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=67 chunks=1395 vocabulary=23096`；
  - `embedding enabled=false active=false backend=none`；
  - 负向证明 **60/60** `NEGATIVE_PROOF_OVERALL=0`；
  - `S42 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **本地全链（Git Bash）**：`.csiv/s42/verify.sh` → `VERIFY_S42_OVERALL=0`（C++ 基线未在本地重跑，由远程 CI `build-and-test` 复核）。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s42/evidence/ci-two-green.json` 与 `.csiv/s42/执行报告.md`。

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
python .csiv/s42/negative_proof.py
python .csiv/s42/doc_audit.py
bash .csiv/s42/verify.sh
```