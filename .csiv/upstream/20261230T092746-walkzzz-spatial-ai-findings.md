# 交给 walkzzz/spatial-ai 的发现（1 条）

> 由 `upstream.report` 生成：正文即 issue 正文，命令即提交入口。

## SAI-1 · MCP schema 校验器忽略 unevaluatedProperties 与 unevaluatedItems

## MCP schema 校验器忽略 unevaluatedProperties 与 unevaluatedItems

- 类型：能力缺口（`gap`）

### 现象

agent/mcp/server.py 的 _validate_value_against_schema 不识别 JSON Schema 的 unevaluatedProperties / unevaluatedItems：工具 schema 声明这两个关键字时既不校验形状，也不对未覆盖的属性/数组元素执行约束，非法输入被静默放行。

### 根因

校验函数对象分支只处理 properties/patternProperties/additionalProperties/dependentRequired/dependentSchemas/propertyNames/patternRequired/minProperties/maxProperties，数组分支只处理 minItems/maxItems/uniqueItems/items/prefixItems/additionalItems/contains/minContains/maxContains；没有维护已求值属性键/元素下标集合，也没有读取 unevaluatedProperties/unevaluatedItems。

### 证据

2026-12-30 在 S45 基线 2b59982 复现：object schema 声明 unevaluatedProperties:false 时传入额外属性返回 None；array schema 声明 unevaluatedItems:false 时传入元素返回 None。S45 规格明确把 unevaluatedItems/unevaluatedProperties 留作后续非目标。

### 复现命令

```bash
cd /d/forWorkbuddy/spatial-ai && python -c "import sys; sys.path.insert(0,'agent/mcp'); import server; t={'name':'x','inputSchema':{'type':'object','unevaluatedProperties':False}}; print(server._validate_tool_arguments(t, {'extra':1})); t2={'name':'x','inputSchema':{'type':'array','unevaluatedItems':False}}; print(server._validate_tool_arguments(t2, [1]))"
```

### 建议修法

在 _validate_value_against_schema 中增加已求值键/下标注解收集，支持 unevaluatedProperties 与 unevaluatedItems 的布尔/子 schema 两种形态；按现有错误标签风格输出 invalid schema for <label> 与值错误；补齐 TDD 红绿、负向证明、文档与 RAG 评测，保持 13 工具/18 资源/2 提示词与零依赖构建不变。

---

发现于 `walkzzz/spatial-ai@2b59982`；本条由 csiv-runtime `upstream.report` 生成，编号 `SAI-1`。

```bash
# 提交后把编号回填到 .csiv/upstream/ledger.jsonl 对应的 id 上
gh issue create -R walkzzz/spatial-ai --title "[SAI-1] MCP schema 校验器忽略 unevaluatedProperties 与 unevaluatedItems" --body-file <(sed -n '/^## SAI-1 /,/^---$/p' 20261230T092746-walkzzz-spatial-ai-findings.md)
```
