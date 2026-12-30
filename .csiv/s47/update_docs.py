from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def patch(rel, pairs, append="", prepend_before=None, insert_before=None, insert_after=None):
    p = ROOT / rel
    s = p.read_text(encoding="utf-8")
    for a, b in pairs:
        s = s.replace(a, b)
    if append:
        if not s.endswith("\n"):
            s += "\n"
        s += append
    if insert_before and prepend_before:
        s = s.replace(prepend_before, insert_before + prepend_before, 1)
    if insert_after and insert_after in s:
        s = s.replace(insert_after, insert_after + insert_before, 1)
    p.write_text(s, encoding="utf-8")

# Report literal token
patch("docs/s47-mcp-schema-type-union-null-report.md", [
    ("范围严格限定为", "英文摘要：S47 type union and null validation（`type` 联合与 `null` 类型校验）。\n\n范围严格限定为"),
])

# Overview
overview_sec = """### 4.49 S47 — MCP 工具 Schema `type` 联合与 `null` 类型校验（2026-12-30，S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION）
- **上游信号**：S46 收口候选「JSON Schema `type` 联合与 `null` 类型」；`_schema_type_ok` 仅识别六种类型且未知类型兜底返回 `True`，`"null"` 与未知类型字符串被静默放行，`type` 数组联合未被支持，因此新增 S47 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s47/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref` 与 `$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s47/规格卡.md` 锁定 S47-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V9；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **合法类型集合与 `null`**：新增 `_SCHEMA_TYPES = ("string", "integer", "number", "boolean", "object", "array", "null")`；`_schema_type_ok` 增加 `null` 仅匹配 `None`，未知类型返回 `False`；既有 `number` 排除 bool、`integer` 排除 bool 的语义保持不变。
  - **`type` 形状校验**：`type` 必须为字符串或非空字符串列表；非字符串/非列表报 `invalid schema for <label>: type must be a string or list of strings`，空列表报 `invalid schema for <label>: type must be a non-empty list of valid JSON Schema types`，列表含非字符串报 `invalid schema for <label>: type list must contain strings`，未知类型名报 `invalid schema for <label>: unknown type: <name>`。
  - **联合类型值校验与顺序**：单类型保持 `<label> must be <type>`；联合类型按声明顺序匹配任一类型即放行，全部不匹配报 `<label> must be one of: <t1>, <t2>, ...`；`type` 形状/值校验位于组合器/条件块之后、`const`/`enum` 形状校验之前，`type` 值错误先于 `const` 值错误；对象/数组关键字继续按值类型分支执行。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.20.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s47/doc_audit.py`；交付测试 31→32 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 26 项、benchmark 5 项保持；负向证明 76→80 类（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.21.0/S47（`mcp.server_version=1.20.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s47/doc_audit.py`）；CI `agent-delivery` 切 S47 审计。
  - **文档**：新增本 §4.49、[s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md) 与 `.csiv/s47/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 32/32`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 80/80 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526`、`embedding enabled=false active=false backend=none`、`S47 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S47_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s47/evidence/ci-two-green.json`、`.csiv/s47/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 32 tests`/`Ran 5 tests`/`Ran 26 tests`、`S47 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

"""
ov_s47_row = "| S47 | 2026-12-30 | MCP 工具 Schema `type` 联合与 `null` 类型校验 | MCP 1.20.0：`_validate_value_against_schema` 支持合法类型集合与 `null`，`type` 形状校验（非字符串非列表/空列表/非字符串元素/未知类型名分别点名），`type` 联合按声明顺序匹配任一类型、失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；manifest 1.21.0/S47；交付测试 32 项 + RAG 26 项 + benchmark 5 项 + 80 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n"
ov_pairs = [
    ("S0–S46", "S0–S47"),
    ("当前收口报告见 [s46-mcp-schema-unevaluated-properties-items-report.md](s46-mcp-schema-unevaluated-properties-items-report.md)（S46）、",
     "当前收口报告见 [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)（S47）、[s46-mcp-schema-unevaluated-properties-items-report.md](s46-mcp-schema-unevaluated-properties-items-report.md)（S46）、"),
    ("更新日期：2026-12-30（S46 收口，覆盖 S0–S47 逐版本设计过程）", "更新日期：2026-12-30（S47 收口，覆盖 S0–S47 逐版本设计过程）"),
    ("S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46 收口", "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47 收口"),
    ("，交付测试 31 项、负向证明 76 类，`agent-delivery` 切 S46 审计。", "，交付测试 31 项、负向证明 76 类，`agent-delivery` 切 S46 审计；S47 起 MCP 校验器补齐 `type` 形状校验（非字符串/非列表、空列表、非字符串元素、未知类型名点名）、`null` 类型与 `type` 联合（任一类型匹配放行，失败报 `must be one of: ...`），`type` 形状/值校验先于 `const`/`enum` 形状校验，交付测试 32 项、负向证明 80 类，`agent-delivery` 切 S47 审计。"),
    ("## 6. 当前状态与后续（2026-12-30 S46）", "## 6. 当前状态与后续（2026-12-30 S47）"),
    ("Agent 交付包测试 31 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项通过、负向证明 76 类。", "Agent 交付包测试 32 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项通过、负向证明 80 类。"),
    ("- **S34–S46 交付与下一步候选**", "- **S34–S47 交付与下一步候选**"),
    ("等等。", "等等。"),
    ("docs/s46-mcp-schema-unevaluated-properties-items-report.md`。后续候选：", "docs/s46-mcp-schema-unevaluated-properties-items-report.md`、`docs/s47-mcp-schema-type-union-null-report.md`。后续候选："),
    ("S46 已落地 `unevaluatedProperties` 与 `unevaluatedItems` 及求值注记收集（远程 `$ref` 与 `$dynamicRef` 仍为候选，须另立规格与测试并明确安全/契约边界）；",
     "S46 已落地 `unevaluatedProperties` 与 `unevaluatedItems` 及求值注记收集；S47 已落地 `type` 联合、`null` 类型与合法类型/形状校验（`type union` 支持 `['string', 'null']` 等声明顺序匹配，未知类型/空列表/非字符串元素均点名），远程 `$ref` 与 `$dynamicRef` 仍为候选（须另立规格与测试并明确安全/契约边界）；"),
]
p = ROOT / "docs/design-development-process-overview.md"
s = p.read_text(encoding="utf-8")
for a, b in ov_pairs:
    s = s.replace(a, b)
# insert table row after S46 table row
marker = "| S46 | 2026-12-30 | MCP 工具 Schema `unevaluatedProperties` 与 `unevaluatedItems` 校验 |"
idx = s.find(marker)
if idx != -1 and "| S47 | 2026-12-30 |" not in s:
    end = s.find("\n", idx)
    s = s[:end+1] + ov_s47_row + s[end+1:]
# insert §4.49 before §5
if "### 4.49 S47" not in s:
    s = s.replace("## 5. 交付前验证与质量门禁", overview_sec + "## 5. 交付前验证与质量门禁", 1)
p.write_text(s, encoding="utf-8")

# Roadmap
roadmap_s47 = "S47（2026-12-30）：`S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION`——MCP 升 1.20.0：`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状校验（非字符串/非列表、空列表、非字符串元素、未知类型名分别报 `invalid schema for <label>: type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`），`type` 联合（`type union`，按声明顺序匹配任一类型，失败报 `<label> must be one of: ...`），`type` 形状与值校验先于 `const`/`enum` 形状校验；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；`agent/manifest.json` 升 1.21.0/S47；交付测试 31→32 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 26 项、benchmark 5 项、76→80 类负向证明（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S47 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`$dynamicRef`；文档新增 [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)。\n"
p = ROOT / "docs/roadmap.md"
s = p.read_text(encoding="utf-8")
s = s.replace("S46 复核", "S47 复核").replace("S1–S46 见 sprints 记录", "S1–S47 见 sprints 记录")
s = s.replace("；默认零依赖、H3/空间索引/PostGIS 可选", "；S47 扩展 MCP schema `type` 联合、`null` 类型与合法类型/形状校验（1.20.0，manifest 1.21.0/S47，交付测试 32 项、负向证明 80 类，`type union` 按声明顺序匹配、未知类型/空列表/非字符串元素点名，`null` 仅匹配 `None`）；默认零依赖、H3/空间索引/PostGIS 可选")
if "S47（2026-12-30）" not in s:
    if not s.endswith("\n"):
        s += "\n"
    s += "\n" + roadmap_s47
p.write_text(s, encoding="utf-8")

# Sprints
sprints_s47 = """
### S47（2026-12-30，S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION）
- **上游信号**：S46 收口候选「JSON Schema `type` 联合与 `null` 类型」；`_schema_type_ok` 仅识别六种类型且未知类型静默放行，`"null"` 与未知类型字符串未被校验，`type` 数组联合未支持。
- **Delivery**：MCP 1.20.0：`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状校验（非字符串/非列表、空列表、非字符串元素、未知类型名分别报 `invalid schema for <label>: type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`），`type` 联合（`type union`，按声明顺序匹配任一类型，失败报 `<label> must be one of: ...`）；`type` 形状与值校验先于 `const`/`enum` 形状校验，对象/数组关键字按值类型分支执行；不实现远程 `$ref` 与 `$dynamicRef`；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；`agent/manifest.json` 升 1.21.0/S47；交付测试 31→32 项（新增 `test_mcp_schema_type_union_and_null_validation`），RAG 26 项、benchmark 5 项、76→80 类负向证明（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S47 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 32/32、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、80 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526`、`embedding enabled=false active=false backend=none`、`S47 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S47 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S47_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s47/evidence/ci-two-green.json` 与 `.csiv/s47/执行报告.md` §6。
"""
patch("docs/sprints.md", [], append=sprints_s47.strip() + "\n")

# README
readme_s47 = "- [S47 MCP schema type union and null report](docs/s47-mcp-schema-type-union-null-report.md) — MCP 1.20.0 adds the `type union` and `null` type validation: valid JSON Schema types are `string`/`integer`/`number`/`boolean`/`object`/`array`/`null` (`null` accepts only `None`), `type` shape errors name non-string/non-list, empty lists, non-string list elements and unknown type names, and union types match any declared member in order (`arguments must be one of: string, null`); `type` shape/value checks precede `const`/`enum` shape checks; `run_doc_audit` moves to `.csiv/s47/doc_audit.py`; manifest 1.21.0/S47; delivery tests 32, RAG tests 26, benchmark tests 5, 80-class negative proof; no C++ changes (`ISpatialIndex` stays L2)\n"
p = ROOT / "README.md"
s = p.read_text(encoding="utf-8")
s = s.replace("S0–S46", "S0–S47").replace("S0–S46 evolution", "S0–S47 evolution")
if "s47-mcp-schema-type-union-null-report.md" not in s:
    marker = "- [S46 MCP schema unevaluatedProperties and unevaluatedItems report]"
    s = s.replace(marker, readme_s47 + marker, 1)
p.write_text(s, encoding="utf-8")

# README.zh
readmezh_s47 = "- [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)（S47：MCP 1.20.0 支持 `type union` 与 `null` 类型校验：合法类型集合为 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状校验对非字符串/非列表、空列表、非字符串元素与未知类型名分别点名，联合类型按声明顺序匹配任一类型、失败报 `arguments must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验；不实现远程 `$ref`/`$dynamicRef`），`run_doc_audit` 切 `.csiv/s47/doc_audit.py`；交付测试 32 项 + RAG 测试 26 项 + benchmark 5 项 + 80 类负向证明；manifest 1.21.0/S47；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n"
p = ROOT / "docs/README.zh-CN.md"
s = p.read_text(encoding="utf-8")
s = s.replace("S0–S46", "S0–S47")
if "s47-mcp-schema-type-union-null-report.md" not in s:
    marker = "- [s46-mcp-schema-unevaluated-properties-items-report.md]"
    s = s.replace(marker, readmezh_s47 + marker, 1)
p.write_text(s, encoding="utf-8")

# CHANGELOG
changelog_s47 = "- S47: MCP tool schema `type` union and `null` validation (`S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION`) — MCP 1.20.0 extends `_validate_value_against_schema` with the valid JSON Schema type set `string`/`integer`/`number`/`boolean`/`object`/`array`/`null` (`null` accepts only `None`), `type` shape validation (`type` must be a string or list of strings -> `invalid schema for <label>: type must be a string or list of strings`, empty list -> `type must be a non-empty list of valid JSON Schema types`, non-string list elements -> `type list must contain strings`, unknown single or list type names -> `unknown type: <name>`), and `type union` matching in declared order with `must be one of: <types>` on mismatch; `type` shape and value checks precede `const`/`enum` shape checks; no remote `$ref` or `$dynamicRef`; `run_doc_audit` switches to `.csiv/s47/doc_audit.py`; manifest 1.21.0/S47; delivery tests 31→32 (`test_mcp_schema_type_union_and_null_validation`), RAG tests 26, benchmark tests 5, 76→80-class negative proof (`mcp_schema_type_null`, `mcp_schema_type_null_guard`, `mcp_schema_type_union`, `mcp_schema_type_union_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S47 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s47-mcp-schema-type-union-null-report.md`.\n"
p = ROOT / "CHANGELOG.md"
s = p.read_text(encoding="utf-8")
if "S47-MCP-SCHEMA-TYPE-UNION-AND-NULL-VALIDATION" not in s:
    marker = "- S46: MCP tool schema `unevaluatedProperties`"
    s = s.replace(marker, changelog_s47 + marker, 1)
p.write_text(s, encoding="utf-8")

# agent/README.md
p = ROOT / "agent/README.md"
s = p.read_text(encoding="utf-8")
s = s.replace(".csiv/s46/doc_audit.py", ".csiv/s47/doc_audit.py")
s = s.replace("交付测试 31 项", "交付测试 32 项").replace("交付 31 项", "交付 32 项")
s = s.replace("负向门禁（76 类）", "负向门禁（80 类）")
s = s.replace("S46 文档审计（`S46 DOC AUDIT OK`）", "S47 文档审计（`S47 DOC AUDIT OK`）")
s = s.replace("S45 文档审计", "S47 文档审计").replace("S45 DOC AUDIT OK", "S47 DOC AUDIT OK")
sect = """
## S47 MCP 工具 Schema `type` 联合与 `null` 校验

- MCP `1.20.0`：`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`，`number`/`integer` 保持排除 bool），并新增 `type union` 按声明顺序匹配（失败报 `arguments must be one of: ...`）。
- `type` 形状错误：非字符串/非列表报 `invalid schema for <label>: type must be a string or list of strings`，空列表报 `type must be a non-empty list of valid JSON Schema types`，列表含非字符串报 `type list must contain strings`，未知类型名报 `unknown type: <name>`；`type` 形状/值校验先于 `const`/`enum` 形状校验。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s47/doc_audit.py`（`S47 DOC AUDIT OK`）；交付测试 32 项、RAG 测试 26 项、benchmark 测试 5 项、负向证明 80 类（新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`）；不实现远程 `$ref`/`$dynamicRef`。
"""
s = s.replace("## 测试与验收", sect + "\n## 测试与验收", 1)
# append S47 negative proof mention at end of negative bullet
s = s.replace("`unevaluatedProperties`/`unevaluatedItems` 的布尔/schema 对象值约束、形状错误、顺序与 `$ref`/组合器/`contains` 注记，校验器均须点名失败",
              "`unevaluatedProperties`/`unevaluatedItems` 的布尔/schema 对象值约束、形状错误、顺序与 `$ref`/组合器/`contains` 注记、`type` 形状/null/type union（`type union` 声明顺序匹配与 `null` 仅匹配 `None`），校验器均须点名失败")
p.write_text(s, encoding="utf-8")

# AGENTS.md
p = ROOT / "AGENTS.md"
s = p.read_text(encoding="utf-8")
s = s.replace(".csiv/s46/doc_audit.py", ".csiv/s47/doc_audit.py")
s = s.replace("S46 固定审计脚本切 `.csiv/s47/doc_audit.py`，S46 工具 schema `unevaluatedProperties`/`unevaluatedItems` 校验",
              "S47 固定审计脚本切 `.csiv/s47/doc_audit.py`，S47 工具 schema `type` 联合/`null` 类型与合法类型集合校验（`type union` 按声明顺序匹配，未知类型/空列表/非字符串元素点名），S46 工具 schema `unevaluatedProperties`/`unevaluatedItems` 校验")
s = s.replace("MCP 1.19.0）。", "MCP 1.20.0）。")
p.write_text(s, encoding="utf-8")

# Cursor rules
p = ROOT / ".cursor/rules/spatial-ai.mdc"
s = p.read_text(encoding="utf-8")
cursor_line = ("5. After changing Agent assets, run `python agent/tests/test_agent_delivery.py`, refresh the RAG index with `python agent/rag/rag.py build`, verify with `python agent/rag/rag.py check`, inspect optional embedding config with `python agent/rag/rag.py embedding-info`, run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, rebuild/verify the RAG eval summary with `python agent/rag/eval_summary.py build` and `python agent/rag/eval_summary.py check`, and run `python .csiv/s47/doc_audit.py` (S47 doc audit: `type union` and `null` type validation with valid types `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`; `null` matches only `None`; `type` must be a string or non-empty list of valid type strings, unknown/empty/non-string shapes name `type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`; unions match any declared type in order and report `must be one of: ...`; `type` shape/value checks precede `const`/`enum` shape checks; S46 `unevaluatedProperties`/`unevaluatedItems` and S45 `const`/`enum` remain implemented, while remote `$ref` and `$dynamicRef` remain out of scope; MCP 1.20.0, manifest 1.21.0; RAG tests 26, delivery tests 32, negative proof 80; S47 lands `type` union and `null`).")
lines = s.splitlines()
for i, line in enumerate(lines):
    if line.startswith("5. After changing Agent assets"):
        lines[i] = cursor_line
        break
p.write_text("\n".join(lines) + "\n", encoding="utf-8")

# KB03
p = ROOT / "agent/knowledge/03-build-test-and-ci.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付测试 31 项", "交付测试 32 项").replace("S46 DOC AUDIT OK", "S47 DOC AUDIT OK").replace(".csiv/s46/doc_audit.py", ".csiv/s47/doc_audit.py")
s = s.replace("S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验",
              "S47 MCP schema `type union`/`null` 类型与合法类型集合校验（`type` 形状错误点名，联合类型按声明顺序匹配，`null` 仅匹配 `None`，`type` 形状/值先于 `const`/`enum` 形状）、S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验")
s = s.replace("负向证明 76 类（S46 新增", "负向证明 80 类（S47 新增 `mcp_schema_type_null`/`mcp_schema_type_null_guard`/`mcp_schema_type_union`/`mcp_schema_type_union_guard`，S46 新增")
p.write_text(s, encoding="utf-8")

# KB05
p = ROOT / "agent/knowledge/05-csiv-workflow-and-gates.md"
s = p.read_text(encoding="utf-8")
s += "\nS47 扩展 MCP schema `type union` 与 `null` 类型校验（合法类型集合含 `null`，`null` 仅匹配 `None`；`type` 形状错误点名非字符串/非列表、空列表、非字符串元素与未知类型名；联合类型按声明顺序匹配，失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验，不实现远程 `$ref`/`$dynamicRef`），由 `.csiv/s47/doc_audit.py`、交付测试 32 项、RAG 测试 26 项与 80 类负向证明（`python .csiv/s47/negative_proof.py`）门禁；修改 `type`/`null` 校验或工具审计脚本路径后必须复跑。\n"
p.write_text(s, encoding="utf-8")

# KB06
p = ROOT / "agent/knowledge/06-agent-tooling-and-mcp.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付测试 30 项", "交付测试 32 项").replace("S45 DOC AUDIT OK", "S47 DOC AUDIT OK")
s += "\nS47 起 MCP `SERVER_VERSION` 为 `1.20.0`，`_validate_value_against_schema` 支持合法类型集合 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`），`type` 形状错误分别点名 `type must be a string or list of strings`、`type must be a non-empty list of valid JSON Schema types`、`type list must contain strings`、`unknown type: <name>`；`type union` 按声明顺序匹配任一类型，失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验，不实现远程 `$ref`/`$dynamicRef`。`run_doc_audit` 调用 `.csiv/s47/doc_audit.py`（成功时输出 `S47 DOC AUDIT OK`）；交付测试 32 项、RAG 测试 26 项、负向证明 80 类。\n"
p.write_text(s, encoding="utf-8")

# Skill main
p = ROOT / "agent/skills/spatial-ai/SKILL.md"
s = p.read_text(encoding="utf-8")
s = s.replace("执行固定 S46 文档/清单/CI 审计脚本", "执行固定 S47 文档/清单/CI 审计脚本")
s = s.replace("交付测试 31 项、负向证明 76 类", "交付测试 32 项、负向证明 80 类")
s += "\n- MCP `type union`/`null`（S47）：合法类型集合为 `string`/`integer`/`number`/`boolean`/`object`/`array`/`null`（`null` 仅匹配 `None`）；`type` 必须为字符串或非空字符串列表，否则分别报 `invalid schema for <label>: type must be a string or list of strings` / `type must be a non-empty list of valid JSON Schema types` / `type list must contain strings` / `unknown type: <name>`；联合类型按声明顺序匹配任一类型，失败报 `<label> must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验；`run_doc_audit` 切 `.csiv/s47/doc_audit.py`，不实现远程 `$ref`/`$dynamicRef`。\n"
p.write_text(s, encoding="utf-8")

# Skill release
p = ROOT / "agent/skills/spatial-ai-release/SKILL.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付 31 项/benchmark 5 项/RAG 26 项测试与 S46 文档审计", "交付 32 项/benchmark 5 项/RAG 26 项测试与 S47 文档审计")
s = s.replace("S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验", "S47 MCP schema `type union`/`null` 类型与合法类型集合校验（`type` 形状和联合类型按声明顺序匹配，`null` 仅匹配 `None`，`type` 形状/值先于 `const`/`enum` 形状）、S46 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验")
s = s.replace("76 类负向证明", "80 类负向证明")
s = s.replace(".csiv/s46/negative_proof.py", ".csiv/s47/negative_proof.py").replace(".csiv/s46/doc_audit.py", ".csiv/s47/doc_audit.py")
p.write_text(s, encoding="utf-8")

print("docs updated")
