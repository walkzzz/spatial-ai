from pathlib import Path

ROOT = Path("/mnt/d/forWorkbuddy/spatial-ai")


def rep(rel: str, old: str, new: str, count: int = 1) -> None:
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"MISSING in {rel}: {old[:120]!r}")
    text = text.replace(old, new, count)
    p.write_text(text, encoding="utf-8")


# ---------------- overview ----------------
ov = "docs/design-development-process-overview.md"
rep(ov, "S0–S28", "S0–S29")
rep(ov, "S28 收口，补全 S0–S28 逐版本设计过程", "S29 收口，补全 S0–S29 逐版本设计过程")
rep(
    ov,
    "当前收口报告见 [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28）、",
    "当前收口报告见 [s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)（S29）、[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28）、",
)
rep(
    ov,
    "| S28 | 2026-12-27 | Agent CI 独立作业与 RAG 新鲜度加固 | 新增独立 `agent-delivery` CI 作业（12 job 定义 / matrix 展开 13 运行 job）并把 Agent 检查迁出 `format`；RAG 新增 `check` 子命令与结构化逐字段比较；MCP 升级 1.2.0：新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources、非对象 `params`/`arguments`/`uri` 参数 `-32602` 加固；交付测试 14 项 + RAG 测试 11 项（含索引陈旧/缺失与 MCP 非法参数负向）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |",
    "| S28 | 2026-12-27 | Agent CI 独立作业与 RAG 新鲜度加固 | 新增独立 `agent-delivery` CI 作业（12 job 定义 / matrix 展开 13 运行 job）并把 Agent 检查迁出 `format`；RAG 新增 `check` 子命令与结构化逐字段比较；MCP 升级 1.2.0：新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources、非对象 `params`/`arguments`/`uri` 参数 `-32602` 加固；交付测试 14 项 + RAG 测试 11 项（含索引陈旧/缺失与 MCP 非法参数负向）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n| S29 | 2026-12-27 | Agent 基准汇总与 MCP `benchmark_summary` | 新增 `agent/benchmark_summary.py` + `agent/benchmark-summary.json`（4 份公开基准证据 -> 4 suites，带来源 SHA-256）；CLI `build`/`check`（陈旧点名字段、缺失/损坏退 2）；MCP 升级 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；交付测试 15 项 + benchmark 5 项 + 7 类负向证明；`agent-delivery` CI 追加 benchmark check/tests；不改 C++ 源码，`ISpatialIndex` 维持 L2 |",
)
rep(
    ov,
    "S4 起每轮均有 `docs/sN-*-report.md` 与 `.csiv/sN/` 过程工件。",
    "S4 起每轮均有 `docs/sN-*-report.md` 与 `.csiv/sN/` 过程工件。",
)
s29_overview = """### 4.31 S29 — Agent 基准汇总与 MCP `benchmark_summary`（2026-12-27，S29-AGENT-BENCHMARK-SUMMARY）

- **上游信号**：S28 收口候选首项「MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）」；S14/S15/S25 的公开基准证据此前只在日志与报告中，缺少可校验的机器可读汇总。
- **范围限定**：仅修改 `agent/**`、`.csiv/s29/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网抓取或重跑基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义/13 个运行 job**。
- **规格/预登记**：`.csiv/s29/规格卡.md` 锁定 S29-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-2901..2909；RED 记录 `benchmark_summary` 缺失与 MCP `11 != 12`。
- **实现**：
  - **机器可读汇总**：`agent/benchmark_summary.py` 纯标准库，复用 `rag.compare_payloads`；`build_summary()` 仅解析 4 份已提交证据日志（S14 GeoNames H3、S15 GeoNames flat/R*Tree、S25 OurAirports R*Tree/Bulk、S25 OurAirports PostGIS），生成 `agent/benchmark-summary.json`（4 suites/4 sources，带来源 SHA-256）；`check_saved_summary()`/CLI `check` 一致退 0 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、陈旧退 1 点名 `suites[0].dataset.records` 等字段路径、缺失/损坏/非对象退 2。
  - **MCP 1.3.0**：`agent/mcp/server.py` 新增第 12 个只读工具 `get_benchmark_summary`（可选 `suite` 精确过滤，未知 suite `isError` `suite not found`）、Resource `spatialai://benchmarks/summary.json`（17 个资源条目/10 个 manifest 资源模式）；`run_doc_audit` 改指 `.csiv/s29/doc_audit.py`；`agent/manifest.json` 同步 S29/1.3.0/12 tools/10 resource patterns/`benchmark_summary_check`。
  - **测试与负向**：新增 `agent/tests/test_benchmark_summary.py` 5 项；交付测试 14->15 项（新增 MCP benchmark 工具/资源用例，旧用例更新为 12 tools/10 资源模式/S29 审计）；`.csiv/s29/negative_proof.py` 7 类突变（含 benchmark 汇总 `suites[0].dataset.records` 陈旧与缺失路径）全部点名失败。
  - **CI/文档**：`agent-delivery` 作业追加 `python agent/benchmark_summary.py check` 与 `python agent/tests/test_benchmark_summary.py -v` 并切到 S29 文档审计；`format` 仍仅 clang-format；新增 S29 报告/报告链接/roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **过程问题与纠偏**：TDD RED 后首轮 GREEN 出现两处小漂移：rstar suite 解析同时收集了同一证据文件尾部 PostGIS 行的 criteria（已在校验 `postgis_dsn=` 时截断并重建汇总），CLI 失败信息原打到 stderr 而测试约定 stdout（已统一 stdout）；修复后复跑 5/5 与 `BENCHMARK SUMMARY CHECK OK`。完整问题与关闭记录见 `.csiv/s29/执行报告.md` 与 `.csiv/issues.jsonl`。
- **验证**：Windows/WSL `test_benchmark_summary.py` 5/5、交付测试 15/15、RAG 11/11；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；`RAG INDEX CHECK OK`；`S29 DOC AUDIT OK`；负向证明 7 类 `NEGATIVE_PROOF_OVERALL=0`；C++ 基线 `ctest` 1/1 且 `spatialai_tests 159 test(s), 0 failure(s)`；CSIV 设计过程/复盘/度量（`insufficient-data`，不填 0）/自我迭代仅提案/state 详见 `.csiv/s29/evidence/`。
- **远程 CI**：待推送后回填连续两绿 13/13 证据；目标 `agent-delivery` 日志含 `RAG INDEX CHECK OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、交付 15/15、benchmark 5/5、RAG 11/11、`S29 DOC AUDIT OK`。

## 5. 交付前验证与质量门禁"""
rep(ov, "\n## 5. 交付前验证与质量门禁", "\n" + s29_overview)
rep(ov, "S25/S26/S27/S28 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：", "S25/S26/S27/S28/S29 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：")
rep(ov, "`agent-delivery` 独立作业与 `format` 作业分别归因；保存 job 摘要、持久化基准摘录与 Agent 作业日志。", "`agent-delivery` 独立作业与 `format` 作业分别归因；S29 起 `agent-delivery` 同时执行 `benchmark_summary.py check` 与 benchmark 单测；保存 job 摘要、持久化基准摘录与 Agent 作业日志。")
rep(ov, "## 6. 当前状态与后续（2026-12-27 S28）", "## 6. 当前状态与后续（2026-12-27 S29）")
rep(ov, "- **主线位置**：S0–S28 全部收口；", "- **主线位置**：S0–S29 全部收口；")
rep(ov, "Agent 交付包测试 14 项（含 4 项资产负向突变、RAG 索引陈旧/缺失负向与 MCP 非法参数负向）+ RAG 测试 11 项在 Windows/WSL 均通过。", "Agent 交付包测试 15 项（含 4 项资产负向突变、RAG 索引陈旧/缺失负向、MCP 非法参数负向与 benchmark 工具/资源用例）+ benchmark 汇总测试 5 项 + RAG 测试 11 项在 Windows/WSL 均通过。")
rep(ov, "S26 交付 `agent/` 项目 Agent 智能体包（MCP/Skills/RAG/Rules/知识库），S27 增加只读工具/结构化资源/负向突变，S28 将 Agent 检查迁入独立 `agent-delivery` CI 作业并加入 RAG 索引新鲜度 `check` 门禁与 MCP 参数加固，C++ 源码与接口语义不变；",
    "S26 交付 `agent/` 项目 Agent 智能体包（MCP/Skills/RAG/Rules/知识库），S27 增加只读工具/结构化资源/负向突变，S28 将 Agent 检查迁入独立 `agent-delivery` CI 作业并加入 RAG 索引新鲜度 `check` 门禁与 MCP 参数加固，S29 将 S14/S15/S25 公开基准证据整理为 `agent/benchmark-summary.json` 并新增 `get_benchmark_summary` 只读工具/`spatialai://benchmarks/summary.json` Resource 与基准新鲜度门禁，C++ 源码与接口语义不变；")
rep(
    ov,
    "- **S28 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，报告 `docs/s28-agent-ci-and-rag-hardening-report.md`。后续候选：MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）；RAG 增加可选 embedding 后端插件（默认仍离线零依赖）；Agent 检查扩展到其他 CI 作业；负向测试扩展到 RAG 配置/资源/提示词更多边界；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。",
    "- **S29 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，基准汇总 `agent/benchmark-summary.json`，报告 `docs/s29-agent-benchmark-summary-report.md`。后续候选：RAG 增加可选 embedding 后端插件（默认仍离线零依赖）；Agent 检查扩展到其他 CI 作业；负向测试扩展到 RAG 配置/资源/提示词更多边界；将汇总扩展到更多公开基准或字段版本升级（需同步测试/文档）；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。",
)
rep(
    ov,
    "python .csiv/s28/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s28/verify.sh\n```",
    "python .csiv/s28/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s28/verify.sh\n\n# 8) S29 Agent 基准汇总验证（Windows 或 WSL）\npython agent/benchmark_summary.py check\npython agent/tests/test_benchmark_summary.py -v\npython agent/tests/test_agent_delivery.py -v\npython .csiv/s29/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s29/verify.sh\n```",
)
rep(
    ov,
    "  [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)、\n  [agent/README.md](../agent/README.md)",
    "  [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)、\n  [s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)、\n  [agent/README.md](../agent/README.md)",
)

# ---------------- roadmap ----------------
rm = "docs/roadmap.md"
rep(rm, "## 1. 现状基线（Baseline，2026-12-27 S28 复核）", "## 1. 现状基线（Baseline，2026-12-27 S29 复核）")
rep(rm, "S1–S28 见 sprints 记录", "S1–S29 见 sprints 记录")
rep(rm, "S26–S28 落地项目 Agent 智能体交付包（MCP/Skills/RAG/Rules/知识库）、只读工具/结构化资源/负向门禁、独立 agent-delivery CI 作业与 RAG 新鲜度门禁；", "S26–S29 落地项目 Agent 智能体交付包（MCP/Skills/RAG/Rules/知识库）、只读工具/结构化资源/负向门禁、独立 agent-delivery CI 作业与 RAG 新鲜度门禁、机器可读公开基准汇总与 benchmark_summary 工具；")
rep(rm, "`docs/sprints.md` S1–S25 |", "`docs/sprints.md` S1–S29 |")
rep(
    rm,
    "S28（2026-12-27）：`S28-AGENT-CI-AND-RAG-HARDENING`——新增独立 `agent-delivery` CI 作业（RAG build/check、交付测试 14 项、RAG 测试 11 项、S28 文档审计），`format` 作业仅保留 clang-format（12 个 job 定义 / matrix 展开 13 个运行 job）；RAG 新增 `check` 子命令与逐字段索引比较；MCP 升级 1.2.0 新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources，非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602`；交付/RAG 测试增加索引陈旧/缺失与 MCP 非法参数负向覆盖；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)。",
    "S28（2026-12-27）：`S28-AGENT-CI-AND-RAG-HARDENING`——新增独立 `agent-delivery` CI 作业（RAG build/check、交付测试 14 项、RAG 测试 11 项、S28 文档审计），`format` 作业仅保留 clang-format（12 个 job 定义 / matrix 展开 13 个运行 job）；RAG 新增 `check` 子命令与逐字段索引比较；MCP 升级 1.2.0 新增 `check_rag_index` 只读工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` Resources，非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602`；交付/RAG 测试增加索引陈旧/缺失与 MCP 非法参数负向覆盖；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)。\nS29（2026-12-27）：`S29-AGENT-BENCHMARK-SUMMARY`——新增 `agent/benchmark_summary.py` 与 `agent/benchmark-summary.json`，从 S14/S15/S25 四份公开基准证据日志生成 4 suites/4 sources 机器可读汇总（带来源 SHA-256）；CLI `build`/`check` 校验新鲜度并点名差异字段（陈旧退 1、缺失/损坏/非对象退 2）；MCP 升级 1.3.0 新增只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` Resource；`agent-delivery` 作业追加 `benchmark_summary.py check` 与 benchmark 5 项测试，交付测试 15 项、7 类负向证明；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s29-agent-benchmark-summary-report.md](s29-agent-benchmark-summary-report.md)。",
)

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
if not sp.read_text(encoding="utf-8").endswith("\n"):
    rep(sp, sp.read_text(encoding="utf-8")[-20:], sp.read_text(encoding="utf-8")[-20:] + "\n")
p = ROOT / sp
p.write_text(p.read_text(encoding="utf-8") + s29_sprint, encoding="utf-8")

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

print("PATCH_DOCS_OK")