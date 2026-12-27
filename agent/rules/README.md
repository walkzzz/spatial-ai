# SpatialAI Agent 规则目录

本目录是项目 Agent 行为约束的完整说明；根级 `AGENTS.md` 是入口摘要，
`.cursor/rules/spatial-ai.mdc` 是 Cursor 入口，`rules.json` 是机器可读清单。
约束变更时以本文件与 `AGENTS.md` 同步为准，并运行 `python agent/tests/test_agent_delivery.py`。

| ID | 级别 | 规则 | 验证方式 |
|---|---|---|---|
| R1 | MUST | 先建立仓库事实（模块、构建、测试、当前状态），再修改代码或文档。 | 修改前阅读相关 `docs/`、`CMakeLists.txt`、测试与 `.csiv/state.json`。 |
| R2 | MUST | 保持默认 C++17 零依赖构建可配置、可编译、可通过测试。 | `cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j && ctest --test-dir build --output-on-failure`。 |
| R3 | MUST | 公共 API 不抛异常，使用 `Status`/`StatusOr`，并覆盖错误路径。 | 代码评审 + 单元测试覆盖失败分支。 |
| R4 | MUST | 新增或修改公开 API 必须补充单元测试；测试计数与文档同步。 | `ctest`；更新 `docs/testing-system.md` 等文档。 |
| R5 | MUST | 格式与告警门禁通过；CI 配置保持有效。 | `./scripts/format.sh`、`./scripts/check.sh` 或 `cmake --preset ci`。 |
| R6 | MUST NOT | 不擅自修改版本号、成熟度等级、能力宣称或 `ISpatialIndex` 等级。 | 检查 `CMakeLists.txt`、`docs/value-ledger.json`、Sprint 规格卡。 |
| R7 | MUST NOT | 不把大型公开数据集 vendor 进仓库；使用固定 commit/SHA-256 拉取脚本。 | 检查 `scripts/fetch_*.sh` 与 `.gitignore`/`benchmarks/data`。 |
| R8 | MUST | 只提交本次任务相关文件；该仓库存在大量历史未跟踪文件，禁止 `git add -A`。 | `git status --short`，显式 `git add <paths>`。 |
| R9 | MUST | 基准/性能结论如实披露，不设不稳定速度阈值，不伪造或填充未采集指标。 | 基准日志 token、CSIV `度量.py` 输出、报告限制章节。 |
| R10 | MUST | 项目 Agent 修改后运行交付包自检并刷新 RAG 索引。 | `python agent/tests/test_agent_delivery.py`、`python agent/rag/rag.py build`。 |
| R11 | MUST | 收口需有真实命令、退出码/摘要与证据；文档与状态文件保持一致。 | `verify.sh`/CI 日志、`.csiv/state.json`、报告证据表。 |
| R12 | MUST | 不绕过安全与权限边界：不修改无关目录、不覆盖历史存档、不在代码/文档写入密钥。 | 检查 diff 与提交范围。 |

## 规则使用顺序

1. 通过 MCP `search_knowledge` 或 `agent/rag/rag.py query` 检索相关文档。
2. 阅读对应 Skill（`agent/skills/`）与根级 `AGENTS.md`。
3. 阅读目标模块头文件/实现/测试，确认契约与边界。
4. 修改后运行最小充分验证，再运行项目级门禁。
5. 记录问题与设计过程（若按 CSIV 流程推进），提交并取证。

## 规则变更

规则由项目维护者统一维护；新增规则需分配新 ID，说明级别、验证方式和适用边界，
并同步 `rules.json`、`AGENTS.md` 与 `.cursor/rules/spatial-ai.mdc`。