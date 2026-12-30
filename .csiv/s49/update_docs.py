from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Overview
ov_sec = """### 4.50 S48 — MCP 工具 Schema `$anchor` 与本地锚点引用（2026-12-30，S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION）
- **上游信号**：S47 收口候选「本地 `$anchor` 与 plain-name `$ref`」；`_resolve_local_ref` 仅支持 `#` 与 `#/...`，`#name` 直接报 unsupported，`$anchor` 无形状校验，因此新增 S48 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s48/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现远程 `$ref` 与 `$dynamicRef`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s48/规格卡.md` 锁定 S48-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V10；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`$anchor` 形状与 schema 位置遍历**：新增 `_ANCHOR_NAME_RE = re.compile(r"[A-Za-z_][-A-Za-z0-9._]*\\Z")` 与 `_collect_anchor_matches`；仅遍历 `properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions` 映射、`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表、`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not` 子 schema，不遍历 `const`/`enum`/`default`/`examples` 等数据值位置。
  - **本地 `$anchor` 引用**：`_resolve_local_ref` 保留 `#` 与 `#/...` 并新增 `#<anchor>`；非法片段报 `unsupported schema reference: #...`，未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`（加入 `_is_schema_error`），循环沿用 `ref_stack` 报 `schema reference cycle: #<name>`。
  - **形状与顺序**：`$ref` 块之后、`allOf` 之前校验 `$anchor`，非法者报 `invalid schema for <label>: $anchor must be a valid anchor name`；`$ref` 未解析错误先于 `$anchor` 形状错误。
  - **协同与测试/清单/CI**：锚点目标经 `_collect_evaluated` 复用 `_resolve_local_ref` 参与 `unevaluatedProperties` 已求值键收集；`$ref` sibling 关键字保持生效；MCP `SERVER_VERSION="1.21.0"`，`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；交付测试 32→33 项，RAG 26 项、benchmark 5 项保持；负向证明 80→84 类（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.22.0/S48（`mcp.server_version=1.21.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s48/doc_audit.py`）；CI `agent-delivery` 切 S48 审计。
  - **文档**：新增本 §4.50、[s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md) 与 `.csiv/s48/执行报告.md`，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 33/33`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、负向证明 84/84 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S48 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`VERIFY_S48_OVERALL=0`（本地 Git Bash 全链；C++ 基线由远程 CI `build-and-test` 复核）。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s48/evidence/ci-two-green.json`、`.csiv/s48/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 33 tests`/`Ran 5 tests`/`Ran 26 tests`、`S48 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

"""
ov_row = "| S48 | 2026-12-30 | MCP 工具 Schema `$anchor` 与本地锚点引用 | MCP 1.21.0：`_resolve_local_ref` 支持 `#<anchor>` 并保留 `#`/`#/...`；`$anchor` 形状校验、schema 位置遍历（跳过数据值）、缺失/重复/循环/非法片段点名；锚点目标参与 `_collect_evaluated` 与 sibling 校验；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；manifest 1.22.0/S48；交付测试 33 项 + RAG 26 项 + benchmark 5 项 + 84 类负向证明；CI 12 job 定义/13 运行 job；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n"
p = ROOT / "docs/design-development-process-overview.md"
s = p.read_text(encoding="utf-8")
s = s.replace("S0–S47", "S0–S48")
s = s.replace("（S47 收口，覆盖 S0–S48 逐版本设计过程）", "（S48 收口，覆盖 S0–S48 逐版本设计过程）")
s = s.replace("当前收口报告见 [s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)（S47）、",
              "当前收口报告见 [s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)（S48）、[s47-mcp-schema-type-union-null-report.md](s47-mcp-schema-type-union-null-report.md)（S47）、")
s = s.replace("S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47 收口",
              "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47/S48 收口")
s = s.replace("，交付测试 32 项、负向证明 80 类，`agent-delivery` 切 S47 审计。",
              "，交付测试 32 项、负向证明 80 类，`agent-delivery` 切 S47 审计；S48 起 MCP 校验器补齐 `$anchor` 形状与 `#name` 本地锚点引用解析（schema 位置遍历、缺失/重复/循环/非法片段点名，锚点目标参与 `_collect_evaluated`），交付测试 33 项、负向证明 84 类，`agent-delivery` 切 S48 审计。")
s = s.replace("## 6. 当前状态与后续（2026-12-30 S47）", "## 6. 当前状态与后续（2026-12-30 S48）")
s = s.replace("Agent 交付包测试 32 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项通过、负向证明 80 类。", "Agent 交付包测试 33 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项通过、负向证明 84 类。")
s = s.replace("- **S34–S47 交付与下一步候选**", "- **S34–S48 交付与下一步候选**")
s = s.replace("docs/s47-mcp-schema-type-union-null-report.md`。后续候选：", "docs/s47-mcp-schema-type-union-null-report.md`、`docs/s48-mcp-schema-anchor-local-ref-report.md`。后续候选：")
s = s.replace("S47 已落地 `type` 联合、`null` 类型与合法类型/形状校验（`type union` 支持 `['string', 'null']` 等声明顺序匹配，未知类型/空列表/非字符串元素均点名），远程 `$ref` 与 `$dynamicRef` 仍为候选（须另立规格与测试并明确安全/契约边界）；",
              "S47 已落地 `type` 联合、`null` 类型与合法类型/形状校验；S48 已落地 `$anchor` 与 `#name` 本地锚点引用（schema 位置遍历、缺失/重复/循环/非法片段点名，锚点目标参与 `_collect_evaluated`），远程 `$ref` 与 `$dynamicRef` 仍为候选（须另立规格与测试并明确安全/契约边界）；")
marker = "| S47 | 2026-12-30 | MCP 工具 Schema `type` 联合与 `null` 类型校验 |"
idx = s.find(marker)
if idx != -1 and "| S48 | 2026-12-30 |" not in s:
    end = s.find("\n", idx)
    s = s[:end+1] + ov_row + s[end+1:]
if "### 4.50 S48" not in s:
    s = s.replace("## 5. 交付前验证与质量门禁", ov_sec + "## 5. 交付前验证与质量门禁", 1)
p.write_text(s, encoding="utf-8")

# Roadmap
roadmap = "S48（2026-12-30）：`S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION`——MCP 升 1.21.0：`_resolve_local_ref` 新增 `#<anchor>` plain-name 本地引用并保留 `#`/`#/...`；新增 `_ANCHOR_NAME_RE` 与 `_collect_anchor_matches`，仅遍历 schema 位置（`properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions`、`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表、`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not`）而不遍历数据值；`$anchor` 形状校验报 `invalid schema for <label>: $anchor must be a valid anchor name`，未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`（schema 错误），非法片段报 `unsupported schema reference: #...`，循环报 `schema reference cycle: #<name>`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；`agent/manifest.json` 升 1.22.0/S48；交付测试 32→33 项（新增 `test_mcp_schema_anchor_and_local_ref_validation`），RAG 26 项、benchmark 5 项、80→84 类负向证明（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S48 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、`$dynamicRef`；文档新增 [s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)。\n"
p = ROOT / "docs/roadmap.md"
s = p.read_text(encoding="utf-8")
s = s.replace("S47 复核", "S48 复核").replace("S1–S47 见 sprints 记录", "S1–S48 见 sprints 记录")
s = s.replace("；默认零依赖、H3/空间索引/PostGIS 可选", "；S48 扩展 MCP schema `$anchor` 与 `#name` 本地锚点引用解析（`anchor_ref`，MCP 1.21.0，manifest 1.22.0/S48，交付测试 33 项、负向证明 84 类，schema 位置遍历、缺失/重复/循环/非法片段点名，`$anchor` 形状校验，锚点目标参与 `_collect_evaluated`）；默认零依赖、H3/空间索引/PostGIS 可选")
if "S48（2026-12-30）" not in s:
    s += "\n" + roadmap
p.write_text(s, encoding="utf-8")

# Sprints
sprints = """
### S48（2026-12-30，S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION）
- **上游信号**：S47 收口候选「本地 `$anchor` 与 plain-name `$ref`」；`_resolve_local_ref` 仅支持 `#` 与 `#/...`，`#name` 报 unsupported，`$anchor` 无形状校验。
- **Delivery**：MCP 1.21.0：`_resolve_local_ref` 支持 `#<anchor>`（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE`/`_collect_anchor_matches` 仅遍历 schema 位置不遍历数据值，`$anchor` 形状校验报 `invalid schema for <label>: $anchor must be a valid anchor name`，未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`（schema 错误），非法片段报 `unsupported schema reference: #...`，循环报 `schema reference cycle: #<name>`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；`agent/manifest.json` 升 1.22.0/S48；交付测试 32→33 项（新增 `test_mcp_schema_anchor_and_local_ref_validation`），RAG 26 项、benchmark 5 项、80→84 类负向证明（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S48 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 33/33、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712`、84 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S48 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S48 audit、远程 CI `build-and-test` 复核 C++ 基线、本地 Git Bash `VERIFY_S48_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s48/evidence/ci-two-green.json` 与 `.csiv/s48/执行报告.md` §6。
"""
p = ROOT / "docs/sprints.md"
p.write_text(p.read_text(encoding="utf-8").rstrip() + "\n" + sprints, encoding="utf-8")

# README
readme = "- [S48 MCP schema anchor and local ref report](docs/s48-mcp-schema-anchor-local-ref-report.md) — MCP 1.21.0 adds `$anchor` shape validation and local `#name` ref resolution (`anchor_ref`): `$anchor` must match `[A-Za-z_][-A-Za-z0-9._]*` or reports `invalid schema for <label>: $anchor must be a valid anchor name`; `_collect_anchor_matches` walks only schema positions (not data-value keywords), resolving missing/duplicate/cycle/unsupported fragments as `unresolved schema reference`, `duplicate schema anchor: <name>`, `schema reference cycle` and `unsupported schema reference`; anchored targets participate in `_collect_evaluated` and `$ref` sibling validation; `run_doc_audit` moves to `.csiv/s48/doc_audit.py`; manifest 1.22.0/S48; delivery tests 33, RAG tests 26, benchmark tests 5, 84-class negative proof; no remote `$ref`/`$dynamicRef`, no C++ changes (`ISpatialIndex` stays L2)\n"
p = ROOT / "README.md"
s = p.read_text(encoding="utf-8").replace("S0–S47", "S0–S48")
if "s48-mcp-schema-anchor-local-ref-report.md" not in s:
    marker = "- [S47 MCP schema type union and null report]"
    s = s.replace(marker, readme + marker, 1)
p.write_text(s, encoding="utf-8")

# README.zh
readmezh = "- [s48-mcp-schema-anchor-local-ref-report.md](s48-mcp-schema-anchor-local-ref-report.md)（S48：MCP 1.21.0 支持 `$anchor` 形状校验与 `#name` 本地锚点引用 `anchor_ref`：schema 位置遍历跳过数据值，缺失/重复/循环/非法片段分别点名 `unresolved schema reference`/`duplicate schema anchor: <name>`/`schema reference cycle`/`unsupported schema reference`，`$anchor` 非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`），`run_doc_audit` 切 `.csiv/s48/doc_audit.py`；交付测试 33 项 + RAG 测试 26 项 + benchmark 5 项 + 84 类负向证明；manifest 1.22.0/S48；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n"
p = ROOT / "docs/README.zh-CN.md"
s = p.read_text(encoding="utf-8").replace("S0–S47", "S0–S48")
if "s48-mcp-schema-anchor-local-ref-report.md" not in s:
    marker = "- [s47-mcp-schema-type-union-null-report.md]"
    s = s.replace(marker, readmezh + marker, 1)
p.write_text(s, encoding="utf-8")

# CHANGELOG
changelog = "- S48: MCP tool schema `$anchor` and local `#name` reference validation (`S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION`) — MCP 1.21.0 adds `_ANCHOR_NAME_RE`, schema-position traversal `_collect_anchor_matches` (skipping data-value keywords such as `const`/`enum`/`default`/`examples`), local `#<anchor>` resolution in `_resolve_local_ref` while keeping `#` and `#/...`, `$anchor` shape errors (`invalid schema for <label>: $anchor must be a valid anchor name`), missing anchors (`unresolved schema reference: #<name>`), duplicate anchors (`duplicate schema anchor: <name>` as schema error prefix), cycles (`schema reference cycle: #<name>`) and invalid plain-name fragments (`unsupported schema reference`); anchored targets participate in `_collect_evaluated` and `$ref` sibling validation; `run_doc_audit` switches to `.csiv/s48/doc_audit.py`; manifest 1.22.0/S48; delivery tests 32→33 (`test_mcp_schema_anchor_and_local_ref_validation`), RAG tests 26, benchmark tests 5, 80→84-class negative proof (`mcp_schema_anchor_ref`, `mcp_schema_anchor_ref_guard`, `mcp_schema_anchor_guard`, `mcp_schema_anchor_shape`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S48 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no remote `$ref`/`$dynamicRef`, no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s48-mcp-schema-anchor-local-ref-report.md`.\n"
p = ROOT / "CHANGELOG.md"
s = p.read_text(encoding="utf-8")
if "S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION" not in s:
    marker = "- S47: MCP tool schema `type` union and `null` validation"
    s = s.replace(marker, changelog + marker, 1)
p.write_text(s, encoding="utf-8")

# agent README
p = ROOT / "agent/README.md"
s = p.read_text(encoding="utf-8")
s = s.replace(".csiv/s47/doc_audit.py", ".csiv/s48/doc_audit.py")
s = s.replace("交付测试 32 项", "交付测试 33 项").replace("交付 32 项", "交付 33 项")
s = s.replace("负向门禁（80 类）", "负向门禁（84 类）")
s = s.replace("S47 文档审计（`S47 DOC AUDIT OK`）", "S48 文档审计（`S48 DOC AUDIT OK`）")
s = s.replace("S47 DOC AUDIT OK", "S48 DOC AUDIT OK")
sect = """
## S48 MCP 工具 Schema `$anchor` 与本地锚点引用

- MCP `1.21.0`（manifest `1.22.0` / S48）：`_resolve_local_ref` 支持 `#<anchor>` plain-name 本地引用（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`。
- `_collect_anchor_matches` 仅遍历 schema 位置（`properties`/`patternProperties`/`dependentSchemas`/`$defs`/`definitions`、`allOf`/`anyOf`/`oneOf`/`prefixItems`/元组 `items` 列表、`items`/`additionalItems`/`additionalProperties`/`unevaluatedItems`/`unevaluatedProperties`/`contains`/`propertyNames`/`if`/`then`/`else`/`not`），不扫描 `const`/`enum`/`default`/`examples` 数据值；未找到报 `unresolved schema reference: #<name>`、重复报 `duplicate schema anchor: <name>`（schema 错误）、非法片段报 `unsupported schema reference: #...`、循环报 `schema reference cycle: #<name>`。
- 锚点目标参与 `_collect_evaluated`（`unevaluatedProperties`/`unevaluatedItems`）与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s48/doc_audit.py`（`S48 DOC AUDIT OK`）；交付测试 33 项、RAG 测试 26 项、benchmark 测试 5 项、负向证明 84 类（新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`）。
"""
s = s.replace("## 测试与验收", sect + "\n## 测试与验收", 1)
p.write_text(s, encoding="utf-8")

# AGENTS
p = ROOT / "AGENTS.md"
s = p.read_text(encoding="utf-8")
s = s.replace(".csiv/s47/doc_audit.py", ".csiv/s48/doc_audit.py")
s = s.replace("S47 固定审计脚本切 `.csiv/s48/doc_audit.py`，S47 工具 schema `type` 联合/`null` 类型与合法类型集合校验（`type union` 按声明顺序匹配，未知类型/空列表/非字符串元素点名），",
              "S48 固定审计脚本切 `.csiv/s48/doc_audit.py`，S48 工具 schema `$anchor` 形状与 `#name` 本地锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，缺失/重复/循环/非法片段点名，`$anchor must be a valid anchor name`，锚点目标参与 `_collect_evaluated`），S47 工具 schema `type` 联合/`null` 类型与合法类型集合校验，")
s = s.replace("MCP 1.20.0）。", "MCP 1.21.0）。")
p.write_text(s, encoding="utf-8")

# Cursor line 5
p = ROOT / ".cursor/rules/spatial-ai.mdc"
s = p.read_text(encoding="utf-8")
cursor_line = ("5. After changing Agent assets, run `python agent/tests/test_agent_delivery.py`, refresh the RAG index with `python agent/rag/rag.py build`, verify with `python agent/rag/rag.py check`, inspect optional embedding config with `python agent/rag/rag.py embedding-info`, run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, rebuild/verify the RAG eval summary with `python agent/rag/eval_summary.py build` and `python agent/rag/eval_summary.py check`, and run `python .csiv/s48/doc_audit.py` (S48 doc audit: `$anchor` shape validation and local `#name` refs (`anchor_ref`) with `_collect_anchor_matches` walking only schema positions and skipping data-value keywords; missing/duplicate/cycle/invalid fragments report `unresolved schema reference`/`duplicate schema anchor: <name>`/`schema reference cycle`/`unsupported schema reference`; `$anchor` invalid reports `$anchor must be a valid anchor name`; anchor targets participate in `_collect_evaluated` and `$ref` siblings; S47 `type union`/`null`, S46 `unevaluatedProperties`/`unevaluatedItems` and S45 `const`/`enum` remain implemented, remote `$ref`/`$dynamicRef` remain out of scope; MCP 1.21.0, manifest 1.22.0; RAG tests 26, delivery tests 33, negative proof 84; S48 lands `$anchor` and `anchor_ref`).")
lines = s.splitlines()
for i, line in enumerate(lines):
    if line.startswith("5. After changing Agent assets"):
        lines[i] = cursor_line
        break
p.write_text("\n".join(lines) + "\n", encoding="utf-8")

# KB03
p = ROOT / "agent/knowledge/03-build-test-and-ci.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付测试 32 项", "交付测试 33 项").replace("S47 DOC AUDIT OK", "S48 DOC AUDIT OK").replace(".csiv/s47/doc_audit.py", ".csiv/s48/doc_audit.py")
s = s.replace("S47 MCP schema `type union`/`null` 类型与合法类型集合校验（`type` 形状错误点名，联合类型按声明顺序匹配，`null` 仅匹配 `None`，`type` 形状/值先于 `const`/`enum` 形状）、",
              "S48 MCP schema `$anchor` 与本地 `#name` 锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，`$anchor` 形状与缺失/重复/循环/非法片段点名，锚点目标参与 `_collect_evaluated`）、S47 MCP schema `type union`/`null` 类型与合法类型集合校验、")
s = s.replace("负向证明 80 类（S47 新增", "负向证明 84 类（S48 新增 `mcp_schema_anchor_ref`/`mcp_schema_anchor_ref_guard`/`mcp_schema_anchor_guard`/`mcp_schema_anchor_shape`，S47 新增")
p.write_text(s, encoding="utf-8")

# KB05
p = ROOT / "agent/knowledge/05-csiv-workflow-and-gates.md"
s = p.read_text(encoding="utf-8")
s += "\nS48 扩展 MCP schema `$anchor` 与 `#name` 本地锚点引用（`anchor_ref`：`_collect_anchor_matches` 仅遍历 schema 位置不扫描数据值；`$anchor` 非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；未找到/重复/循环/非法片段分别报 `unresolved schema reference: #<name>`/`duplicate schema anchor: <name>`/`schema reference cycle: #<name>`/`unsupported schema reference: #...`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`），由 `.csiv/s48/doc_audit.py`、交付测试 33 项、RAG 测试 26 项与 84 类负向证明（`python .csiv/s48/negative_proof.py`）门禁；修改 `$anchor`/本地引用/审计脚本路径后必须复跑。\n"
p.write_text(s, encoding="utf-8")

# KB06
p = ROOT / "agent/knowledge/06-agent-tooling-and-mcp.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付测试 32 项", "交付测试 33 项").replace("S47 DOC AUDIT OK", "S48 DOC AUDIT OK").replace(".csiv/s47/doc_audit.py", ".csiv/s48/doc_audit.py")
s += "\nS48 起 MCP `SERVER_VERSION` 为 `1.21.0`，`_resolve_local_ref` 支持 `#<anchor>` 本地锚点引用（`anchor_ref`）并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；`_collect_anchor_matches` 只遍历 schema 位置（跳过 `const`/`enum`/`default`/`examples` 数据值）；未找到报 `unresolved schema reference: #<name>`、重复报 `duplicate schema anchor: <name>`（schema 错误）、非法片段报 `unsupported schema reference`、循环报 `schema reference cycle: #<name>`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`。`run_doc_audit` 调用 `.csiv/s48/doc_audit.py`（成功时输出 `S48 DOC AUDIT OK`）；交付测试 33 项、RAG 测试 26 项、负向证明 84 类。\n"
p.write_text(s, encoding="utf-8")

# Skill main
p = ROOT / "agent/skills/spatial-ai/SKILL.md"
s = p.read_text(encoding="utf-8")
s = s.replace("执行固定 S47 文档/清单/CI 审计脚本", "执行固定 S48 文档/清单/CI 审计脚本")
s = s.replace("交付测试 32 项、负向证明 80 类", "交付测试 33 项、负向证明 84 类")
s += "\n- MCP `$anchor`/`anchor_ref`（S48）：`_resolve_local_ref` 支持 `#<anchor>` 并保留 `#`/`#/...`；`_ANCHOR_NAME_RE` 校验 `$anchor` 名称，非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；`_collect_anchor_matches` 仅遍历 schema 位置不扫描数据值；未找到报 `unresolved schema reference: #<name>`，重复报 `duplicate schema anchor: <name>`，循环报 `schema reference cycle: #<name>`，非法片段报 `unsupported schema reference: #...`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；`run_doc_audit` 切 `.csiv/s48/doc_audit.py`，不实现远程 `$ref`/`$dynamicRef`。\n"
p.write_text(s, encoding="utf-8")

# Skill release
p = ROOT / "agent/skills/spatial-ai-release/SKILL.md"
s = p.read_text(encoding="utf-8")
s = s.replace("交付 32 项/benchmark 5 项/RAG 26 项测试与 S47 文档审计", "交付 33 项/benchmark 5 项/RAG 26 项测试与 S48 文档审计")
s = s.replace("S47 MCP schema `type union`/`null` 类型与合法类型集合校验（`type` 形状和联合类型按声明顺序匹配，`null` 仅匹配 `None`，`type` 形状/值先于 `const`/`enum` 形状）、",
              "S48 MCP schema `$anchor` 与本地 `#name` 锚点引用校验（`anchor_ref`，schema 位置遍历跳过数据值，`$anchor` 形状与缺失/重复/循环/非法片段点名，锚点目标参与 `_collect_evaluated`）、S47 MCP schema `type union`/`null` 类型与合法类型集合校验、")
s = s.replace("80 类负向证明", "84 类负向证明")
s = s.replace(".csiv/s47/negative_proof.py", ".csiv/s48/negative_proof.py").replace(".csiv/s47/doc_audit.py", ".csiv/s48/doc_audit.py")
p.write_text(s, encoding="utf-8")
print("docs updated")
