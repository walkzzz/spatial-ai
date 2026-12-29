# S39 — MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验

> 本报告覆盖 MCP 工具 schema 元组尾部 `additionalItems` 与对象未匹配键 `additionalProperties` 校验（S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION）。

- 任务编号：`S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`
- 日期：2026-12-30
- 基线：S38 收口 `cacb26b`（[S38 报告](s38-mcp-schema-tuple-items-pattern-properties-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S38 已补齐元组 `items` 与 `patternProperties`，但明确留下 `additionalItems` 与 `additionalProperties` schema 对象扩展两个相邻缺口：元组尾部元素只能无条件放行，对象未匹配 `properties`/`patternProperties` 的键只能被 `false` 判未知或无条件放行，无法声明尾部/未知键的校验规则。本 Sprint 在 `_validate_value_against_schema` 中补齐这两类关键字，并保持 `dependentRequired`、`propertyNames`、`contains`、远程 `$ref` 为非目标。

## 2. 实现摘要

### 2.1 元组 `items` 的 `additionalItems`

- 仅当 `items` 为元组列表时生效；`items` 为单一 schema 对象或缺失时，`additionalItems` 关键字整体忽略（即使值畸形也不报错），保持 S38 兼容。
- `additionalItems: true` 或缺省：元组长度之外的额外元素不受约束（保持 S38 行为）。
- `additionalItems: false`：数组元素个数大于元组长度时返回 `pair must not contain additional items`（label 为当前数组，如 `pair`）。
- `additionalItems` 为 schema 对象（`dict`）：对索引 `i >= len(tuple_items)` 的额外元素按该 schema 校验，label 为 `<label>[i]`；子 schema 的 schema 结构/引用错误原样返回。
- `additionalItems` 不是布尔且不是对象：`invalid schema for <label>: additionalItems must be a boolean or schema object`；在元组形状校验通过后、值校验前返回。
- 元组位置元素先按 `tuple[i]` 校验，再校验额外元素；既有空元组、非对象元素、标量 `items` 文案与优先级不变。

### 2.2 对象 `additionalProperties`

- `additionalProperties` 可为布尔或 schema 对象；其他类型返回 `invalid schema for <label>: additionalProperties must be a boolean or schema object`，在 `properties`/`patternProperties` 形状校验后、`required` 与值校验前返回。
- 对象值每个键仍先按 `properties[key]` 校验，再按所有 `re.search` 匹配的 `patternProperties` 声明顺序逐一校验；命中任一者的键不受 `additionalProperties` 约束。
- 未命中 `properties` 且不匹配任何 `patternProperties` 的键：
  - `additionalProperties: false`：返回 `unknown argument: <key>`（保持既有文案）；
  - `additionalProperties: true` 或缺省：放行；
  - `additionalProperties` 为 schema 对象：按该 schema 校验 `value[key]`，label 为 `<key>`；失败返回子校验错误；子 schema 的 schema 结构/引用错误原样返回。
- 仅含 `additionalProperties`（无 `type`/`properties`/`patternProperties`/`required`）的 schema 对对象值同样生效。

### 2.3 兼容性

- 既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、`not`、`if/then/else`、类型/字符串/数值/枚举、元组 `items`、`patternProperties` 等关键字行为与错误文案不变；多错误时返回首错。
- 不改变现有生产工具 `inputSchema`；工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.11.0 → **1.12.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s39/doc_audit.py`，旧 S38 审计路径从描述与执行路径移除。
- `agent/manifest.json`：1.12.0/S38 → **1.13.0 / S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION**，`mcp.server_version=1.12.0`，`validation.doc_audit="python .csiv/s39/doc_audit.py"`。
- 交付测试：23 → **24 项**（新增 `test_mcp_schema_additional_items_and_properties`，覆盖 `additionalItems` 布尔/schema/畸形/忽略/远程引用与 `additionalProperties` schema/畸形/仅该关键字/远程引用）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：40 → **44 类**（新增 `mcp_schema_additional_items`、`mcp_schema_additional_items_guard`、`mcp_schema_additional_properties`、`mcp_schema_additional_properties_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S39 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.41、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：`python agent/tests/test_agent_delivery.py -v` → `Ran 24 tests`、`FAILED (failures=2)`（新测试因 `additionalItems: false` 未拒绝额外元素失败，且旧审计计数 23 与 24 不一致）；日志 `.csiv/s39/evidence/red-delivery.log`。
- **GREEN 目标测试**：`test_mcp_schema_additional_items_and_properties` 单独运行通过（`.csiv/s39/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **24/24**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.6069 ndcg_at_k=0.6842`（S39 文档进入语料后默认 BM25 评测基线较 S38 的 1.0000/0.6319/0.7237 变为 0.9167/0.6069/0.6842，仍满足阈值 0.90/0.55/0.65 且 `passed=true`；未改检索算法、评测集与阈值，如实披露并重建索引与摘要）；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=64 chunks=1318 vocabulary=22771`；
  - `embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15`；
  - 负向证明 **44/44** `NEGATIVE_PROOF_OVERALL=0`；
  - `S39 DOC AUDIT OK`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **WSL 全链**：`.csiv/s39/verify.sh` → `VERIFY_S39_OVERALL=0`；C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`ctest 1/1` 保持。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s39/evidence/ci-two-green.json` 与 `.csiv/s39/执行报告.md`。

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
python .csiv/s39/negative_proof.py
python .csiv/s39/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s39/verify.sh
```