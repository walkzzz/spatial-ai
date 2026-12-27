# SpatialAI Agent 智能体交付包

本目录是 SpatialAI 项目的 Agent 能力交付包，包含 **MCP 服务、项目 Skills、离线 RAG、
Rules 与知识库**。全部组件仅依赖 Python 3 标准库 / C++ 项目现有工具，可离线运行、
可重复测试。

## 目录结构

```
AGENTS.md                        # 根级 Agent 指令入口
.cursor/rules/spatial-ai.mdc     # Cursor alwaysApply 规则
agent/
├── README.md                    # 本文件
├── manifest.json                # 机器可读交付清单
├── mcp/
│   └── server.py                # stdio MCP 服务（JSON-RPC 2.0）
├── skills/
│   ├── spatial-ai/SKILL.md      # 项目工作流 Skill
│   ├── spatial-ai-gis/SKILL.md  # GIS/PostGIS/基准 Skill
│   └── spatial-ai-release/SKILL.md  # CSIV 收口/发布 Skill
├── rag/
│   ├── rag.py                   # 离线 BM25 RAG 核心 + CLI
│   ├── config.json              # 语料来源、权重、切块参数
│   ├── index.json               # 预构建索引（由 build 生成）
│   └── tests/test_rag.py        # RAG 单测
├── rules/
│   ├── README.md                # 规则目录（R1–R12）
│   └── rules.json               # 机器可读规则
├── knowledge/
│   ├── manifest.json            # 知识库清单
│   └── 01..06-*.md              # 六篇结构化知识
└── tests/
    ├── test_agent_delivery.py   # RAG + MCP + Skills/Rules/KB 自检
    └── run_agent_delivery_tests.sh
```

## 快速开始

```bash
# 1. 运行交付包自检
python agent/tests/test_agent_delivery.py

# 2. RAG 检索与索引构建
python agent/rag/rag.py stats
python agent/rag/rag.py query "PostGIS 连接池 临时表隔离" --top-k 5
python agent/rag/rag.py query "OurAirports airports.csv" --top-k 3 --json
python agent/rag/rag.py build

# 3. 启动 MCP stdio 服务（供 MCP 客户端连接）
python agent/mcp/server.py
```

MCP 客户端配置示例（把 `<REPO_ROOT>` 替换为本仓库绝对路径）：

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

Windows 使用 `python`，WSL/Linux 使用 `python3` 与对应路径（如
`/mnt/d/forWorkbuddy/spatial-ai/agent/mcp/server.py`）。

## 组件说明

### 1. MCP 服务（`agent/mcp/server.py`）

零第三方依赖的 stdio JSON-RPC 2.0 服务，支持 `initialize`、`tools/list`、
`tools/call`、`resources/list`、`resources/read`、`prompts/list`、`prompts/get`、`ping`。

| Tool | 用途 |
|---|---|
| `search_knowledge` | 离线 BM25 RAG 检索文档/知识库/Skills/Rules |
| `get_document` | 在允许范围内读取 Markdown/JSON/TXT，拒绝路径穿越 |
| `list_modules` | 扫描 `modules/*`，返回 `SpatialAI::<name>` 与公开头文件 |
| `get_project_status` | 返回 git 状态与 `.csiv/state.json` 摘要 |
| `list_skills` / `get_skill` | 发现/读取 `agent/skills` |
| `git_status` | 只读 git 分支/HEAD/变更列表 |
| `run_project_check` | 运行白名单检查：`agent-tests` 或 `ctest`（`build*` 目录） |

Resources：`spatialai://knowledge/<file>`、`spatialai://skill/<name>`；
Prompts：`project-onboarding`、`gis-change-checklist`。

### 2. Skills（`agent/skills/`）

- `spatial-ai`：项目地图、构建/测试命令、MCP/RAG 工具路由、完成前检查。
- `spatial-ai-gis`：GIS/PostGIS/公开数据集与基准判据、已知坑位。
- `spatial-ai-release`：CSIV 规格→RED→GREEN→VERIFY→RELEASE→RETRO→CI 两绿收口。

每个 Skill 使用标准 YAML front matter（`name`、`description`），可直接安装到支持
`SKILL.md` 的 Agent 技能目录。

### 3. 离线 RAG（`agent/rag/rag.py`）

- 语料：`agent/knowledge`、`agent/skills`、`agent/rules`、`docs` 与根级文档（见 `config.json`）。
- 切块：Markdown 标题分节 + 段落切块（默认 1200 字符 / 120 overlap）。
- 打分：BM25（k1=1.5, b=0.75）+ 标题加权 + 路径加权 + 短语命中加权。
- 分词：ASCII 标识符保留完整词与下划线子词；中文 bigram；中英文混合。
- 接口：CLI（`query` / `build` / `stats`）与 Python `KnowledgeIndex`；MCP 共用同一实现。
- 无网络请求、无外部向量库、无 API Key；生成式回答由 MCP 客户端侧模型完成。

### 4. Rules（`agent/rules/` + 根入口）

- `AGENTS.md`：根级指令摘要与命令。
- `agent/rules/README.md`：完整规则 R1–R12 与使用顺序。
- `agent/rules/rules.json`：机器可读规则清单。
- `.cursor/rules/spatial-ai.mdc`：Cursor `alwaysApply` 入口。

### 5. 知识库（`agent/knowledge/`）

六篇结构化知识：项目概览、架构与模块、构建测试与 CI、GIS/PostGIS/数据集、
CSIV 流程与门禁、Agent 工具链与 MCP；清单见 `manifest.json`。RAG 默认索引这些文档，
也可通过 MCP Resources 直接读取。

## 测试与验收

```bash
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
bash agent/tests/run_agent_delivery_tests.sh
```

测试覆盖：

- MCP：`initialize`、`tools/list`、`tools/call`（RAG/读文档/模块/状态/越权拒绝）、
  `resources/list`/`read`、`ping`、未知方法 `-32601`。
- RAG：语料统计、PostGIS/H3/OurAirports/CSIV 检索命中、索引保存加载往返、路径边界。
- 交付一致性：Skills front matter、Rules 数量与入口文件、知识库 manifest 完整性、
  Agent manifest 路径存在性。

## 维护约定

1. 新增/修改文档后运行 `python agent/rag/rag.py build` 刷新 `index.json`。
2. 修改 Skills/Rules/KB/MCP 后运行 `python agent/tests/test_agent_delivery.py`。
3. 不引入第三方 Python 依赖；保持离线可运行。
4. 遵守 `AGENTS.md` 与 `agent/rules/README.md`；提交时只暂存本次相关文件。