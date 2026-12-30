# S51 设计/交付报告 — MCP 工具 Schema 字符串约束关键字形状校验

- 任务编号：`S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION`
- 基线：S50 收口 `e68923c`
- 版本：MCP `1.24.0`、manifest `1.25.0/S51`
- 范围：仅 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s51/**`、`.github/workflows/ci.yml`、Agent KB/Skills/README/Rules、根文档与设计过程概要；不改 C++ 源码/版本/默认 RAG/既有工具资源提示词。

## 1. 需求与实现

- 为 MCP `inputSchema` 校验器补齐字符串长度上下界与正则关键字的 schema-wide 形状校验（关键字名：`minLength`、`maxLength`、`pattern`）。
- 长度关键字必须为非负整数（拒绝 bool、负数、浮点、字符串、None、列表、对象），否则报 `invalid schema for <label>: minLength must be a non-negative integer` 或对应上界文案。
- 正则关键字必须为字符串，否则报 `invalid schema for <label>: pattern must be a string`；字符串必须可编译为正则，否则报 `invalid schema for <label>: pattern must be a valid regex`，不抛出未捕获异常。
- 固定顺序：形状校验位于 `format` 形状/未知格式校验之后、`allOf` 之前，按长度下界→长度上界→正则关键字排列；`$ref`/`$anchor`/`$defs`/元数据/`default`/`format` 既有优先级不变；值校验保持长度下界→长度上界→正则关键字→`format`，非字符串实例不应用值校验。
- 使用标准库 `re`，零第三方依赖、无网络。

## 2. 测试与负向证明

- 交付测试新增 `test_mcp_schema_string_keyword_shape_validation`，覆盖非法形状、嵌套标签、schema-wide（非字符串实例）、合法边界、值校验不变、固定顺序与既有优先级；交付测试 36 项、RAG 26 项、benchmark 5 项。
- 负向证明扩至 96 类，新增 `mcp_schema_string_keyword_shapes`、`mcp_schema_string_keyword_shapes_guard`、`mcp_schema_string_keyword_patterns`、`mcp_schema_string_keyword_values_guard`；`python .csiv/s51/negative_proof.py` 输出 `NEGATIVE_PROOF_OVERALL=0`。
- `run_doc_audit` 指向 `.csiv/s51/doc_audit.py`；doc_audit 通过输出 `S51 DOC AUDIT OK`；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。

## 3. RAG 与验收

- RAG 统计与评测随 S51 文档更新后刷新：`RAG INDEX CHECK OK index=agent/rag/index.json sources=76 chunks=1590 vocabulary=23904`；`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`；`RAG EVAL SUMMARY CHECK OK`；默认 embedding `none`。
- 交付证据见 `.csiv/s51/执行报告.md` 与 `.csiv/s51/evidence/`。
