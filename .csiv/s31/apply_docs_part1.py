from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def edit(rel, pairs):
    p = ROOT / rel
    text = p.read_text(encoding="utf-8")
    for old, new in pairs:
        if old not in text:
            raise SystemExit(f"MISSING in {rel}: {old[:100]!r}")
        if text.count(old) != 1:
            raise SystemExit(f"NON-UNIQUE in {rel} ({text.count(old)}): {old[:100]!r}")
        text = text.replace(old, new, 1)
    p.write_text(text, encoding="utf-8")
    print("updated", rel)


edit("docs/design-development-process-overview.md", [
    ("> 本文回答「每个 sprint（S0–S30）是怎么从问题走到设计、实现与验收的」。",
     "> 本文回答「每个 sprint（S0–S31）是怎么从问题走到设计、实现与验收的」。"),
    ("> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30）",
     "> 质量门禁见 [testing-system.md](testing-system.md)，当前收口报告见 [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)（S31）、[s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30）"),
    ("> 更新日期：2026-12-27（S30 收口，覆盖 S0–S30 逐版本设计过程）。",
     "> 更新日期：2026-12-27（S31 收口，覆盖 S0–S31 逐版本设计过程）。"),
    ("## 3. S0–S30 演进概要", "## 3. S0–S31 演进概要"),
    ("| S30 | 2026-12-27 | Agent RAG 可选嵌入后端插件 |",
     "| S31 | 2026-12-27 | Agent MCP / RAG 边界加固与负向门禁扩展 | MCP 1.5.0：工具按 `inputSchema` 校验（必填/未知/类型/enum/范围，bool 不算数值）、`prompts/get` 拒绝未知参数与非字符串 `goal`、`resources/read` 拒绝 query/fragment/params/百分号/非规范路径；RAG 配置结构与索引载荷显式校验并点名 `chunks[i].field`、CLI 退 2 无 traceback；RAG 20 项 + 交付 17 项 + 15 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2 |\n| S30 | 2026-12-27 | Agent RAG 可选嵌入后端插件 |"),
    ("## 4. 各版本设计开发过程（S0–S30）", "## 4. 各版本设计开发过程（S0–S31）"),
    ("## 5. 交付前验证与质量门禁", """### 4.33 S31 — Agent MCP / RAG 边界加固与负向门禁扩展（2026-12-27，S31-AGENT-BOUNDARY-HARDENING）

- **上游信号**：S30 收口候选「负向测试扩展到 RAG 配置/资源/提示词更多边界」；MCP 工具虽然声明 `inputSchema`，但处理器各自零散校验，额外字段被静默忽略、`bool` 可被 `int()` 强转；`prompts/get` 忽略多余参数并把 `goal` 强转字符串；`resources/read` 对 query/fragment 静默忽略；RAG 非法配置与损坏索引载荷会静默产出空索引或抛未命名 `TypeError`/`KeyError` 直至 CLI traceback。
- **范围限定**：仅修改 `agent/**`、`.csiv/s31/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仍仅 clang-format。
- **规格/预登记**：`.csiv/s31/规格卡.md` 锁定 S31-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-3101..3110；设计过程记录 SPECIFY/PLAN/RED/GREEN。
- **实现**：
  - **MCP 工具 schema 校验**：`call_tool` 入口按 `TOOLS[*].inputSchema` 校验 `required`、`additionalProperties: false`、`type`（`bool` 不算 integer/number）、`enum`、`minimum`/`maximum`；违约返回 `isError=true` 的工具结果并点名工具与字段（`invalid arguments for <tool>: unknown argument: <key>`、`missing required argument: <key>`、`<field> must be ...`）；`arguments` 非对象与未知工具仍保持 JSON-RPC `-32602`。
  - **MCP 提示词参数**：`prompts/get` 要求 `name` 非空字符串；按 `PROMPTS` 声明拒绝未知参数（`project-onboarding` 仅无参数，`gis-change-checklist` 仅可选 `goal`）；`goal` 出现时必须为字符串，否则 `-32602` 点名 `prompt argument goal must be a string`。
  - **MCP 资源 URI**：`resources/read` 严格拒绝 query/fragment/`;` 路径参数、路径 `%` 转义、双斜杠、尾斜杠、无前导斜杠、反斜杠与控制字符，返回 `-32602` 命名原因；保留既有 scheme/netloc/白名单与越权拒绝。
  - **RAG 配置校验**：新增 `validate_rag_config` 并接入 `load_config` 与 `KnowledgeIndex.__init__`，校验 `chunk_chars`（1..100000 非 bool 整数）、`chunk_overlap`（非负且小于 `chunk_chars`）、`bm25`（对象；`k1` 有限 ≥0；`b` 有限 0..1）与 `sources`（列表，每项 `root` 字符串、`patterns` 非空字符串列表、`weight` 有限正数），错误点名字段。
  - **RAG 索引载荷校验**：`KnowledgeIndex.load/from_payload` 新增 `validate_index_payload`，校验顶层对象、`chunks` 列表、每项对象且只含已知字段、必填字段与类型、行号非负且顺序正确、`weight` 有限正数；损坏载荷抛含 `chunks[i]` 与字段名的 `ValueError`，CLI 经 `RAG ERROR:` 退 2 且无 traceback；保持 `INDEX_VERSION=2` 与默认 BM25 行为不变。
  - **MCP/清单/测试/负向**：`agent/mcp/server.py` 升 `1.5.0` 并切 `.csiv/s31/doc_audit.py`；`agent/manifest.json` 同步 S31/1.5.0；RAG 测试 18→20 项、交付测试 16→17 项（新增 MCP 23 条消息边界用例与 RAG 配置/载荷边界用例）；`.csiv/s31/negative_proof.py` 由 9 类扩至 15 类（新增提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
  - **CI/文档**：`agent-delivery` 作业切到 `.csiv/s31/doc_audit.py`（job 数不变）；新增 S31 报告/overview §4.33/roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 更新与 RAG 索引重建。
- **验证**：本地全链 `verify.sh`：`RAG 20/20`、`交付 17/17`、`benchmark 5/5`、负向证明 15/15 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`S31 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S31_OVERALL=0`。
- **远程 CI**：连续两绿 13/13 jobs success 证据与最终 HEAD run 回填于 `.csiv/s31/执行报告.md` §6 与 `.csiv/s31/evidence/ci-two-green.json`；`agent-delivery` 日志须含 `RAG INDEX CHECK OK`、`embedding enabled=false`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 17 tests`/`Ran 5 tests`/`Ran 20 tests`、`S31 DOC AUDIT OK`，`format` 仅 clang-format。

## 5. 交付前验证与质量门禁"""),
    ("S25/S26/S27/S28/S29/S30 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁：",
     "S25/S26/S27/S28/S29/S30/S31 收口把前面的验证经验、Agent 交付检查与文档门禁固化为可复跑门禁："),
    ("S30 起追加 `rag.py embedding-info` 与可选嵌入/配置漂移测试；保存 job 摘要、持久化基准摘录与 Agent 作业日志。",
     "S30 起追加 `rag.py embedding-info` 与可选嵌入/配置漂移测试；S31 起 Agent 边界测试（MCP 工具 schema、提示词参数、资源 URI、RAG 配置/索引载荷）与 15 类负向证明纳入本地/CI 门禁；保存 job 摘要、持久化基准摘录与 Agent 作业日志。"),
    ("## 6. 当前状态与后续（2026-12-27 S30）", "## 6. 当前状态与后续（2026-12-27 S31）"),
    ("- **主线位置**：S0–S30 全部收口；", "- **主线位置**：S0–S31 全部收口；"),
    ("- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过；Agent 交付包测试 16 项 + benchmark 汇总测试 5 项 + RAG 测试 18 项在 Windows/WSL 均通过、负向证明 9 类。",
     "- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过；Agent 交付包测试 17 项 + benchmark 汇总测试 5 项 + RAG 测试 20 项在 Windows/WSL 均通过、负向证明 15 类。"),
    ("`config.embedding.*` 漂移门禁（默认关闭保持 BM25 零回归），C++ 源码与接口语义不变；",
     "`config.embedding.*` 漂移门禁（默认关闭保持 BM25 零回归），S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验、扩展负向证明至 15 类（C++ 源码与接口语义不变）；"),
    ("- **S30 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，RAG 嵌入插件 `agent/rag/embeddings/`，报告 `docs/s30-agent-rag-embedding-plugin-report.md`。后续候选：Agent 检查扩展到其他 CI 作业；负向测试扩展到 RAG 配置/资源/提示词更多边界；将嵌入插件接入真实但可离线运行的向量后端（需先完成依赖/索引格式/基准 ADR）；将 benchmark 汇总扩展到更多公开基准或字段版本升级（需同步测试/文档）；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。",
     "- **S31 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，RAG 嵌入插件 `agent/rag/embeddings/`，报告 `docs/s31-agent-boundary-hardening-report.md`。后续候选：Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 校验关键字扩展（`pattern`/`minLength`/`allOf`）与新工具契约测试；RAG 检索质量与索引格式演进（需 ADR 与基准判据）；将嵌入插件接入真实但可离线运行的向量后端（需先完成依赖/索引格式/延迟基准 ADR）；将 benchmark 汇总扩展到更多公开基准或字段版本升级；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。"),
    ("wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s30/verify.sh\n```",
     "wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s30/verify.sh\n\n# 10) S31 Agent MCP/RAG 边界加固验证（Windows 或 WSL）\npython agent/tests/test_agent_delivery.py -v\npython agent/rag/tests/test_rag.py -v\npython .csiv/s31/negative_proof.py\npython .csiv/s31/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s31/verify.sh\n```"),
    ("  [s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)、\n  [agent/README.md](../agent/README.md)",
     "  [s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)、\n  [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)、\n  [agent/README.md](../agent/README.md)"),
])

edit("docs/roadmap.md", [
    ("## 1. 现状基线（Baseline，2026-12-27 S30 复核）", "## 1. 现状基线（Baseline，2026-12-27 S31 复核）"),
    ("S1–S30 见 sprints 记录；", "S1–S31 见 sprints 记录；"),
    ("可选 RAG 嵌入后端插件接缝与零依赖 `hashed_ngram` 混合检索/`embedding-info` 配置漂移门禁；默认零依赖",
     "可选 RAG 嵌入后端插件接缝与零依赖 `hashed_ngram` 混合检索/`embedding-info` 配置漂移门禁；S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验并扩展 15 类负向证明（1.5.0）；默认零依赖"),
    ("`docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S30", "`docs/environment-matrix.md` §8–§29、`docs/sprints.md` S1–S31"),
    ("Roadmap 目标维持 **L3**，不贪 L4（自适应需要元观测，先不承诺）。",
     "S31（2026-12-27）：`S31-AGENT-BOUNDARY-HARDENING`——MCP 升级 1.5.0：`tools/call` 按 `TOOLS[*].inputSchema` 校验必填/未知/type/enum/min/max（bool 不算 integer/number）并返回 `isError=true` 点名工具与字段；`prompts/get` 拒绝未知参数与非字符串 `goal`（`-32602` 点名）；`resources/read` 拒绝 query/fragment/`;` 参数/百分号转义/非规范路径；RAG 新增 `validate_rag_config` 与 `validate_index_payload`，非法配置与损坏索引载荷点名 `chunks[i].field` 且 CLI 退 2 无 traceback；RAG 测试 20 项 + 交付测试 17 项 + 15 类负向证明（`NEGATIVE_PROOF_OVERALL=0`）；MCP 工具/资源模式保持 12/10，CI `agent-delivery` 切 S31 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)。\nRoadmap 目标维持 **L3**，不贪 L4（自适应需要元观测，先不承诺）。"),
])

edit("docs/sprints.md", [
    ("- **Θ 修订**：确立「嵌入插件默认关闭且不改变默认排序；确定性特征哈希不冒充学习型语义模型；索引版本 2 记录 `config.embedding` 以便 `check` 点名漂移；未知/非法 backend 与配置值错误必须点名字段并退 2；负向证明覆盖配置与漂移」口径。",
     """- **Θ 修订**：确立「嵌入插件默认关闭且不改变默认排序；确定性特征哈希不冒充学习型语义模型；索引版本 2 记录 `config.embedding` 以便 `check` 点名漂移；未知/非法 backend 与配置值错误必须点名字段并退 2；负向证明覆盖配置与漂移」口径。

### S31（2026-12-27，S31-AGENT-BOUNDARY-HARDENING）
- **上游信号**：S30 收口候选「负向测试扩展到 RAG 配置/资源/提示词更多边界」；工具 schema 与处理器校验不一致、提示词/资源 URI 边界宽松、RAG 非法配置与损坏索引载荷会静默或 traceback。
- **Delivery**：MCP 1.5.0：`call_tool` 入口按 `TOOLS[*].inputSchema` 校验必填/未知/type/enum/min/max（bool 不算 integer/number），违约 `isError=true` 点名工具与字段；`prompts/get` 按声明拒绝未知参数、要求 `goal` 为字符串（`-32602` 点名）；`resources/read` 拒绝 query/fragment/`;` 路径参数/百分号转义/双斜杠/尾斜杠/无前导斜杠/反斜杠/控制字符；RAG `validate_rag_config` 校验 `chunk_chars/chunk_overlap/bm25/sources`，`validate_index_payload` 校验顶层对象/chunks 列表/字段集与类型/行号关系/weight 并点名 `chunks[i].field`，CLI 退 2 `RAG ERROR` 无 traceback；RAG 测试 18→20 项、交付测试 16→17 项、负向证明 9→15 类（`NEGATIVE_PROOF_OVERALL=0`）；`agent/manifest.json` 同步 S31/1.5.0，CI `agent-delivery` 切 `.csiv/s31/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；文档新增 [s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md) 与 overview §4.33、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步、RAG 索引重建；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 20/20、交付测试 17/17、benchmark 测试 5/5、`RAG INDEX CHECK OK`、`S31 DOC AUDIT OK`、15 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 embedding-info/S31 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S31_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿 13/13 jobs success（证据回填 `.csiv/s31/执行报告.md` §6 与 `ci-two-green.json`）。
- **结果摘要**：Agent 交付包获得工具 schema、提示词参数、资源 URI 与 RAG 配置/索引载荷的显式边界校验和 15 类可证伪负向证明，默认检索行为与工具/资源数量保持不变。
- **Θ 修订**：确立「工具契约以 `inputSchema` 为单一事实源，协议层 `-32602` 与工具级 `isError` 分层；RAG 配置与索引载荷错误必须点名字段且 CLI 退 2 无 traceback；负向证明每类突变必须点名坏项并汇总 `NEGATIVE_PROOF_OVERALL=0`」口径。"""),
])

edit("README.md", [
    ("- [S30 Agent RAG embedding plugin report](docs/s30-agent-rag-embedding-plugin-report.md)",
     "- [S31 Agent boundary hardening report](docs/s31-agent-boundary-hardening-report.md) — hardens MCP tool schema validation (required/additionalProperties/type/enum/min/max, bool not numeric), strict `prompts/get` arguments and `resources/read` URI handling, RAG config structure and index payload validation with named `chunks[i].field` errors (CLI exit 2 without traceback); MCP 1.5.0, 20 RAG + 17 delivery tests, 15-class negative proof; no C++ changes (`ISpatialIndex` stays L2)\n- [S30 Agent RAG embedding plugin report](docs/s30-agent-rag-embedding-plugin-report.md)"),
    ("S0–S30 evolution", "S0–S31 evolution"),
])

edit("docs/README.zh-CN.md", [
    ("[s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30：",
     "[s31-agent-boundary-hardening-report.md](s31-agent-boundary-hardening-report.md)（S31：MCP 升级 1.5.0，工具按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值），`prompts/get` 拒绝未知参数与非字符串 `goal`，`resources/read` 严格拒绝 query/fragment/参数/百分号/非规范路径；RAG 新增配置结构与索引载荷校验并点名 `chunks[i].field`、CLI 退 2 无 traceback；RAG 测试 20 项 + 交付测试 17 项 + 15 类负向证明；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n[s30-agent-rag-embedding-plugin-report.md](s30-agent-rag-embedding-plugin-report.md)（S30："),
    ("S0–S30 演进", "S0–S31 演进"),
])

edit("CHANGELOG.md", [
    ("Report `docs/s30-agent-rag-embedding-plugin-report.md`.\n",
     "Report `docs/s30-agent-rag-embedding-plugin-report.md`.\n- S31: Agent MCP / RAG boundary hardening (`S31-AGENT-BOUNDARY-HARDENING`) — MCP 1.5.0 validates `tools/call` arguments against each tool `inputSchema` (required, unknown arguments, types with bool not numeric, enum, minimum/maximum; violations return `isError=true` naming tool and field), rejects unknown `prompts/get` arguments and non-string `goal` with `-32602`, and strictly rejects resource URIs with query/fragment/params, percent escapes or non-canonical paths; RAG adds `validate_rag_config` (chunk/overlap/bm25/sources structure) and `validate_index_payload` (top-level object, chunks list, allowed/required fields, line ranges, finite positive weight) with named `chunks[i].field` errors and exit-2 `RAG ERROR` without traceback; RAG tests 20 + delivery tests 17 + 15-class negative proof (`NEGATIVE_PROOF_OVERALL=0`); `agent-delivery` CI switches to `.csiv/s31/doc_audit.py` (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. Report `docs/s31-agent-boundary-hardening-report.md`.\n"),
])

edit("AGENTS.md", [
    ("修改文档后运行对应审计（如 `.csiv/s30/doc_audit.py`、`scripts/value_dashboard.py --check`）。",
     "修改文档后运行对应审计（如 `.csiv/s31/doc_audit.py`、`scripts/value_dashboard.py --check`）。"),
    ("   `python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`\n   与 `python .csiv/s30/doc_audit.py`（刷新 `agent/rag/index.json`）。",
     "   `python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`\n   与 `python .csiv/s31/doc_audit.py`（刷新 `agent/rag/index.json`）。"),
    ("- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索）。",
     "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S31 工具 schema/提示词/资源 URI 边界校验）。"),
    ("- `agent/rag/rag.py`：离线 BM25 RAG（可选 `embedding` 混合打分）；配置 `agent/rag/config.json`；索引 `agent/rag/index.json`。",
     "- `agent/rag/rag.py`：离线 BM25 RAG（可选 `embedding` 混合打分；S31 配置结构与索引载荷校验）；配置 `agent/rag/config.json`；索引 `agent/rag/index.json`。"),
])

edit(".cursor/rules/spatial-ai.mdc", [
    ("run `python .csiv/s30/doc_audit.py` (S30 doc audit).",
     "run `python .csiv/s31/doc_audit.py` (S31 doc audit; boundary checks cover MCP schema/prompts/resources and RAG config/index payload)."),
])