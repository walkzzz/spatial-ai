# S32 — MCP 工具 Schema 字符串约束扩展与负向门禁（`S32-MCP-SCHEMA-CONSTRAINT-EXTENSION`）

- **日期**：2026-12-28
- **档位**：M
- **基线**：`cd3d159`（S31 收口，Agent MCP 1.5.0 / 交付测试 17 项 / RAG 测试 20 项 / 15 类负向证明）
- **范围**：仅 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s32/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。

## 1. 上游信号与问题

S31 已将 `tools/call` 的参数校验收口到 `TOOLS[*].inputSchema`（必填/未知/type/enum/minimum/maximum），但字符串参数仍只有「处理器各自做零散检查」：

1. `search_knowledge.query` 的空白判定、`get_skill.name` 的名称正则、`get_value_ledger.seam` 与 `get_benchmark_summary.suite` 的非空判定、`run_project_check.build_dir` 的反斜杠归一与字符集正则都散落在处理器中，schema 未显式声明约束，MCP 客户端无法从 `tools/list` 获知合法形状；
2. 处理器检查在参数分派之后才生效，错误文本前缀是各处理器自有文案，而不是统一的 `invalid arguments for <tool>:` 工具级 `isError`；
3. 字符串长度上限缺失（超长 query/path/name 直达处理器），空白字符串、非法字符集与危险相对路径无法在入口统一拒绝。

## 2. 规格与设计（S32-R1..R5）

- **S32-R1**：`_validate_tool_arguments` 在类型检查后对 `expected == "string"` 依次执行 `minLength`（`len(value) < min` 拒绝）、`maxLength`（`len(value) > max` 拒绝）、`pattern`（`re.search` 不匹配拒绝）；错误文本固定为 `<key> must be at least N characters`、`<key> must be at most N characters`、`<key> must match pattern: <pattern>`，统一包在 `invalid arguments for <tool>:` 并返回 `isError=true` 的工具结果。
- **S32-R2**：显式声明 6 个字符串入参约束为 `inputSchema` 单一事实源，处理器删除重复的形状/非空/名称正则/字符集检查，仅保留语义与路径/文件系统安全检查。
- **S32-R3**：既有合法调用行为、12 个工具、10 个资源模式、17 个资源条目、2 个提示词、默认 `none` 嵌入后端与 `INDEX_VERSION=2`、BM25 检索排序保持不变；不实现 `allOf`/`anyOf`/`$ref`，不新增数组/嵌套对象校验。
- **S32-R4**：交付测试 17→18 项（新增 `TestMcpServer.test_mcp_schema_constraint_extension`，17 条 MCP 消息）；RAG 测试保持 20 项、benchmark 测试保持 5 项；`.csiv/s32/negative_proof.py` 由 15 类扩至 18 类（新增 `mcp_schema_min_length`、`mcp_schema_max_length`、`mcp_schema_pattern`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
- **S32-R5**：`agent/manifest.json` 与 `agent/mcp/server.py` 升至 `1.6.0`、任务号 `S32-MCP-SCHEMA-CONSTRAINT-EXTENSION`、日期 `2026-12-28`；`run_doc_audit` 指向 `.csiv/s32/doc_audit.py`；CI `agent-delivery` 作业切 S32 审计（12 个 job 定义 / 13 个运行 job 不变，`format` 仅 clang-format）；文档、Skills、Rules/KB、RAG 索引同步。

### 2.1 六个字符串约束

| 工具 | 入参 | minLength | maxLength | pattern |
|---|---|---:|---:|---|
| `search_knowledge` | `query` | 1 | 2000 | `\S` |
| `get_document` | `path` | 1 | 512 | `^[A-Za-z0-9._/-]+$` |
| `get_skill` | `name` | 1 | 64 | `^[a-z0-9][a-z0-9-]*$` |
| `run_project_check` | `build_dir` | 1 | 128 | `^[A-Za-z0-9][A-Za-z0-9._/-]*$` |
| `get_value_ledger` | `seam` | 1 | 128 | `^[A-Za-z][A-Za-z0-9_]*$` |
| `get_benchmark_summary` | `suite` | 1 | 128 | `^[a-z0-9][a-z0-9-]*$` |

`get_document.path` 仍保留仓库范围、后缀白名单与越权拒绝；`run_project_check.build_dir` 仍保留 `..` 段拒绝、`resolve()`、仓库内校验与 `build*` 前缀校验；其余工具只保留业务语义检查。

## 3. TDD 过程

- **RED**：先在 `agent/tests/test_agent_delivery.py` 新增 `test_mcp_schema_constraint_extension` 并把既有断言更新到 S32/1.6.0、`S32 DOC AUDIT OK`，定向运行失败（`RED_RC=1`），失败点为旧行为返回处理器错误 `query must be a non-empty string` 而非 `invalid arguments for search_knowledge:`；证据 `.csiv/s32/evidence/red-agent.log`。
- **GREEN**：随后修改 `agent/mcp/server.py`、`agent/manifest.json` 与处理器清理；定向运行 `Ran 2 tests ... OK`（`GREEN_TARGETED_RC=0`）；证据 `.csiv/s32/evidence/green-agent-targeted.log`。
- **覆盖范围**：`test_mcp_schema_constraint_extension` 覆盖空 `query`/空 `path`（minLength）、2001 字符 `query`/65 字符技能名（maxLength）、纯空白 `query`、`Bad_Name`、`../build`、`BadSuite`（pattern）以及合法 query/path/name/build_dir/seam/suite 回归。

## 4. 实现摘要

- `agent/mcp/server.py`：`SERVER_VERSION = "1.6.0"`；`_validate_tool_arguments` 新增字符串 `minLength`/`maxLength`/`pattern`（`re.search`）校验；6 个工具 schema 声明上述约束；处理器删除重复检查；`run_doc_audit` 改指 `.csiv/s32/doc_audit.py`。
- `agent/manifest.json`：方法 / 版本 / `server_version` 均为 `1.6.0`，`task_id` 为 `S32-MCP-SCHEMA-CONSTRAINT-EXTENSION`，`date` 为 `2026-12-28`，`validation.doc_audit` 指向 `.csiv/s32/doc_audit.py`；12 工具 / 10 资源模式 / 2 提示词 / RAG 嵌入元数据保持不变。
- `agent/tests/test_agent_delivery.py`：交付测试 18 项；既有 S32/1.6.0/`S32 DOC AUDIT OK` 断言同步；新增 17 条 MCP 消息的 schema 字符串约束用例。
- `.csiv/s32/negative_proof.py`：18 类负向证明；新增 `mcp_schema_min_length`（空 `query` / 空 `path`）、`mcp_schema_max_length`（2001 字符 `query` / 65 字符技能名）、`mcp_schema_pattern`（纯空白 `query`、`Bad_Name`、`../build`、`BadSuite`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
- `.csiv/s32/doc_audit.py`：S32 文档/清单/MCP 字符串约束/测试/18 类负向证明/Skills/Rules/KB/CI 审计，断言 12 个 job 定义与 13 个运行 job，并验证 `format` 仅执行 clang-format。
- `.github/workflows/ci.yml`：`agent-delivery` 作业切到 `.csiv/s32/doc_audit.py` 与 S32 步骤名；12 个 job 定义 / 13 个运行 job 保持不变。
- 文档与 Agent 资产：新增本报告，更新 `docs/design-development-process-overview.md`（§4.34）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、KB 03/05/06、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`，并重建 `agent/rag/index.json`。

## 5. 本地验证

| 检查 | 结果 |
|---|---|
| 交付测试（Windows/WSL） | 18 项通过 |
| RAG 测试（Windows/WSL） | 20 项通过 |
| benchmark 汇总测试（Windows/WSL） | 5 项通过 |
| 负向证明 | 18 类通过，`NEGATIVE_PROOF_OVERALL=0` |
| RAG 索引 | `RAG INDEX CHECK OK`，默认 `embedding enabled=false active=false backend=none` |
| 基准汇总 | `BENCHMARK SUMMARY CHECK OK suites=4 sources=4` |
| S32 文档审计 | `S32 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13` |
| C++ 基线 | `spatialai_tests 159 test(s), 0 failure(s)` |
| WSL 全链 | `VERIFY_S32_OVERALL=0` |

## 6. CI 与收口

- **CI 结构**：12 个 job 定义 / 13 个运行 job；`agent-delivery` 执行 RAG build/check、`embedding-info`、benchmark check、交付 18 项、benchmark 5 项、RAG 20 项与 `.csiv/s32/doc_audit.py`；`format` 仅 clang-format。
- **两绿证据**：见 `.csiv/s32/evidence/ci-two-green.json`（`two_green=true`）与 `.csiv/s32/执行报告.md` §6；首绿/第二绿 run 均为 13/13 jobs success、attempt 1。
- **设计过程与复盘**：`.csiv/设计过程.jsonl` 含 S32 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 记录与 VERIFY addendum；`.csiv/复盘报告-S32-MCP-SCHEMA-CONSTRAINT-EXTENSION-*.md` 记录本轮问题与沉淀；度量按 `insufficient-data` 口径，不填 0、不估造。
- **结论**：S32 在保持工具/资源数量、默认检索行为与 C++ 基线不变的前提下，把 MCP 字符串参数约束收口到 `inputSchema` 单一事实源，统一工具级 `isError` 文案，并以交付测试 18 项、RAG 测试 20 项与 18 类负向证明钉住。