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

# ---------- docs/design-development-process-overview.md ----------
p = "docs/design-development-process-overview.md"
replace(p, "每个 sprint（S0–S37）", "每个 sprint（S0–S38）")
replace(p, "当前收口报告见 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)（S37）、",
           "当前收口报告见 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38）、[s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)（S37）、")
replace(p, "更新日期：2026-12-28（S37 收口，覆盖 S0–S37 逐版本设计过程）。",
           "更新日期：2026-12-30（S38 收口，覆盖 S0–S38 逐版本设计过程）。")
replace(p, "## 3. S0–S37 演进概要", "## 3. S0–S38 演进概要")
s38_row = (
    "| S38 | 2026-12-30 | MCP 工具 schema 元组 `items` 与 `patternProperties` 校验 | "
    "MCP 1.11.0：`_validate_value_against_schema` 新增数组元组 `items`（非空 schema 对象列表；按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受元组约束，畸形列表/元素点名单）与对象 `patternProperties`（对象映射、合法正则与 schema 对象校验；`re.search` 命中按声明顺序叠加校验，与 `properties` 同键叠加，匹配模式不判未知）；"
    "`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项 + RAG 26 项 + benchmark 5 项 + 40 类负向证明；manifest 1.12.0/S38；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n"
)
needle = "| S37 | 2026-12-28 | MCP 工具 schema `not` 与 `if/then/else` 条件校验 |"
idx = (ROOT / p).read_text(encoding="utf-8").find(needle)
if idx < 0:
    raise SystemExit("S37 table row not found")
text = (ROOT / p).read_text(encoding="utf-8")
(ROOT / p).write_text(text[:idx] + s38_row + text[idx:], encoding="utf-8", newline="\n")
replace(p, "## 4. 各版本设计开发过程（S0–S37）", "## 4. 各版本设计开发过程（S0–S38）")

s38_section = """### 4.40 S38 — MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（2026-12-30，S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION）
- **上游信号**：S37 收口候选「MCP 远程 `$ref`、元组 `items` 与 `patternProperties` 约束」；S31–S37 已把工具参数校验收敛到 `inputSchema` 单一事实源，但 `items` 仍仅支持单一 schema 对象、对象仍仅支持固定 `properties`。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s38/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `additionalItems`、远程 `$ref`、`dependentRequired`、`additionalProperties` schema 对象扩展，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s38/规格卡.md` 锁定 S38-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **元组 `items`**：`items` 为 schema 对象时沿用 S36；为列表时必须为非空且每项为 schema 对象：空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持旧文案 `invalid schema for <label>: items must be a schema object`；数组索引 `i < len(tuple)` 用 `tuple[i]` 校验，label 为 `<label>[i]`，额外元素不受元组约束。
  - **`patternProperties`**：必须为对象，否则 `invalid schema for <label>: patternProperties must be an object`；键必须是合法正则，否则 `invalid schema for <label>: patternProperties pattern must be a valid regex`；值必须是 schema 对象，否则 `invalid schema for <label>: patternProperties values must be schema objects`；对象属性先按 `properties[key]` 校验（label `<key>`），再对所有 `re.search` 匹配的 `patternProperties` 按声明顺序逐一校验（label `<key>`）；未命中 `properties` 与任何 pattern 且 `additionalProperties=false` 报 `unknown argument: <key>`，匹配 pattern 的键不判未知；`additionalProperties` 仅保持布尔语义；模式/元组子 schema 的 schema 结构/引用错误原样返回。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.11.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s38/doc_audit.py`；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 26 项、benchmark 5 项保持；负向证明 36→40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.12.0/S38（`mcp.server_version=1.11.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s38/doc_audit.py`）；CI `agent-delivery` 切 S38 审计。
  - **文档**：新增本 §4.40 与 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 23/23`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、负向证明 40/40 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S38 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S38_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s38/evidence/ci-two-green.json`、`.csiv/s38/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 23 tests`/`Ran 5 tests`/`Ran 26 tests`、`S38 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

"""
replace(p, "\n\n## 5. 交付前验证与质量门禁", "\n" + s38_section + "## 5. 交付前验证与质量门禁")
replace(p, "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：",
           "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：")
replace(p, "S37 起 MCP 校验器补齐 `not` 与 `if/then/else` 条件校验（`_is_schema_error` 使 schema 结构/引用错误透传，分支保留子字段错误），交付测试 22 项、负向证明 36 类，`agent-delivery` 切 S37 审计。",
           "S37 起 MCP 校验器补齐 `not` 与 `if/then/else` 条件校验（`_is_schema_error` 使 schema 结构/引用错误透传，分支保留子字段错误），交付测试 22 项、负向证明 36 类，`agent-delivery` 切 S37 审计；S38 起 MCP 校验器补齐元组 `items`（按位置校验 `<label>[i]`，畸形元组点名单）与 `patternProperties`（`re.search` 匹配按声明顺序叠加校验，非法正则/非对象值点名单，匹配模式不判未知），交付测试 23 项、负向证明 40 类，`agent-delivery` 切 S38 审计。")
replace(p, "## 6. 当前状态与后续（2026-12-28 S37）", "## 6. 当前状态与后续（2026-12-30 S38）")
replace(p, "S0–S37 全部收口；", "S0–S38 全部收口；")
replace(p, "Agent 交付包测试 22 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项在 Windows/WSL 均通过、负向证明 36 类。",
           "Agent 交付包测试 23 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项在 Windows/WSL 均通过、负向证明 40 类。")
replace(p, "- **S34/S35/S36/S37 交付与下一步候选**：", "- **S34/S35/S36/S37/S38 交付与下一步候选**：")
replace(p, "、`docs/s37-mcp-schema-conditional-negation-report.md`。后续候选：S36 已落地 `oneOf`/`items`/`minItems`/`maxItems`/`uniqueItems` 本地 schema 约束；S37 已落地 `not` 与 `if/then/else` 条件约束（`_is_schema_error` 透传 schema 结构/引用错误）；RAG 评测摘要历史趋势/更多指标或摘要资源过滤扩展（须另立 ADR 与规格）；Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 远程 `$ref`、元组 `items` 与 `patternProperties` 约束（如需引入须另立规格与测试，并明确安全/契约边界）；",
           "、`docs/s37-mcp-schema-conditional-negation-report.md`、`docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`。后续候选：S36 已落地 `oneOf`/`items`/`minItems`/`maxItems`/`uniqueItems` 本地 schema 约束；S37 已落地 `not` 与 `if/then/else` 条件约束（`_is_schema_error` 透传 schema 结构/引用错误）；S38 已落地数组元组 `items` 与对象 `patternProperties` 约束（`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展仍为候选，须另立规格与测试并明确安全/契约边界）；RAG 评测摘要历史趋势/更多指标或摘要资源过滤扩展（须另立 ADR 与规格）；Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；")
replace(p, "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s36/verify.sh\n```",
           "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s36/verify.sh\n\n# 22) S38 MCP 工具 Schema 元组 `items` 与 `patternProperties` 校验（Windows 或 WSL）\npython agent/tests/test_agent_delivery.py -v\npython agent/rag/tests/test_rag.py -v\npython .csiv/s38/negative_proof.py\npython .csiv/s38/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s38/verify.sh\n```")
replace(p, "  [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)、\n  [agent/README.md](../agent/README.md)",
           "  [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)、\n  [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)、\n  [agent/README.md](../agent/README.md)")

# ---------- docs/roadmap.md ----------
p = "docs/roadmap.md"
replace(p, "现状基线（Baseline，2026-12-28 S37 复核）", "现状基线（Baseline，2026-12-30 S38 复核）")
replace(p, "S1–S37 见 sprints 记录；", "S1–S38 见 sprints 记录；")
replace(p, "S37 扩展 MCP schema `not` 与 `if/then/else` 条件校验（1.10.0，manifest 1.11.0/S37，交付测试 22 项、负向证明 36 类，关键字形状与 schema 结构/引用错误透传，仅本地 `$ref`）；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S37 |",
           "S37 扩展 MCP schema `not` 与 `if/then/else` 条件校验（1.10.0，manifest 1.11.0/S37，交付测试 22 项、负向证明 36 类，关键字形状与 schema 结构/引用错误透传，仅本地 `$ref`）；S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（1.11.0，manifest 1.12.0/S38，交付测试 23 项、负向证明 40 类，非空 schema 元组按位置校验、对象模式映射按 `re.search` 命中叠加且非法正则/值点名，未实现 `additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展）；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S38 |")
replace(p, "文档新增 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)。",
           "文档新增 [s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)。\n\nS38（2026-12-30）：`S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`——MCP 升 1.11.0：`_validate_value_against_schema` 支持 `items` 元组（非空 schema 对象列表；空列表与含非对象元素点名单；按位置 `tuple[i]` 校验 `<label>[i]`，额外元素不受约束；标量畸形保持旧文案）与 `patternProperties`（必须为对象，键须为合法正则，值须为 schema 对象；属性先按 `properties` 校验再按所有 `re.search` 匹配模式声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回）；`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 1.12.0/S38；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 测试 26 项、benchmark 5 项保持，负向证明 36→40 类（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)。")

# ---------- docs/sprints.md ----------
p = "docs/sprints.md"
text = (ROOT / p).read_text(encoding="utf-8").rstrip("\n") + "\n\n"
s38_sprint = """### S38（2026-12-30，S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION）
- **上游信号**：S37 收口候选「MCP 远程 `$ref`、元组 `items` 与 `patternProperties` 约束」；S31–S37 已建立 `inputSchema` 单一事实源与本地 `$ref`/`allOf`/`anyOf`/`oneOf`/`not`/`if/then/else`，但 `items` 仅单一 schema、对象仅固定 `properties`。
- **Delivery**：MCP 1.11.0：`_validate_value_against_schema` 新增数组元组 `items`（列表必须非空且每项为 schema 对象；空列表报 `invalid schema for <label>: items tuple must be a non-empty list of schema objects`，含非对象元素报 `invalid schema for <label>: items tuple must contain schema objects`，标量畸形保持 `items must be a schema object`；`i < len(tuple)` 用 `tuple[i]` 校验 `<label>[i]`，额外元素不受元组约束）与 `patternProperties`（必须为对象，否则 `...: patternProperties must be an object`；键须为合法正则，否则 `...: patternProperties pattern must be a valid regex`；值须为 schema 对象，否则 `...: patternProperties values must be schema objects`；属性先按 `properties[key]` 再按所有 `re.search` 匹配模式声明顺序校验，label `<key>`；匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回）；`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；`agent/manifest.json` 升 1.12.0/S38；交付测试 22→23 项（新增 `test_mcp_schema_tuple_items_and_pattern_properties`），RAG 26 项、benchmark 5 项、36→40 类负向证明（新增 `mcp_schema_tuple_items`/`mcp_schema_tuple_shape`/`mcp_schema_pattern_properties`/`mcp_schema_pattern_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S38 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 23/23、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、40 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S38 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S38 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S38_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s38/evidence/ci-two-green.json` 与 `.csiv/s38/执行报告.md` §6。
"""
(ROOT / p).write_text(text + s38_sprint, encoding="utf-8", newline="\n")

# ---------- README.md ----------
p = "README.md"
replace(p, "- [S37 MCP schema not and conditional validation report](docs/s37-mcp-schema-conditional-negation-report.md)",
           "- [S38 MCP schema tuple items and patternProperties report](docs/s38-mcp-schema-tuple-items-pattern-properties-report.md) — MCP 1.11.0 adds tuple `items` (non-empty list of schema objects; positional `<label>[i]` validation; extra elements unconstrained; named malformed-tuple errors) and `patternProperties` (object map with valid-regex keys and schema-object values; `re.search` matches validated in declaration order alongside `properties`; matched keys are not unknown; schema errors propagate; no `additionalItems`, remote `$ref`, `dependentRequired` or `additionalProperties` schema-object extension), `run_doc_audit` moves to `.csiv/s38/doc_audit.py`; manifest 1.12.0/S38; delivery tests 23, RAG tests 26, benchmark tests 5, 40-class negative proof; no C++ changes (`ISpatialIndex` stays L2)\n- [S37 MCP schema not and conditional validation report](docs/s37-mcp-schema-conditional-negation-report.md)")
replace(p, "S0–S37 evolution", "S0–S38 evolution")

# ---------- docs/README.zh-CN.md ----------
p = "docs/README.zh-CN.md"
replace(p, "[s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)",
           "[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38：MCP 1.11.0 支持数组元组 `items`（非空 schema 对象列表，按位置校验 `<label>[i]`，额外元素不受约束，畸形元组点名单）与对象 `patternProperties`（合法正则键与 schema 对象值，`re.search` 命中按声明顺序叠加校验且与 `properties` 同键叠加，匹配模式不判未知，子 schema 结构/引用错误原样返回；不支持 `additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展），`run_doc_audit` 切 `.csiv/s38/doc_audit.py`；交付测试 23 项 + RAG 测试 26 项 + benchmark 5 项 + 40 类负向证明；manifest 1.12.0/S38；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n[s37-mcp-schema-conditional-negation-report.md](s37-mcp-schema-conditional-negation-report.md)")
replace(p, "S0–S37 演进", "S0–S38 演进")

# ---------- CHANGELOG.md ----------
p = "CHANGELOG.md"
replace(p, "- S37: MCP tool schema `not` and `if/then/else` conditional validation",
           "- S38: MCP tool schema tuple `items` and `patternProperties` validation (`S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION`) — MCP 1.11.0 extends `_validate_value_against_schema` with tuple `items` (a list must be a non-empty list of schema objects; errors `invalid schema for <label>: items tuple must be a non-empty list of schema objects` and `invalid schema for <label>: items tuple must contain schema objects`; scalar malformed values keep `invalid schema for <label>: items must be a schema object`; array index `i < len(tuple)` is validated against `tuple[i]` as `<label>[i]`, extra elements are unconstrained; no `additionalItems`) and `patternProperties` (must be an object; keys must compile as regexes; values must be schema objects; property values are first validated by `properties[key]` then by every matching `patternProperties` entry in declaration order using `re.search` with label `<key>`; matched keys are not reported unknown under `additionalProperties=false`; schema errors inside pattern/tuple subschemas propagate unchanged); `run_doc_audit` switches to `.csiv/s38/doc_audit.py`; manifest 1.12.0/S38; delivery tests 22→23 (`test_mcp_schema_tuple_items_and_pattern_properties`), RAG tests 26, benchmark tests 5, 36→40-class negative proof (`mcp_schema_tuple_items`, `mcp_schema_tuple_shape`, `mcp_schema_pattern_properties`, `mcp_schema_pattern_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S38 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`.\n- S37: MCP tool schema `not` and `if/then/else` conditional validation")

# ---------- AGENTS.md ----------
p = "AGENTS.md"
replace(p, "- 修改文档后运行对应审计（如 `.csiv/s37/doc_audit.py`、`scripts/value_dashboard.py --check`）。",
           "- 修改文档后运行对应审计（如 `.csiv/s38/doc_audit.py`、`scripts/value_dashboard.py --check`）。")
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
           "- MCP `not`/条件约束（S37）：`not` 必须为 schema 对象，命中报 `<label> must not match the not schema`；`if/then/else` 形状错误点名，命中走 `then`/未命中走 `else`、缺失分支放行、分支错误保留子字段错误、无 `if` 时合法分支忽略；子 schema 的 schema 结构/引用错误透传，仅本地 `$ref`。\n- MCP 元组 `items`/对象 `patternProperties`（S38）：元组 `items` 须为非空 schema 对象列表（空列表/含非对象元素点名，标量畸形保持旧文案），数组按位置 `tuple[i]` 校验 `<label>[i]`，越界元素不受约束；`patternProperties` 须为对象、键为合法正则、值为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配模式声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties=false` 仅对未匹配键报 `unknown argument: <key>`，子 schema 结构/引用错误原样返回。")

# ---------- agent/skills/spatial-ai-release/SKILL.md ----------
p = "agent/skills/spatial-ai-release/SKILL.md"
replace(p, "交付 22 项/benchmark 5 项/RAG 26 项测试与 S37 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、S35 `agent/rag/eval-summary.json` 摘要新鲜度/通过门禁与只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S37 MCP schema `not` 与 `if/then/else` 条件校验、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S33 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 36 类负向证明），",
           "交付 23 项/benchmark 5 项/RAG 26 项测试与 S38 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、S35 `agent/rag/eval-summary.json` 摘要新鲜度/通过门禁与只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S38 MCP schema 元组 `items` 与 `patternProperties` 校验、S37 MCP schema `not` 与 `if/then/else` 条件校验、S36 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验、S33 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 40 类负向证明），")
replace(p, "`python .csiv/s37/negative_proof.py`、`python .csiv/s37/doc_audit.py`",
           "`python .csiv/s38/negative_proof.py`、`python .csiv/s38/doc_audit.py`")

print("docs-sync-ok")