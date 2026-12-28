#!/usr/bin/env python3
"""Synchronize all S35-facing docs and agent assets (preserve original line endings)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def patch(rel: str, edits: list[tuple[str, str]]) -> None:
    path = ROOT / rel
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    if "S35" in text:
        print(f"skip already-synchronized: {rel}")
        return
    for old, new in edits:
        if old not in text:
            raise SystemExit(f"missing anchor in {rel}: {old[:120]!r}")
        text = text.replace(old, new, 1)
    if crlf:
        out = text.replace("\n", "\r\n").encode("utf-8")
    else:
        out = text.encode("utf-8")
    path.write_bytes(out)


# ---- docs/design-development-process-overview.md ----
patch("docs/design-development-process-overview.md", [
    ("本文回答「每个 sprint（S0–S34）是怎么从问题走到设计、实现与验收的」。",
     "本文回答「每个 sprint（S0–S35）是怎么从问题走到设计、实现与验收的」。"),
    ("当前收口报告见 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34）、",
     "当前收口报告见 [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)（S35）、[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34）、"),
    ("更新日期：2026-12-28（S34 收口，覆盖 S0–S34 逐版本设计过程）。",
     "更新日期：2026-12-28（S35 收口，覆盖 S0–S35 逐版本设计过程）。"),
    ("## 3. S0–S34 演进概要", "## 3. S0–S35 演进概要"),
    ("| S34 | 2026-12-28 | 离线 RAG 检索质量评测与门禁 | ADR-0001 + 固定 12 条评测集（k=5、单权威来源）；`load_eval_dataset`/`evaluate_retrieval`/`rag.py eval` 计算 Recall@k/MRR@k/nDCG@k（阈值 0.90/0.55/0.65，默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143）；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP server_version 保持 1.7.0；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n",
     "| S34 | 2026-12-28 | 离线 RAG 检索质量评测与门禁 | ADR-0001 + 固定 12 条评测集（k=5、单权威来源）；`load_eval_dataset`/`evaluate_retrieval`/`rag.py eval` 计算 Recall@k/MRR@k/nDCG@k（阈值 0.90/0.55/0.65，默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143）；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP server_version 保持 1.7.0；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n| S35 | 2026-12-28 | 离线 RAG 评测摘要与 MCP 只读暴露 | `agent/rag/eval_summary.py` + `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation、`build`/`check` 字段级新鲜度/通过门禁）；MCP 1.8.0 新增只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；manifest 1.9.0/S35；CI `agent-delivery` 增加 `eval_summary.py check` 并切 S35 审计；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n"),
    ("## 4. 各版本设计开发过程（S0–S34）", "## 4. 各版本设计开发过程（S0–S35）"),
    ("\n## 5. 交付前验证与质量门禁", """
### 4.37 S35 — 离线 RAG 评测摘要与 MCP 只读暴露（2026-12-28，S35-RAG-EVAL-SUMMARY-MCP）
- **上游信号**：S34 收口非目标明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格；S34 评测结果仅存在于 CLI 输出，缺可提交摘要与只读入口；S29 `benchmark_summary.py` / `benchmark-summary.json` / `get_benchmark_summary` / `spatialai://benchmarks/summary.json` 提供同类模式。
- **范围限定**：仅改/新增 `agent/rag/eval_summary.py`、`agent/rag/eval-summary.json`、`agent/mcp/server.py`、`agent/manifest.json`、`agent/rag/tests/test_rag.py`、`agent/tests/test_agent_delivery.py`、`.csiv/s35/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与本概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改评测集/阈值/BM25/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s35/规格卡.md` 锁定 S35-R1..R5 与非目标；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-3501..3509；`docs/adr-0002-rag-eval-summary-mcp.md` 固化摘要 schema、新鲜度门禁、MCP 工具/资源与非目标；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：
  - **摘要生成器**：`agent/rag/eval_summary.py` 仅用标准库并复用 `rag.load_eval_dataset`/`rag.build_index`/`rag.evaluate_retrieval`/`rag.compare_payloads`；`build_summary` 生成 `schema_version=1`、`sprint="S35-RAG-EVAL-SUMMARY-MCP"`、`generated_by="agent/rag/eval_summary.py"`，记录 `dataset.path=agent/rag/eval_queries.json`/64 位 SHA-256/`eval_version=1`、实时 `index.sources/chunks/vocabulary` 与 S34 完整 `evaluation`（`k/query_count/thresholds/metrics/passed/failures/queries`）；`write_summary` 写 UTF-8 + `ensure_ascii=False` + `indent=2` + 结尾换行；`agent/rag/eval-summary.json` 已提交。
  - **新鲜度门禁**：`check_saved_summary` 实时重算并字段级比较，且要求 `evaluation.passed=true`；一致输出 `RAG EVAL SUMMARY CHECK OK ... queries=12 recall_at_k=... mrr_at_k=... ndcg_at_k=...` rc0；陈旧/漂移/评测不通过输出 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 并点名 `evaluation.metrics.*`/`evaluation.queries[*].*`，rc1；缺失、非法 JSON、非对象 JSON 输出 `... error=...` rc2；构建时数据集错误 `RAG ERROR ...` rc2，均无 traceback。
  - **MCP 只读暴露**：`SERVER_VERSION="1.8.0"`；新增第 13 个只读工具 `get_rag_eval_summary`（可选 `query_id`：1..128、`^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`；全量返回摘要字段与 queries，未知 query `isError=true` 含 `query not found`）；新增资源 `spatialai://rag/eval-summary.json`（`rag` 资源白名单由仅 `config.json` 扩为 `config.json`/`eval-summary.json`），资源条目 17→18；`run_doc_audit` 描述与处理器切 `.csiv/s35/doc_audit.py`。
  - **测试/负向/清单/CI**：RAG 测试 23→26 项（`TestRagEvalSummary` 3 项：构建/检查一致与 CLI、陈旧字段点名、缺失/损坏/构建数据错误 rc2）；交付测试 19→20 项（`test_mcp_rag_eval_summary_tool_and_resource` 覆盖全量/过滤/未知 query/非法 query_id/资源读取/计数/版本）；benchmark 测试保持 5 项；`.csiv/s35/negative_proof.py` 24→28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.9.0/S35（13 tools、11 resource patterns、18 resources），登记 `rag.eval.summary` 与 `rag_eval_summary_build/check`；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切 S35 审计。
  - **文档**：新增本 §4.37 与 [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)、ADR-0002，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引；S35 文档入库后最终语料实测基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180`，摘要以最终重建索引与构建结果为准。
- **验证**：本地全链 `verify.sh`：`RAG 26/26`、`交付 20/20`、`benchmark 5/5`、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180`、负向证明 28/28 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding enabled=false active=false backend=none`、`S35 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S35_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s35/evidence/ci-two-green.json`、`.csiv/s35/执行报告.md` §6；`agent-delivery` 日志包含 `RAG EVAL SUMMARY CHECK OK`、`RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 20 tests`/`Ran 5 tests`/`Ran 26 tests`、`S35 DOC AUDIT OK`，`format` 仅 clang-format。

## 5. 交付前验证与质量门禁"""),
    ("S25/S26/S27/S28/S29/S30/S31/S32/S33/S34 收口把前面的验证经验",
     "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35 收口把前面的验证经验"),
    ("RAG 测试 23 项、负向证明 24 类，保存 job 摘要、持久化基准摘录与 Agent 作业日志。",
     "RAG 测试 23 项、负向证明 24 类；S35 起 `agent/rag/eval_summary.py check` 校验 `agent/rag/eval-summary.json` 新鲜度并强制实时 `evaluation.passed=true`，MCP 1.8.0 以只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json` 暴露摘要，RAG 测试 26 项、交付测试 20 项、负向证明 28 类；保存 job 摘要、持久化基准摘录与 Agent 作业日志。"),
    ("## 6. 当前状态与后续（2026-12-28 S34）", "## 6. 当前状态与后续（2026-12-28 S35）"),
    ("- **主线位置**：S0–S34 全部收口；", "- **主线位置**：S0–S35 全部收口；"),
    ("Agent 交付包测试 19 项 + benchmark 汇总测试 5 项 + RAG 测试 23 项在 Windows/WSL 均通过、负向证明 24 类。",
     "Agent 交付包测试 20 项 + benchmark 汇总测试 5 项 + RAG 测试 26 项在 Windows/WSL 均通过、负向证明 28 类。"),
    ("S34 为离线 RAG 增加固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`、ADR-0001），RAG 测试 23 项、负向证明 24 类（C++ 源码与接口语义仍不变）；",
     "S34 为离线 RAG 增加固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`、ADR-0001），RAG 测试 23 项、负向证明 24 类（C++ 源码与接口语义仍不变）；S35 将 S34 评测结果沉淀为 `agent/rag/eval-summary.json`（dataset SHA-256、index 统计、完整 evaluation）并提供 `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`（RAG 测试 26 项、交付测试 20 项、负向证明 28 类；C++ 源码与接口语义仍不变）；"),
    ("- **S33/S34 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，RAG 嵌入插件 `agent/rag/embeddings/`，报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`、`docs/s34-rag-retrieval-eval-gate-report.md`。后续候选：",
     "- **S34/S35 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，RAG 嵌入插件 `agent/rag/embeddings/`，评测摘要 `agent/rag/eval-summary.json`，报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`、`docs/s34-rag-retrieval-eval-gate-report.md`、`docs/s35-rag-eval-summary-mcp-report.md`。后续候选：RAG 评测摘要历史趋势/更多指标或摘要资源过滤扩展（须另立 ADR 与规格）；"),
    ("python .csiv/s34/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s34/verify.sh\n```",
     "python .csiv/s34/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s34/verify.sh\n\n# 19) S35 离线 RAG 评测摘要与 MCP 只读暴露验证（Windows 或 WSL）\npython agent/rag/eval_summary.py build\npython agent/rag/eval_summary.py check\npython agent/rag/rag.py check\npython agent/rag/rag.py eval\npython agent/rag/tests/test_rag.py -v\npython agent/tests/test_agent_delivery.py -v\npython .csiv/s35/negative_proof.py\npython .csiv/s35/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s35/verify.sh\n```"),
    ("  [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、\n  [agent/README.md](../agent/README.md)",
     "  [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、\n  [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)、\n  [agent/README.md](../agent/README.md)"),
])

# ---- docs/roadmap.md ----
patch("docs/roadmap.md", [
    ("## 1. 现状基线（Baseline，2026-12-28 S32 复核）", "## 1. 现状基线（Baseline，2026-12-28 S35 复核）"),
    ("S1–S34 见 sprints 记录", "S1–S35 见 sprints 记录"),
    ("S34 增加离线 RAG 检索质量评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`，1.8.0）；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S31 |",
     "S34 增加离线 RAG 检索质量评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`，1.8.0）、S35 将评测结果沉淀为机器可读 `agent/rag/eval-summary.json` 并新增 `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json` 资源（manifest 1.9.0/S35）；默认零依赖、H3/空间索引/PostGIS 可选 | `docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S35 |"),
    ("S34（2026-12-28）：`S34-RAG-RETRIEVAL-EVAL-GATE`",
     "S35（2026-12-28）：`S35-RAG-EVAL-SUMMARY-MCP`——新增 `agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation 结果）；`build`/`check` 复用 S34 评测函数并以 `rag.compare_payloads` 做字段级新鲜度门禁（OK rc0 / 陈旧点名字段 rc1 / 缺失损坏与数据错误 rc2 无 traceback），且要求实时 `evaluation.passed=true`；MCP 升 1.8.0 新增只读 `get_rag_eval_summary`（精确 `query_id` 过滤、1..128、`^[a-z0-9][a-z0-9_-]*$`）与 `spatialai://rag/eval-summary.json` 资源，工具 13/资源模式 11/资源条目 18/提示词 2；`agent/manifest.json` 升 1.9.0/S35 并登记 `rag.eval.summary`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；CI `agent-delivery` 增加 `eval_summary.py check` 并切 S35 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；S35 文档入库后最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180`；不改 C++ 源码/评测集/阈值/BM25/索引格式 2/默认嵌入 none/项目版本号，`ISpatialIndex` 维持 L2；文档新增 [adr-0002-rag-eval-summary-mcp.md](adr-0002-rag-eval-summary-mcp.md) 与 [s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)。\nS34（2026-12-28）：`S34-RAG-RETRIEVAL-EVAL-GATE`"),
])

# ---- docs/sprints.md ----
sprints_path = ROOT / "docs/sprints.md"
sprints_raw = sprints_path.read_bytes()
sprints_crlf = b"\r\n" in sprints_raw
sprints_text = sprints_raw.decode("utf-8").replace("\r\n", "\n")
if "### S35（2026-12-28，S35-RAG-EVAL-SUMMARY-MCP）" not in sprints_text:
    sprints_text = sprints_text.rstrip("\n") + "\n\n" + """### S35（2026-12-28，S35-RAG-EVAL-SUMMARY-MCP）
- **上游信号**：S34 规格卡非目标明确将 `RAG Eval Summary` MCP 工具与新 Resource URI 留待后续独立 ADR 与规格；S34 评测结果仅有 CLI 输出，缺可提交机器可读摘要与只读入口；S29 `benchmark_summary.py` + `get_benchmark_summary` + `spatialai://benchmarks/summary.json` 提供同类模式。
- **Delivery**：新增 `docs/adr-0002-rag-eval-summary-mcp.md`、`agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（`schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`generated_by=agent/rag/eval_summary.py`；`dataset.path/agent/rag/eval_queries.json`+SHA-256+eval_version、实时 `index.sources/chunks/vocabulary`、完整 `evaluation`）✅；`build_summary`/`write_summary`/`check_saved_summary` 复用 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`，`build` 输出 `RAG EVAL SUMMARY BUILT ...`，`check` 一致且实时 `passed=true` rc0 `RAG EVAL SUMMARY CHECK OK ...`、陈旧/漂移/评测不通过 rc1 点名 `evaluation.metrics.*`/`evaluation.queries[*].*`、缺失/非法 JSON/非对象 rc2 无 traceback、构建数据集错误 `RAG ERROR` rc2 ✅；`agent/mcp/server.py` 升 1.8.0，新增第 13 个只读工具 `get_rag_eval_summary`（`query_id` 1..128、pattern `^[a-z0-9][a-z0-9_-]*$`、未知 query `isError` 含 `query not found`）与资源 `spatialai://rag/eval-summary.json`（rag 白名单 config/eval-summary；资源条目 18、资源模式 11、提示词 2），`run_doc_audit` 切 `.csiv/s35/doc_audit.py` ✅；`agent/manifest.json` 升 1.9.0/S35 并登记 `rag.eval.summary`/`rag_eval_summary_build`/`rag_eval_summary_check`/`rag_eval_summary_cli`/`rag_eval_summary_json`/`rag_eval_summary_adr` ✅；RAG 测试 23→26 项（`TestRagEvalSummary` 3 项）、交付测试 19→20 项（MCP 摘要工具/资源）、benchmark 测试保持 5 项；`.csiv/s35/negative_proof.py` 24→28 类（新增 `rag_eval_summary_stale_metrics`/`rag_eval_summary_missing`/`rag_eval_summary_corrupt`/`mcp_eval_summary_unknown_query`）`NEGATIVE_PROOF_OVERALL=0` ✅；CI `agent-delivery` 增加 `python agent/rag/eval_summary.py check` 并切 S35 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）✅；新增 S35 报告、overview §4.37、roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新并重建 RAG 索引，最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180` ✅；不改 C++ 源码/评测集/阈值/BM25/索引格式/默认嵌入/项目版本号，不引入第三方依赖/网络/模型，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 26/26、交付测试 20/20、benchmark 测试 5/5、`RAG EVAL SUMMARY BUILT/CHECK OK`、`RAG EVAL OK`、28 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S35 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `eval_summary.py check`/S35 audit、既有 `spatialai_tests 159 test(s), 0 failure(s)`、本地 `VERIFY_S35_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿与最终 HEAD 证据见 `.csiv/s35/evidence/ci-two-green.json` 与 `.csiv/s35/执行报告.md` §6。
- **结果摘要**：S34 固定评测结果获得可提交、可字段级核对新鲜度的机器可读摘要与 MCP 只读入口，CI 与本地门禁都能在索引/语料/评测集/阈值漂移时点名坏项；默认 BM25 检索行为、评测集与阈值不变，仅因 S35 文档进入语料使 MRR/nDCG 基线从 S34 的 0.6208/0.7143 变为 0.6250/0.7180，如实披露并重新生成摘要。
- **Θ 修订**：确立「评测摘要由实时评测函数生成并提交，不复制算法；新鲜度检查必须字段级比较且要求实时评测通过；缺失/损坏/构建数据错误 rc2 无 traceback；MCP 摘要工具只读且严格参数/资源白名单，未知 query 明确 `isError`；文档入库后必须按最终语料重建索引与摘要并回写实测数字」口径。
""" + "\n"
    if sprints_crlf:
        sprints_text = sprints_text.replace("\r\n", "\n").replace("\n", "\r\n")
    sprints_path.write_bytes(sprints_text.encode("utf-8") if not sprints_crlf else sprints_text.encode("utf-8"))

# ---- README.md ----
patch("README.md", [
    ("- [S34 offline RAG retrieval eval gate report](docs/s34-rag-retrieval-eval-gate-report.md)",
     "- [S35 RAG eval summary and MCP exposure report](docs/s35-rag-eval-summary-mcp-report.md) — ADR-0002 adds `agent/rag/eval_summary.py` + `agent/rag/eval-summary.json` (schema 1: dataset SHA-256, live index stats, full evaluation) with `build`/`check` field-level freshness and pass gates; MCP 1.8.0 adds read-only `get_rag_eval_summary` (exact `query_id` filter) and `spatialai://rag/eval-summary.json`; RAG tests 26 + delivery tests 20 + benchmark 5 + 28-class negative proof, manifest 1.9.0/S35; no C++ changes (`ISpatialIndex` stays L2)\n- [S34 offline RAG retrieval eval gate report](docs/s34-rag-retrieval-eval-gate-report.md)"),
    ("[Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S34 evolution, gates, evidence and reproduction entry points",
     "[Design & development process overview](docs/design-development-process-overview.md) — CSIV dual-loop workflow, architecture seams, S0–S35 evolution, gates, evidence and reproduction entry points"),
])

# ---- docs/README.zh-CN.md ----
patch("docs/README.zh-CN.md", [
    ("[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34：",
     "[s35-rag-eval-summary-mcp-report.md](s35-rag-eval-summary-mcp-report.md)（S35：ADR-0002 新增 `agent/rag/eval_summary.py` 与 `agent/rag/eval-summary.json`（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation）及 `build`/`check` 字段级新鲜度/通过门禁；MCP 1.8.0 新增只读 `get_rag_eval_summary`（精确 `query_id` 过滤）与 `spatialai://rag/eval-summary.json`；RAG 测试 26 项 + 交付测试 20 项 + benchmark 5 项 + 28 类负向证明；manifest 1.9.0/S35；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34："),
    ("设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S34 演进、门禁与证据体系、复现入口",
     "设计开发过程概要：CSIV 双环流程、五接缝架构、S0–S35 演进、门禁与证据体系、复现入口"),
])

# ---- CHANGELOG.md ----
patch("CHANGELOG.md", [
    ("- S34: Offline RAG retrieval quality evaluation gate (`S34-RAG-RETRIEVAL-EVAL-GATE`)",
     "- S35: Offline RAG retrieval eval summary and read-only MCP exposure (`S35-RAG-EVAL-SUMMARY-MCP`) — ADR-0002 adds `agent/rag/eval_summary.py` and `agent/rag/eval-summary.json` (schema 1; dataset path/SHA-256/eval_version, live index sources/chunks/vocabulary, full `evaluation` from `rag.evaluate_retrieval`), with `build` (`RAG EVAL SUMMARY BUILT ...`) and `check` (`RAG EVAL SUMMARY CHECK OK ...` rc0; stale/field drift or live eval failure rc1 naming `evaluation.metrics.*`/`evaluation.queries[*].*`; missing/corrupt/non-object rc2 and malformed dataset `RAG ERROR` rc2 without traceback); MCP 1.8.0 adds read-only `get_rag_eval_summary` (optional exact `query_id`, 1..128, `^[a-z0-9][a-z0-9_-]*$`, unknown query `isError` `query not found`) and `spatialai://rag/eval-summary.json` resource (13 tools / 11 resource patterns / 18 resources / 2 prompts), `run_doc_audit` switches to `.csiv/s35/doc_audit.py`; manifest 1.9.0/S35 registers `rag.eval.summary` and eval-summary build/check; RAG tests 26 + delivery tests 20 + benchmark tests 5 + 28-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI adds `python agent/rag/eval_summary.py check` and switches to S35 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); final corpus baseline `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180` (S34 baseline 0.6208/0.7143 reflects pre-S35 corpus; no metric/threshold/BM25/index-format/embedding-default change); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s35-rag-eval-summary-mcp-report.md`.\n- S34: Offline RAG retrieval quality evaluation gate (`S34-RAG-RETRIEVAL-EVAL-GATE`)"),
])

# ---- agent/README.md ----
patch("agent/README.md", [
    ("本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、\nRules 与知识库**（S34 为离线 RAG 增加固定评测集、Recall@k/MRR@k/nDCG@k 指标、阈值门禁与 `rag.py eval` CLI）。",
     "本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、\nRules 与知识库**（S34 为离线 RAG 增加固定评测集、Recall@k/MRR@k/nDCG@k 指标、阈值门禁与 `rag.py eval` CLI；S35 增加 `agent/rag/eval-summary.json` + `eval_summary.py build/check` 字段级新鲜度门禁与 MCP 1.8.0 只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`）。"),
    ("├── rag/\n│   ├── rag.py                   # 离线 BM25 RAG 核心 + 可选嵌入混合 + CLI",
     "├── rag/\n│   ├── rag.py                   # 离线 BM25 RAG 核心 + 可选嵌入混合 + CLI\n│   ├── eval_summary.py          # RAG 评测摘要 build/check（S35）\n│   ├── eval-summary.json        # 机器可读 RAG 评测摘要（S35）"),
    ("│   └── tests/test_rag.py        # RAG 单测（23 项，含检索评测门禁、配置结构与索引载荷边界）",
     "│   └── tests/test_rag.py        # RAG 单测（26 项，含检索评测门禁、评测摘要、配置结构与索引载荷边界）"),
    ("    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB/边界与组合校验自检（19 项）",
     "    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB/边界与组合校验自检（20 项，含评测摘要工具/资源）"),
    ("| `run_doc_audit` | 执行固定 S34 文档/清单/CI 审计脚本 `.csiv/s34/doc_audit.py` |",
     "| `run_doc_audit` | 执行固定 S35 文档/清单/CI 审计脚本 `.csiv/s35/doc_audit.py` |"),
    ("| `get_benchmark_summary` | 只读返回 `agent/benchmark-summary.json`（可选 `suite` 精确过滤；未知 suite `isError`），12 个工具之一 |",
     "| `get_benchmark_summary` | 只读返回 `agent/benchmark-summary.json`（可选 `suite` 精确过滤；未知 suite `isError`），13 个工具之一 |\n| `get_rag_eval_summary` | 只读返回 `agent/rag/eval-summary.json`（可选 `query_id` 精确过滤；未知 query `isError`），13 个工具之一 |"),
    ("`spatialai://agent/README.md`、`spatialai://rag/config.json`、`spatialai://benchmarks/summary.json`；",
     "`spatialai://agent/README.md`、`spatialai://rag/config.json`、`spatialai://rag/eval-summary.json`、`spatialai://benchmarks/summary.json`；"),
    ("- 接口：CLI（`query` / `build` / `check` / `stats` / `embedding-info`）与 Python `KnowledgeIndex`；MCP 共用同一实现。",
     "- 接口：CLI（`query` / `build` / `check` / `stats` / `embedding-info` / `eval`）与 Python `KnowledgeIndex`；MCP 共用同一实现。\n- 评测摘要（S35）：`agent/rag/eval_summary.py build` 生成 `agent/rag/eval-summary.json`，`check` 字段级比对实时评测并强制 `evaluation.passed=true`；缺失/损坏/构建数据集错误退 2 无 traceback。"),
    ("S34 增加固定 12 条评测集与 `rag.py eval` 检索质量门禁（Recall@k/MRR@k/nDCG@k，阈值 0.90/0.55/0.65）。",
     "S34 增加固定 12 条评测集与 `rag.py eval` 检索质量门禁（Recall@k/MRR@k/nDCG@k，阈值 0.90/0.55/0.65）；S35 增加 `TestRagEvalSummary` 3 项摘要构建/检查/缺失损坏测试（RAG 测试 26 项）。"),
    ("S33 再扩至 21 类；S34 增至 24 类（新增 RAG eval 缺来源/阈值违约/畸形数据集）。",
     "S33 再扩至 21 类；S34 增至 24 类（新增 RAG eval 缺来源/阈值违约/畸形数据集）；S35 增至 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）。"),
    ("\n## 测试与验收", """
### 12. 离线 RAG 评测摘要与 MCP 只读暴露（S35）

- ADR-0002（`docs/adr-0002-rag-eval-summary-mcp.md`）固定摘要 schema 与门禁：`agent/rag/eval_summary.py` 仅用标准库并复用 S34 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`；`agent/rag/eval-summary.json` 记录 `schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`generated_by=agent/rag/eval_summary.py`、`dataset.path/sha256/eval_version`、实时 `index.sources/chunks/vocabulary` 与完整 `evaluation`。
- `python agent/rag/eval_summary.py build` 输出 `RAG EVAL SUMMARY BUILT ...` 并写摘要；`check` 一致且实时 `evaluation.passed=true` 输出 `RAG EVAL SUMMARY CHECK OK ...` 退 0；陈旧/字段漂移/实时评测失败输出 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 并点名 `evaluation.metrics.*`/`evaluation.queries[*].*` 退 1；缺失/非法 JSON/非对象 JSON 输出 `... error=...` 退 2；构建时数据集错误 `RAG ERROR` 退 2，均无 traceback。
- MCP `1.8.0` 新增第 13 个只读工具 `get_rag_eval_summary`（可选 `query_id`：1..128、`^[a-z0-9][a-z0-9_-]*$`、`additionalProperties=false`；未知 query 返回 `isError=true` 含 `query not found`）与资源 `spatialai://rag/eval-summary.json`（`rag` 资源白名单扩为 `config.json`/`eval-summary.json`）；`run_doc_audit` 描述与处理器切 `.csiv/s35/doc_audit.py`；资源模式 11/资源条目 18/提示词 2。
- `agent/manifest.json` 升 `1.9.0` / `S35-RAG-EVAL-SUMMARY-MCP`，登记 `rag.eval.summary`、`rag_eval_summary_cli/json/adr` 与 `rag_eval_summary_build/check`；RAG 测试 26 项、交付测试 20 项、benchmark 测试 5 项；负向证明 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；不改 BM25/分块/权重/评测集/阈值/索引格式 2/默认嵌入 none。

## 测试与验收"""),
    ("python agent/rag/rag.py embedding-info\npython agent/benchmark_summary.py check\npython agent/tests/test_benchmark_summary.py -v\npython .csiv/s34/doc_audit.py",
     "python agent/rag/rag.py embedding-info\npython agent/rag/rag.py eval\npython agent/rag/eval_summary.py check\npython agent/benchmark_summary.py check\npython agent/tests/test_benchmark_summary.py -v\npython .csiv/s35/doc_audit.py"),
    ("测试覆盖（交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项）：",
     "测试覆盖（交付测试 20 项、benchmark 测试 5 项、RAG 测试 26 项）："),
    ("- MCP：`initialize`、`tools/list`（12 个工具）、`tools/call`（RAG/读文档/模块/状态/越权拒绝/\n  价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤，以及 schema 违约 `isError` 点名）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源，`rag/config.json` 含默认关闭的 embedding 块；严格 URI 校验）",
     "- MCP：`initialize`、`tools/list`（13 个工具）、`tools/call`（RAG/读文档/模块/状态/越权拒绝/\n  价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤/RAG 评测摘要全量与 `query_id` 过滤/未知 query 与非法 query_id `isError`，以及 schema 违约 `isError` 点名）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源，`rag/config.json` 含默认关闭的 embedding 块、`rag/eval-summary.json` 可读；严格 URI 校验）"),
    ("- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、索引 `check` 一致/陈旧/缺失/损坏、路径边界、嵌入插件/混合召回/默认零回归/配置漂移、配置结构非法与索引载荷损坏（CLI 退 2 无 traceback）。",
     "- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、索引 `check` 一致/陈旧/缺失/损坏、路径边界、嵌入插件/混合召回/默认零回归/配置漂移、配置结构非法与索引载荷损坏（CLI 退 2 无 traceback）、固定评测集通过/阈值失败/数据错误、评测摘要构建/新鲜度字段点名/缺失损坏/CLI。"),
    ("- 负向门禁（24 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、\n  manifest 缺入口、RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词未知参数、MCP 提示词非字符串 `goal`、MCP 资源 URI query/fragment/百分号/非规范路径、MCP 工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引 index payload，校验器均须点名失败（不改动真实仓库资产）。",
     "- 负向门禁（28 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、\n  manifest 缺入口、RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词未知参数、MCP 提示词非字符串 `goal`、MCP 资源 URI query/fragment/百分号/非规范路径、MCP 工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引 index payload、RAG 评测缺来源/阈值违约/畸形数据集、RAG 评测摘要陈旧指标/缺失/损坏、MCP 摘要未知 query，校验器均须点名失败（不改动真实仓库资产）。"),
    ("- CI：独立 `agent-delivery` 作业执行 RAG build/check、`embedding-info`、benchmark check、交付 19 项 + benchmark 5 项 + RAG 23 项测试、S34 文档审计；`format` 作业只做 clang-format。",
     "- CI：独立 `agent-delivery` 作业执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、benchmark check、交付 20 项 + benchmark 5 项 + RAG 26 项测试、S35 文档审计；`format` 作业只做 clang-format。"),
])

# ---- AGENTS.md ----
patch("AGENTS.md", [
    ("python agent/rag/rag.py eval\npython agent/rag/rag.py query",
     "python agent/rag/rag.py eval\npython agent/rag/eval_summary.py check\npython agent/rag/eval_summary.py build\npython agent/rag/rag.py query"),
    ("修改文档后运行对应审计（如 `.csiv/s34/doc_audit.py`、`scripts/value_dashboard.py --check`）。",
     "修改文档后运行对应审计（如 `.csiv/s35/doc_audit.py`、`scripts/value_dashboard.py --check`）。"),
    ("`python agent/rag/rag.py embedding-info`、`python agent/rag/rag.py eval`、\n   `python agent/benchmark_summary.py check` 与 `python .csiv/s34/doc_audit.py`（刷新 `agent/rag/index.json`）。",
     "`python agent/rag/rag.py embedding-info`、`python agent/rag/rag.py eval`、\n   `python agent/rag/eval_summary.py build`、`python agent/rag/eval_summary.py check`、\n   `python agent/benchmark_summary.py check` 与 `python .csiv/s35/doc_audit.py`（刷新 `agent/rag/index.json` 与 `agent/rag/eval-summary.json`）。"),
    ("- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S34 固定审计脚本切 `.csiv/s34/doc_audit.py`，S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。",
     "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`、S35 只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`；`search_knowledge` 支持可选嵌入混合检索；S35 固定审计脚本切 `.csiv/s35/doc_audit.py`，S34 评测门禁、S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.8.0）。"),
    ("- `agent/rag/eval_queries.json`：S34 固定 12 条检索评测集（k=5、单权威来源，阈值 0.90/0.55/0.65），由 `python agent/rag/rag.py eval` 执行。",
     "- `agent/rag/eval_queries.json`：S34 固定 12 条检索评测集（k=5、单权威来源，阈值 0.90/0.55/0.65），由 `python agent/rag/rag.py eval` 执行。\n- `agent/rag/eval_summary.py` / `agent/rag/eval-summary.json`：S35 离线 RAG 评测摘要与新鲜度门禁（`build`/`check`，实时复用 S34 评测函数）；ADR-0002。"),
])

# ---- .cursor/rules/spatial-ai.mdc ----
patch(".cursor/rules/spatial-ai.mdc", [
    ("5. After changing Agent assets, run `python agent/tests/test_agent_delivery.py`, refresh the RAG index with `python agent/rag/rag.py build`, verify with `python agent/rag/rag.py check`, inspect optional embedding config with `python agent/rag/rag.py embedding-info`, run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, and run `python .csiv/s34/doc_audit.py` (S34 doc audit, ADR-0001 RAG retrieval eval gate: 12 queries, Recall@k/MRR@k/nDCG@k thresholds 0.90/0.55/0.65; MCP 1.7.0 schema validation; RAG tests 23, delivery tests 19, negative proof 24).",
     "5. After changing Agent assets, run `python agent/tests/test_agent_delivery.py`, refresh the RAG index with `python agent/rag/rag.py build`, verify with `python agent/rag/rag.py check`, inspect optional embedding config with `python agent/rag/rag.py embedding-info`, run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, rebuild/verify the RAG eval summary with `python agent/rag/eval_summary.py build` and `python agent/rag/eval_summary.py check`, and run `python .csiv/s35/doc_audit.py` (S35 doc audit, ADR-0001 eval gate + ADR-0002 eval summary/MCP exposure: summary schema 1, field-level check, read-only `get_rag_eval_summary` and `spatialai://rag/eval-summary.json`; MCP 1.8.0, manifest 1.9.0; RAG tests 26, delivery tests 20, negative proof 28)."),
])

# ---- KB 03 ----
patch("agent/knowledge/03-build-test-and-ci.md", [
    ("`agent-delivery` 独立作业：RAG `build`/`check`、`rag.py eval`（S34 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁）、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项、`S34 DOC AUDIT OK`；S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 24 类；",
     "`agent-delivery` 独立作业：RAG `build`/`check`、`rag.py eval`（S34 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁）、`eval_summary.py check`（S35 评测摘要新鲜度/实时通过门禁）、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 20 项、benchmark 测试 5 项、RAG 测试 26 项、`S35 DOC AUDIT OK`；S35 RAG 评测摘要与 MCP 只读暴露、S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 28 类；"),
    ("- `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` 提供只读基准汇总入口。",
     "- `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json` 提供只读基准汇总入口；S35 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json` 提供只读 RAG 评测摘要入口。"),
])

# ---- KB 05 ----
patch("agent/knowledge/05-csiv-workflow-and-gates.md", [
    ("修改检索算法、分块/权重、`eval_queries.json`、阈值或文档语料后必须复跑 `rag.py eval`。",
     "修改检索算法、分块/权重、`eval_queries.json`、阈值或文档语料后必须复跑 `rag.py eval`。S35 增加离线 RAG 评测摘要与 MCP 只读暴露（`agent/rag/eval_summary.py` + `eval-summary.json`，字段级新鲜度/实时通过门禁；只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`），由 `.csiv/s35/doc_audit.py`、RAG 测试 26 项、交付测试 20 项与 28 类负向证明（`python .csiv/s35/negative_proof.py`）门禁；修改评测集、索引、检索算法或文档语料后必须重建索引、重新 `eval_summary.py build` 并复跑 `check`。"),
    ("S34 起离线 RAG 检索质量由 S34 审计、`rag.py eval`、RAG 测试 23 项与 24 类负向证明门禁（默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143，阈值 0.90/0.55/0.65）。",
     "S34 起离线 RAG 检索质量由 S34 审计、`rag.py eval`、RAG 测试 23 项与 24 类负向证明门禁（阈值 0.90/0.55/0.65）；S35 起评测摘要 `agent/rag/eval-summary.json` 由 `eval_summary.py check`、RAG 测试 26 项、交付测试 20 项与 28 类负向证明门禁（最终语料默认 BM25 基线 recall=1.0、MRR≈0.6250、nDCG≈0.7180，摘要新鲜度与实时 `evaluation.passed=true` 同时校验）。"),
])

# ---- KB 06 ----
patch("agent/knowledge/06-agent-tooling-and-mcp.md", [
    ("| RAG | `agent/rag/rag.py` | 离线 BM25 检索，可选嵌入后端混合打分，支持 CLI 与 Python API |",
     "| RAG | `agent/rag/rag.py` | 离线 BM25 检索，可选嵌入后端混合打分，支持 CLI 与 Python API |\n| RAG 评测摘要 | `agent/rag/eval_summary.py` / `eval-summary.json` | S35 固定评测摘要、build/check 新鲜度门禁与 MCP 只读暴露 |"),
    ("| 测试 | `agent/tests/test_agent_delivery.py` | 19 项自检：RAG、MCP 协议/资源/参数/schema 字符串与组合关键字边界、Skills/Rules/KB 与负向突变 |",
     "| 测试 | `agent/tests/test_agent_delivery.py` | 20 项自检：RAG、MCP 协议/资源/参数/schema 字符串与组合关键字边界、评测摘要工具/资源、Skills/Rules/KB 与负向突变 |"),
    ("- `run_doc_audit()`：执行仓库固定脚本 `.csiv/s34/doc_audit.py`，返回 `returncode` /`passed` / `output_tail`；不接受用户命令或路径参数。",
     "- `run_doc_audit()`：执行仓库固定脚本 `.csiv/s35/doc_audit.py`，返回 `returncode` /`passed` / `output_tail`；不接受用户命令或路径参数。"),
    ("  `spatialai://rag/config.json`、`spatialai://benchmarks/summary.json`（S29，只读基准汇总）。",
     "  `spatialai://rag/config.json`、`spatialai://rag/eval-summary.json`（S35，只读 RAG 评测摘要）、`spatialai://benchmarks/summary.json`（S29，只读基准汇总）。"),
    ("- `check_rag_index()`：将已保存 `agent/rag/index.json` 与实时离线构建逐字段比较（含 `config.embedding` 配置），\n  只读返回 `{check:\"rag-index\", passed, stats, mismatches, error}`；索引缺失/损坏返回 `isError`。",
     "- `check_rag_index()`：将已保存 `agent/rag/index.json` 与实时离线构建逐字段比较（含 `config.embedding` 配置），\n  只读返回 `{check:\"rag-index\", passed, stats, mismatches, error}`；索引缺失/损坏返回 `isError`。\n- `get_rag_eval_summary(query_id=None)`：只读读取 `agent/rag/eval-summary.json`；`query_id` 1..128 且匹配 `^[a-z0-9][a-z0-9_-]*$`，未知 query 返回 `isError` 含 `query not found`。"),
    ("- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；S34 阶段 RAG 23 项、交付 19 项、负向证明 24 类；当前审计 `.csiv/s34/doc_audit.py`。",
     "- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；S34 阶段 RAG 23 项、交付 19 项、负向证明 24 类；S35 阶段 RAG 26 项、交付 20 项、负向证明 28 类；当前审计 `.csiv/s35/doc_audit.py`。"),
    ("- RAG 测试 23 项（新增 3 项评测门禁用例）、交付测试 19 项、benchmark 测试 5 项；负向证明 24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）。",
     "- RAG 测试 23 项（新增 3 项评测门禁用例）、交付测试 19 项、benchmark 测试 5 项；负向证明 24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）。\n\n### 离线 RAG 评测摘要与 MCP 只读暴露（S35）\n\n- `agent/rag/eval_summary.py` 仅用标准库并复用 `rag.load_eval_dataset`/`build_index`/`evaluate_retrieval`/`compare_payloads`；生成 `agent/rag/eval-summary.json`（`schema_version=1`、`sprint=S35-RAG-EVAL-SUMMARY-MCP`、`dataset.path/sha256/eval_version`、实时 `index.sources/chunks/vocabulary`、完整 `evaluation`）。\n- `python agent/rag/eval_summary.py build` 输出 `RAG EVAL SUMMARY BUILT ...`；`check` 一致且实时 `evaluation.passed=true` 退 0 `RAG EVAL SUMMARY CHECK OK ...`，陈旧/字段漂移/评测不通过退 1 `RAG EVAL SUMMARY CHECK FAIL ... mismatches=N` 点名 `evaluation.metrics.*`/`evaluation.queries[*].*`，缺失/非法 JSON/非对象退 2、构建数据集错误 `RAG ERROR` 退 2，均无 traceback。\n- MCP 1.8.0 新增第 13 个只读工具 `get_rag_eval_summary`（可选精确 `query_id`，1..128、`^[a-z0-9][a-z0-9_-]*$`，未知 query `isError`）与资源 `spatialai://rag/eval-summary.json`（资源模式 11/资源条目 18/提示词 2）；`run_doc_audit` 切 `.csiv/s35/doc_audit.py`；manifest 1.9.0/S35 登记 `rag.eval.summary`。\n- 最终语料基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180`；RAG 测试 26 项、交付测试 20 项、benchmark 测试 5 项、负向证明 28 类（新增 `rag_eval_summary_stale_metrics`、`rag_eval_summary_missing`、`rag_eval_summary_corrupt`、`mcp_eval_summary_unknown_query`）。"),
    ("python agent/rag/rag.py embedding-info\n```\n\nRAG 默认语料",
     "python agent/rag/rag.py embedding-info\npython agent/rag/rag.py eval\npython agent/rag/eval_summary.py build\npython agent/rag/eval_summary.py check\n```\n\nRAG 默认语料"),
    ("`python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check` 与\n  `python .csiv/s34/doc_audit.py`；",
     "`python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/rag/eval_summary.py check`、`python agent/benchmark_summary.py check` 与\n  `python .csiv/s35/doc_audit.py`；"),
    ("- CI 的 `agent-delivery` 独立作业执行 RAG build/check、`embedding-info`、交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项与\n  `S34 DOC AUDIT OK`；`format` 作业只做 clang-format。",
     "- CI 的 `agent-delivery` 独立作业执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、交付测试 20 项、benchmark 测试 5 项、RAG 测试 26 项与\n  `S35 DOC AUDIT OK`；`format` 作业只做 clang-format。"),
])

# ---- Skills ----
patch("agent/skills/spatial-ai/SKILL.md", [
    ("   python agent/benchmark_summary.py check\n   python agent/rag/rag.py eval\n   python .csiv/s34/doc_audit.py\n   python .csiv/s34/negative_proof.py",
     "   python agent/benchmark_summary.py check\n   python agent/rag/rag.py eval\n   python agent/rag/eval_summary.py build\n   python agent/rag/eval_summary.py check\n   python .csiv/s35/doc_audit.py\n   python .csiv/s35/negative_proof.py"),
    ("- `run_doc_audit`：执行固定 S34 文档/清单/CI 审计脚本并返回退出码与输出尾部。",
     "- `run_doc_audit`：执行固定 S35 文档/清单/CI 审计脚本并返回退出码与输出尾部。"),
    ("- `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`（可按 `suite` 精确过滤，未知 suite `isError`）。",
     "- `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`（可按 `suite` 精确过滤，未知 suite `isError`）。\n- `get_rag_eval_summary`：只读读取 `agent/rag/eval-summary.json`（可按 `query_id` 精确过滤，未知 query `isError`）。\n- RAG 评测摘要（S35）：`eval_summary.py build` 生成 `agent/rag/eval-summary.json`，`check` 字段级比对实时评测并强制 `evaluation.passed=true`；摘要/ADR-0002 与 `spatialai://rag/eval-summary.json` 资源同步。"),
])

patch("agent/skills/spatial-ai-release/SKILL.md", [
    ("`agent-delivery` 独立执行 RAG build/check、`embedding-info`、`benchmark_summary.py check`、交付 19 项/benchmark 5 项/RAG 23 项测试与 S34 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 24 类负向证明），`format`",
     "`agent-delivery` 独立执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、`benchmark_summary.py check`、交付 20 项/benchmark 5 项/RAG 26 项测试与 S35 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、S35 `agent/rag/eval-summary.json` 摘要新鲜度/通过门禁与只读 `get_rag_eval_summary`/`spatialai://rag/eval-summary.json`、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 28 类负向证明），`format`"),
    ("`python agent/benchmark_summary.py check`、`python agent/rag/rag.py eval`、`python .csiv/s34/negative_proof.py`、`python .csiv/s34/doc_audit.py` 与相关 C++ 测试。",
     "`python agent/benchmark_summary.py check`、`python agent/rag/rag.py eval`、`python agent/rag/eval_summary.py build`、`python agent/rag/eval_summary.py check`、`python .csiv/s35/negative_proof.py`、`python .csiv/s35/doc_audit.py` 与相关 C++ 测试。"),
])

print("S35 docs and agent assets synced")