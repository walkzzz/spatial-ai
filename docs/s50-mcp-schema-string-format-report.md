# S50 设计/交付报告 — MCP 工具 Schema 字符串 format 形状与格式校验

- 任务编号：`S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION`
- 基线：S49 收口 `fb26983`
- 版本：MCP `1.23.0`、manifest `1.24.0/S50`
- 范围：仅 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s50/**`、`.github/workflows/ci.yml`、Agent KB/Skills/README/Rules、根文档与设计过程概要；不改 C++ 源码/版本/默认 RAG/既有工具资源提示词。

## 1. 需求与实现

- 为 MCP `inputSchema` 校验器补齐字符串 `format` 关键字。
- shape：`format` 必须是字符串，否则报 `invalid schema for <label>: format must be a string`；仅接受 `_SUPPORTED_FORMATS` = `email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex`，未知格式报 `invalid schema for <label>: unknown format: <format>`。
- 值校验：字符串实例按 format 校验，失败报 `<label> must be a valid <format>`（如 `arguments must be a valid email`、嵌套属性 `email must be a valid date`）；非字符串实例不应用 format 值校验。
- 固定顺序：schema-wide 形状校验在 `default` 之后、`allOf` 之前；值校验在字符串 `minLength`/`maxLength`/`pattern` 之后。`$ref`/`$anchor`/`$defs`/元数据既有错误优先级不变。
- 校验实现使用标准库 `datetime`、`ipaddress`、`urllib.parse` 与 `re`，零第三方依赖、无网络。

## 2. 测试与负向证明

- 交付测试新增 `test_mcp_schema_string_format_validation`，覆盖 10 种格式正反例、根/嵌套标签、非字符串实例、shape/未知格式、固定顺序与优先级；交付测试 35 项、RAG 26 项、benchmark 5 项。
- 负向证明扩至 92 类，新增 `mcp_schema_format_strings`、`mcp_schema_format_strings_guard`、`mcp_schema_format_values`、`mcp_schema_format_values_guard`；`python .csiv/s50/negative_proof.py` 输出 `NEGATIVE_PROOF_OVERALL=0`。
- `run_doc_audit` 指向 `.csiv/s50/doc_audit.py`；doc_audit 通过输出 `S50 DOC AUDIT OK`；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。

## 3. RAG 与验收

- RAG 基线：`RAG INDEX CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、`RAG EVAL SUMMARY CHECK OK`；默认 embedding `none`。
- 交付证据见 `.csiv/s50/执行报告.md` 与 `.csiv/s50/evidence/`。
