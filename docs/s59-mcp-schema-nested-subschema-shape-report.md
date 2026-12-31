# S59 — MCP 工具 Schema 嵌套子 Schema 全树形状校验报告

- 任务编号：`S59-MCP-SCHEMA-NESTED-SUBSCHEMA-SHAPE-VALIDATION`
- 基线：S58 收口 `fbc0c6c`
- 版本：MCP `1.32.0` / manifest `1.33.0`
- 交付计数：交付测试 44 项、负向证明 130 类、RAG 测试 26 项、benchmark 测试 5 项；CI 12 job 定义/13 运行 job。

## 1. 问题

旧校验器只在实例值触达某个子 schema 时执行形状检查：`{"type":"object","properties":{"unused":{"allOf":5}}}` 对 `{}` 返回通过，`{"$defs":{"bad":{"allOf":5}}}` 无法检出，隐藏的坏子 schema 被值路径短路。S59 为 MCP 工具 `inputSchema` 增加嵌套子 schema 全树形状校验。

## 2. 实现

- `_validate_schema_keyword_shapes(label, spec)`：单一形状校验 owner，覆盖既有全部 schema-wide 关键字形状。
- `_validate_schema_type_shape` / `_validate_schema_const_shape` / `_validate_schema_enum_shape` / `_validate_schema_node_shape`：复用助手；非对象子 schema 报 `invalid schema for <label>: schema must be an object`，非字符串 `$ref` 报 `invalid schema for <label>: $ref must be a string`。
- `_validate_schema_shape_tree(label, spec, seen=None)`：递归遍历 `$defs`、`definitions`、`properties`、`patternProperties`、`dependentSchemas`、`additionalProperties`、`unevaluatedProperties`、`propertyNames`、`items`（对象与元组）、`prefixItems`、`additionalItems`、`unevaluatedItems`、`contains`、`contentSchema`、`allOf`、`anyOf`、`oneOf`、`not`、`if`、`then`、`else`；固定顺序，map 容器按 key 排序、列表按索引递进，`seen` 防止循环/共享递归。
- `_validate_tool_arguments`：先执行 `_validate_value_against_schema`，有错误直接返回；仅在值校验通过后执行 `_validate_schema_shape_tree("arguments", schema)`，保持既有值错误/schema 错误优先级与文案。
- `run_doc_audit` 切 `.csiv/s59/doc_audit.py`；`SERVER_VERSION="1.32.0"`。

## 3. 测试与证据

- RED：`.csiv/s59/evidence/red-target.log`（S58 版本对隐藏嵌套坏子 schema 返回 `None`）。
- GREEN：`.csiv/s59/evidence/green-target.log`（目标测试 `test_mcp_schema_nested_subschema_shape_validation` 通过）。
- 负向证明：`.csiv/s59/negative_proof.py` 130 类，新增 `mcp_schema_nested_subschema_shape`、`mcp_schema_nested_subschema_shape_guard`、`mcp_schema_nested_subschema_values`、`mcp_schema_nested_subschema_existing_guard`；`NEGATIVE_PROOF_OVERALL=0`。
- 交付测试：44 项；RAG 测试：26 项；benchmark 测试：5 项。

## 4. 验证

- 本地全链：`bash .csiv/s59/verify.sh` → `VERIFY_S59_OVERALL=0`；`S59 DOC AUDIT OK checks=1312 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK`。
- RAG 评测：`RAG EVAL OK` recall_at_k=0.9167、mrr_at_k=0.5903、ndcg_at_k=0.6712；索引 sources=84 chunks=1748 vocabulary=24259；默认嵌入 `none`。
- 文档与资产：AGENTS、cursor、Agent README、KB、Skills、README、zh-CN README、roadmap、sprints、设计开发过程概要、CHANGELOG、CI 均已同步 S59；RAG 索引与评测摘要已重建。

## 5. 边界

不改 C++ 源码/测试/基准、项目版本号、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none、CI 12 job 定义/13 运行 job；不引入第三方依赖/网络/模型；不 vendor 数据；`ISpatialIndex` 维持 L2；远程 `$ref` 与 `$dynamicRef` 仍为后续候选。

## 6. 结论

S59 完成嵌套子 schema 全树形状校验并保持既有值校验优先级；远程 CI 两绿与最终 HEAD 证据记录于 `.csiv/s59/evidence/` 与 `.csiv/state.json`（13/13 个运行 job）。
