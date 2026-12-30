# S49 MCP Schema `$defs` 容器与元数据关键字形状校验报告

- 任务编号：`S49-MCP-SCHEMA-DEFS-METADATA-SHAPE-VALIDATION`
- 日期：2026-12-30
- 档位：M
- 基线：S48 收口 `83f6da1`
- 版本：MCP `1.21.0` → `1.22.0`；manifest `1.22.0` → `1.23.0 / S49`；`run_doc_audit` → `.csiv/s49/doc_audit.py`

## 1. 需求与实现

S49 为 MCP 工具 `inputSchema` 校验器补齐 `$defs`/`definitions` 容器与元数据关键字的形状校验，修复此前畸形定义容器与元数据被静默忽略的问题。

- **`$defs`/`definitions` 容器**：若声明，值必须为对象且每个值必须为 schema 对象；错误文案为 `invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`。容器不约束实例值，未引用定义不递归执行。
- **元数据关键字**：`title`/`description`/`$comment` 必须为字符串；`deprecated`/`readOnly`/`writeOnly` 必须为布尔；`examples` 必须为列表且元素均为合法 JSON 值；`default` 必须为合法 JSON 值。错误文案固定为 `invalid schema for <label>: <keyword> must be a string` / `<keyword> must be a boolean` / `examples must be a list` / `examples values must be JSON values` / `default must be a JSON value`。
- **作用域与顺序**：位于 `$ref` 与 `$anchor` 校验之后、`allOf`/`anyOf`/`oneOf`/`not`/`if`/`then`/`else` 与 `type` 之前；对所有实例值类型生效；固定顺序 `$defs` → `definitions` → `title` → `description` → `$comment` → `deprecated` → `readOnly` → `writeOnly` → `examples` → `default`，首错返回；元数据不改变实例校验结果。
- **协同与边界**：`$defs`/`definitions` 继续作为 `#/...` JSON Pointer 与 `#name` 锚点引用目标并参与 `_collect_evaluated`；`$ref` 未解析/循环与 `$anchor` 形状错误先于本组；不实现远程 `$ref` 与 `$dynamicRef`。

## 2. 测试与证据

- 交付测试 33 → 34 项（新增 `test_mcp_schema_defs_and_metadata_validation`），RAG 测试 26 项、benchmark 测试 5 项保持。
- 负向证明 84 → 88 类（新增 `mcp_schema_defs_containers`、`mcp_schema_defs_containers_guard`、`mcp_schema_metadata_annotations`、`mcp_schema_metadata_annotations_guard`），`NEGATIVE_PROOF_OVERALL=0`。
- RED：实现前目标用例失败（`$defs` 畸形输入返回 `None != 'invalid schema for arguments: $defs must be an object'`）；GREEN：目标用例通过 `Ran 1 test OK`。
- 本地全链：`VERIFY_S49_OVERALL=0`；交付测试 34/34、RAG 测试 26/26、benchmark 测试 5/5；`S49 DOC AUDIT OK`。

## 3. RAG 与门禁

- RAG 索引重建后实测统计见 `.csiv/s49/evidence/` 与 `VERIFY_S49_OVERALL=0` 证据；默认 embedding 保持 `none`，索引格式 2，评测集/阈值（0.90/0.55/0.65）不变。
- 评测输出：`RAG EVAL OK`，`recall_at_k=0.9167`、`mrr_at_k=0.5972`、`ndcg_at_k=0.6769`（阈值通过）；`RAG INDEX CHECK OK`；`RAG EVAL SUMMARY BUILT/CHECK OK`。
- CI：`agent-delivery` 切 S49 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词不变。

## 4. 范围与不变式

仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s49/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档、设计过程概要与 RAG 索引/摘要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本号 bump，`ISpatialIndex` 维持 L2。

## 5. 结论

S49 完成 `$defs`/`definitions` 容器与元数据关键字形状校验、固定顺序与 schema-wide 作用域、34 项交付测试、88 类负向证明、S49 doc audit、manifest/CI/文档/Agent 资产同步、RAG 索引与评测摘要重建；远程 `$ref`/`$dynamicRef` 保持非目标。

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。
