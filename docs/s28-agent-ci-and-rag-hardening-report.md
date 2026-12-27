# S28 — Agent CI 独立作业与 RAG 新鲜度加固

- **任务号**：`S28-AGENT-CI-AND-RAG-HARDENING`
- **日期**：2026-12-27
- **档位**：M
- **基线**：`ce2ee91`（S27 收口）
- **结论**：新增独立 `agent-delivery` CI 作业（12 个 job 定义 / matrix 展开 13 个运行 job），把 Agent 检查从 `format`（clang-format）作业剥离；RAG 新增 `check` 子命令与逐字段索引比较；MCP 升级 `1.2.0`，新增只读 `check_rag_index` 工具、`spatialai://agent/*` 与 `spatialai://rag/config.json` 结构化 Resources，并对非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602`；交付测试 14 项、RAG 测试 11 项（含索引陈旧/缺失与 MCP 非法参数负向）；不改 C++ 源码/测试/基准，不引入第三方 Python 依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。

## 1. 上游信号与范围

- S27 收口报告的后续候选明确列出：Agent 检查扩展到独立 CI job、负向测试扩展到 RAG/资源/MCP 参数错误、更多结构化资源。
- **范围**：`agent/**`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`.github/workflows/ci.yml`、文档与 `.csiv/s28/**`。
- **非目标**：不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/`；不接 embedding/网络/向量库；不改 `docs/value-ledger.json`；不删除或改写历史 S26/S27 叙述。

## 2. 实现

### 2.1 RAG 索引新鲜度检查（`agent/rag/rag.py`）

- `compare_payloads(expected, actual, max_diffs=50)`：对 `version/repo_root/config/stats/chunks` 做递归结构化比较，差异用点路径点名（如 `stats.chunks`、`chunks[0].text`），确定性排序、上限截断。
- `check_saved_index(index_path, repo_root=REPO_ROOT, config_path=DEFAULT_CONFIG)`：只读加载已保存索引并与实时构建对照；返回 `{check:"rag-index", passed, index, stats, mismatches, error}`；缺失索引、非 JSON、非对象分别返回明确错误并点名路径。
- CLI `check`：一致输出 `RAG INDEX CHECK OK ...` 退 0；陈旧退 1 并逐行打印差异；缺失/损坏退 2 并输出 `RAG INDEX CHECK FAIL: ...`。保持 `build`/`query`/`stats` 与索引确定性不变。

### 2.2 MCP 工具、结构化 Resources 与参数加固（`agent/mcp/server.py`）

- `SERVER_VERSION` 升级 `1.2.0`；工具 10→11，新增 `check_rag_index()`（复用 `check_saved_index()`，只读，不写索引；失败返回 `isError`）。
- `run_doc_audit()` 固定执行 `.csiv/s28/doc_audit.py`（不接受用户路径/命令）。
- 新增 Resources：`spatialai://agent/manifest.json`、`spatialai://agent/README.md`、`spatialai://rag/config.json`；agent/rag 命名空间采用白名单，JSON/Markdown 按后缀返回 mime，未知资源返回 `-32602`。
- 参数加固：`handle_request` 拒绝非对象 `params`；`tools/call` 拒绝非对象 `arguments`；`resources/read` 拒绝空或非字符串 `uri`；`prompts/get` 拒绝非对象 `arguments`；上述协议错误返回 `-32602`，工具级非法参数保持 `isError`。

### 2.3 CI 独立 `agent-delivery` 作业（`.github/workflows/ci.yml`）

- 新增 `agent-delivery` job（`ubuntu-latest`，checkout + setup-python 3.12）：
  - `python agent/rag/rag.py build --out /tmp/rag-index.json`
  - `python agent/rag/rag.py check`
  - `python agent/tests/test_agent_delivery.py -v`
  - `python agent/rag/tests/test_rag.py -v`
  - `python .csiv/s28/doc_audit.py`
- `format` 作业移除 setup-python 与 Agent 步骤，只保留 `clang-format --dry-run --Werror`。
- CI 由 11 个 job 定义 / matrix 展开 12 个运行 job 调整为 **12 个 job 定义 / 13 个运行 job**；既有 C++、PostGIS、H3、R*-tree、Ceres/GTSAM、latent/VLN/quality 作业保持不变。

### 2.4 测试与负向证明

- `agent/rag/tests/test_rag.py` 9→11 项：索引检查一致与陈旧字段点名、缺失/损坏/非对象索引错误。
- `agent/tests/test_agent_delivery.py` 11→14 项：更新正向用例到 11 tools/9 资源模式/S28 审计；新增 `test_negative_rag_index_stale_and_missing`、`test_negative_mcp_invalid_params_and_prompts`、`test_mcp_agent_rag_resources_and_rag_check`。
- `.csiv/s28/negative_proof.py`：临时副本/内存夹具执行 6 类突变（Skills front matter、Rules 缺 R12、知识库清单缺文件、manifest 缺入口、RAG 索引文本陈旧、RAG 索引缺失），要求校验器均点名坏项，输出 `NEGATIVE_PROOF_OVERALL=0`。

### 2.5 清单与文档

- `agent/manifest.json`：task_id `S28-AGENT-CI-AND-RAG-HARDENING`、version/server_version `1.2.0`、11 tools、9 资源模式、`rag_check` 与 `.csiv/s28/doc_audit.py`。
- 同步 `agent/README.md`、`agent/knowledge/03-build-test-and-ci.md`、`05-csiv-workflow-and-gates.md`、`06-agent-tooling-and-mcp.md`、`agent/skills/spatial-ai/SKILL.md`、`spatial-ai-release/SKILL.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`。
- 新增 `.csiv/s28/doc_audit.py`、`verify.sh`、`negative_proof.py` 及本报告；更新过程概要（S0–S28、§4.30）、roadmap、sprints、README、README.zh-CN、CHANGELOG，刷新 `agent/rag/index.json`。

## 3. 验证矩阵

| ID | 判据 | 结果 | 证据 |
|---|---|---|---|
| VM-2801 | RAG 测试 11/11（含 check 一致/陈旧/缺失/损坏） | 通过（Windows/WSL） | `.csiv/s28/evidence/rag-tests-windows.log`、`rag-tests-wsl.log` |
| VM-2802 | 交付测试 14/14（含 MCP 参数负向与 agent/rag 资源） | 通过（Windows/WSL） | `.csiv/s28/evidence/agent-delivery-windows.log`、`agent-delivery-wsl.log` |
| VM-2803 | 负向证明 6 类突变点名失败 | `NEGATIVE_PROOF_OVERALL=0` | `.csiv/s28/evidence/negative-proof.log` |
| VM-2804 | 文档/清单/CI 审计 | `S28 DOC AUDIT OK` | `.csiv/s28/evidence/doc-audit.log` |
| VM-2805 | RAG 索引 build 后 check 一致 | `RAG INDEX CHECK OK` | `.csiv/s28/evidence/rag-build.log`、`rag-check.log`、`rag-stats.log` |
| VM-2806 | CI 配置 12 定义/13 运行 job 且作业步骤正确 | 通过 | `.csiv/s28/evidence/ci-config-check.log` |
| VM-2807 | 既有 C++ 基线不回归 | `spatialai_tests 159 test(s), 0 failure(s)` | `.csiv/s28/evidence/cpp-baseline-ctest.log` |
| VM-2808 | WSL 全链验证 | `VERIFY_S28_OVERALL=0` | `.csiv/s28/evidence/` |
| VM-2809 | CSIV 设计过程/复盘/度量/自我迭代/state | 通过（度量缺项保持 `insufficient-data`） | `.csiv/s28/evidence/`、`.csiv/state.json` |
| VM-2810 | 远程 CI 连续两绿 13/13 | 连续两绿 13/13：run `52106175566`（`b18b918`，attempt 1）与 `52106982930`（`89699f8`，attempt 1） | `.csiv/s28/evidence/ci-two-green.json`、`ci-run-52106175566.json`、`ci-run-52106982930.json` |

## 4. TDD 与负向证据

- RED：先修改 RAG 与交付测试，运行 `python agent/rag/tests/test_rag.py -v` 与 `python agent/tests/test_agent_delivery.py -v` 均因缺少 `check_saved_index` 失败（rc=1），红灯期间未改生产代码；证据 `.csiv/s28/evidence/red-tests.log`。
- GREEN：实现 `compare_payloads`/`check_saved_index`/CLI `check` 后 RAG 11/11 通过；实现 MCP 1.2.0/resource/params 与 manifest/S28 审计后交付 14/14 通过。
- 负向证明：6 类定向破坏均观察到点名失败项并还原/复跑绿，详见 `.csiv/s28/evidence/negative-proof.log`。

## 5. CSIV 过程与限制

- 设计过程台账 43 条（S28 7 条：SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO），`--check`/`--render` rc=0。
- 问题记录/关闭、事后复盘指纹存档、度量与自我迭代结果见 `.csiv/s28/执行报告.md` 与 `.csiv/s28/evidence/`。
- 限制：RAG 仍为离线 BM25（不含 embedding/向量检索）；`check_rag_index` 每次实时重建索引（仓库当前规模约数秒）；MCP 参数校验只覆盖协议/工具入参边界，不替代生产 API 鉴权；CI 两绿证据待最终回填。

## 6. 远程 CI

- 首绿：run `52106175566`（head `b18b918`，attempt 1）**13/13 jobs success**；`agent-delivery` 独立日志含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`；`format` 仅 clang-format；证据 `.csiv/s28/evidence/ci-run-52106175566.json`、`ci-jobs-summary-run52106175566.txt`、`ci-run-52106175566-agent-delivery.log`、`ci-run-52106175566-format.log`。
- 第二绿：run `52106982930`（head `89699f8`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志同样含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`；`format` 仅 clang-format；证据 `.csiv/s28/evidence/ci-run-52106982930.json`、`ci-jobs-summary-run52106982930.txt`、`ci-run-52106982930-agent-delivery.log`、`ci-run-52106982930-format.log`。汇总见 `.csiv/s28/evidence/ci-two-green.json`（`two_green=true`）。