# S55 — MCP 工具 Schema 数值关键字形状校验报告

- 任务编号：`S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION`
- 基线：S54 收口 `4180fbe`
- 口径：MCP `1.28.0` / manifest `1.29.0` / 交付测试 `40` 项 / RAG `26` 项 / benchmark `5` 项 / 负向证明 `114` 类

## 1. 问题与目标

校验器的 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 形状校验只在数值实例分支执行；对字符串/数组/对象/布尔/null 实例，非法数值关键字被静默忽略。S55 将数值关键字形状校验提升为 schema-wide。

## 2. 规格

- S55-R1：`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 若存在必须为有限数值（非布尔、非 NaN/Inf），错误文案 `minimum must be a number`、`maximum must be a number`、`exclusiveMinimum must be a number`、`exclusiveMaximum must be a number`。
- S55-R2：`multipleOf` 若存在必须为有限正数（非布尔、非 NaN/Inf、>0），错误文案 `multipleOf must be a positive number`。
- S55-R3：数值形状校验 schema-wide，顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`，位于数组关键字 `minItems`/`maxItems`/`uniqueItems` 之后、`allOf` 之前；既有数值值约束与错误优先级不变。
- S55-R4：MCP `1.28.0`、manifest `1.29.0`、`run_doc_audit` 切 `.csiv/s55/doc_audit.py`；交付测试 40 项、负向证明 114 类、RAG 26 项、benchmark 5 项。

## 3. 实现与证据

- `agent/mcp/server.py`：新增数值关键字 schema-wide 形状校验；`SERVER_VERSION="1.28.0"`。
- `agent/tests/test_agent_delivery.py`：新增 `test_mcp_schema_numeric_keyword_shape_validation`，交付测试 40 项。
- `.csiv/s55/negative_proof.py`：114 类负向证明，`NEGATIVE_PROOF_OVERALL=0`；既有数值约束负向断言同步至 schema-wide 语义。
- RAG `RAG INDEX CHECK OK`、`RAG EVAL OK` 指标 recall@5=0.9167、mrr@5=0.5903、ndcg@5=0.6712；默认嵌入 none。
- `S55 DOC AUDIT OK checks=969 jobs=12 runtime_jobs=13`；CI 为 `12 job 定义/13 运行 job`。
