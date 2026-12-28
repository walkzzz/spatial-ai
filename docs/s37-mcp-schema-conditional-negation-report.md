# S37 — MCP 工具 Schema `not` 与 `if/then/else` 条件约束校验

> 本报告覆盖 MCP 工具 schema `not` 否定与 `if/then/else` 条件分支校验（S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION）。

- 任务编号：`S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION`
- 日期：2026-12-28
- 基线：S36 收口 `969cf68`（[S36 报告](s36-mcp-schema-oneof-array-report.md)）
- 范围：仅扩展本地 MCP 工具 `inputSchema` 校验器与 Agent 交付门禁；不改 C++ 源码、工具/资源/提示词数量、RAG 算法/评测集/阈值、项目版本号，`ISpatialIndex` 维持 L2。

## 1. 背景与目标

S31–S36 已将 MCP 工具参数校验收敛到 `inputSchema` 单一事实源，并支持本地 `$ref`、`allOf`、`anyOf`、`oneOf`、对象/数组/字符串/数值/枚举约束；尚不支持 JSON Schema 的 `not` 否定与 `if`/`then`/`else` 条件分支。本 Sprint 在 `_validate_value_against_schema` 中补齐 `not` 与 `if`/`then`/`else`，并明确本地安全/契约边界：不实现远程 `$ref`、元组 `items`、`patternProperties` 等关键字，不改变任何生产工具契约。

## 2. 实现摘要

### 2.1 `not` 否定关键字

- 关键字形状：`not` 必须为 schema 对象（`dict`），否则返回 `invalid schema for <label>: not must be a schema object`。
- 校验语义：对当前值递归执行 `not` 子 schema；若子 schema 通过（无错误），返回 `<label> must not match the not schema`；若子 schema 仅因值不匹配而失败，则 `not` 通过。
- 错误边界：子 schema 若返回 schema 结构/引用错误（`invalid schema for `、`unsupported schema reference: `、`unresolved schema reference: `、`schema reference cycle: ` 前缀），原样透传，避免内嵌远程 `$ref` 或畸形 schema 被当作「未命中」静默放行。

### 2.2 `if` / `then` / `else` 条件分支

- 关键字形状：`if`、`then`、`else` 存在时均必须为 schema 对象，否则分别返回 `invalid schema for <label>: if must be a schema object`、`...: then must be a schema object`、`...: else must be a schema object`。
- 语义：以 `if` 子 schema 校验当前值；命中时存在 `then` 则执行 `then`，未命中时存在 `else` 则执行 `else`；缺失对应分支视为恒通过；分支错误直接返回子校验错误（如 `count must be >= 10`、`missing required argument: note`），保留具体字段定位。
- 无 `if` 时：`then`/`else` 完成形状检查后被忽略（合法形状不产生约束）。
- 条件求值：条件子 schema 的 schema 结构/引用错误同样原样透传，其余值不匹配视为条件未命中。

### 2.3 兼容性

- `not` 与 `if`/`then`/`else` 与既有 `$ref`（仅本地）、`allOf`、`anyOf`、`oneOf`、类型、对象、字符串、数值、枚举、数组关键字可同时出现，任一失败返回首错；既有错误文案与行为不变。
- 保留 `not`/`if`/`then`/`else` **不改变现有生产工具 `inputSchema`**，工具 13 / 资源模式 11 / 资源条目 18 / 提示词 2 保持不变。

## 3. 版本、清单与门禁变更

- MCP `SERVER_VERSION`：1.9.0 → **1.10.0**；`run_doc_audit` 工具描述与执行路径统一切至 `.csiv/s37/doc_audit.py`，旧 S36 审计路径从描述与执行路径移除。
- `agent/manifest.json`：1.10.0/S36 → **1.11.0 / S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION**，`mcp.server_version=1.10.0`，`validation.doc_audit="python .csiv/s37/doc_audit.py"`。
- 交付测试：21 → **22 项**（新增 `test_mcp_schema_not_and_conditional_validation`，覆盖 `not`、`if`/`then`、`if`/`else`、分支/关键字畸形、本地与远程 `$ref` 边界）；RAG 测试 **26 项**、benchmark 测试 **5 项**保持。
- 负向证明：32 → **36 类**（新增 `mcp_schema_not`、`mcp_schema_if_then`、`mcp_schema_if_else`、`mcp_schema_conditional_guard`），全部点名 `NEGATIVE_PROOF_OVERALL=0`。
- CI：`agent-delivery` 独立作业切换至 S37 文档审计，CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告、overview §4.39、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引与评测摘要。

## 4. 验证结果

- **RED（先测后实现）**：`python agent/tests/test_agent_delivery.py -v` → `Ran 22 tests`、`FAILED (failures=8)`（新测试因尚无 `not`/`if`/`then`/`else` 校验失败，版本/审计路径断言亦失败）；日志 `.csiv/s37/evidence/red-delivery.log`。
- **GREEN 目标测试**：`test_mcp_schema_not_and_conditional_validation` 单独运行通过（`.csiv/s37/evidence/green-target.log`）。
- **本地全链（Windows）**：
  - 交付测试 **22/22**、RAG 测试 **26/26**、benchmark 测试 **5/5**；
  - `RAG EVAL SUMMARY BUILT/CHECK OK`，`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`；
  - `RAG INDEX CHECK OK index=agent/rag/index.json sources=62 chunks=1264 vocabulary=22480`；
  - `embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15`；
  - 负向证明 **36/36** `NEGATIVE_PROOF_OVERALL=0`；
  - `S37 DOC AUDIT OK checks=464 jobs=12 runtime_jobs=13`；
  - `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **WSL 全链**：`.csiv/s37/verify.sh` → `VERIFY_S37_OVERALL=0`；C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`ctest 1/1` 保持。
- **远程 CI**：连续两次全绿（13/13 jobs），最终 HEAD run 通过；证据见 `.csiv/s37/evidence/ci-two-green.json` 与 `.csiv/s37/执行报告.md`。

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
python .csiv/s37/negative_proof.py
python .csiv/s37/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s37/verify.sh
```
