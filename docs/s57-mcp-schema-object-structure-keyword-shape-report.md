# S57 — MCP 工具 Schema 对象结构关键字形状校验报告

- 任务编号：`S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION`
- 基线：S56 收口 `e5f11b3`
- 口径：MCP `1.30.0` / manifest `1.31.0` / 交付测试 `42` 项 / RAG `26` 项 / benchmark `5` 项 / 负向证明 `122` 类

## 1. 问题与目标

校验器的对象结构关键字 `patternProperties`/`additionalProperties`/`unevaluatedProperties`/`dependentRequired`/`propertyNames`/`dependentSchemas`/`minProperties`/`maxProperties`/`patternRequired` 形状校验只在对象实例分支执行；对字符串/数组/数值/布尔/null 实例，非法对象结构关键字被静默忽略。S57 将这些形状校验提升为 schema-wide。

## 2. 规格

- S57-R1：`patternProperties` 必须为对象，pattern 必须为合法正则字符串（`patternProperties must be an object`、`patternProperties pattern must be a valid regex`），values 必须为 schema 对象（`patternProperties values must be schema objects`）；`additionalProperties`/`unevaluatedProperties` 必须为布尔或 schema 对象（`additionalProperties must be a boolean or schema object`、`unevaluatedProperties must be a boolean or schema object`）；`propertyNames` 必须为 schema 对象（`propertyNames must be a schema object`）。
- S57-R2：`dependentRequired` 必须为对象（`dependentRequired must be an object`）且值必须为字符串列表（`dependentRequired values must be lists of strings`）；`dependentSchemas` 必须为对象（`dependentSchemas must be an object`）且值必须为 schema 对象（`dependentSchemas values must be schema objects`）；`minProperties`/`maxProperties` 必须为非负整数（`minProperties must be a non-negative integer`、`maxProperties must be a non-negative integer`）。
- S57-R3：`patternRequired` 必须为非空正则字符串列表（`patternRequired must be a non-empty list of regex strings`），值必须为字符串（`patternRequired values must be regex strings`）且可编译正则（`patternRequired pattern must be a valid regex`）。
- S57-R4：对象结构形状校验 schema-wide，固定顺序 `patternProperties`→`additionalProperties`→`unevaluatedProperties`→`dependentRequired`→`propertyNames`→`dependentSchemas`→`minProperties`→`maxProperties`→`patternRequired`，位于数组结构关键字之后、`allOf` 之前；既有对象值约束与错误优先级不变。
- S57-R5：MCP `1.30.0`、manifest `1.31.0`、`run_doc_audit` 切 `.csiv/s57/doc_audit.py`；交付测试 42 项、负向证明 122 类、RAG 26 项、benchmark 5 项。

## 3. 实现与证据

- `agent/mcp/server.py`：新增 `_validate_object_structure_keyword_shapes` 对象结构关键字 schema-wide 形状校验，并重构对象实例分支复用已验证形状；`SERVER_VERSION="1.30.0"`。
- `agent/tests/test_agent_delivery.py`：新增 `test_mcp_schema_object_structure_keyword_shape_validation`，交付测试 42 项。
- `.csiv/s57/negative_proof.py`：122 类负向证明，`NEGATIVE_PROOF_OVERALL=0`；既有对象结构负向断言同步至 schema-wide 语义。
- RAG `RAG INDEX CHECK OK`、`RAG EVAL OK` 指标 recall@5=0.9167、mrr@5=0.5903、ndcg@5=0.6712；默认嵌入 none。
- `S57 DOC AUDIT OK checks=1031 jobs=12 runtime_jobs=13`；CI 为 `12 job 定义/13 运行 job`。
