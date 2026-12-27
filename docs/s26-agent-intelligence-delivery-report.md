# S26 — Agent 智能体交付包：MCP、Skills、RAG、Rules 与知识库

- **日期**：2026-12-27
- **分支/基线**：`main`，基线 `087f8c9`（S25 收口）
- **任务号**：`S26-AGENT-INTELLIGENCE-DELIVERY`（tier M）
- **规格/任务/验证**：`.csiv/s26/规格卡.md`、`.csiv/s26/任务卡.md`、`.csiv/s26/验证矩阵.md`
- **范围**：新增 `agent/` 交付包、根级 `AGENTS.md`、Cursor 规则入口，CI `format` 作业追加 Agent 检查步骤，配套文档与 CSIV 记录；**不改 C++ 生产代码/测试/基准**，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 **L2**。

## 1. 交付摘要

本 Sprint 为 SpatialAI 交付一套**零外部 Python 依赖、离线可运行、可测试**的 Agent 智能体资产包：

| 组件 | 位置 | 内容 |
|---|---|---|
| MCP 服务 | `agent/mcp/server.py` | stdio JSON-RPC 2.0；`initialize`/`ping`/`tools/list`/`tools/call`/`resources/list`/`resources/read`/`prompts/list`/`prompts/get` |
| MCP Tools（8） | 同上 | `search_knowledge`、`get_document`、`list_modules`、`get_project_status`、`list_skills`、`get_skill`、`git_status`、`run_project_check` |
| MCP Resources | 同上 | `spatialai://knowledge/<file>`、`spatialai://skill/<name>` |
| MCP Prompts | 同上 | `project-onboarding`、`gis-change-checklist` |
| Skills（3） | `agent/skills/*/SKILL.md` | `spatial-ai`（项目工作流）、`spatial-ai-gis`（GIS/PostGIS/基准）、`spatial-ai-release`（CSIV 收口/发布） |
| 离线 RAG | `agent/rag/rag.py`、`config.json`、`index.json` | BM25（k1=1.5, b=0.75）+ 标题/路径/短语加权；中英文混合分词；`query`/`build`/`stats` CLI 与 Python API；语料 49 个来源；chunk/词汇统计以最终 `rag-stats.log` 为准 |
| Rules | `AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/rules/README.md`、`rules.json` | R1–R12 规则目录、根入口、Cursor alwaysApply 入口与机器可读清单 |
| 知识库（6 篇） | `agent/knowledge/01..06-*.md` + `manifest.json` | 项目概览、架构模块、构建测试 CI、GIS/PostGIS/数据集、CSIV 流程门禁、Agent 工具链 |
| 交付清单/文档 | `agent/manifest.json`、`agent/README.md` | 组件入口、MCP 工具、验证命令、快速开始与维护约定 |
| 测试 | `agent/tests/test_agent_delivery.py`、`agent/rag/tests/test_rag.py`、`run_agent_delivery_tests.sh` | 6 项交付测试 + 9 项 RAG 测试；Windows Python 与 WSL Python3 均通过 |

## 2. 设计决策

1. **RAG 采用离线 BM25 而非外部向量库/LLM API**：项目要求零依赖、可离线、可重复验证；BM25 + 标题/路径/短语加权对 API 名、错误码、Sprint 报告等关键词密集型技术文档检索稳定，且无需 API Key/网络/向量库。生成式回答由 MCP 客户端侧模型完成。
2. **MCP 服务仅用 Python 标准库**：不引入 `mcp` 第三方包；按 MCP stdio 传输实现换行分隔 JSON-RPC 2.0，覆盖 tools/resources/prompts 核心能力，便于在任意有 Python 3 的环境直接启动。
3. **只读优先 + 白名单执行**：MCP 文件读取仅允许 `agent/{knowledge,skills,rules}`、`docs/` 与根级文档，拒绝绝对路径、路径穿越与非允许后缀；`run_project_check` 仅允许 `agent-tests` 与 `build*` 目录的 `ctest`，不提供任意 shell。
4. **规则单一入口、分层引用**：`AGENTS.md` 是根级入口摘要，`agent/rules/README.md` 是完整目录，`.cursor/rules/spatial-ai.mdc` 为 Cursor 入口，`rules.json` 为机器可读清单；测试校验四处一致。
5. **知识库与 RAG 索引可追溯**：知识库为 6 篇人工整理文档；RAG 同时索引知识库、Skills、Rules、`docs/*.md` 与根文档，`index.json` 由 `rag.py build` 生成并由测试校验与实时语料一致；MCP Resources 直接提供知识库与 Skills 原文。

## 3. 使用方式

```bash
# 交付包自检
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v

# RAG
python agent/rag/rag.py stats
python agent/rag/rag.py query "PostGIS 连接池 临时表隔离" --top-k 5
python agent/rag/rag.py build

# 启动 MCP（供 MCP 客户端连接）
python agent/mcp/server.py
```

MCP 客户端配置示例：

```json
{
  "mcpServers": {
    "spatial-ai": {
      "command": "python",
      "args": ["<REPO_ROOT>/agent/mcp/server.py"]
    }
  }
}
```

## 4. 验证与证据

| VM | 验证项 | 结果 | 证据 |
|---|---|---|---|
| VM-2601 | 交付包测试（Windows） | 6/6 OK（manifest/Skills/Rules/KB/RAG 索引、MCP 协议往返 13 响应、越权拒绝、未知方法 `-32601`） | `.csiv/s26/evidence/agent-delivery-windows.log` |
| VM-2602 | RAG 单测（Windows） | 9/9 OK（分词、切块、语料统计、PostGIS/H3/OurAirports/CSIV 查询、索引往返、空查询） | `.csiv/s26/evidence/rag-tests-windows.log` |
| VM-2603 | WSL/Linux 兼容 | `run_agent_delivery_tests.sh` 退出码 0，交付 6/6 + RAG 9/9 + 索引刷新 | `.csiv/s26/evidence/agent-delivery-wsl.log`、`rag-tests-wsl.log` |
| VM-2604 | 索引统计与新鲜度 | `sources=49`，chunk/词汇统计以最终 `rag-stats.log` 为准；`index.json` 与实时语料一致 | `.csiv/s26/evidence/rag-stats.log`、`rag-build.log` |
| VM-2605 | 文档与清单审计 | `S26 DOC AUDIT OK` | `.csiv/s26/evidence/doc-audit.log` |
| VM-2606 | CI 配置 | workflow YAML 可解析、11 个 job 定义（`build-and-test` matrix 展开 12 个运行 job）、format 作业包含 Agent/RAG 测试步骤 | `.csiv/s26/evidence/ci-config-check.log` |
| VM-2607 | C++ 基线未回归 | `ctest --test-dir build/s25-zero-bench` 1/1 CTest target 通过；直接运行 `spatialai_tests` 输出 `159 test(s), 0 failure(s)`（无 C++ 源码改动） | `.csiv/s26/evidence/cpp-baseline-ctest.log` |
| VM-2608 | 远程 CI 两绿 | 连续两绿 run `52090022373`（head `310a70f`）/ `52090526766`（head `a29c9f7`）均 12/12 jobs success，format 作业 Agent delivery package 步骤通过（交付 6/6、RAG 9/9） | `.csiv/s26/evidence/ci-two-green.json`、`ci-run-52090022373.json`、`ci-run-52090526766.json`、`ci-run-*-format.log` |

验证边界：本轮未改 C++ 生产代码/测试/基准，因此未重跑全部四套 C++ 构建与 PostGIS 基准；仅对既有零依赖构建做 ctest 回归。PostgreSQL/PostGIS 服务未参与 Agent 交付包测试。

## 5. 问题、复盘与度量

- 过程问题：本轮记录并 `--strict` 关闭 4 项 minor：知识库 GIS 头文件名与模块实际头文件不一致（`geohash.hpp`/`coordinates.hpp`/`spatial_index.hpp` → 实际的 `geo.hpp`/`geonames.hpp`/`index.hpp`/`ourairports.hpp`/`spherical_index.hpp`）、MCP 单测错误断言 `spatial_index.hpp`、`doc_audit.py` 硬编码 WSL 路径导致 Windows Python 失败、CI 作业审计把 matrix 展开数（12 运行 job）当成 YAML 定义数（实际 11 个 job 定义，`build-and-test` matrix 展开为 2）；均以测试/审计门禁钉住，累计关闭 **116/116**，blocking=false。
- 设计过程：`.csiv/设计过程.jsonl` 共 30 条，S26 含 SPECIFY/PLAN/GREEN/VERIFY/RELEASE/RETRO 6 条；`--check` 与 `--render` 通过，`.csiv/设计过程.md` 已重渲染。
- 复盘：`事后复盘.py` 产生指纹存档 `.csiv/复盘报告-S26-AGENT-INTELLIGENCE-DELIVERY-f7f74a7a.md`；`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0），`pass_rate=1.0`、`loopValue.rate=0.5172 (closed=116, asseted=60)`；`自我迭代.py` 仅生成 34 条提案，未 `--apply`。
- 限制：RAG 是确定性关键词/BM25 检索，不是语义向量检索；对纯同义词或跨语言意译的召回弱于 embedding 模型（可用 MCP 客户端侧模型或后续扩展插件增强）。`index.json` 需在文档/知识库变更后重新运行 `python agent/rag/rag.py build`，否则 CI 的 freshness 断言会失败。

## 6. 后续候选

1. 在 MCP 增加只读 `benchmark_summary`/`doc_audit` 工具与更多结构化 Resources。
2. 为 RAG 增加可选 embedding 后端插件接口（保持默认离线零依赖）。
3. 把 Agent 交付检查扩展到其他 CI 作业或独立 job（当前保持 12 作业不变）。
4. 增加 Skills/Rules 变更的负向测试（如故意缺失 front matter/规则 ID 时失败）。