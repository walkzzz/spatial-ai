# S56 — MCP 工具 Schema 数组结构关键字形状校验报告

- 任务编号：`S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION`
- 基线：S55 收口 `72d71a4`
- 口径：MCP `1.29.0` / manifest `1.30.0` / 交付测试 `41` 项 / RAG `26` 项 / benchmark `5` 项 / 负向证明 `118` 类

## 1. 问题与目标

校验器的数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 形状校验只在数组实例分支执行；对字符串/对象/数值/布尔/null 实例，非法数组结构关键字被静默忽略。S56 将这些形状校验提升为 schema-wide。

## 2. 规格

- S56-R1：`items` 必须为 schema 对象或非空 schema 对象元组，空元组报 `items tuple must be a non-empty list of schema objects`，非对象元素报 `items tuple must contain schema objects`，其他标量报 `items must be a schema object`；`prefixItems` 必须为非空 schema 对象列表，分别报 `prefixItems must be a non-empty list of schema objects` / `prefixItems must contain schema objects`；`prefixItems` 与元组 `items` 组合报 `prefixItems cannot be combined with tuple items`；`additionalItems`/`unevaluatedItems` 必须为布尔或 schema 对象（`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`）；`contains` 必须为 schema 对象（`contains must be a schema object`）。
- S56-R2：`minContains`/`maxContains` 必须为非负整数（排除布尔），错误文案 `minContains must be a non-negative integer`、`maxContains must be a non-negative integer`；两者同时存在且 `minContains > maxContains` 时错误文案 `minContains must not exceed maxContains`。
- S56-R3：数组结构形状校验 schema-wide，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`，位于数值关键字 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 之后、`allOf` 之前；既有数组值约束与错误优先级不变。
- S56-R4：MCP `1.29.0`、manifest `1.30.0`、`run_doc_audit` 切 `.csiv/s56/doc_audit.py`；交付测试 41 项、负向证明 118 类、RAG 26 项、benchmark 5 项。

## 3. 实现与证据

- `agent/mcp/server.py`：新增 `_validate_array_structure_keyword_shapes` 数组结构关键字 schema-wide 形状校验，并重构数组实例分支复用已验证形状；`SERVER_VERSION="1.29.0"`。
- `agent/tests/test_agent_delivery.py`：新增 `test_mcp_schema_array_structure_keyword_shape_validation`，交付测试 41 项。
- `.csiv/s56/negative_proof.py`：118 类负向证明，`NEGATIVE_PROOF_OVERALL=0`；既有数组结构负向断言同步至 schema-wide 语义。
- RAG `RAG INDEX CHECK OK`、`RAG EVAL OK` 指标 recall@5=0.9167、mrr@5=0.5903、ndcg@5=0.6712；默认嵌入 none。
- `S56 DOC AUDIT OK checks=997 jobs=12 runtime_jobs=13`；CI 为 `12 job 定义/13 运行 job`。
