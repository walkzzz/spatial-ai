from pathlib import Path

ROOT = Path(r"D:\forWorkbuddy\spatial-ai")

def replace(path, old, new, count=1):
    p = ROOT / path
    text = p.read_text(encoding="utf-8")
    actual = text.count(old)
    if actual < count:
        raise SystemExit(f"{path}: expected >= {count} occurrences, got {actual}: {old[:80]!r}")
    text = text.replace(old, new, count if count else -1)
    p.write_text(text, encoding="utf-8", newline="\n")

# ---------- AGENTS.md ----------
p = "AGENTS.md"
replace(p, "7. 修改文档后运行对应审计（如 `.csiv/s37/doc_audit.py`、`scripts/value_dashboard.py --check`）。",
           "7. 修改文档后运行对应审计（如 `.csiv/s38/doc_audit.py`、`scripts/value_dashboard.py --check`）。")
replace(p, "`python agent/benchmark_summary.py check` 与 `python .csiv/s37/doc_audit.py`（刷新 `agent/rag/index.json` 与 `agent/rag/eval-summary.json`）。",
           "`python agent/benchmark_summary.py check` 与 `python .csiv/s38/doc_audit.py`（刷新 `agent/rag/index.json` 与 `agent/rag/eval-summary.json`）。")
replace(p, "S37 固定审计脚本切 `.csiv/s37/doc_audit.py`，S37 工具 schema `not` 与 `if/then/else` 条件校验（schema 结构/引用错误透传）、S36 工具 schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.10.0）。",
           "S38 固定审计脚本切 `.csiv/s38/doc_audit.py`，S38 工具 schema 元组 `items` 与 `patternProperties` 校验、S37 工具 schema `not` 与 `if/then/else` 条件校验（schema 结构/引用错误透传）、S36 工具 schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.11.0）。")

# ---------- .cursor/rules/spatial-ai.mdc ----------
p = ".cursor/rules/spatial-ai.mdc"
replace(p, "and run `python .csiv/s37/doc_audit.py` (S37 doc audit: `not` negation and `if/then/else` conditional branches with schema error propagation and child-detail branch errors; plus S36 `oneOf`/array `items`/`minItems`/`maxItems`/`uniqueItems`, S35 eval summary/MCP exposure and S34 eval gate; MCP 1.10.0, manifest 1.11.0; RAG tests 26, delivery tests 22, negative proof 36).",
           "and run `python .csiv/s38/doc_audit.py` (S38 doc audit: tuple `items` with positional `<label>[i]` validation and named malformed-tuple errors, plus `patternProperties` with valid-regex keys, schema-object values, declaration-order `re.search` overlay and unknown-key semantics; schema errors propagate; no `additionalItems`, remote `$ref`, `dependentRequired` or `additionalProperties` schema-object extension; plus S37 `not`/`if/then/else` conditional branches, S36 `oneOf`/array constraints, S35 eval summary/MCP exposure and S34 eval gate; MCP 1.11.0, manifest 1.12.0; RAG tests 26, delivery tests 23, negative proof 40).")

# ---------- agent/README.md ----------
p = "agent/README.md"
replace(p, "（S37 扩展 MCP 工具 schema `not` 与 `if/then/else` 条件校验至 MCP 1.10.0；S36 扩展 `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验至 MCP 1.9.0；",
           "（S38 扩展 MCP 工具 schema 元组 `items` 与 `patternProperties` 校验至 MCP 1.11.0；S37 扩展 `not` 与 `if/then/else` 条件校验至 MCP 1.10.0；S36 扩展 `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验至 MCP 1.9.0；")
s38_readme_section = """### 15. MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（S38）

- MCP `1.11.0`：`_validate_value_against_schema` 支持数组元组 `items`：列表必须非空且每项为 schema 对象（空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `invalid schema for <label>: items must be a schema object`）；数组索引 `i < len(tuple)` 用 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束（不实现 `additionalItems`）。
- 对象 `patternProperties` 必须为对象（否则 `...: patternProperties must be an object`），键须编译为合法正则（否则 `...: patternProperties pattern must be a valid regex`），值须为 schema 对象（否则 `...: patternProperties values must be schema objects`）；属性值先按 `properties[key]` 校验，再按所有 `re.search` 匹配模式声明顺序叠加校验（label `<key>`）；匹配模式的键不判未知，`additionalProperties=false` 仅对未同时命中 `properties` 与任何模式的键报 `unknown argument: <key>`；`additionalProperties` 保持布尔语义，不扩展为 schema 对象；元组/模式子 schema 的结构/引用错误原样返回。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 `1.12.0` / `S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 测试 26 项、benchmark 测试 5 项保持，负向证明 36→40 类（新增 `mcp_schema_tuple_items`、`mcp_schema_tuple_shape`、`mcp_schema_pattern_properties`、`mcp_schema_pattern_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索与 C++ 基线不变。

"""
replace(p, "## 测试与验收\n", s38_readme_section + "## 测试与验收\n")
replace(p, "python .csiv/s37/doc_audit.py\nbash agent/tests/run_agent_delivery_tests.sh",
           "python .csiv/s38/doc_audit.py\nbash agent/tests/run_agent_delivery_tests.sh")
replace(p, "测试覆盖（交付测试 22 项、benchmark 测试 5 项、RAG 测试 26 项）：",
           "测试覆盖（交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项）：")
replace(p, "- 负向门禁（36 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、",
           "- 负向门禁（40 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、")
replace(p, "`not` 否定、`if/then`、`if/else` 与条件关键字畸形，校验器均须点名失败（不改动真实仓库资产）。",
           "`not` 否定、`if/then`、`if/else` 与条件关键字畸形、schema 元组 `items`、元组形状与 `patternProperties` 合法/非法模式及值，校验器均须点名失败（不改动真实仓库资产）。")
replace(p, "交付 22 项 + benchmark 5 项 + RAG 26 项测试、S37 文档审计（`S37 DOC AUDIT OK`）；`format` 作业只做 clang-format。",
           "交付 23 项 + benchmark 5 项 + RAG 26 项测试、S38 文档审计（`S38 DOC AUDIT OK`）；`format` 作业只做 clang-format。")

# ---------- agent/knowledge/03-build-test-and-ci.md ----------
p = "agent/knowledge/03-build-test-and-ci.md"
replace(p, "交付测试 22 项、benchmark 测试 5 项、RAG 测试 26 项、`S37 DOC AUDIT OK`；S37 MCP schema `not` 与 `if/then/else` 条件校验（`_is_schema_error` 透传 schema 结构/引用错误）、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 36 类；",
           "交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项、`S38 DOC AUDIT OK`；S38 MCP schema 元组 `items` 与 `patternProperties` 校验（非空 schema 对象列表按位置 `<label>[i]` 校验，对象模式映射须合法正则与 schema 对象值并按 `re.search` 命中叠加校验，匹配模式不判未知，子 schema 结构/引用错误原样返回）、S37 MCP schema `not` 与 `if/then/else` 条件校验（`_is_schema_error` 透传 schema 结构/引用错误）、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 40 类；")

# ---------- agent/knowledge/05-csiv-workflow-and-gates.md ----------
p = "agent/knowledge/05-csiv-workflow-and-gates.md"
replace(p, "修改 schema `not`/`if/then/else` 条件关键字或工具审计脚本路径后必须复跑。",
           "修改 schema `not`/`if/then/else` 条件关键字或工具审计脚本路径后必须复跑。S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（元组必须为非空 schema 对象列表、按位置 `<label>[i]` 校验且越界元素不受约束；`patternProperties` 必须为对象、键须为合法正则、值须为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配模式声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties` 保持布尔语义），由 `.csiv/s38/doc_audit.py`、交付测试 23 项、RAG 测试 26 项与 40 类负向证明（`python .csiv/s38/negative_proof.py`）门禁；修改元组 `items`/`patternProperties` 关键字、正则编译或工具审计脚本路径后必须复跑。")
replace(p, "S37 起 MCP `not`/`if/then/else` 条件约束由 S37 审计、交付测试 22 项与 36 类负向证明门禁（最终语料默认 BM25 基线保持 1.0000/0.6278/0.7201）。",
           "S37 起 MCP `not`/`if/then/else` 条件约束由 S37 审计、交付测试 22 项与 36 类负向证明门禁（最终语料默认 BM25 基线保持 1.0000/0.6278/0.7201）；S38 起 MCP 元组 `items`/`patternProperties` 约束由 S38 审计、交付测试 23 项与 40 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6278/0.7201，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。")

# ---------- agent/knowledge/06-agent-tooling-and-mcp.md ----------
p = "agent/knowledge/06-agent-tooling-and-mcp.md"
replace(p, "执行仓库固定脚本 `.csiv/s37/doc_audit.py`", "执行仓库固定脚本 `.csiv/s38/doc_audit.py`")
replace(p, "S37 阶段交付 22 项、RAG 26 项、负向证明 36 类；当前审计 `.csiv/s37/doc_audit.py`。",
           "S37 阶段交付 22 项、RAG 26 项、负向证明 36 类；S38 阶段交付 23 项、RAG 26 项、负向证明 40 类；当前审计 `.csiv/s38/doc_audit.py`。")
s38_kb_section = """### MCP 工具 Schema 元组 `items` 与 `patternProperties` 约束（S38）

- `_validate_value_against_schema` 支持数组元组 `items`：列表必须为非空列表且每项为 schema 对象；空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `invalid schema for <label>: items must be a schema object`；数组索引 `i < len(tuple)` 按 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束（不实现 `additionalItems`）。
- 对象 `patternProperties` 必须为对象（否则 `invalid schema for <label>: patternProperties must be an object`），键须为合法正则（否则 `...: patternProperties pattern must be a valid regex`），值须为 schema 对象（否则 `...: patternProperties values must be schema objects`）；属性先按 `properties[key]` 校验，再按所有 `re.search` 匹配模式声明顺序叠加校验（label `<key>`）；匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配任何 `properties` 与模式的键报 `unknown argument: <key>`；`additionalProperties` 仅保持布尔语义；元组/模式子 schema 的 schema 结构/引用错误原样透传。
- `run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项、RAG 26 项、benchmark 5 项、负向证明 40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）。

"""
replace(p, "### MCP 工具 Schema 字符串约束扩展（S32）", s38_kb_section + "### MCP 工具 Schema 字符串约束扩展（S32）")
replace(p, "`python .csiv/s37/doc_audit.py`；负向测试通过临时副本突变",
           "`python .csiv/s38/doc_audit.py`；负向测试通过临时副本突变")
replace(p, "交付测试 22 项、benchmark 测试 5 项、RAG 测试 26 项与\n  `S37 DOC AUDIT OK`；`format` 作业只做 clang-format。",
           "交付测试 23 项、benchmark 测试 5 项、RAG 测试 26 项与\n  `S38 DOC AUDIT OK`；`format` 作业只做 clang-format。")

# ---------- agent/skills/spatial-ai/SKILL.md ----------
p = "agent/skills/spatial-ai/SKILL.md"
replace(p, "   python .csiv/s37/doc_audit.py\n   python .csiv/s37/negative_proof.py",
           "   python .csiv/s38/doc_audit.py\n   python .csiv/s38/negative_proof.py")
replace(p, "- `run_doc_audit`：执行固定 S37 文档/清单/CI 审计脚本并返回退出码与输出尾部。",
           "- `run_doc_audit`：执行固定 S38 文档/清单/CI 审计脚本并返回退出码与输出尾部。")
replace(p, "- 边界契约（S32/S33/S36/S37）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern`、本地 `$ref`/`allOf`/`anyOf`/`oneOf`/数组约束及 `not`/`if/then/else` 条件约束（拒绝外部/缺失/循环引用与畸形组合/条件关键字，`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传，无 `type` 子 schema 的长度/模式/范围按值类型生效）并以 `isError=true` 点名；",
           "- 边界契约（S32/S33/S36/S37/S38）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern`、本地 `$ref`/`allOf`/`anyOf`/`oneOf`/数组约束（含元组 `items` 按位置校验 `<label>[i]`，额外元素不受元组约束）、对象 `patternProperties`（合法正则键与 schema 对象值，`re.search` 匹配按声明顺序叠加校验，匹配模式不判未知）及 `not`/`if/then/else` 条件约束（拒绝外部/缺失/循环引用与畸形组合/条件关键字，`_is_schema_error` 使新关键字子 schema 的 schema 结构/引用错误透传，无 `type` 子 schema 的长度/模式/范围按值类型生效）并以 `isError=true` 点名；")
replace(p, "RAG 测试 26 项、交付测试 22 项、负向证明 36 类。",
           "RAG 测试 26 项、交付测试 23 项、负向证明 40 类。")
replace(p, "- MCP `not`/条件约束（S37）：`not` 必须为 schema 对象，命中报 `<label> must not match the not schema`；`if/then/else` 形状错误点名，命中走 `then`/未命中走 `else`、缺失分支放行、分支错误保留子字段错误、无 `if` 时合法分支忽略；子 schema 的 schema 结构/引用错误透传，仅本地 `$ref`。",
           "- MCP `not`/条件约束（S37）：`not` 必须为 schema 对象，命中报 `<label> must not match the not schema`；`if/then/else` 形状错误点名，命中走 `then`/未命中走 `else`、缺失分支放行、分支错误保留子字段错误、无 `if` 时合法分支忽略；子 schema 的 schema 结构/引用错误透传，仅本地 `$ref`。\n- MCP 元组 `items`/对象 `patternProperties`（S38）：元组 `items` 须为非空 schema 对象列表（空列表/含非对象元素点名，标量畸形保持旧文案），数组按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受约束；`patternProperties` 须为对象、键为合法正则、值为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回。")

# ---------- agent/skills/spatial-ai-release/SKILL.md ----------
p = "agent/skills/spatial-ai-release/SKILL.md"
replace(p, "交付 22 项/benchmark 5 项/RAG 26 项测试与 S37 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、S35 `agent/rag/eval-summary.json` 摘要新鲜度/通过门禁与只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S37 MCP schema `not` 与 `if/then/else` 条件校验、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S33 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 36 类负向证明），",
           "交付 23 项/benchmark 5 项/RAG 26 项测试与 S38 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、S35 `agent/rag/eval-summary.json` 摘要新鲜度/通过门禁与只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、S37 MCP schema `not` 与 `if/then/else` 条件校验、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S33 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 40 类负向证明），")
replace(p, "`python .csiv/s37/negative_proof.py`、`python .csiv/s37/doc_audit.py`",
           "`python .csiv/s38/negative_proof.py`、`python .csiv/s38/doc_audit.py`")

print("docs-sync-rest-ok")