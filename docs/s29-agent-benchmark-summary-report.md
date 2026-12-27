# S29 — Agent 基准汇总与 MCP `benchmark_summary` 报告

- **任务号**：`S29-AGENT-BENCHMARK-SUMMARY`
- **日期**：2026-12-27
- **基线**：`bfca4f2`（S28 收口）
- **档位**：M

## 1. 上游信号与范围

S28 报告与设计过程概要的后续候选首项为「MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）」。此前 S14/S15/S25 的公开基准数值散落在证据日志与报告中，Agent 只能先读大段日志或靠印象回答，缺少可校验的机器可读权威汇总。本轮因此新增 `agent/benchmark-summary.json`、其生成/核对 CLI、MCP 只读工具与 Resource，并把新鲜度检查接入 `agent-delivery` CI 作业。

**范围限定**：仅修改 `agent/**`、`.csiv/s29/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准；不引入第三方 Python 依赖；不联网抓取或重跑基准；不 vendor 数据；不做项目版本 bump；`ISpatialIndex` 维持 L2。

## 2. 实现

### 2.1 机器可读基准汇总（`agent/benchmark_summary.py` + `agent/benchmark-summary.json`）

- 纯 Python 标准库；复用 `agent/rag/rag.py` 的 `compare_payloads` 作为单一点路径 diff 持有者。
- `build_summary()` 只从 4 份既有公开基准证据日志确定性提取 4 个 suite，并为每个来源记录路径与 SHA-256：

| Suite | 来源证据 | 数据规模 | 关键内容 |
|---|---|---|---|
| `geonames-geodesic-h3-s14` | `.csiv/s14/evidence/global-index-bench-h3.log` | GeoNames cities1000，135,233 城市 / 100 查询 | `brute-force`/`geohash`/`h3` 的 `build_ms`、10/100/1000 km、2° bbox、nearest P50；`h3_radius_10km_speedup=598.9594238`、`h3_radius_100km_speedup=26.1944097`、`h3_nearest_speedup=101.645647`；`parity=ok`、`criterion=ok` |
| `geonames-flat-vs-rstar-s15` | `.csiv/s15/evidence/rstar-public.log` | GeoNames cities1000，135,233 / 100 | `flat`/`rstar` 构建与 radius/bbox/nearest P50；`flat build_ms=1.580137`、`rstar build_ms=70.988445`；`parity=ok`、`criterion=ok` |
| `ourairports-rstar-bulk-s25` | `.csiv/s25/evidence/ci-ourairports-rstar-benchmark-extract-run2.txt` | OurAirports airports，86,611 机场 / 100 查询 | degree 与 ×10,000 metric 两套 `flat`/`rstar`/`rstar_bulk`；degree `rstar_bulk build_ms=3.239812`、`degree_build_speedup=2.861894456`、`degree_radius_speedup=20.29422582`；metric `metric_build_speedup=2.890675123`、`metric_radius_speedup=21.03735926`；两套 parity/criterion 均 `ok` |
| `ourairports-postgis-s25` | `.csiv/s25/evidence/ci-ourairports-postgis-benchmark-extract-run2.txt` | OurAirports airports，86,611 / 100 | 平面 `postgis`、`postgis_persistent`（`built_rows=86611`、`reopened_rows=86611`、`dropped=1`）、`postgis_geography`、`postgis_geography_spheroid`、`postgis_geography_spheroid_persistent`；连接池 `created=1`、`reused=10`、`temp_isolation_ok=ok`、`reuse_ok=ok`；`overall_criterion=ok` |

- `check_saved_summary()`/CLI `check`：实时重建并与已保存汇总逐字段比较；一致退 0 输出 `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；陈旧退 1 并点名差异点路径（如 `suites[0].dataset.records`）；缺失/损坏/非对象退 2 并给出明确错误（`benchmark summary not found: ...`、`invalid benchmark summary JSON: ...`、`... expected JSON object`）。
- 来源 SHA-256：S14 `15a36c14...398`、S15 `e164286a...8e1`、S25 R*Tree/Bulk `be670cea...1f1`、S25 PostGIS `22e4c0f4...901e`（完整值见 `agent/benchmark-summary.json` 的 `sources`）。

### 2.2 MCP 1.3.0 与结构化 Resource

- `agent/mcp/server.py` 升级至 `1.3.0`，新增第 12 个工具 `get_benchmark_summary`：只读读取 `agent/benchmark-summary.json`，返回 `summary_path`、`schema_version`、`sprint`、`sources`、`count`、`suites`；可选 `suite` 精确过滤；未知 suite 返回 `isError` 与 `suite not found: ...`；空/非字符串 `suite` 返回 `isError`。
- 新增 Resource 白名单 `spatialai://benchmarks/summary.json`（`application/json`，只映射 `agent/benchmark-summary.json`）；`resources/list` 总数由 16 增至 17，manifest 资源模式由 9 增至 10。
- `run_doc_audit` 固定执行 `.csiv/s29/doc_audit.py`；`agent/manifest.json` 同步 `S29-AGENT-BENCHMARK-SUMMARY` / `1.3.0` / 12 tools / 10 resource patterns / `benchmark_summary_check` / S29 doc audit。

### 2.3 测试、负向与 CI

- 新增 `agent/tests/test_benchmark_summary.py` **5 项**：4 个 suite 与关键数值提取、已提交汇总新鲜度、陈旧字段点名与缺失/损坏/非对象、CLI `build`/`check` 往返退出码、来源路径存在与 SHA-256 稳定。
- `agent/tests/test_agent_delivery.py` 由 14 项增至 **15 项**：新增 `test_mcp_benchmark_summary_tool_and_resource`（12 tools、1.3.0、全量/过滤/未知 suite、10 资源模式与 17 个资源条目、benchmark Resource JSON）；既有 MCP 用例更新到 12 tools/10 资源模式/S29 审计与 manifest 1.3.0。
- `.csiv/s29/negative_proof.py` 覆盖 **7 类**：Skills 缺 front matter、Rules 缺 R12、知识库清单缺文件、manifest 缺入口、RAG 索引 `chunks[0].text` 陈旧、benchmark 汇总 `suites[0].dataset.records` 陈旧、benchmark 汇总缺失路径；全部点名失败并输出 `NEGATIVE_PROOF_OVERALL=0`。
- `.github/workflows/ci.yml` 的独立 `agent-delivery` 作业追加 `python agent/benchmark_summary.py check` 与 `python agent/tests/test_benchmark_summary.py -v`，并把审计切至 `.csiv/s29/doc_audit.py`；job 定义仍 **12 个 job 定义 / matrix 展开 13 个运行 job**，`format` 仍仅 clang-format。

### 2.4 文档与审计

- `.csiv/s29/doc_audit.py` 检查 S29 工件、manifest、benchmark payload、实现 token、Skills/Rules/KB、报告/联动文档与 CI 12 定义/13 运行 job；输出 `S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13`。
- 同步 `docs/design-development-process-overview.md`（S0–S29 与 §4.31）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、知识库 03/05/06 与项目 Skills；重建 `agent/rag/index.json`。

## 3. 验证

- **RED**：实现前运行 `agent/tests/test_benchmark_summary.py` 因缺少 `benchmark_summary` 模块失败；交付测试新增 MCP 用例因 `11 != 12` 失败（日志 `.csiv/s29/evidence/red-benchmark-tests.log`、`red-agent-delivery.log`）。
- **GREEN/本地**：
  - `python agent/benchmark_summary.py check` → `BENCHMARK SUMMARY CHECK OK suites=4 sources=4`。
  - `agent/tests/test_benchmark_summary.py` 5/5；`agent/tests/test_agent_delivery.py` 15/15（Windows 与 WSL）。
  - `.csiv/s29/negative_proof.py` 7/7，`NEGATIVE_PROOF_OVERALL=0`。
  - `S29 DOC AUDIT OK`；CI 配置检查 12 job 定义 / 13 运行 job，`agent-delivery` 含 benchmark check/tests/S29 audit，`format` 仅 clang-format。
  - `agent/rag/rag.py build` + `check` → `RAG INDEX CHECK OK`；C++ 基线 `ctest --test-dir build/s25-zero-bench` 1/1 且 `spatialai_tests 159 test(s), 0 failure(s)`（无 C++ 改动）。
  - CSIV 设计过程、问题台账、复盘、度量（未采集项保持 `insufficient-data`，不填 0）、自我迭代仅提案与 `.csiv/state.json` 见 `.csiv/s29/evidence/`。
- **远程 CI**：连续两绿 run `52111107129`（head `2c8daf5`，attempt 1）与 `52111728418`（head `40fadd5`，attempt 1）均 **13/13 jobs success**；两次 `agent-delivery` 日志均含 `RAG INDEX CHECK OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、交付 15/15、benchmark 5/5、RAG 11/11、`S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13`；`format` 仅 clang-format；证据 `.csiv/s29/evidence/ci-run-52111107129*.json/.log`、`ci-run-52111728418*.json/.log`、`ci-two-green.json`。

## 4. 限制与后续候选

- 汇总仅覆盖已提交的 S14/S15/S25 四份公开基准证据，不新增数据集、不重跑基准、不改变任何速度判据或价值等级；`schema_version=1` 为手工版本号，字段升级需同步测试与文档。
- 后续候选：RAG 可选 embedding 后端插件（默认仍离线零依赖）；Agent 检查扩展到其他 CI 作业；负向测试扩展到 RAG 配置/资源/提示词更多边界；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力继续按 `docs/value-ledger.json` 评估。