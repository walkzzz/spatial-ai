from pathlib import Path

ROOT = Path("/mnt/d/forWorkbuddy/spatial-ai")


def rep(rel: str, old: str, new: str, count: int = 1) -> None:
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"MISSING in {rel}: {old[:120]!r}")
    text = text.replace(old, new, count)
    p.write_text(text, encoding="utf-8")


# ---------------- sprints ----------------
sp = "docs/sprints.md"
s29_sprint = """
### S29（2026-12-27，S29-AGENT-BENCHMARK-SUMMARY）
- **上游信号**：S28 收口候选首项「MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）」；S14/S15/S25 公开基准数字散落在证据日志/报告，Agent 缺少可校验的机器可读权威汇总。
- **Delivery**：新增 `agent/benchmark_summary.py` 与 `agent/benchmark-summary.json`（纯标准库，复用 `rag.compare_payloads`；`build_summary` 解析 S14 GeoNames H3、S15 GeoNames flat/R*Tree、S25 OurAirports R*Tree/Bulk、S25 OurAirports PostGIS 四份已提交证据为 4 suites/4 sources 并记录来源 SHA-256；CLI `build`/`check`：一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名 `suites[i].field`，缺失/损坏/非对象退 2）✅；`agent/mcp/server.py` 升至 1.3.0，新增只读 `get_benchmark_summary`（可选 `suite` 精确过滤，未知 suite `isError` `suite not found`）、Resource `spatialai://benchmarks/summary.json`，`run_doc_audit` 指向 `.csiv/s29/doc_audit.py` ✅；`agent/manifest.json` 同步 S29/1.3.0/12 tools/10 resource patterns/`benchmark_summary_check` ✅；`agent/tests/test_benchmark_summary.py` 5 项、`test_agent_delivery.py` 15 项（新增 MCP benchmark 工具/资源用例并更新 12 tools/10 资源模式/S29 审计）✅；`.csiv/s29/negative_proof.py` 7 类（含 benchmark `suites[0].dataset.records` 陈旧与缺失路径）全点名 `NEGATIVE_PROOF_OVERALL=0` ✅；CI `agent-delivery` 追加 `python agent/benchmark_summary.py check` 与 benchmark 单测并切 S29 审计（12 job 定义/13 运行 job 不变，`format` 仍仅 clang-format）✅；报告/overview §4.31/roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新并重建 RAG 索引 ✅；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：benchmark 测试 5/5（Windows/WSL）✅、交付测试 15/15（Windows/WSL）✅、RAG 11/11（Windows/WSL）✅、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4` ✅、`RAG INDEX CHECK OK` ✅、`S29 DOC AUDIT OK` ✅、负向证明 7 类 `NEGATIVE_PROOF_OVERALL=0` ✅、CI 配置 12 定义/13 运行 job 且 `agent-delivery` 含 benchmark check/tests/S29 audit ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、设计过程/复盘/度量/自我迭代/state 详证据、远程 CI 两绿回填。
- **结果摘要**：Agent 交付包新增可校验的公开基准权威汇总与只读 MCP 入口；所有数字均从既有证据日志提取，不重跑基准、不设新速度阈值、不改变任何价值等级或 C++ 行为。
- **Θ 修订**：确立「机器可读汇总只能从已提交证据确定性提取并记录来源 SHA-256；新鲜度检查复用 `rag.compare_payloads`、缺失/损坏/陈旧退出码区分并点名字段；MCP 只读工具过滤未知 suite 返回 `isError`；Agent manifest/测试/CI/文档四处同步」口径。
"""
p = ROOT / sp
text = p.read_text(encoding="utf-8")
if not text.endswith("\n"):
    text += "\n"
if "S29-AGENT-BENCHMARK-SUMMARY" not in text:
    text += s29_sprint
    p.write_text(text, encoding="utf-8")

# ---------------- README ----------------
rd = "README.md"
rep(
    rd,
    "- [S28 Agent CI and RAG hardening report](docs/s28-agent-ci-and-rag-hardening-report.md) — isolates Agent delivery checks into a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs), adds RAG `check` subcommand and `check_rag_index` MCP tool, structured `spatialai://agent/*` and `spatialai://rag/config.json` resources, strict `-32602` JSON-RPC params validation, 14 delivery + 11 RAG tests with RAG index stale/missing and MCP invalid-parameter negatives; no C++ changes (`ISpatialIndex` stays L2)",
    "- [S28 Agent CI and RAG hardening report](docs/s28-agent-ci-and-rag-hardening-report.md) — isolates Agent delivery checks into a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs), adds RAG `check` subcommand and `check_rag_index` MCP tool, structured `spatialai://agent/*` and `spatialai://rag/config.json` resources, strict `-32602` JSON-RPC params validation, 14 delivery + 11 RAG tests with RAG index stale/missing and MCP invalid-parameter negatives; no C++ changes (`ISpatialIndex` stays L2)\n- [S29 Agent benchmark summary report](docs/s29-agent-benchmark-summary-report.md) — adds `agent/benchmark_summary.py` + `agent/benchmark-summary.json` (4 suites from S14/S15/S25 public-benchmark evidence logs with source SHA-256), CLI `build`/`check` freshness gate, MCP 1.3.0 read-only `get_benchmark_summary` tool + `spatialai://benchmarks/summary.json` resource, 5 benchmark + 15 delivery tests, 7-class negative proof, and `agent-delivery` CI benchmark check/tests; no C++ changes (`ISpatialIndex` stays L2)",
)
rep(rd, "S0–S28 evolution", "S0–S29 evolution")

# ---------------- README.zh ----------------
rz = "docs/README.zh-CN.md"
rep(
    rz,
    "[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28：独立 `agent-delivery` CI 作业、RAG `check` 索引新鲜度门禁与 `check_rag_index` MCP 工具、`spatialai://agent/*`/`spatialai://rag/config.json` 结构化 Resources、非对象参数 `-32602` 加固，交付测试 14 项 + RAG 测试 11 项，不改 C++ 源码，`ISpatialIndex` 维持 L2）、",
    "[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28：独立 `agent-delivery` CI 作业、RAG `check` 索引新鲜度门禁与 `check_rag_index` MCP 工具、`spatialai://agent/*`/`spatialai://rag/config.json` 结构化 Resources、非对象参数 `-32602` 加固，交付测试 14 项 + RAG 测试 11 项，不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n[s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)（S29：新增 `agent/benchmark_summary.py` 与机器可读 `agent/benchmark-summary.json`（S14/S15/S25 四份公开基准证据 -> 4 suites/4 sources，带来源 SHA-256），CLI `build`/`check` 新鲜度门禁，MCP 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` Resource，benchmark 测试 5 项 + 交付测试 15 项 + 7 类负向证明，不改 C++ 源码，`ISpatialIndex` 维持 L2）、",
)
rep(rz, "S0–S28 演进", "S0–S29 演进")

# ---------------- CHANGELOG ----------------
cl = "CHANGELOG.md"
p = ROOT / cl
text = p.read_text(encoding="utf-8")
if "S29-AGENT-BENCHMARK-SUMMARY" not in text:
    if not text.endswith("\n"):
        text += "\n"
    text += "- S29: project-local Agent benchmark summary and MCP `benchmark_summary` (`S29-AGENT-BENCHMARK-SUMMARY`) — adds `agent/benchmark_summary.py` and `agent/benchmark-summary.json`, deterministically extracting four suites (GeoNames 135,233-city H3 fast path; GeoNames flat vs R*Tree; OurAirports 86,611-airport R*Tree/BulkLoad; OurAirports PostGIS planar/persistent/geography/spheroid/pool) from committed S14/S15/S25 evidence logs with source SHA-256; CLI `build`/`check` reuses `rag.compare_payloads` (OK `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`, stale exit 1 with field paths, missing/corrupt exit 2); MCP 1.3.0 adds read-only `get_benchmark_summary` (optional exact `suite`, unknown `isError`) and `spatialai://benchmarks/summary.json` resource; manifest 12 tools/10 resource patterns; 5 benchmark tests + 15 delivery tests + 7-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI job adds benchmark check/tests and S29 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s29-agent-benchmark-summary-report.md`.\n"
    p.write_text(text, encoding="utf-8")

# ---------------- AGENTS.md ----------------
ag = "AGENTS.md"
rep(ag, "python agent/rag/rag.py check\npython agent/rag/rag.py query", "python agent/rag/rag.py check\npython agent/benchmark_summary.py check\npython agent/rag/rag.py query")
rep(ag, "`.csiv/s28/doc_audit.py`", "`.csiv/s29/doc_audit.py`")
rep(ag, "python .csiv/s28/doc_audit.py", "python .csiv/s29/doc_audit.py")
rep(ag, "python agent/rag/rag.py build`、`python agent/rag/rag.py check` 与\n   `python .csiv/s29/doc_audit.py`", "python agent/rag/rag.py build`、`python agent/rag/rag.py check`、\n   `python agent/benchmark_summary.py check` 与 `python .csiv/s29/doc_audit.py`")
rep(ag, "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts）。", "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`）。\n- `agent/benchmark_summary.py` / `agent/benchmark-summary.json`：公开基准证据的机器可读汇总与新鲜度检查（S29）。")

# ---------------- Cursor ----------------
cu = ".cursor/rules/spatial-ai.mdc"
rep(cu, "verify with `python agent/rag/rag.py check` (S28 freshness gate), and run `python .csiv/s28/doc_audit.py` (S28 doc audit).", "verify with `python agent/rag/rag.py check` and `python agent/benchmark_summary.py check`, and run `python .csiv/s29/doc_audit.py` (S29 doc audit).")

# ---------------- agent/README.md ----------------
ar = "agent/README.md"
rep(ar, "├── manifest.json                # 机器可读交付清单", "├── manifest.json                # 机器可读交付清单\n├── benchmark_summary.py         # 公开基准证据汇总/核对 CLI（S29）\n├── benchmark-summary.json       # 机器可读权威基准汇总（S29）")
rep(ar, "    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB 自检", "    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB 自检（15 项）\n    ├── test_benchmark_summary.py # 基准汇总提取/新鲜度/CLI 自检（5 项）")
rep(ar, "python agent/rag/rag.py check\n\n# 3. 启动 MCP stdio 服务", "python agent/rag/rag.py check\n\n# 3. 基准汇总检查（S29）\npython agent/benchmark_summary.py check\n\n# 4. 启动 MCP stdio 服务")
rep(ar, "| `run_doc_audit` | 执行固定 S28 文档/清单/CI 审计脚本 `.csiv/s28/doc_audit.py` |\n| `check_rag_index` | 将 `agent/rag/index.json` 与实时离线 BM25 构建逐字段比较，只读返回 `passed/stats/mismatches` |", "| `run_doc_audit` | 执行固定 S29 文档/清单/CI 审计脚本 `.csiv/s29/doc_audit.py` |\n| `check_rag_index` | 将 `agent/rag/index.json` 与实时离线 BM25 构建逐字段比较，只读返回 `passed/stats/mismatches` |\n| `get_benchmark_summary` | 只读返回 `agent/benchmark-summary.json`（可选 `suite` 精确过滤；未知 suite `isError`），12 个工具之一 |")
rep(ar, "`spatialai://agent/README.md`、`spatialai://rag/config.json`；", "`spatialai://agent/README.md`、`spatialai://rag/config.json`、`spatialai://benchmarks/summary.json`；")
rep(ar, "## 测试与验收", "### 6. 基准汇总（`agent/benchmark_summary.py` / `agent/benchmark-summary.json`，S29）\n\n- 仅从既有 S14/S15/S25 公开基准证据日志提取 4 个 suite（GeoNames H3、GeoNames flat/R*Tree、OurAirports R*Tree/Bulk、OurAirports PostGIS），记录来源路径与 SHA-256。\n- `build` 生成汇总；`check` 与实时证据逐字段比较：一致退 0 输出 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名差异字段，缺失/损坏/非对象退 2。\n- MCP `get_benchmark_summary` 与 Resource `spatialai://benchmarks/summary.json` 提供只读访问；`agent-delivery` CI 作业执行 `python agent/benchmark_summary.py check`。\n\n## 测试与验收")
rep(ar, "python agent/rag/rag.py check\npython .csiv/s28/doc_audit.py", "python agent/rag/rag.py check\npython agent/benchmark_summary.py check\npython agent/tests/test_benchmark_summary.py -v\npython .csiv/s29/doc_audit.py")
rep(ar, "测试覆盖（交付测试 14 项、RAG 测试 11 项）：", "测试覆盖（交付测试 15 项、benchmark 测试 5 项、RAG 测试 11 项）：")
rep(ar, "- MCP：`initialize`、`tools/list`（11 个工具）", "- MCP：`initialize`、`tools/list`（12 个工具）")
rep(ar, "价值台账/文档审计/RAG 索引检查）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag 资源）", "价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源）")
rep(ar, "RAG 索引块文本陈旧/索引缺失、MCP 非法参数与越权资源，校验器均须点名失败（不改动真实仓库资产）。", "RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、MCP 非法参数与越权资源，校验器均须点名失败（不改动真实仓库资产）。")
rep(ar, "- CI：独立 `agent-delivery` 作业执行 RAG build/check、交付与 RAG 测试、S28 文档审计；`format` 作业只做 clang-format。", "- CI：独立 `agent-delivery` 作业执行 RAG build/check、benchmark check、交付 15 项 + benchmark 5 项 + RAG 11 项测试、S29 文档审计；`format` 作业只做 clang-format。")

# ---------------- KB03 ----------------
k3 = "agent/knowledge/03-build-test-and-ci.md"
rep(k3, "`agent-delivery` 独立作业：RAG `build`/`check`、交付测试 14 项、RAG 测试 11 项、`S28 DOC AUDIT OK`；", "`agent-delivery` 独立作业：RAG `build`/`check`、`benchmark_summary.py check`（S29）、交付测试 15 项、benchmark 测试 5 项、RAG 测试 11 项、`S29 DOC AUDIT OK`；")
rep(k3, "macOS 验证独立在工作流 `macos.yml`", "`get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` 提供只读基准汇总入口。\nmacOS 验证独立在工作流 `macos.yml`")

# ---------------- KB05 ----------------
k5 = "agent/knowledge/05-csiv-workflow-and-gates.md"
rep(k5, "- 文档：Sprint 的 `doc_audit.py` 校验报告引用、测试计数、token 与设计过程。", "- 文档：Sprint 的 `doc_audit.py` 校验报告引用、测试计数、token 与设计过程；S29 起 `agent/benchmark_summary.py check` 另校验基准汇总新鲜度。")
rep(k5, "问题关闭使用", "S29 的 `agent/benchmark-summary.json` 由证据日志确定性提取，修改证据或汇总后需复跑 `benchmark_summary.py check` 与对应测试。\n\n问题关闭使用")

# ---------------- KB06 ----------------
k6 = "agent/knowledge/06-agent-tooling-and-mcp.md"
rep(k6, "`spatialai://rag/config.json`。", "`spatialai://rag/config.json`、`spatialai://benchmarks/summary.json`（S29，只读基准汇总）。")
rep(k6, "## RAG 使用", "### 基准汇总（S29）\n\n- `agent/benchmark_summary.py` 从已提交的 S14/S15/S25 公开基准证据日志生成 `agent/benchmark-summary.json`（4 suites/4 sources，带 SHA-256）。\n- `python agent/benchmark_summary.py check`：一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`，陈旧退 1 点名字段，缺失/损坏退 2。\n- MCP 工具 `get_benchmark_summary(suite?)` 与 `spatialai://benchmarks/summary.json` 提供只读访问；未知 suite 返回 `isError`。\n\n## RAG 使用")
rep(k6, "python agent/rag/rag.py check\npython .csiv/s28/doc_audit.py", "python agent/rag/rag.py check\npython agent/benchmark_summary.py check\npython .csiv/s29/doc_audit.py")
rep(k6, "CI 的 `agent-delivery` 独立作业执行 RAG build/check、交付测试 14 项、RAG 测试 11 项与\n  `S28 DOC AUDIT OK`；", "CI 的 `agent-delivery` 独立作业执行 RAG build/check、benchmark check、交付测试 15 项、benchmark 测试 5 项、RAG 测试 11 项与\n  `S29 DOC AUDIT OK`；")

# ---------------- Skills ----------------
sk = "agent/skills/spatial-ai/SKILL.md"
rep(sk, "python agent/rag/rag.py check\npython .csiv/s28/doc_audit.py", "python agent/rag/rag.py check\npython agent/benchmark_summary.py check\npython .csiv/s29/doc_audit.py")
rep(sk, "- `run_doc_audit`：执行固定 S28 文档/清单/CI 审计脚本并返回退出码与输出尾部。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。", "- `run_doc_audit`：执行固定 S29 文档/清单/CI 审计脚本并返回退出码与输出尾部。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。\n- `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`（可按 `suite` 精确过滤，未知 suite `isError`）。")
sr = "agent/skills/spatial-ai-release/SKILL.md"
rep(sr, "  `agent-delivery` 独立执行 RAG build/check、交付/RAG 测试与 S28 文档审计，`format`", "  `agent-delivery` 独立执行 RAG build/check、`benchmark_summary.py check`、交付 15 项/benchmark 5 项/RAG 11 项测试与 S29 文档审计（含 `get_benchmark_summary` 工具），`format`")
rep(sr, "python agent/rag/rag.py check 与相关 C++ 测试。", "python agent/rag/rag.py check、`python agent/benchmark_summary.py check` 与相关 C++ 测试。")

print("PATCH_DOCS_REST_OK")