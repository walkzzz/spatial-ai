# S58 — MCP 工具 Schema 组合器关键字形状校验报告

- 任务：`S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION`
- 版本：MCP `1.31.0` / manifest `1.32.0`
- 交付：测试 43 项、负向证明 126 类、RAG 26 项、benchmark 5 项
- 基线：`74d2456`（S57 收口）

## 1. 问题

原校验器在 `_validate_value_against_schema` 中边执行组合器边做形状检查：
- `anyOf`/`oneOf` 含非法子 schema 时，若存在合法兄弟分支命中，坏子 schema 被 `any` 短路或 `matches` 统计吞掉，非法 schema 静默通过；
- `oneOf` 值错误等较早返回会掩盖 `else`/`then` 等形状错误；
- `allOf` 非法元素沿递归返回泛化 `schema must be an object`，未点名 `allOf values must be schema objects`。

## 2. 变更

新增 `_validate_combinator_keyword_shapes(label, spec)`，位于对象结构关键字（S57）之后、`allOf` 执行之前，固定顺序 `allOf`→`anyOf`→`oneOf`→`not`→`if`→`then`→`else`：
- `allOf` 必须为列表（空列表合法），元素必须为 schema 对象；
- `anyOf`/`oneOf` 必须为非空列表，元素必须为 schema 对象；
- `not`/`if`/`then`/`else` 必须为 schema 对象。

固定错误文案（均带 `invalid schema for <label>: ` 前缀）：`allOf must be a list`、`allOf values must be schema objects`、`anyOf must be a non-empty list`、`anyOf values must be schema objects`、`oneOf must be a non-empty list`、`oneOf values must be schema objects`、`not must be a schema object`、`if must be a schema object`、`then must be a schema object`、`else must be a schema object`。

组合器/条件执行分支复用已验证形状，既有值约束与错误文案保持：
- `allOf` 逐子 schema 校验；
- `anyOf` 至少命中一个；
- `oneOf` 恰好命中一个；
- `not` 禁止命中，schema 错误透传；
- `if`/`then`/`else` 条件分支及 schema 错误透传。

`run_doc_audit` 切 `.csiv/s58/doc_audit.py`；版本推进至 MCP `1.31.0` / manifest `1.32.0`。

## 3. 证据

- RED：`.csiv/s58/evidence/red-target.log`；GREEN：`.csiv/s58/evidence/green-target.log`。
- 本地全链：`VERIFY_S58_OVERALL=0`；`RAG EVAL OK` 0.9167/0.5903/0.6712；`RAG INDEX CHECK OK`；`NEGATIVE_PROOF_OVERALL=0`；`S58 DOC AUDIT OK`。
- 测试：交付 43/43、RAG 26/26、benchmark 5/5；CI 12 job 定义/13 运行 job。
