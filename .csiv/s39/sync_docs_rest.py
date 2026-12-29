from pathlib import Path

ROOT = Path(r"D:\forWorkbuddy\spatial-ai")

def replace(path, old, new, count=1):
    p = ROOT / path
    text = p.read_text(encoding="utf-8")
    actual = text.count(old)
    if actual < count:
        raise SystemExit(f"{path}: expected >= {count} occurrences, got {actual}: {old[:100]!r}")
    text = text.replace(old, new, count if count else -1)
    p.write_text(text, encoding="utf-8", newline="\n")

# ---------- AGENTS.md ----------
p = "AGENTS.md"
replace(p, ".csiv/s38/doc_audit.py", ".csiv/s39/doc_audit.py", count=0)
replace(p, "S38 固定审计脚本切 `.csiv/s39/doc_audit.py`，S38 工具 schema 元组 `items` 与 `patternProperties` 校验、S37 工具 schema `not` 与 `if/then/else` 条件校验（schema 结构/引用错误透传）、S36 工具 schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.11.0）。",
           "S39 固定审计脚本切 `.csiv/s39/doc_audit.py`，S39 工具 schema `additionalItems` 与 `additionalProperties` 校验、S38 工具 schema 元组 `items` 与 `patternProperties` 校验、S37 工具 schema `not` 与 `if/then/else` 条件校验（schema 结构/引用错误透传）、S36 工具 schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.12.0）。")

# ---------- .cursor/rules/spatial-ai.mdc ----------
p = ".cursor/rules/spatial-ai.mdc"
replace(p, "and run `python .csiv/s38/doc_audit.py` (S38 doc audit: tuple `items` with positional `<label>[i]` validation and named malformed-tuple errors, plus `patternProperties` with valid-regex keys, schema-object values, declaration-order `re.search` overlay and unknown-key semantics; schema errors propagate; no `additionalItems`, remote `$ref`, `dependentRequired` or `additionalProperties` schema-object extension; plus S37 `not`/`if/then/else` conditional branches, S36 `oneOf`/array constraints, S35 eval summary/MCP exposure and S34 eval gate; MCP 1.11.0, manifest 1.12.0; RAG tests 26, delivery tests 23, negative proof 40).",
           "and run `python .csiv/s39/doc_audit.py` (S39 doc audit: tuple-tail `additionalItems` with `false`/`true`/schema-object semantics, positional `<label>[i]` extras and named malformed values, ignored for non-tuple items; `additionalProperties` schema object for unmatched keys with `properties`/`patternProperties` precedence, `false` keeping `unknown argument`, named malformed values and schema-error propagation; standalone `additionalProperties` applies to objects; no `dependentRequired`, `propertyNames`, `contains` or remote `$ref`; plus S38 tuple `items`/`patternProperties`, S37 `not`/`if/then/else`, S36 `oneOf`/array constraints, S35 eval summary/MCP exposure and S34 eval gate; MCP 1.12.0, manifest 1.13.0; RAG tests 26, delivery tests 24, negative proof 44).")

# ---------- agent/README.md ----------
p = "agent/README.md"
replace(p, "Rules 与知识库**（S38 扩展 MCP 工具 schema 元组 `items` 与 `patternProperties` 校验至 MCP 1.11.0；S37 扩展 `not` 与 `if/then/else` 条件校验至 MCP 1.10.0；",
           "Rules 与知识库**（S39 扩展 MCP 工具 schema `additionalItems` 与 `additionalProperties` 校验至 MCP 1.12.0；S38 扩展元组 `items` 与 `patternProperties` 校验至 MCP 1.11.0；S37 扩展 `not` 与 `if/then/else` 条件校验至 MCP 1.10.0；")
s39_readme_section = """### 16. MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（S39）

- MCP `1.12.0`：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`：仅当 `items` 为元组列表时生效；`true`/缺省放行额外元素；`false` 在存在额外元素时报 `<label> must not contain additional items`；schema 对象对索引 `i >= len(tuple)` 的额外元素按 `<label>[i]` 校验并透传子 schema 结构/引用错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时整体忽略该关键字（即使值畸形）。
- 对象 `additionalProperties` 可为布尔或 schema 对象（否则 `invalid schema for <label>: additionalProperties must be a boolean or schema object`）；命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 结构/引用错误；仅含 `additionalProperties` 的 schema 对对象值同样生效。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 `1.13.0` / `S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 40→44 类（新增 `mcp_schema_additional_items`、`mcp_schema_additional_items_guard`、`mcp_schema_additional_properties`、`mcp_schema_additional_properties_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

"""
replace(p, "## 测试与验收\n", s39_readme_section + "## 测试与验收\n")
replace(p, "python .csiv/s38/doc_audit.py\nbash agent/tests/run_agent_delivery_tests.sh",
           "python .csiv/s39/doc_audit.py\nbash agent/tests/run_agent_delivery_tests.sh")
replace(p, "测试覆盖（交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项）：",
           "测试覆盖（交付测试 24 项、benchmark 测试 5 项、RAG 测试 26 项）：")
replace(p, "- 负向门禁（40 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、",
           "- 负向门禁（44 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、")
replace(p, "`not` 否定、`if/then`、`if/else` 与条件关键字畸形、schema 元组 `items`、元组形状与 `patternProperties` 合法/非法模式及值，校验器均须点名失败（不改动真实仓库资产）。",
           "`not` 否定、`if/then`、`if/else` 与条件关键字畸形、schema 元组 `items`、元组形状与 `patternProperties` 合法/非法模式及值、schema `additionalItems` 尾部与 `additionalProperties` 未匹配键的合法/非法/忽略/远程引用，校验器均须点名失败（不改动真实仓库资产）。")
replace(p, "交付 23 项 + benchmark 5 项 + RAG 26 项测试、S38 文档审计（`S38 DOC AUDIT OK`）；`format` 作业只做 clang-format。",
           "交付 24 项 + benchmark 5 项 + RAG 26 项测试、S39 文档审计（`S39 DOC AUDIT OK`）；`format` 作业只做 clang-format。")

# ---------- agent/knowledge/03-build-test-and-ci.md ----------
p = "agent/knowledge/03-build-test-and-ci.md"
replace(p, "交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项、`S38 DOC AUDIT OK`；S38 MCP schema 元组 `items` 与 `patternProperties` 校验（非空 schema 对象列表按位置 `<label>[i]` 校验，对象模式映射须合法正则与 schema 对象值并按 `re.search` 命中叠加校验，匹配模式不判未知，子 schema 结构/引用错误原样返回）、S37 MCP schema `not` 与 `if/then/else` 条件校验（`_is_schema_error` 透传 schema 结构/引用错误）、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 40 类；",
           "交付测试 24 项、benchmark 测试 5 项、RAG 测试 26 项、`S39 DOC AUDIT OK`；S39 MCP schema `additionalItems` 与 `additionalProperties` 校验（元组 `items` 尾部 `additionalItems` 仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素，畸形点名；对象 `additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验、`false` 保持 `unknown argument`，畸形点名，子 schema 错误原样返回）、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、S37 MCP schema `not` 与 `if/then/else` 条件校验（`_is_schema_error` 透传 schema 结构/引用错误）、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 44 类；")

# ---------- agent/knowledge/05-csiv-workflow-and-gates.md ----------
p = "agent/knowledge/05-csiv-workflow-and-gates.md"
replace(p, "修改元组 `items`/`patternProperties` 关键字、正则编译或工具审计脚本路径后必须复跑。",
           "修改元组 `items`/`patternProperties` 关键字、正则编译或工具审计脚本路径后必须复跑。S39 扩展 MCP schema `additionalItems` 与 `additionalProperties` 校验（元组尾部 `additionalItems` 仅元组 `items` 生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素；`additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument`，畸形点名，子 schema 错误透传；不实现 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`），由 `.csiv/s39/doc_audit.py`、交付测试 24 项、RAG 测试 26 项与 44 类负向证明（`python .csiv/s39/negative_proof.py`）门禁；修改 `additionalItems`/`additionalProperties` 关键字或工具审计脚本路径后必须复跑。")
replace(p, "S38 起 MCP 元组 `items`/`patternProperties` 约束由 S38 审计、交付测试 23 项与 40 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。",
           "S38 起 MCP 元组 `items`/`patternProperties` 约束由 S38 审计、交付测试 23 项与 40 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）；S39 起 MCP `additionalItems`/`additionalProperties` 约束由 S39 审计、交付测试 24 项与 44 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。")

# ---------- agent/knowledge/06-agent-tooling-and-mcp.md ----------
p = "agent/knowledge/06-agent-tooling-and-mcp.md"
replace(p, "执行仓库固定脚本 `.csiv/s38/doc_audit.py`", "执行仓库固定脚本 `.csiv/s39/doc_audit.py`")
replace(p, "S38 阶段交付 23 项、RAG 26 项、负向证明 40 类；当前审计 `.csiv/s38/doc_audit.py`。",
           "S38 阶段交付 23 项、RAG 26 项、负向证明 40 类；S39 阶段交付 24 项、RAG 26 项、负向证明 44 类；当前审计 `.csiv/s39/doc_audit.py`。")
s39_kb_section = """### MCP 工具 Schema `additionalItems` 与 `additionalProperties` 约束（S39）

- `_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`：仅元组 `items` 生效；`true`/缺省放行额外元素；`false` 在额外元素存在时报 `<label> must not contain additional items`；schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 结构/引用错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时整体忽略（畸形也不报错）。
- 对象 `additionalProperties` 可为布尔或 schema 对象（否则 `invalid schema for <label>: additionalProperties must be a boolean or schema object`）；命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 结构/引用错误；仅含 `additionalProperties` 的 schema 对对象值生效。
- `run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项、RAG 26 项、benchmark 5 项、负向证明 44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）。

"""
replace(p, "### MCP 工具 Schema 元组 `items` 与 `patternProperties` 约束（S38）", s39_kb_section + "### MCP 工具 Schema 元组 `items` 与 `patternProperties` 约束（S38）")
replace(p, "`python .csiv/s38/doc_audit.py`；负向测试通过临时副本突变",
           "`python .csiv/s39/doc_audit.py`；负向测试通过临时副本突变")
replace(p, "交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项与\n  `S38 DOC AUDIT OK`；`format` 作业只做 clang-format。",
           "交付测试 24 项、benchmark 测试 5 项、RAG 测试 26 项与\n  `S39 DOC AUDIT OK`；`format` 作业只做 clang-format。")

# ---------- agent/skills/spatial-ai/SKILL.md ----------
p = "agent/skills/spatial-ai/SKILL.md"
replace(p, "python .csiv/s38/doc_audit.py\n   python .csiv/s38/negative_proof.py",
           "python .csiv/s39/doc_audit.py\n   python .csiv/s39/negative_proof.py")
replace(p, "执行固定 S38 文档/清单/CI 审计脚本并返回退出码与输出尾部。",
           "执行固定 S39 文档/清单/CI 审计脚本并返回退出码与输出尾部。")
replace(p, "- 边界契约（S32/S33/S36/S37/S38）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern`、本地 `$ref`/`allOf`/`anyOf`/`oneOf`/数组约束（含元组 `items` 按位置校验 `<label>[i]`，额外元素不受元组约束）、对象 `patternProperties`（合法正则键与 schema 对象值，`re.search` 匹配按声明顺序叠加校验，匹配模式不判未知）及 `not`/`if/then/else` 条件约束（拒绝外部/缺失/循环引用与畸形组合/条件关键字，`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传，无 `type` 子 schema 的长度/模式/范围按值类型生效）并以 `isError=true` 点名；",
           "- 边界契约（S32/S33/S36/S37/S38/S39）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern`、本地 `$ref`/`allOf`/`anyOf`/`oneOf`/数组约束（含元组 `items` 按位置校验 `<label>[i]`，`additionalItems` 仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素）、对象 `patternProperties` 与 `additionalProperties` schema 对象（合法正则键与 schema 对象值，`re.search` 匹配按声明顺序叠加校验，匹配模式不判未知；未匹配 `properties`/`patternProperties` 的键按 `additionalProperties` schema 以 `<key>` 校验，`false` 保持 `unknown argument`）及 `not`/`if/then/else` 条件约束（拒绝外部/缺失/循环引用与畸形组合/条件关键字，`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传，无 `type` 子 schema 的长度/模式/范围按值类型生效）并以 `isError=true` 点名；")
replace(p, "RAG 测试 26 项、交付测试 23 项、负向证明 40 类。",
           "RAG 测试 26 项、交付测试 24 项、负向证明 44 类。")
replace(p, "- MCP 元组 `items`/对象 `patternProperties`（S38）：元组 `items` 须为非空 schema 对象列表（空列表/含非对象元素点名，标量畸形保持旧文案），数组按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受约束；`patternProperties` 须为对象、键为合法正则、值为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回。",
           "- MCP 元组 `items`/对象 `patternProperties`（S38）：元组 `items` 须为非空 schema 对象列表（空列表/含非对象元素点名，标量畸形保持旧文案），数组按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受约束；`patternProperties` 须为对象、键为合法正则、值为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回。\n- MCP `additionalItems`/`additionalProperties`（S39）：元组 `additionalItems` 仅元组 `items` 生效（`false` 拒绝额外元素并报 `<label> must not contain additional items`，`true`/缺省放行，schema 按 `<label>[i]` 校验额外元素，非布尔/非对象点名，非元组忽略）；对象 `additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象点名，仅含该关键字的 schema 对对象生效。")

# ---------- agent/skills/spatial-ai-release/SKILL.md ----------
p = "agent/skills/spatial-ai-release/SKILL.md"
replace(p, "交付 23 项/benchmark 5 项/RAG 26 项测试与 S38 文档审计",
           "交付 24 项/benchmark 5 项/RAG 26 项测试与 S39 文档审计")
replace(p, "S38 MCP schema 元组 `items` 与 `patternProperties` 校验、",
           "S39 MCP schema `additionalItems` 与 `additionalProperties` 校验、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、")
replace(p, "及 40 类负向证明），", "及 44 类负向证明），")
replace(p, "python .csiv/s38/negative_proof.py", "python .csiv/s39/negative_proof.py")
replace(p, "python .csiv/s38/doc_audit.py", "python .csiv/s38/doc_audit.py")  # keep historical? check separately below

print("docs-sync-stage2-ok")