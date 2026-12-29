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
replace(p, "每个 sprint（S0–S38）", "每个 sprint（S0–S39）")
replace(p, "当前收口报告见 [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38）、",
           "当前收口报告见 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)（S39）、[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)（S38）、")
replace(p, "更新日期：2026-12-30（S38 收口，覆盖 S0–S38 逐版本设计过程）。",
           "更新日期：2026-12-30（S39 收口，覆盖 S0–S39 逐版本设计过程）。")
replace(p, "## 3. S0–S38 演进概要", "## 3. S0–S39 演进概要")
s39_row = (
    "| S39 | 2026-12-30 | MCP 工具 schema `additionalItems` 与 `additionalProperties` 校验 | "
    "MCP 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`false` 拒绝额外元素、`true`/缺省放行、schema 对象按 `<label>[i]` 校验额外元素，畸形点名单，子 schema 结构/引用错误透传）与对象 `additionalProperties` schema 对象（仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 仍报 `unknown argument`，畸形点名单）；"
    "`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项 + RAG 26 项 + benchmark 5 项 + 44 类负向证明；manifest 1.13.0/S39；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n"
)
needle = "| S38 | 2026-12-30 | MCP 工具 schema 元组 `items` 与 `patternProperties` 校验 |"
idx = (ROOT / p).read_text(encoding="utf-8").find(needle)
if idx < 0:
    raise SystemExit("S38 table row not found")
text = (ROOT / p).read_text(encoding="utf-8")
(ROOT / p).write_text(text[:idx] + s39_row + text[idx:], encoding="utf-8", newline="\n")
replace(p, "## 4. 各版本设计开发过程（S0–S38）", "## 4. 各版本设计开发过程（S0–S39）")

s39_section = """### 4.41 S39 — MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（2026-12-30，S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION）
- **上游信号**：S38 收口候选「`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展」；S38 已交付元组 `items` 与 `patternProperties`，但元组尾部元素只能无条件放行、对象未匹配键只能 `false` 判未知或放行。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s39/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不实现 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`，不新增工具/资源/提示词；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s39/规格卡.md` 锁定 S39-R1..R5 与不变式；`任务卡.md` 拆分 T1–T6；`验证矩阵.md` 映射 R1–R5；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **`additionalItems`**：仅当 `items` 为元组列表时生效；`items` 为单一 schema 对象或缺失时整体忽略（畸形也不报错）。`true`/缺省放行；`false` 在额外元素存在时报 `<label> must not contain additional items`；schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 结构/引用错误；非布尔且非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；元组位置元素先校验，再校验额外元素。
  - **`additionalProperties`**：可为布尔或 schema 对象；其他类型报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`。命中 `properties[key]` 或任一 `re.search` 匹配 `patternProperties` 的键不受其约束；未命中键在 `false` 时报 `unknown argument: <key>`，`true`/缺省放行，schema 对象时按 `<key>` 校验并透传子 schema 错误；仅含 `additionalProperties` 的 schema 对对象值同样生效。
  - **测试/负向/清单/CI**：MCP `SERVER_VERSION="1.12.0"`；`run_doc_audit` 描述与处理器切 `.csiv/s39/doc_audit.py`；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 26 项、benchmark 5 项保持；负向证明 40→44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.13.0/S39（`mcp.server_version=1.12.0`、13 tools/11 resource patterns/18 resources/2 prompts，`validation.doc_audit=.csiv/s39/doc_audit.py`）；CI `agent-delivery` 切 S39 审计。
  - **文档**：新增本 §4.41 与 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 24/24`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、负向证明 44/44 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=22650`、`embedding enabled=false active=false backend=none`、`S39 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S39_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s39/evidence/ci-two-green.json`、`.csiv/s39/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 24 tests`/`Ran 5 tests`/`Ran 26 tests`、`S39 DOC AUDIT OK`，`format` 仅 clang-format；两绿默认 13/13。

"""
replace(p, "\n\n## 5. 交付前验证与质量门禁", "\n" + s39_section + "## 5. 交付前验证与质量门禁")
replace(p, "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：",
           "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：")
replace(p, "S38 起 MCP 校验器补齐元组 `items`（按位置校验 `<label>[i]`，畸形元组点名单）与 `patternProperties`（`re.search` 匹配按声明顺序叠加校验，非法正则/非对象值点名单，匹配模式不判未知），交付测试 23 项、负向证明 40 类，`agent-delivery` 切 S38 审计。",
           "S38 起 MCP 校验器补齐元组 `items`（按位置校验 `<label>[i]`，畸形元组点名单）与 `patternProperties`（`re.search` 匹配按声明顺序叠加校验，非法正则/非对象值点名单，匹配模式不判未知），交付测试 23 项、负向证明 40 类，`agent-delivery` 切 S38 审计；S39 起 MCP 校验器补齐元组 `items` 的 `additionalItems`（仅元组生效：`false` 拒绝额外元素，`true`/缺省放行，schema 按 `<label>[i]` 校验额外元素，畸形与子 schema 错误点名/透传）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument`，畸形点名），交付测试 24 项、负向证明 44 类，`agent-delivery` 切 S39 审计。")
replace(p, "## 6. 当前状态与后续（2026-12-30 S38）", "## 6. 当前状态与后续（2026-12-30 S39）")
replace(p, "S0–S38 全部收口；", "S0–S39 全部收口；")
replace(p, "Agent 交付包测试 23 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项在 Windows/WSL 均通过、负向证明 40 类。",
           "Agent 交付包测试 24 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项在 Windows/WSL 均通过、负向证明 44 类。")
replace(p, "- **S34/S35/S36/S37/S38 交付与下一步候选**：", "- **S34/S35/S36/S37/S38/S39 交付与下一步候选**：")
replace(p, "、`docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`。后续候选：S36 已落地 `oneOf`/`items`/`minItems`/`maxItems`/`uniqueItems` 本地 schema 约束；S37 已落地 `not` 与 `if/then/else` 条件约束（`_is_schema_error` 透传 schema 结构/引用错误）；S38 已落地数组元组 `items` 与对象 `patternProperties` 约束（`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展仍为候选，须另立规格与测试并明确安全/契约边界）；",
           "、`docs/s38-mcp-schema-tuple-items-pattern-properties-report.md`、`docs/s39-mcp-schema-additional-items-properties-report.md`。后续候选：S36 已落地 `oneOf`/`items`/`minItems`/`maxItems`/`uniqueItems` 本地 schema 约束；S37 已落地 `not` 与 `if/then/else` 条件约束（`_is_schema_error` 透传 schema 结构/引用错误）；S38 已落地数组元组 `items` 与对象 `patternProperties` 约束；S39 已落地元组 `additionalItems` 与对象 `additionalProperties` schema 对象约束（`dependentRequired`/`propertyNames`/`contains`/远程 `$ref` 仍为候选，须另立规格与测试并明确安全/契约边界）；")
replace(p, "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s38/verify.sh\n```",
           "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s38/verify.sh\n\n# 23) S39 MCP 工具 Schema `additionalItems` 与 `additionalProperties` 校验（Windows 或 WSL）\npython agent/tests/test_agent_delivery.py -v\npython agent/rag/tests/test_rag.py -v\npython .csiv/s39/negative_proof.py\npython .csiv/s39/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s39/verify.sh\n```")
replace(p, "  [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)、\n  [agent/README.md](../agent/README.md)",
           "  [s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)、\n  [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)、\n  [agent/README.md](../agent/README.md)")

# ---------- docs/roadmap.md ----------
p = "docs/roadmap.md"
replace(p, "现状基线（Baseline，2026-12-30 S38 复核）", "现状基线（Baseline，2026-12-30 S39 复核）")
replace(p, "S1–S38 见 sprints 记录；", "S1–S39 见 sprints 记录；")
replace(p, "S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（1.11.0，manifest 1.12.0/S38，交付测试 23 项、负向证明 40 类，非空 schema 元组按位置校验、对象模式映射按 `re.search` 命中叠加且非法正则/值点名，未实现 `additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展）；默认零依赖",
           "S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（1.11.0，manifest 1.12.0/S38，交付测试 23 项、负向证明 40 类，非空 schema 元组按位置校验、对象模式映射按 `re.search` 命中叠加且非法正则/值点名）；S39 扩展 MCP schema `additionalItems` 与 `additionalProperties` schema 对象校验（1.12.0，manifest 1.13.0/S39，交付测试 24 项、负向证明 44 类，元组尾部按 `additionalItems` 拒绝/放行/按位置校验，对象未匹配键按 `additionalProperties` schema 校验且 `false` 保持 `unknown argument`，畸形与子 schema 错误点名/透传，未实现 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`）；默认零依赖")
text = (ROOT / p).read_text(encoding="utf-8").rstrip("\n") + "\n\n"
s39_para = "S39（2026-12-30）：`S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`——MCP 升 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`true`/缺省放行、`false` 在额外元素存在时报 `<label> must not contain additional items`、schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误，非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时忽略该关键字）与对象 `additionalProperties` schema 对象（仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验并透传子 schema 错误，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`；仅含该关键字的 schema 对对象值生效）；`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 1.13.0/S39；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 测试 26 项、benchmark 5 项保持，负向证明 40→44 类（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；13 工具/11 资源模式/18 资源/2 提示词与默认 RAG 配置不变；不改 C++ 源码与项目版本号，`ISpatialIndex` 维持 L2；文档新增 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)。\n"
(ROOT / p).write_text(text + s39_para, encoding="utf-8", newline="\n")

# ---------- docs/sprints.md ----------
p = "docs/sprints.md"
text = (ROOT / p).read_text(encoding="utf-8").rstrip("\n") + "\n\n"
s39_sprint = """### S39（2026-12-30，S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION）
- **上游信号**：S38 收口候选「`additionalItems`/远程 `$ref`/`dependentRequired`/`additionalProperties` schema 对象扩展」；S38 已交付元组 `items` 与 `patternProperties`，但元组尾部元素只能无条件放行、对象未匹配键只能 `false` 判未知或放行。
- **Delivery**：MCP 1.12.0：`_validate_value_against_schema` 补齐元组 `items` 的 `additionalItems`（仅元组生效：`true`/缺省放行、`false` 报 `<label> must not contain additional items`、schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误；非布尔/非对象报 `invalid schema for <label>: additionalItems must be a boolean or schema object`；`items` 为单一 schema 或缺失时忽略）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验并透传子 schema 错误，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，非布尔/非对象报 `invalid schema for <label>: additionalProperties must be a boolean or schema object`；仅含该关键字的 schema 对对象值生效）；`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；`agent/manifest.json` 升 1.13.0/S39；交付测试 23→24 项（新增 `test_mcp_schema_additional_items_and_properties`），RAG 26 项、benchmark 5 项、40→44 类负向证明（新增 `mcp_schema_additional_items`/`mcp_schema_additional_items_guard`/`mcp_schema_additional_properties`/`mcp_schema_additional_properties_guard`）全点名 `NEGATIVE_PROOF_OVERALL=0`；CI `agent-delivery` 切 S39 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码、项目版本号与既有工具/资源/提示词面，`ISpatialIndex` 维持 L2；报告 [s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)。
- **DoD**：RAG 测试 26/26、交付测试 24/24、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`、44 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S39 DOC AUDIT OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S39 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S39_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 两绿与最终 HEAD 证据见 `.csiv/s39/evidence/ci-two-green.json` 与 `.csiv/s39/执行报告.md` §6。
"""
(ROOT / p).write_text(text + s39_sprint, encoding="utf-8", newline="\n")

# ---------- README.md ----------
p = "README.md"
replace(p, "- [S38 MCP schema tuple items and patternProperties report](docs/s38-mcp-schema-tuple-items-pattern-properties-report.md)",
           "- [S39 MCP schema additionalItems and additionalProperties report](docs/s39-mcp-schema-additional-items-properties-report.md) — MCP 1.12.0 adds tuple-tail `additionalItems` (`true`/absent allows extras, `false` rejects with `<label> must not contain additional items`, schema object validates extras as `<label>[i]` and propagates schema errors; malformed values named; ignored unless `items` is a tuple list) and `additionalProperties` schema-object validation (only unmatched keys after `properties`/`patternProperties` are validated as `<key>`; `false` keeps `unknown argument`; malformed values named; standalone `additionalProperties` applies to objects; no `dependentRequired`, `propertyNames`, `contains` or remote `$ref`), `run_doc_audit` moves to `.csiv/s39/doc_audit.py`; manifest 1.13.0/S39; delivery tests 24, RAG tests 26, benchmark tests 5, 44-class negative proof; no C++ changes (`ISpatialIndex` stays L2)\n- [S38 MCP schema tuple items and patternProperties report](docs/s38-mcp-schema-tuple-items-pattern-properties-report.md)")
replace(p, "S0–S38 evolution", "S0–S39 evolution")

# ---------- docs/README.zh-CN.md ----------
p = "docs/README.zh-CN.md"
replace(p, "[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)",
           "[s39-mcp-schema-additional-items-properties-report.md](s39-mcp-schema-additional-items-properties-report.md)（S39：MCP 1.12.0 支持元组尾部 `additionalItems`（仅元组 `items` 生效：`false` 拒绝额外元素并报 `<label> must not contain additional items`，`true`/缺省放行，schema 对象按 `<label>[i]` 校验额外元素并透传子 schema 错误，畸形值点名；非元组时忽略）与对象 `additionalProperties` schema 对象（仅未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument: <key>`，`true`/缺省放行，畸形点名；仅含该关键字的 schema 对对象生效；不支持 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`），`run_doc_audit` 切 `.csiv/s39/doc_audit.py`；交付测试 24 项 + RAG 测试 26 项 + benchmark 5 项 + 44 类负向证明；manifest 1.13.0/S39；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n[s38-mcp-schema-tuple-items-pattern-properties-report.md](s38-mcp-schema-tuple-items-pattern-properties-report.md)")
replace(p, "S0–S38 演进", "S0–S39 演进")

# ---------- CHANGELOG.md ----------
p = "CHANGELOG.md"
replace(p, "- S38: MCP tool schema tuple `items` and `patternProperties` validation",
           "- S39: MCP tool schema `additionalItems` and `additionalProperties` validation (`S39-MCP-SCHEMA-ADDITIONAL-ITEMS-AND-PROPERTIES-VALIDATION`) — MCP 1.12.0 extends `_validate_value_against_schema` with tuple-tail `additionalItems` (only active when `items` is a tuple list; `true`/absent allows extra elements; `false` rejects extras with `<label> must not contain additional items`; schema objects validate each extra element at `<label>[i]` and propagate schema errors; non-bool/non-object values fail with `invalid schema for <label>: additionalItems must be a boolean or schema object`; ignored when `items` is a single schema or absent) and `additionalProperties` schema-object validation (bool or schema object, otherwise `invalid schema for <label>: additionalProperties must be a boolean or schema object`; keys matched by `properties` or `patternProperties` are exempt; unmatched keys are validated as `<key>` by the schema, rejected as `unknown argument: <key>` when `false`, and allowed when `true`/absent; schema-object errors propagate; standalone `additionalProperties` applies to object values); `run_doc_audit` switches to `.csiv/s39/doc_audit.py`; manifest 1.13.0/S39; delivery tests 23→24 (`test_mcp_schema_additional_items_and_properties`), RAG tests 26, benchmark tests 5, 40→44-class negative proof (`mcp_schema_additional_items`, `mcp_schema_additional_items_guard`, `mcp_schema_additional_properties`, `mcp_schema_additional_properties_guard`, `NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to S39 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); 13 tools / 11 resource patterns / 18 resources / 2 prompts unchanged; no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s39-mcp-schema-additional-items-properties-report.md`.\n- S38: MCP tool schema tuple `items` and `patternProperties` validation")

print("docs-sync-stage1-ok")