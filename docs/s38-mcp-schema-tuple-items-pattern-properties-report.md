# S38 — MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验

> 本报告覆盖 MCP 工具 schema 元组 `items` 与 `patternProperties` 校验（S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION）。

- 任务编号：`S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`
- 日期：2026-12-30
- 基线：S37 收口 `b8f2983`（[S37 报告](s37-mcp-schema-conditional-negation-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S31–S37 已将 MCP 工具参数校验收敛到 `inputSchema` 单一事实源，并支持本地 `$ref`、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、对象/数组/字符串/数值/枚举约束；但 `items` 仅支持单一 schema 对象，对象仅支持固定 `properties`，尚不支持按位置校验的元组 `items` 与按属性名正则匹配的 `patternProperties`。本 Sprint 在 `_validate_value_against_schema` 中补齐这两类关键字，并明确不实现 `additionalItems`、远程 `$ref`、`dependentRequired` 与 `additionalProperties` schema 对象扩展。

## 2. 实现摘要

### 2.1 数组元组 `items`

- `items` 为 schema 对象时保持 S36 语义：数组每个元素按同一子 schema 校验，label 为 `<label>[i]`。
- `items` 为列表时启用元组校验：列表必须非空且每个元素都是 schema 对象。
  - 空列表：`invalid schema for <label>: items tuple must be a non-empty list of schema objects`。
  - 含非对象元素：`invalid schema for <label>: items tuple must contain schema objects`。
  - 非对象且非列表的非法值保持既有错误文案：`invalid schema for <label>: items must be a schema object`。
- 对数组值，索引 `i < len(tuple)` 的元素用 `tuple[i]` 校验，label 为 `<label>[i]`；超过元组长度的元素不由元组 `items` 约束（`additionalItems` 不在本 Sprint 范围）。
- 元组子 schema 内的 schema 结构/引用错误原样返回，不转换为值不匹配。

### 2.2 对象 `patternProperties`

- `patternProperties` 存在时必须为对象；否则 `invalid schema for <label>: patternProperties must be an object`。
- 每个键必须是合法正则表达式，编译失败返回 `invalid schema for <label>: patternProperties pattern must be a valid regex`，不抛出 `re.error`。
- 每个值必须是 schema 对象，否则 `invalid schema for <label>: patternProperties values must be schema objects`。
- 对对象值的每个属性键：若键在 `properties` 中，先按 `properties[key]` 校验；对所有与键 `re.search` 匹配的 `patternProperties` 模式，按声明顺序逐一按对应子 schema 校验；`properties` 与 `patternProperties` 同时适用，错误 label 均为属性键 `<key>`。
- 若键既不在 `properties` 也不匹配任何 `patternProperties`，且 `additionalProperties` 为 `False`，返回 `unknown argument: <key>`；匹配任一 `patternProperties` 的键不再被判为未知。`additionalProperties` 仍保持既有布尔语义，不扩展为 schema 对象。
- 模式子 schema 内的 schema 结构/引用错误原样返回；非对象值按既有对象关键字规则忽略。

### 2.3 兼容性

- 元组 `items` 与 `patternProperties` 与既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型、对象、字符串、数值、枚举、数组关键字可同时出现，任一失败返回首错；既有错误文案与行为不变。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.10.0 → **1.11.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s38/doc_audit.py`，旧 S37 审计路径从描述与执行路径移除。
- `agent/manifest.json`：1.11.0/S37 → **1.12.0 / S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION**，`mcp.server_version=1.11.0`，`validation.doc_audit="python .csiv/s38/doc_audit.py"`。
- 交付测试：22 → **23 项**（新增 `test_mcp_schema_tuple_items_and_pattern_properties`，覆盖元组正反例、元组畸形与远程引用透传、`patternProperties` 正反例/叠加/未知键/非法正则/非法值/远程引用透传）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：36 → **40 类**（新增 `mcp_schema_tuple_items`、`mcp_schema_tuple_shape`、`mcp_schema_pattern_properties`、`mcp_schema_pattern_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S38 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.40、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：`python agent/tests/test_agent_delivery.py -v` → `Ran 23 tests`、`FAILED (failures=9)`（新测试因尚无元组 `items`/`patternProperties` 校验失败，版本/审计路径断言亦失败）；日志 `.csiv/s38/evidence/red-delivery.log`。
- **GREEN 目标测试**：`test_mcp_schema_tuple_items_and_pattern_properties` 单独运行通过（`.csiv/s38/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **23/23**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=22650`；
  - `embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15`；
  - 负向证明 **40/40** `NEGATIVE_PROOF_OVERALL=0`；
  - `S38 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **WSL 全链**：`.csiv/s38/verify.sh` → `VERIFY_S38_OVERALL=0`；C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`ctest 1/1` 保持。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s38/evidence/ci-two-green.json` 与 `.csiv/s38/执行报告.md`。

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
python .csiv/s38/negative_proof.py
python .csiv/s38/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s38/verify.sh
```