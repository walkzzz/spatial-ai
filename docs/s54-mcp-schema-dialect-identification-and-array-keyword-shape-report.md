# S54 — MCP 工具 Schema 方言/标识与数组关键字形状校验报告

- 任务编号：`S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION`
- 基线：S53 收口 `d809b07`
- 口径：MCP `1.27.0` / manifest `1.28.0` / 交付测试 `39` 项 / RAG `26` 项 / benchmark `5` 项 / 负向证明 `110` 类

## 1. 问题与目标

校验器缺少 `$id`/`$schema`/`$dynamicRef`/`$dynamicAnchor`/`$vocabulary` 形状校验，数组关键字 `minItems`/`maxItems`/`uniqueItems` 仅在数组实例分支内校验。S54 将两者补齐为 schema-wide 形状校验。

## 2. 规格

- S54-R1：`$id`/`$schema`/`$dynamicRef` 若存在必须为字符串，错误文案 `$id must be a string`、`$schema must be a string`、`$dynamicRef must be a string`；`$dynamicAnchor` 必须为合法锚点名，错误文案 `$dynamicAnchor must be a valid anchor name`；`$vocabulary` 必须为对象且值为布尔，错误文案 `$vocabulary must be an object`、`$vocabulary values must be booleans`；顺序 `$id`→`$schema`→`$dynamicRef`→`$dynamicAnchor`→`$vocabulary`，位于 `$anchor` 之后、`$defs` 之前。
- S54-R2：`minItems`/`maxItems` 必须为非负整数，错误文案 `minItems must be a non-negative integer`/`maxItems must be a non-negative integer`；`uniqueItems` 必须为布尔，错误文案 `uniqueItems must be a boolean`；顺序 `minItems`→`maxItems`→`uniqueItems`，位于 `contentSchema` 之后、`allOf` 之前，schema-wide。
- S54-R3：既有 `$ref`/`$anchor`/`$defs`/元数据/`default`/`format`/字符串关键字/对象结构关键字/内容注解关键字优先级与对象实例校验行为不变。
- S54-R4：MCP `1.27.0`、manifest `1.28.0`、`run_doc_audit` 切 `.csiv/s54/doc_audit.py`；交付测试 39 项、负向证明 110 类、RAG 26 项、benchmark 5 项。

## 3. 实现与证据

- `agent/mcp/server.py`：新增方言/标识与数组关键字 schema-wide 形状校验；`SERVER_VERSION="1.27.0"`。
- `agent/tests/test_agent_delivery.py`：新增 `test_mcp_schema_dialect_identification_and_array_keyword_shape_validation`，交付测试 39 项。
- `.csiv/s54/negative_proof.py`：110 类负向证明，`NEGATIVE_PROOF_OVERALL=0`。
- RAG `RAG INDEX CHECK OK`、`RAG EVAL OK` 指标 recall@5=0.9167、mrr@5=0.5903、ndcg@5=0.6712；默认嵌入 none。
- `S54 DOC AUDIT OK checks=970 jobs=12 runtime_jobs=13`；CI 为 `12 job 定义/13 运行 job`。
