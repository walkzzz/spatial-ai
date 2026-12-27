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


edit("agent/README.md", [
    ("本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、\nRules 与知识库**。",
     "本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、\nRules 与知识库**（S31 加固 MCP 工具/提示词/资源 URI 边界与 RAG 配置/索引载荷校验）。"),
    ("│   └── tests/test_rag.py        # RAG 单测（18 项）",
     "│   └── tests/test_rag.py        # RAG 单测（20 项，S31 含配置结构与索引载荷边界）"),
    ("    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB 自检（16 项）",
     "    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB/边界校验自检（17 项）"),
    ("| `run_doc_audit` | 执行固定 S30 文档/清单/CI 审计脚本 `.csiv/s30/doc_audit.py` |",
     "| `run_doc_audit` | 执行固定 S31 文档/清单/CI 审计脚本 `.csiv/s31/doc_audit.py` |"),
    ("- `INDEX_VERSION=2` 记录索引配置嵌入口；RAG 测试 18 项覆盖注册表、确定性/归一化/相似度、拼写容错召回、默认零回归、weight/min_similarity、配置校验/CLI、配置漂移。",
     "- `INDEX_VERSION=2` 记录索引配置嵌入口；RAG 测试 20 项覆盖注册表、确定性/归一化/相似度、拼写容错召回、默认零回归、weight/min_similarity、配置校验/CLI、配置漂移，以及 S31 配置结构与损坏索引载荷边界。\n\n### 8. MCP / RAG 边界加固（S31）\n\n- MCP `1.5.0`：`tools/call` 在分派前按 `TOOLS[*].inputSchema` 校验必填、未知字段（`additionalProperties: false`）、类型（bool 不算 integer/number）、`enum` 与最小/最大值；违约返回 `isError=true` 工具结果并点名工具与字段；`arguments` 非对象与未知工具仍为 `-32602`。\n- `prompts/get`：`name` 必须为非空字符串；按 `PROMPTS` 声明拒绝未知参数（`project-onboarding` 无参数，`gis-change-checklist` 仅可选 `goal`）；`goal` 出现时必须是字符串，否则 `-32602` 点名 `prompt argument goal must be a string`。\n- `resources/read`：拒绝 query/fragment/路径分号参数、路径百分号转义、双斜杠、尾斜杠、无前导斜杠、反斜杠与控制字符，返回 `-32602` 命名原因；既有资源白名单与越权拒绝不变。\n- RAG 配置：`validate_rag_config` 校验 `chunk_chars`（1..100000 非 bool 整数）、`chunk_overlap`（非负且小于 `chunk_chars`）、`bm25`（`k1` 有限 ≥0、`b` 有限 0..1）与 `sources`（`root` 字符串、`patterns` 非空字符串列表、`weight` 有限正数），错误点名字段。\n- RAG 索引载荷：`validate_index_payload` 校验顶层对象、`chunks` 列表、每项对象且只含已知字段、必填字段与类型、行号关系与 `weight` 有限正数；错误含 `chunks[i]` 与字段名，CLI 经 `RAG ERROR:` 退 2 且无 traceback。\n- 负向证明扩展至 15 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷）。"),
    ("python .csiv/s30/doc_audit.py", "python .csiv/s31/doc_audit.py"),
    ("测试覆盖（交付测试 16 项、benchmark 测试 5 项、RAG 测试 18 项）：",
     "测试覆盖（交付测试 17 项、benchmark 测试 5 项、RAG 测试 20 项）："),
    ("- MCP：`initialize`、`tools/list`（12 个工具）、`tools/call`（RAG/读文档/模块/状态/越权拒绝/\n  价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源，`rag/config.json` 含默认关闭的 embedding 块）、`ping`、\n  未知方法 `-32601`、未知资源/工具/提示词与非法 `params`/`arguments`/`uri` `-32602`。",
     "- MCP：`initialize`、`tools/list`（12 个工具）、`tools/call`（RAG/读文档/模块/状态/越权拒绝/\n  价值台账/文档审计/RAG 索引检查/benchmark 汇总过滤，以及 schema 违约 `isError` 点名）、`resources/list`/`read`（含 rules/ledger/knowledge/agent/rag/benchmarks 资源，`rag/config.json` 含默认关闭的 embedding 块；严格 URI 校验）、`prompts/get`（合法与未知参数/非字符串 `goal` 负向）、`ping`、\n  未知方法 `-32601`、未知资源/工具/提示词与非法 `params`/`arguments`/`uri` `-32602`。"),
    ("- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、索引 `check` 一致/陈旧/缺失/损坏、路径边界、嵌入插件/混合召回/默认零回归/配置漂移。",
     "- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、索引 `check` 一致/陈旧/缺失/损坏、路径边界、嵌入插件/混合召回/默认零回归/配置漂移、配置结构非法与索引载荷损坏（CLI 退 2 无 traceback）。"),
    ("- 负向门禁（9 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、\n  manifest 缺入口、RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、未知 embedding backend、embedding 配置漂移、MCP 非法参数与越权资源，校验器均须点名失败（不改动真实仓库资产）。\n- CI：独立 `agent-delivery` 作业执行 RAG build/check、`embedding-info`、benchmark check、交付 16 项 + benchmark 5 项 + RAG 18 项测试、S30 文档审计；`format` 作业只做 clang-format。",
     "- 负向门禁（15 类）：临时副本突变缺 Skills front matter、Rules 缺 R12、知识库清单引用缺失文件、\n  manifest 缺入口、RAG 索引块文本陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧与汇总缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词未知参数、MCP 提示词非字符串 `goal`、MCP 资源 URI query/fragment/百分号/非规范路径、MCP 工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引 payload，校验器均须点名失败（不改动真实仓库资产）。\n- CI：独立 `agent-delivery` 作业执行 RAG build/check、`embedding-info`、benchmark check、交付 17 项 + benchmark 5 项 + RAG 20 项测试、S31 文档审计；`format` 作业只做 clang-format。"),
])

edit("agent/knowledge/03-build-test-and-ci.md", [
    ("- `agent-delivery` 独立作业：RAG `build`/`check`、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 16 项、benchmark 测试 5 项、RAG 测试 18 项、`S30 DOC AUDIT OK`；",
     "- `agent-delivery` 独立作业：RAG `build`/`check`、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 17 项、benchmark 测试 5 项、RAG 测试 20 项、`S31 DOC AUDIT OK`；S31 的负向与边界测试覆盖 MCP tool schema、prompt 参数、resource URI 以及 RAG config/index payload 校验；"),
])

edit("agent/knowledge/05-csiv-workflow-and-gates.md", [
    ("S30 的 RAG 嵌入后端插件默认关闭（`enabled=false, backend=none`），修改 `agent/rag/config.json` 的 `embedding` 或 `agent/rag/embeddings/` 后需复跑 `rag.py embedding-info`、`rag.py check`、RAG 测试与交付测试。",
     "S30 的 RAG 嵌入后端插件默认关闭（`enabled=false, backend=none`），修改 `agent/rag/config.json` 的 `embedding` 或 `agent/rag/embeddings/` 后需复跑 `rag.py embedding-info`、`rag.py check`、RAG 测试与交付测试。S31 的 MCP tool schema / prompt 参数 / resource URI 边界与 RAG config/index payload 结构校验由 `.csiv/s31/doc_audit.py`、交付测试 17 项、RAG 测试 20 项与 15 类负向证明（`python .csiv/s31/negative_proof.py`）共同门禁，修改 `agent/mcp/server.py` 或 `agent/rag/rag.py` 后必须复跑。"),
    ("S29 起 `agent/benchmark_summary.py check` 另校验基准汇总新鲜度；S30 起 `rag.py check` 同时比较 `config.embedding` 配置，发现启用/后端/权重漂移会点名字段。",
     "S29 起 `agent/benchmark_summary.py check` 另校验基准汇总新鲜度；S30 起 `rag.py check` 同时比较 `config.embedding` 配置，发现启用/后端/权重漂移会点名字段；S31 起 `agent/mcp/server.py` 的 schema/prompt/URI 边界与 `rag.py` 的 config/index payload 校验由 S31 审计与 15 类负向证明门禁。"),
])

edit("agent/knowledge/06-agent-tooling-and-mcp.md", [
    ("| 测试 | `agent/tests/test_agent_delivery.py` | 16 项自检：RAG、MCP 协议/资源/参数错误、Skills/Rules/KB 与负向突变 |",
     "| 测试 | `agent/tests/test_agent_delivery.py` | 17 项自检：RAG、MCP 协议/资源/参数/schema 边界、Skills/Rules/KB 与负向突变 |"),
    ("- `run_doc_audit()`：执行仓库固定脚本 `.csiv/s30/doc_audit.py`，返回 `returncode` /\n  `passed` / `output_tail`；不接受用户命令或路径参数。",
     "- `run_doc_audit()`：执行仓库固定脚本 `.csiv/s31/doc_audit.py`，返回 `returncode` /`passed` / `output_tail`；不接受用户命令或路径参数。"),
    ("### RAG 可选嵌入后端插件（S30）",
     """### MCP / RAG 边界加固（S31）

- `tools/call` 入口按 `TOOLS[*].inputSchema` 校验 `required`、未知字段（`additionalProperties: false`）、`type`（bool 不算 integer/number）、`enum`、`minimum`/`maximum`；违约返回 `isError=true` 并点名工具与字段（`invalid arguments for <tool>: ...`），协议层参数错误仍为 `-32602`。
- `prompts/get`：`name` 非空字符串；按 `PROMPTS` 声明拒绝未知参数；`goal` 出现时必须为字符串，否则 `-32602` 点名；`resources/read` 拒绝 query/fragment/`;` 路径参数/百分号转义/双斜杠/尾斜杠/无前导斜杠/反斜杠/控制字符。
- RAG `validate_rag_config` 校验 `chunk_chars/chunk_overlap/bm25/sources` 并点名字段；`validate_index_payload` 校验顶层对象、`chunks` 列表、字段集合/类型/行号关系/weight，错误含 `chunks[i]` 与字段名；CLI 经 `RAG ERROR:` 退 2 无 traceback。
- 测试：交付 17 项、RAG 20 项；负向证明 15 类（`NEGATIVE_PROOF_OVERALL=0`）；S31 审计 `.csiv/s31/doc_audit.py`。

### RAG 可选嵌入后端插件（S30）"""),
    ("- Agent 资产修改后运行 `python agent/tests/test_agent_delivery.py`、刷新 RAG 索引\n  `python agent/rag/rag.py build`、再运行 `python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check` 与\n  `python .csiv/s30/doc_audit.py`；负向测试通过临时副本突变 Skills/Rules/知识库/Manifest、\n  RAG 索引陈旧、benchmark 汇总陈旧/缺失、未知 embedding backend、embedding 配置漂移与 MCP 非法参数/越权资源断言校验器点名失败，不修改真实资产。\n- CI 的 `agent-delivery` 独立作业执行 RAG build/check、`embedding-info`、交付测试 16 项、benchmark 测试 5 项、RAG 测试 18 项与\n  `S30 DOC AUDIT OK`；`format` 作业只做 clang-format。",
     "- Agent 资产修改后运行 `python agent/tests/test_agent_delivery.py`、刷新 RAG 索引\n  `python agent/rag/rag.py build`、再运行 `python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check` 与\n  `python .csiv/s31/doc_audit.py`；负向测试通过临时副本突变 Skills/Rules/知识库/Manifest、\n  RAG 索引陈旧、benchmark 汇总陈旧/缺失、未知 embedding backend、embedding 配置漂移、MCP 提示词/schema/URI 边界、RAG config/index payload 断言校验器点名失败，不修改真实资产。\n- CI 的 `agent-delivery` 独立作业执行 RAG build/check、`embedding-info`、交付测试 17 项、benchmark 测试 5 项、RAG 测试 20 项与\n  `S31 DOC AUDIT OK`；`format` 作业只做 clang-format。"),
])

edit("agent/skills/spatial-ai/SKILL.md", [
    ("   python .csiv/s30/doc_audit.py",
     "   python .csiv/s31/doc_audit.py\n   python .csiv/s31/negative_proof.py"),
    ("- `run_doc_audit`：执行固定 S30 文档/清单/CI 审计脚本并返回退出码与输出尾部。",
     "- `run_doc_audit`：执行固定 S31 文档/清单/CI 审计脚本并返回退出码与输出尾部。\n- 边界契约（S31）：`tools/call` 按 `inputSchema` 校验必填/未知/type/enum/min/max（bool 不算数值）并以 `isError=true` 点名；`prompts/get` 拒绝未知参数与非字符串 `goal`；`resources/read` 拒绝 query/fragment/参数/百分号/非规范路径；RAG 配置结构与索引载荷错误点名 `chunks[i].field` 且 CLI 退 2 无 traceback。"),
])

edit("agent/skills/spatial-ai-release/SKILL.md", [
    ("  `agent-delivery` 独立执行 RAG build/check、`embedding-info`、`benchmark_summary.py check`、交付 16 项/benchmark 5 项/RAG 18 项测试与 S30 文档审计（含 `hashed_ngram` 可选嵌入混合检索与 `get_benchmark_summary` 工具），`format`\n  只做 clang-format；",
     "  `agent-delivery` 独立执行 RAG build/check、`embedding-info`、`benchmark_summary.py check`、交付 17 项/benchmark 5 项/RAG 20 项测试与 S31 文档审计（含 `hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S31 MCP tool schema/prompt/URI 与 RAG config/index payload 边界校验及 15 类负向证明），`format`\n  只做 clang-format；"),
    ("  `python agent/rag/rag.py build`、`python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check` 与相关 C++ 测试。",
     "  `python agent/rag/rag.py build`、`python agent/rag/rag.py check`、`python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`、`python .csiv/s31/negative_proof.py`、`python .csiv/s31/doc_audit.py` 与相关 C++ 测试。"),
])