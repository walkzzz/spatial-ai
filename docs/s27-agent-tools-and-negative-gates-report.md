# S27 — Agent 只读工具、结构化 Resources 与负向门禁报告

- **任务**：`S27-AGENT-TOOLS-AND-NEGATIVE-GATES`
- **日期**：2026-12-27
- **档位/基线**：M / `d65ce0e`（S26 收口）
- **结论**：在 S26 Agent 交付包上新增 2 个只读 MCP 工具、4 个结构化 Resources 与 4 项负向突变测试；交付测试从 6 项扩展为 11 项，CI `format` 作业接入 S27 文档审计。不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2，CI 保持 11 个 job 定义（matrix 展开 12 个运行 job）。

## 1. 范围与不变式

- MCP 仅新增只读工具 `get_value_ledger` 与 `run_doc_audit`；不提供任意命令/路径执行，不接受用户传入脚本路径。
- 既有 8 个工具、prompts 与原有 `spatialai://knowledge/<file>` / `spatialai://skill/<name>` 语义保持兼容。
- Rules 仍为 R1–R12，知识库仍为 6 篇，Skills 仍为 3 个；不扩大能力宣称、不提升成熟度或接缝等级。
- 负向测试全部在 `tempfile` 临时副本上突变，不污染真实仓库资产。

## 2. 生产实现（`agent/mcp/server.py`）

服务版本升至 `1.1.0`，新增：

| 工具/资源 | 行为 |
|---|---|
| `get_value_ledger(seam=None)` | 读取 `docs/value-ledger.json`，返回 `updated`/`sprint`/`count`/`seams[]`（`seam`、`module`、`level`、`criterion_id`、`criterion_met`、`measured`、`gap`、`next_action`、`evidence_count`）；传 `seam` 精确过滤且仅 1 条；未知 seam 返回 `isError=true` 与 `seam not found: <name>` |
| `run_doc_audit()` | 固定执行 `[sys.executable, ".csiv/s27/doc_audit.py"]`，`cwd` 为仓库根，超时 120 s；返回 `{check, returncode, passed, output_tail}`，非零退出或脚本缺失为 `isError=true` |
| `spatialai://knowledge/manifest.json` | `application/json`，知识库清单 |
| `spatialai://rules/README.md` | `text/markdown`，规则目录 |
| `spatialai://rules/rules.json` | `application/json`，机器可读规则 |
| `spatialai://ledger/value-ledger.json` | `application/json`，映射 `docs/value-ledger.json` |

- 新增资源按后缀返回 `application/json` 或 `text/markdown`；`rules` 仅允许 `README.md` / `rules.json`，`ledger` 仅允许 `value-ledger.json`，未知资源名由现有 `resources/read` 错误处理返回 `-32602`。
- `agent/manifest.json` 同步为 10 tools、6 条资源模式、`task_id=S27-AGENT-TOOLS-AND-NEGATIVE-GATES`、`version=1.1.0`，并登记 `doc_audit` 验证命令。
- `agent/README.md`、`agent/knowledge/06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc` 同步工具/资源/门禁事实。

## 3. 负向门禁与测试（`agent/tests/test_agent_delivery.py`）

交付测试从 6 项扩展为 **11 项**，全部零第三方 Python 依赖：

- 正向校验器拆为 `validate_manifest_entrypoints`、`validate_skills`、`validate_rules`、`validate_knowledge`，既覆盖 S26 既有断言，也为负向突变提供点名校验。
- 4 项负向突变测试（临时副本）：
  1. `test_negative_missing_skill_frontmatter`：去掉 `SKILL.md` front matter 起始 `---`，断言错误包含 `frontmatter` 与 `SKILL.md`；
  2. `test_negative_rules_missing_rule_id`：删除 R12，断言错误包含 `rules ids mismatch` 与 `R12`；
  3. `test_negative_knowledge_manifest_missing_file`：清单追加 `99-missing.md`，断言错误包含该文件名；
  4. `test_negative_manifest_missing_entrypoint`：`readme` 入口改为不存在文件，断言错误包含 `missing entrypoint` 与 `readme`。
- MCP 往返扩展为 10 工具；新增 `test_mcp_extended_tools_and_resources` 覆盖：工具数 10、价值台账无参/过滤/未知 seam、`run_doc_audit`、4 个结构化资源列表与读取、JSON 解析、未知 rules/ledger 资源与未知工具 `-32602`。
- 文档审计脚本 `.csiv/s27/doc_audit.py` 检查交付文件、manifest（10 tools/4 类结构化资源/version 1.1.0）、server 实现 token、Skills/Rules/KB、报告/过程概要/README/README.zh/CHANGELOG/roadmap/sprints、CI 作业数（11 定义/12 运行 job）与 format 作业步骤，输出 `S27 DOC AUDIT OK`。
- CI `format` 作业在 RAG 构建、交付测试、RAG 测试之后追加 `python .csiv/s27/doc_audit.py`；未增删 CI 作业。

## 4. 验证

- 交付测试：`python agent/tests/test_agent_delivery.py -v`（Windows）与 WSL Python3 均 **11 tests OK**，见 `.csiv/s27/evidence/`。
- RAG 测试：`python agent/rag/tests/test_rag.py -v` 9 tests OK；文档/资产修改后执行 `python agent/rag/rag.py build` 刷新 `agent/rag/index.json`。
- 文档审计：`python .csiv/s27/doc_audit.py` → `S27 DOC AUDIT OK`。
- 既有 C++ 基线：`ctest --test-dir build/s25-zero-bench` 1/1 target 通过且 `spatialai_tests` 输出 `159 test(s), 0 failure(s)`（本轮无 C++ 改动）。
- 全链验证脚本 `.csiv/s27/verify.sh` 串联语法检查、交付 11、RAG 9、RAG 构建/统计、S27 文档审计、ctest 与 `spatialai_tests`。
- 设计过程台账追加 S27 记录并运行 `设计过程.py --check` / `--render`；问题记录 `.csiv/issues.jsonl` 与复盘/度量按 CSIV 收口。

## 5. 远程 CI

连续两绿 run `52092962400`（head `987990a`，attempt 2）与 `52095044198`（head `2a5b2bb`，attempt 1）均 **12/12 jobs success**；两次 `clang-format` 作业的 `Agent delivery package` 步骤均通过：RAG build `sources=50 chunks=1030 vocabulary=20065`、交付测试 `Ran 11 tests` OK、RAG `Ran 9 tests` OK、`S27 DOC AUDIT OK`。run `52092962400` 首次 attempt 1 中 Ceres 作业停留在 `Install Ceres and Ninja` 超过 13 分钟（历史同作业约 40 s），取消后重跑 attempt 2 Ceres 47 s 通过、整轮 12/12；已作为 minor 过程问题记录并关闭。证据：`.csiv/s27/evidence/ci-two-green.json`、`ci-run-52092962400.json`、`ci-run-52095044198.json`、`ci-jobs-summary-run*.txt`、`ci-run-*-format.log`。

## 6. 限制与未做

- `get_value_ledger` 是只读展示，不写台账、不改接缝等级。
- `run_doc_audit` 仅运行固定仓库脚本，返回输出尾部（最多 12,000 字符），不是通用命令执行器。
- RAG 仍为离线确定性 BM25，不引入 embedding/网络依赖。
- 未新增或修改 C++ 模块 API、benchmark、数据集与版本号。