# S31 交付报告 — Agent MCP / RAG 边界加固与负向门禁扩展

- **任务号**：`S31-AGENT-BOUNDARY-HARDENING`
- **日期**：2026-12-27
- **档位**：M
- **基线**：`1f756cd`（S30 收口）
- **规格/任务/矩阵**：`.csiv/s31/规格卡.md`、`.csiv/s31/任务卡.md`、`.csiv/s31/验证矩阵.md`
- **执行报告**：`.csiv/s31/执行报告.md`

## 1. 目标与范围

S31 聚焦 Agent 交付包的协议边界与数据载荷边界，不增加新工具或新资源模式，不改变默认 RAG 检索行为，也不修改 C++ 源码/测试/基准：

1. **MCP 工具参数契约**：`tools/call` 在分发到处理器前按 `TOOLS[*].inputSchema` 校验必填项、未知字段（`additionalProperties: false`）、类型（bool 不算 integer/number）、`enum` 与最小/最大值；违约返回 `isError=true` 的工具结果并点名工具与字段。`arguments` 非对象与未知工具仍保持 JSON-RPC `-32602`。
2. **MCP 提示词参数**：`prompts/get` 要求 `name` 非空字符串；按 `PROMPTS` 声明拒绝未知参数（`project-onboarding` 仅接受无参数，`gis-change-checklist` 仅接受可选 `goal`）；`goal` 出现时必须为字符串，否则 `-32602` 点名 `prompt argument goal must be a string`。
3. **MCP 资源 URI**：`resources/read` 拒绝 query/fragment/路径分号参数、路径百分号转义、双斜杠、尾斜杠、无前导斜杠、反斜杠与控制字符，返回 `-32602` 命名原因；保留既有 scheme/netloc/白名单与越权路径拒绝。
4. **RAG 配置结构**：`load_config` 与 `KnowledgeIndex.__init__` 统一调用 `validate_rag_config`，校验 `chunk_chars`（1..100000 的整数、非 bool）、`chunk_overlap`（非负整数且小于 `chunk_chars`）、`bm25.k1`（有限数 ≥0）、`bm25.b`（有限数 0..1）与 `sources` 列表形状（`root` 字符串、`patterns` 非空字符串列表、`weight` 有限正数），错误点名字段。
5. **RAG 索引载荷**：`KnowledgeIndex.load` / `from_payload` 校验顶层对象、`chunks` 列表、每项对象且只含已知字段、必填字符串字段非空、`line_start/line_end` 非负整数且顺序正确、`weight` 有限正数；损坏载荷抛含 `chunks[i]` 与字段名的 `ValueError`，CLI 经现有 `RAG ERROR:` 通道退 2 而非 traceback。
6. **测试与负向门禁**：RAG 测试 18→20 项；Agent 交付测试 16→17 项；`.csiv/s31/negative_proof.py` 由 9 类扩至 15 类；MCP/清单版本升至 `1.5.0`，CI 审计切 `.csiv/s31/doc_audit.py`，保持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。

## 2. 实现摘要

| 组件 | 变更 | 证据 |
|---|---|---|
| `agent/mcp/server.py` | 新增 `_schema_type_ok`、`_validate_tool_arguments`、`_validate_prompt_arguments`、`_strict_resource_path`；`call_tool` 入口统一 schema 校验；`prompts/get` 严格参数；`resources/read` 严格 URI；版本 `1.5.0`；`run_doc_audit` 指向 `.csiv/s31/doc_audit.py` | `agent/tests/test_agent_delivery.py::test_mcp_boundary_validation_hardening` |
| `agent/rag/rag.py` | 新增 `validate_rag_config`、`validate_index_payload`、`_is_int`、`_is_finite_number`；接入 `load_config`、`KnowledgeIndex.__init__`、`from_payload`；保持 `INDEX_VERSION=2` 与默认 BM25 行为 | `agent/rag/tests/test_rag.py::test_rag_config_structure_validation`、`test_rag_index_payload_validation_and_cli` |
| `agent/manifest.json` | `task_id=S31-AGENT-BOUNDARY-HARDENING`、`version=1.5.0`、`mcp.server_version=1.5.0`、S31 描述与 `.csiv/s31/doc_audit.py`；工具 12/资源模式 10/资源条目 17 不变 | `python agent/tests/test_agent_delivery.py` |
| `.csiv/s31/negative_proof.py` | 15 类定向破坏：保留 S30 的 9 类，新增提示词未知参数、提示词非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 6 类 | `NEGATIVE_PROOF_OVERALL=0` |
| `.csiv/s31/doc_audit.py` | S31 文件/清单/实现 token/测试/负向证明/文档/CI 结构审计 | `S31 DOC AUDIT OK` |
| `.github/workflows/ci.yml` | `agent-delivery` 的审计命令切到 `.csiv/s31/doc_audit.py`，其余命令不变 | 12 job 定义/13 运行 job，`format` 仅 clang-format |

## 3. 验证结果（本地）

- **RAG 测试**：`python agent/rag/tests/test_rag.py -v` → `Ran 20 tests` OK；新增配置结构与索引载荷边界用例，覆盖 CLI `build`/`stats` 退 2、stdout `RAG ERROR:` 与无 traceback。
- **交付测试**：`python agent/tests/test_agent_delivery.py -v` → `Ran 17 tests` OK；MCP 新增用例覆盖工具 schema、提示词参数、资源 URI 23 条消息的正向/负向断言。
- **benchmark 汇总测试**：`python agent/tests/test_benchmark_summary.py -v` → `Ran 5 tests` OK；`python agent/benchmark_summary.py check` → `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
- **负向证明**：`python .csiv/s31/negative_proof.py` → 15/15 PASS，`NEGATIVE_PROOF_OVERALL=0`。
- **文档审计**：`python .csiv/s31/doc_audit.py` → `S31 DOC AUDIT OK`，CI 12 job 定义/13 运行 job，`agent-delivery` 含 `embedding-info` 与 S31 audit，`format` 仅 clang-format。
- **RAG 索引**：重建 `agent/rag/index.json` 后 `python agent/rag/rag.py check` → `RAG INDEX CHECK OK index=agent/rag/index.json sources=54`（chunks/vocabulary 以索引文件为准，不在报告固化易漂移数值）；`embedding-info` 默认 `enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`。
- **C++ 基线**：ctest 1/1 target；`spatialai_tests` → `159 test(s), 0 failure(s)`；未修改 C++ 源码/测试/基准。
- **全链脚本**：`wsl.exe -e bash .csiv/s31/verify.sh` → `VERIFY_S31_OVERALL=0`。

## 4. 设计取舍与边界

- **schema 违约返回 `isError=true` 工具结果**：保持既有 MCP 工具错误约定与测试口径，不改变 `arguments` 非对象/未知工具等协议层 `-32602`；错误文本统一为 `invalid arguments for <tool>: <field reason>`，便于负向断言点名字段。
- **资源 URI 拒绝 `;` 路径参数**：Python `urlparse` 对自定义 scheme 的 `;` 不会稳定分离 `params`，因此在 `_strict_resource_path` 中把路径含 `;` 与 query/fragment 一并拒绝，避免 `manifest.json;v=1` 落入文件不存在兜底。
- **RAG 配置默认值兼容**：`chunk_chars/chunk_overlap/bm25` 缺省时沿用 S30 默认值（1200/120/k1=1.5,b=0.75），`sources` 仅在出现时校验；因此既有最小测试配置与 S30 索引格式保持兼容，`INDEX_VERSION=2` 不变。
- **不引入 `jsonschema`**：`agent/` 保持纯 Python 标准库、离线可运行；schema 校验只覆盖当前 12 个工具实际使用的关键字（required/additionalProperties/type/enum/minimum/maximum），后续扩展关键字时再评估抽取通用校验器。
- **零能力扩张**：MCP 仍为 12 工具 / 10 资源模式 / 17 资源条目 / 2 提示词；不提高 `ISpatialIndex` 等级，不改项目版本号。

## 5. 后续候选

1. **Agent 检查扩展到其他 CI 作业**（需保持 `format` 纯 clang-format 与既有 job 数断言）。
2. **RAG 检索质量与索引格式演进**（如字段版本升级、更多边界用例或预计算向量；需先 ADR 与基准判据）。
3. **MCP 校验关键字扩展**（如 `pattern`/`minLength`/`allOf`）：在出现新工具或协议升级时，以测试驱动补充并保持纯标准库。
4. **真实可离线嵌入后端**（S30 后续候选）：需先完成依赖/索引格式/延迟基准 ADR。
5. **S25 遗留地理函数面/Auto 切换/外部连接池**等，按 `docs/value-ledger.json` 与公开基准证据评估。

## 6. 远程 CI 与收口

- 首绿：run `52134108856`（head `f6c4244`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志含 `RAG INDEX CHECK OK index=agent/rag/index.json sources=54 chunks=1114 vocabulary=21134`、`embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 17 tests`、`Ran 5 tests`、`Ran 20 tests`、`S31 DOC AUDIT OK checks=276 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；证据 `.csiv/s31/evidence/ci-run-52134108856.json`、`ci-jobs-summary-run52134108856.txt`、`ci-run-52134108856-agent-delivery.log`、`ci-run-52134108856-format.log`。
- 第二绿：run `52135069460`（head `1f17735`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志含 `RAG INDEX CHECK OK index=agent/rag/index.json sources=54 chunks=1114 vocabulary=21142`、`embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 17 tests`、`Ran 5 tests`、`Ran 20 tests`、`S31 DOC AUDIT OK checks=276 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；证据 `.csiv/s31/evidence/ci-run-52135069460.json`、`ci-jobs-summary-run52135069460.txt`、`ci-run-52135069460-agent-delivery.log`、`ci-run-52135069460-format.log`。
- 连续两绿汇总写入 `.csiv/s31/evidence/ci-two-green.json`（`two_green=true`）；最终 HEAD run 见 `.csiv/s31/执行报告.md` §6。
- 收口后 `python .csiv/s31/doc_audit.py`、`python agent/rag/rag.py check` 与交付测试保持通过；设计过程、复盘、度量与 state 由 `.csiv/s31/retro-metrics.sh` 与 `.csiv/s31/update_state.py` 产出。