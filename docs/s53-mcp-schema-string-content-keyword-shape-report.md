# S53 — MCP 工具 Schema 字符串内容注解关键字形状校验报告

- 任务编号：`S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION`
- 基线：S52 收口 `806ec8d`
- 口径：MCP `1.26.0` / manifest `1.27.0` / 交付测试 `38` 项 / RAG `26` 项 / benchmark `5` 项 / 负向证明 `104` 类

## 1. 问题与目标

MCP 工具 `inputSchema` 校验器对字符串内容注解关键字 `contentEncoding` / `contentMediaType` / `contentSchema` 缺少 schema-wide 形状校验，非法 schema 在任意实例类型上被静默忽略。S53 为三者补齐固定顺序的形状校验。

## 2. 规格

- S53-R1：`contentEncoding`、`contentMediaType` 若存在必须为字符串，否则报 `invalid schema for <label>: contentEncoding must be a string` / `contentMediaType must be a string`。
- S53-R2：`contentSchema` 若存在必须为 schema 对象（接受空对象 `{}`），否则报 `invalid schema for <label>: contentSchema must be a schema object`。
- S53-R3：schema-wide，固定在对象结构关键字形状校验（`properties`/`required`）之后、`allOf` 之前，块内顺序 `contentEncoding`→`contentMediaType`→`contentSchema`；既有校验顺序与错误文案不变。
- S53-R4：保留 S52 对象结构关键字（`properties must be an object`、`properties values must be schema objects`、`required must be a list of strings`、`required must not contain duplicate entries`）与 S51/S50/S49 等既有能力；MCP `1.26.0`、manifest `1.27.0`、`run_doc_audit` 切 `.csiv/s53/doc_audit.py`。

## 3. 实现与证据

- `agent/mcp/server.py`：新增 `contentEncoding`/`contentMediaType`/`contentSchema` 形状校验；`SERVER_VERSION="1.26.0"`。
- `agent/tests/test_agent_delivery.py`：新增 `test_mcp_schema_string_content_keyword_shape_validation`，交付测试 38 项。
- `.csiv/s53/negative_proof.py`：104 类负向证明，`NEGATIVE_PROOF_OVERALL=0`。
- RAG 索引 `sources=78 chunks=1613 vocabulary=24024`，`RAG INDEX CHECK OK`；评测 `RAG EVAL OK` 指标 recall@5=0.9167、mrr@5=0.5903、ndcg@5=0.6712；默认嵌入 none。
- `S53 DOC AUDIT OK checks=927 jobs=12 runtime_jobs=13`；CI 为 12 job 定义/13 运行 job（12 个 job 定义与 13 个运行 job；文档口径：`12 job 定义/13 运行 job`，运行 13 个）。
