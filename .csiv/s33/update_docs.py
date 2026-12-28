from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def save(rel, text):
    (ROOT / rel).write_text(text, encoding="utf-8")


def rep(text, old, new, count=1, label=""):
    if old not in text:
        raise SystemExit(f"missing replacement anchor [{label or old[:60]}]: {old[:100]!r}")
    return text.replace(old, new, count)


# --- docs/sprints.md ---
p = "docs/sprints.md"
t = load(p)
s33_sprint = '''### S33（2026-12-28，S33-MCP-SCHEMA-COMBINATOR-VALIDATION）
- **上游信号**：S32 收口后续候选「MCP 校验关键字扩展（`allOf`/`anyOf`/`$ref`，先明确适用范围与契约测试）」；同时发现 `run_doc_audit` 描述仍写 `.csiv/s31/doc_audit.py` 而处理器已指向 S32 的文案漂移。
- **Delivery**：MCP 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 内本地 `$ref`（`#`、`#/$defs`、`#/definitions`、`~0`/`~1`、数组下标）、`allOf`（全部子 schema，返回首错）与 `anyOf`（至少一个分支），拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式、数值范围在子 schema 未写 `type` 时按值类型生效；`run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`；`agent/manifest.json` 同步 S33/1.7.0；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持，负向证明 18→21 类（新增 `mcp_schema_allof`/`mcp_schema_anyof`/`mcp_schema_ref`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent-delivery` CI 切 `.csiv/s33/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；新增 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md) 与 overview §4.35，roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 20/20、交付测试 19/19、benchmark 测试 5/5、`RAG INDEX CHECK OK`、`S33 DOC AUDIT OK`、21 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S33 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S33_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿见 `.csiv/s33/evidence/ci-two-green.json`（`two_green=true`，均 13/13 jobs success）。
- **结果摘要**：MCP 工具 schema 校验器具备本地引用复用、`allOf`/`anyOf` 组合与安全引用边界，外部/缺失/循环引用明确失败；`run_doc_audit` 描述与真实路径一致；现有 12 工具合法调用、默认检索与 C++ 基线不变。
- **Θ 修订**：确立「schema 组合关键字仅支持同一 `inputSchema` 本地 `$ref`、`allOf`、`anyOf`；引用先校验目标再校验同级关键字；错误文案必须点名关键字/字段并拒绝外部、缺失、循环引用；测试通过直接导入 server 模块对校验器做契约断言，不改现有 12 工具 schema 形状」口径。

'''
marker = "## 5. 回溯案例对照"
t = rep(t, marker, s33_sprint + marker, label="sprints insert")
save(p, t)

# --- docs/roadmap.md ---
p = "docs/roadmap.md"
t = load(p)
t = t.replace("S1–S32", "S1–S33").replace("S0–S32", "S0–S33")
s32_line_start = t.index("S32（2026-12-28）：")
s32_line_end = t.index("\n", s32_line_start)
s33_roadmap = "\nS33（2026-12-28）：`S33-MCP-SCHEMA-COMBINATOR-VALIDATION`——MCP 升级 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 本地 `$ref`（`#`/`#/$defs`/`#/definitions`/`~0`/`~1`/数组下标）、`allOf` 与 `anyOf`，拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式与数值范围在子 schema 未写 `type` 时按值类型生效；修复 `run_doc_audit` 描述仍写 S31 的漂移并统一切 `.csiv/s33/doc_audit.py`；交付测试 19 项 + RAG 20 项 + benchmark 5 项 + 21 类负向证明；`agent/manifest.json` 同步 S33/1.7.0，CI `agent-delivery` 切 `.csiv/s33/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)。"
t = t[:s32_line_end] + s33_roadmap + t[s32_line_end:]
# current status sentence in table row
old_agent_chain = "S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验并扩展 15 类负向证明（1.5.0）"
new_agent_chain = "S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验并扩展 15 类负向证明（1.5.0）、S32 扩展字符串 schema `minLength`/`maxLength`/`pattern` 约束（1.6.0）、S33 扩展本地 `$ref`/`allOf`/`anyOf` 组合校验并修复 `run_doc_audit` 描述漂移（1.7.0）"
if old_agent_chain in t:
    t = t.replace(old_agent_chain, new_agent_chain, 1)
save(p, t)

# --- docs/design-development-process-overview.md ---
p = "docs/design-development-process-overview.md"
t = load(p)
t = t.replace("S0–S32", "S0–S33").replace("S1–S32", "S1–S33")
t = rep(t, "更新日期：2026-12-28（S32 收口，覆盖 S0–S33 逐版本设计过程）", "更新日期：2026-12-28（S33 收口，覆盖 S0–S33 逐版本设计过程）", label="overview date")
t = rep(
    t,
    "[s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)（S32）、",
    "[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33）、[s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)（S32）、",
    label="overview report link",
)
# table row after S32
s32_row_start = t.index("| S32 | 2026-12-28 |")
s32_row_end = t.index("\n", s32_row_start)
s33_row = "\n| S33 | 2026-12-28 | MCP 工具 schema 组合关键字校验 | MCP 1.7.0：`_validate_tool_arguments` 递归支持同一 `inputSchema` 本地 `$ref`（`#`/`#/$defs`/`#/definitions`/`~0`/`~1`/数组下标）、`allOf` 与 `anyOf`，拒绝外部/缺失/循环引用与畸形组合关键字；字符串长度/模式与数值范围在无 `type` 子 schema 中按值类型生效；修复 `run_doc_audit` 描述 S31 漂移并统一指 `.csiv/s33/doc_audit.py`；交付测试 19 项 + RAG 20 项 + benchmark 5 项 + 21 类负向证明；`agent-delivery` 切 S33 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |"
t = t[:s32_row_end] + s33_row + t[s32_row_end:]

s33_section = '''### 4.35 S33 — MCP 工具 Schema 组合关键字校验（2026-12-28，S33-MCP-SCHEMA-COMBINATOR-VALIDATION）
- **上游信号**：S32 收口候选「MCP 校验关键字扩展（`allOf`/`anyOf`/`$ref`，需先明确适用范围与契约测试）」；S32 后字符串约束已进入 `inputSchema`，但校验器仍忽略 `$ref`/`allOf`/`anyOf`，组合 schema 会静默放行，且 `run_doc_audit` 描述仍写 `.csiv/s31/doc_audit.py` 而处理器已指 S32。
- **范围限定**：仅修改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s33/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组 `items`/`minItems` 与新增嵌套对象约束；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s33/规格卡.md` 锁定 S33-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 登记 VM-3301..3311；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 与 VERIFY addendum。
- **实现**：
  - **本地 `$ref`**：支持 `#`、`#/$defs/<name>`、`#/definitions/<name>`、JSON Pointer 数组下标与 `~1`/`~0` 解码；`$ref` 先校验目标，再校验同级关键字；外部/非片段引用报 `unsupported schema reference: <ref>`，缺失指针报 `unresolved schema reference: <ref>`，循环引用报 `schema reference cycle: <ref>`。
  - **`allOf`/`anyOf`**：`allOf` 依次应用全部子 schema 并返回首错；`anyOf` 至少一个子 schema 通过，否则 `<key> must match at least one anyOf schema`；非数组/空 anyOf 报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`；支持根级与属性级组合，对象 required/unknown/properties/additionalProperties 与既有字段文案保持。
  - **值类型关键字与描述漂移**：字符串长度/模式与数值 min/max 在子 schema 未显式写 `type` 时按值类型生效；`run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`；`agent/mcp/server.py` 升 `1.7.0`，`agent/manifest.json` 同步 S33/1.7.0；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持；`.csiv/s33/negative_proof.py` 18→21 类（新增 `mcp_schema_allof`/`mcp_schema_anyof`/`mcp_schema_ref`）全点名 `NEGATIVE_PROOF_OVERALL=0`；工具 12/资源模式 10/提示词 2/RAG 默认 `enabled=false backend=none` 与 `INDEX_VERSION=2` 不变。
  - **CI/文档**：`agent-delivery` 作业切 `.csiv/s33/doc_audit.py`（job 数不变）；新增 S33 报告 [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、本 §4.35、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh`：`RAG 20/20`、`交付 19/19`、`benchmark 5/5`、负向证明 21/21 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S33 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S33_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s33/evidence/ci-two-green.json`、`.csiv/s33/执行报告.md` §6；`agent-delivery` 日志包含 `RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 19 tests`/`Ran 5 tests`/`Ran 20 tests`、`S33 DOC AUDIT OK`，`format` 仅 clang-format。

'''
marker5 = "## 5. 交付前验证与质量门禁"
t = rep(t, marker5, s33_section + marker5, label="overview insert 4.35")
t = rep(t, "S25/S26/S27/S28/S29/S30/S31/S32 收口", "S25/S26/S27/S28/S29/S30/S31/S32/S33 收口", label="overview section5 intro")
ci_bullet_old = "S32 起 MCP 字符串参数按 `inputSchema` 的 `minLength`/`maxLength`/`pattern` 校验并扩展至 18 类负向证明，交付测试 18 项，保存 job 摘要、持久化基准摘录与 Agent 作业日志。"
ci_bullet_new = "S32 起 MCP 字符串参数按 `inputSchema` 的 `minLength`/`maxLength`/`pattern` 校验并扩展至 18 类负向证明，交付测试 18 项；S33 起 MCP 校验器支持本地 `$ref`/`allOf`/`anyOf` 并拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移，负向证明 21 类、交付测试 19 项，保存 job 摘要、持久化基准摘录与 Agent 作业日志。"
t = rep(t, ci_bullet_old, ci_bullet_new, label="overview ci bullet")
t = rep(t, "## 6. 当前状态与后续（2026-12-28 S32）", "## 6. 当前状态与后续（2026-12-28 S33）", label="overview section6 heading")
t = rep(t, "Agent 交付包测试 18 项 + benchmark 汇总测试 5 项 + RAG 测试 20 项在 Windows/WSL 均通过、负向证明 18 类。", "Agent 交付包测试 19 项 + benchmark 汇总测试 5 项 + RAG 测试 20 项在 Windows/WSL 均通过、负向证明 21 类。", label="overview counts")
chain_old = "S32 将 MCP 工具字符串参数约束收口到 `inputSchema` 单一事实源（`minLength`/`maxLength`/`pattern`，6 个字符串入参显式声明，处理器移除重复形状检查），交付测试 18 项、负向证明 18 类（C++ 源码与接口语义仍不变）"
chain_new = "S32 将 MCP 工具字符串参数约束收口到 `inputSchema` 单一事实源（`minLength`/`maxLength`/`pattern`，6 个字符串入参显式声明，处理器移除重复形状检查），S33 为同一 `inputSchema` 增加本地 `$ref`/`allOf`/`anyOf` 组合校验与外部/缺失/循环引用拒绝、修复 `run_doc_audit` 描述 S31 漂移，交付测试 19 项、负向证明 21 类（C++ 源码与接口语义仍不变）"
t = rep(t, chain_old, chain_new, label="overview chain")
t = rep(t, "**S31/S32 交付与下一步候选**", "**S32/S33 交付与下一步候选**", label="overview candidates heading")
t = rep(
    t,
    "报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`。后续候选：Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 校验关键字扩展（`allOf`/`anyOf`/`$ref`，需先明确适用范围与契约测试）与新工具契约测试；",
    "报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`。后续候选：Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束（如需引入须另立规格与测试）；",
    label="overview candidates text",
)
# repro commands append S33 after S32 verify line
old_cmd = "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s32/verify.sh\n```"
new_cmd = "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s32/verify.sh\n\n# 17) S33 MCP schema 组合关键字与描述漂移修复验证（Windows 或 WSL）\npython agent/tests/test_agent_delivery.py -v\npython agent/rag/rag.py build\npython agent/rag/rag.py check\npython agent/rag/rag.py embedding-info\npython agent/benchmark_summary.py check\npython .csiv/s33/negative_proof.py\npython .csiv/s33/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s33/verify.sh\n```"
t = rep(t, old_cmd, new_cmd, label="overview repro S33")
t = rep(
    t,
    "  [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)、\n",
    "  [s32-mcp-schema-constraint-extension-report.md](s32-mcp-schema-constraint-extension-report.md)、\n  [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、\n",
    label="overview references S33",
)
save(p, t)

# --- README.md ---
p = "README.md"
t = load(p)
s33_bullet = "- [S33 MCP schema combinators report](docs/s33-mcp-schema-combinator-validation-report.md) — MCP 1.7.0 adds local `$ref` (`#/$defs`, `#/definitions`, JSON Pointer escapes/indices), `allOf` and `anyOf` validation with external/missing/cycle rejection, applies string/number keywords by value type in untyped subschemas, fixes `run_doc_audit` description drift, delivery tests 19 + RAG 20 + benchmark 5 + 21-class negative proof; no C++ changes (`ISpatialIndex` stays L2)\n"
marker_b32 = "- [S32 MCP schema string constraints report]"
t = rep(t, marker_b32, s33_bullet + marker_b32, label="README S33 bullet")
t = t.replace("S0–S32", "S0–S33")
save(p, t)

# --- docs/README.zh-CN.md ---
p = "docs/README.zh-CN.md"
t = load(p)
s33_zh = "[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33：MCP 1.7.0 支持同一 `inputSchema` 本地 `$ref`、`allOf`、`anyOf` 组合校验，拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移；交付测试 19 项 + RAG 测试 20 项 + benchmark 测试 5 项 + 21 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n"
marker_zh32 = "[s32-mcp-schema-constraint-extension-report.md]"
t = rep(t, marker_zh32, s33_zh + marker_zh32, label="README.zh S33 bullet")
t = t.replace("S0–S32", "S0–S33")
save(p, t)

# --- CHANGELOG.md ---
p = "CHANGELOG.md"
t = load(p)
s33_changelog = "- S33: MCP tool schema combinators and description drift fix (`S33-MCP-SCHEMA-COMBINATOR-VALIDATION`) — MCP 1.7.0 adds local `$ref` (`#`, `#/$defs/...`, `#/definitions/...`, `~0`/`~1` escapes and JSON Pointer array indices), `allOf` (all subschemas, first error) and `anyOf` (at least one branch) validation in `_validate_tool_arguments`, rejects external/missing/cycle refs and malformed combinator keywords, and applies string length/pattern and numeric min/max by value type even when subschemas omit `type`; `$ref` validates target then sibling keywords; fixes `run_doc_audit` description drift from S31 to `.csiv/s33/doc_audit.py`; delivery tests 19 + RAG tests 20 + benchmark tests 5 + 21 类负向证明 (21-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to `.csiv/s33/doc_audit.py` (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s33-mcp-schema-combinator-validation-report.md`.\n"
marker_ch = "- S32: MCP tool schema string constraints"
t = rep(t, marker_ch, s33_changelog + marker_ch, label="CHANGELOG S33")
save(p, t)

# --- agent/README.md ---
p = "agent/README.md"
t = load(p)
t = rep(
    t,
    "Rules 与知识库**（S32 扩展 MCP 工具 schema 字符串 `minLength`/`maxLength`/`pattern` 校验与显式约束声明）。",
    "Rules 与知识库**（S33 为 MCP 工具 schema 增加本地 `$ref`/`allOf`/`anyOf` 组合校验并修复 `run_doc_audit` 描述漂移）。",
    label="agent README intro",
)
t = t.replace("RAG 单测（20 项，S32 含配置结构与索引载荷边界）", "RAG 单测（20 项，含配置结构与索引载荷边界）")
t = rep(t, "RAG + MCP + Skills/Rules/KB/边界校验自检（18 项）", "RAG + MCP + Skills/Rules/KB/边界与组合校验自检（19 项）", label="agent README tree test count")
t = rep(t, "| `run_doc_audit` | 执行固定 S32 文档/清单/CI 审计脚本 `.csiv/s32/doc_audit.py` |", "| `run_doc_audit` | 执行固定 S33 文档/清单/CI 审计脚本 `.csiv/s33/doc_audit.py` |", label="agent README tool row")
t = rep(t, "以及 S32 配置结构与损坏索引载荷边界。", "以及 S32 配置结构与损坏索引载荷边界；S33 补齐 schema 组合关键字契约。", label="agent README rag note")
t = rep(t, "- 负向证明扩展至 18 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 + S32 字符串 `minLength`/`maxLength`/`pattern` 三类）。", "- 负向证明在 S32 阶段扩至 18 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 + S32 字符串 `minLength`/`maxLength`/`pattern` 三类）；S33 再扩至 21 类。", label="agent README negative history")
s33_agent_section = '''### 10. MCP 工具 Schema 组合关键字与描述漂移修复（S33）

- MCP `1.7.0`：`_validate_tool_arguments` 递归支持同一 `inputSchema` 根内本地 `$ref`（`#`、`#/$defs/<name>`、`#/definitions/<name>`、JSON Pointer 数组下标与 `~0`/`~1` 解码）、`allOf`（依次校验全部子 schema 并返回首错）与 `anyOf`（至少一个子 schema 通过）；外部/非片段引用报 `unsupported schema reference: <ref>`，缺失指针报 `unresolved schema reference: <ref>`，循环引用报 `schema reference cycle: <ref>`，畸形组合关键字报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`。
- `$ref` 先校验引用目标再校验同级关键字；字符串 `minLength`/`maxLength`/`pattern` 与数值 `minimum`/`maximum` 在子 schema 未显式写 `type` 时按值类型生效；根级与属性级组合均支持，对象 required/unknown/properties/additionalProperties 与既有字段错误保持；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组 `items` 或新增嵌套对象约束。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`（修复 S32 遗留的描述仍写 S31 漂移）；交付测试 18→19 项（新增 `test_mcp_schema_combinator_validation`），RAG 20 项、benchmark 5 项保持；负向证明 18→21 类（新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；工具 12/资源模式 10/提示词 2 与默认检索行为不变。

'''
marker_agent_test = "## 测试与验收"
t = rep(t, marker_agent_test, s33_agent_section + marker_agent_test, label="agent README S33 section")
t = t.replace("python .csiv/s32/doc_audit.py", "python .csiv/s33/doc_audit.py")
t = t.replace("测试覆盖（交付测试 18 项、benchmark 测试 5 项、RAG 测试 20 项）：", "测试覆盖（交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项）：")
t = t.replace("交付 18 项 + benchmark 5 项 + RAG 20 项测试、S32 文档审计", "交付 19 项 + benchmark 5 项 + RAG 20 项测试、S33 文档审计")
t = t.replace("- 负向门禁（18 类）：", "- 负向门禁（21 类）：")
save(p, t)

# --- KB 03 ---
p = "agent/knowledge/03-build-test-and-ci.md"
t = load(p)
t = rep(
    t,
    "- `agent-delivery` 独立作业：RAG `build`/`check`、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 18 项、benchmark 测试 5 项、RAG 测试 20 项、`S32 DOC AUDIT OK`；S32 字符串 schema `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 18 类；",
    "- `agent-delivery` 独立作业：RAG `build`/`check`、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项、`S33 DOC AUDIT OK`；S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 21 类；",
    label="KB03 bullet",
)
save(p, t)

# --- KB 05 ---
p = "agent/knowledge/05-csiv-workflow-and-gates.md"
t = load(p)
s32_sentence_end = "修改 schema 字符串约束后必须复跑。"
t = rep(
    t,
    s32_sentence_end,
    s32_sentence_end + "S33 增加 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与 `run_doc_audit` 描述漂移修复，由 `.csiv/s33/doc_audit.py`、交付测试 19 项、RAG 测试 20 项与 21 类负向证明（`python .csiv/s33/negative_proof.py`）门禁；修改 schema 组合关键字、引用解析或工具审计脚本路径后必须复跑。",
    label="KB05 S33 paragraph",
)
t = rep(
    t,
    "S32 起字符串 schema 的 `pattern`/`minLength`/`maxLength` 由 S32 审计、交付测试 18 项与 18 类负向证明门禁。",
    "S32 起字符串 schema 的 `pattern`/`minLength`/`maxLength` 由 S32 审计、交付测试 18 项与 18 类负向证明门禁；S33 起本地 `$ref`/`allOf`/`anyOf` 组合关键字与引用安全边界由 S33 审计、交付测试 19 项与 21 类负向证明门禁。",
    label="KB05 quality line",
)
save(p, t)

# --- KB 06 ---
p = "agent/knowledge/06-agent-tooling-and-mcp.md"
t = load(p)
t = t.replace("18 项自检：RAG、MCP 协议/资源/参数/schema 字符串约束边界", "19 项自检：RAG、MCP 协议/资源/参数/schema 字符串与组合关键字边界")
t = rep(t, "执行仓库固定脚本 `.csiv/s32/doc_audit.py`", "执行仓库固定脚本 `.csiv/s33/doc_audit.py`", label="KB06 doc audit path")
t = rep(t, "- 测试：交付 18 项、RAG 20 项；负向证明 18 类（`NEGATIVE_PROOF_OVERALL=0`）；S32 审计 `.csiv/s32/doc_audit.py`。", "- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；当前审计 `.csiv/s33/doc_audit.py`。", label="KB06 S31 line")
s33_kb = '''### MCP 工具 Schema 组合关键字与描述漂移修复（S33）

- `tools/call` 校验器递归支持同一 `inputSchema` 根内本地 `$ref`（`#`、`#/$defs/...`、`#/definitions/...`、JSON Pointer 数组下标、`~0`/`~1` 解码）、`allOf`（全部子 schema，返回首错）与 `anyOf`（至少一个子 schema 通过）；外部/缺失/循环引用分别报 `unsupported schema reference` / `unresolved schema reference` / `schema reference cycle`；畸形组合关键字报 `invalid schema for <key>: allOf must be a list` / `anyOf must be a non-empty list`。
- `$ref` 先校验引用目标再校验同级关键字；无显式 `type` 的子 schema 中字符串长度/模式与数值范围按值类型生效；根级与属性级组合均支持，对象 required/unknown/properties/additionalProperties 与既有字段文案保持；不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组约束与新增嵌套对象约束。
- `run_doc_audit` 描述与处理器统一指 `.csiv/s33/doc_audit.py`（修复 S32 遗留的 S31 描述漂移）；交付测试 19 项（新增 `test_mcp_schema_combinator_validation`）、负向证明 21 类（新增 `mcp_schema_allof`、`mcp_schema_anyof`、`mcp_schema_ref`）；工具 12/资源模式 10/提示词 2 与默认检索不变。

'''
marker_kb = "### RAG 可选嵌入后端插件（S30）"
t = rep(t, marker_kb, s33_kb + marker_kb, label="KB06 S33 section")
t = t.replace("`python .csiv/s32/doc_audit.py`", "`python .csiv/s33/doc_audit.py`")
t = t.replace("交付测试 18 项、benchmark 测试 5 项、RAG 测试 20 项与\n  `S32 DOC AUDIT OK`", "交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项与\n  `S33 DOC AUDIT OK`")
save(p, t)

# --- Skills ---
p = "agent/skills/spatial-ai/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s32/doc_audit.py", "python .csiv/s33/doc_audit.py").replace("python .csiv/s32/negative_proof.py", "python .csiv/s33/negative_proof.py")
t = rep(t, "- `run_doc_audit`：执行固定 S32 文档/清单/CI 审计脚本并返回退出码与输出尾部。", "- `run_doc_audit`：执行固定 S33 文档/清单/CI 审计脚本并返回退出码与输出尾部。", label="skill spatial doc audit")
t = rep(
    t,
    "- 边界契约（S32）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）及字符串 `minLength`/`maxLength`/`pattern` 约束并以 `isError=true` 点名；",
    "- 边界契约（S32/S33）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）、字符串 `minLength`/`maxLength`/`pattern` 及本地 `$ref`/`allOf`/`anyOf`（拒绝外部/缺失/循环引用与畸形组合关键字，无 `type` 子 schema 的长度/模式/范围按值类型生效）并以 `isError=true` 点名；",
    label="skill spatial boundary",
)
save(p, t)

p = "agent/skills/spatial-ai-release/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s32/negative_proof.py", "python .csiv/s33/negative_proof.py").replace("python .csiv/s32/doc_audit.py", "python .csiv/s33/doc_audit.py")
t = rep(
    t,
    "交付 18 项/benchmark 5 项/RAG 20 项测试与 S32 文档审计（含 `hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S32 MCP schema 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 18 类负向证明）",
    "交付 19 项/benchmark 5 项/RAG 20 项测试与 S33 文档审计（含 `hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 21 类负向证明）",
    label="skill release CI line",
)
save(p, t)

# --- AGENTS.md ---
p = "AGENTS.md"
t = load(p)
t = t.replace(".csiv/s32/doc_audit.py", ".csiv/s33/doc_audit.py")
t = rep(
    t,
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S32 工具 schema 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验）。",
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。",
    label="AGENTS mcp map",
)
save(p, t)

# --- Cursor ---
p = ".cursor/rules/spatial-ai.mdc"
t = load(p)
t = t.replace(".csiv/s32/doc_audit.py", ".csiv/s33/doc_audit.py")
t = rep(
    t,
    "(S32 doc audit; schema string constraints cover MCP `minLength`/`maxLength`/`pattern`, prompts/resources boundaries and RAG config/index payload).",
    "(S33 doc audit, MCP 1.7.0; schema validation covers local `$ref`/`allOf`/`anyOf`, string `minLength`/`maxLength`/`pattern`, prompts/resources boundaries and RAG config/index payload; delivery tests 19, negative proof 21).",
    label="cursor S33",
)
save(p, t)

print("updated S33 docs and agent assets")