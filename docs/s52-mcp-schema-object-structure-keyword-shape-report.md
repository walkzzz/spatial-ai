# S52 — MCP 工具 Schema 对象结构关键字形状校验报告

- 任务编号：`S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION`
- 日期：2026-12-30
- 基线：S51 收口 `740cccd`
- 版本：MCP `1.25.0` / manifest `1.26.0`
- 交付口径：交付测试 37 项、负向证明 100 类、RAG 26 项、benchmark 5 项；CI 12 job 定义/13 运行 job。

## 问题与目标

MCP 工具 `inputSchema` 校验器对对象结构关键字的形状校验不完整：

- `properties` 仅在对象实例分支且实例为字典时检查是否为对象，其值是否为 schema 对象直到访问对应属性才检查；非对象实例遇到畸形 `properties` 会被静默接受。
- `required` 未做形状校验：`{"required": 5}` 对对象实例直接抛出未捕获 `TypeError: 'int' object is not iterable`；`{"required": "name"}` 被当成字符序列并返回误导性的 `missing required argument: n`；`["a", 1]`、重复项等畸形 schema 未被拒绝。

S52 为这两个对象结构关键字补齐 schema-wide 形状校验，消除未捕获异常与静默忽略。

## 规格与实现

- S52-R1：`properties` 若存在必须为对象，否则 `invalid schema for <label>: properties must be an object`；其每个值必须为 schema 对象，否则 `invalid schema for <label>: properties values must be schema objects`。
- S52-R2：`required` 若存在必须为字符串列表（空列表合法），非列表或含非字符串元素报 `invalid schema for <label>: required must be a list of strings`；存在重复项报 `invalid schema for <label>: required must not contain duplicate entries`。
- S52-R3：形状校验为 schema-wide（与实例类型/取值无关），固定顺序在字符串关键字形状校验（`minLength`/`maxLength`/`pattern`）之后、`allOf` 之前，块内按 `properties` → `required` 排列；不改变既有 `$ref`/`$anchor`/`$defs`/元数据/`default`/`format`/字符串关键字优先级，不改变对象实例上的既有属性/必填校验行为与错误文案。
- S52-R4：MCP `1.25.0`、manifest `1.26.0/S52`、`run_doc_audit` 切 `.csiv/s52/doc_audit.py`；交付测试 37、负向证明 100 类、RAG 26、benchmark 5；不改 C++/项目版本/默认 RAG/既有工具资源提示词。

实现位置：`agent/mcp/server.py` 在 `pattern` 形状校验之后、`allOf` 之前插入 `properties` 与 `required` 的 schema-wide 形状块；对象实例分支原有 `properties`/`required` 运行期校验保留。

## 测试与验证

- RED：新增 `test_mcp_schema_object_structure_keyword_shape_validation`，实现前失败 `AssertionError: None != 'invalid schema for arguments: properties must be an object' : (5, 'x')`（`.csiv/s52/evidence/red-target.log`）。
- GREEN：目标用例 `Ran 1 test OK`（`.csiv/s52/evidence/green-target.log`）。
- 负向证明扩充至 100 类，新增 `mcp_schema_object_properties_shape`、`mcp_schema_object_properties_shape_guard`、`mcp_schema_object_required_shape`、`mcp_schema_object_required_shape_guard`；覆盖对象/非对象实例、嵌套标签、固定顺序、空列表/唯一列表合法与既有对象校验不变。
- 本地全链：交付 37/37、RAG 26/26、benchmark 5/5、负向 100/100 `NEGATIVE_PROOF_OVERALL=0`、`S52 DOC AUDIT OK`、RAG 统计 `sources=76 chunks=1590 vocabulary=23906`、`RAG INDEX CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、`RAG EVAL SUMMARY CHECK OK`、默认 embedding `none`。
- 远程 CI：两绿 13/13 success 与最终 HEAD 证据见 `.csiv/s52/evidence/ci-two-green.json` 与 `.csiv/s52/执行报告.md`。
