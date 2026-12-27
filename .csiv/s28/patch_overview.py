from pathlib import Path

p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/design-development-process-overview.md')
text = p.read_text(encoding='utf-8')

s28_section = '''### 4.30 S28 — Agent CI 独立作业与 RAG 新鲜度加固（2026-12-27）

- **上游信号**：S27 收口列出的后续候选明确包含「Agent 检查扩展到独立 CI job」「负向测试扩展到 RAG/资源/MCP 参数错误」「更多结构化资源」；用户要求继续按 CSIV 无阻塞推进下一 Sprint。
- **范围限定**：仅修改 `agent/**`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`.github/workflows/ci.yml`、文档与 CSIV；不改 C++ 源码/测试/基准，不引入第三方 Python 依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；CI 由 11 个 job 定义/12 个运行 job 调整为 **12 个 job 定义/13 个运行 job**。
- **规格/预登记**：`.csiv/s28/规格卡.md` 锁定 S28-R1..R7 与不变式；`任务卡.md` 拆分 T1–T7；`验证矩阵.md` 登记 VM-2801..2810；CSIV 1.50.1 同步/doctor PASS，`成熟度.py` 定级 M1（无门禁、适配有效）。
- **实现**：
  - **RAG 新鲜度门禁**：`agent/rag/rag.py` 新增 `compare_payloads()` 逐字段 diff（点路径点名 `stats.chunks`/`chunks[i].text`）、`check_saved_index()`（读取已保存索引、缺失/损坏/非对象分别给明确错误、实时构建对照）与 `check` 子命令（一致退 0 输出 `RAG INDEX CHECK OK`，陈旧退 1 点名差异，缺失/损坏退 2）；`build`/`query`/`stats` 与索引确定性保持不变。
  - **MCP**：`agent/mcp/server.py` 升级 `1.2.0`，新增只读工具 `check_rag_index()`（复用 `check_saved_index()`，返回 `check/passed/index/stats/mismatches/error`，失败 `isError`）；`run_doc_audit` 固定执行 `.csiv/s28/doc_audit.py`；Resources 新增 `spatialai://agent/manifest.json`、`spatialai://agent/README.md`、`spatialai://rag/config.json`（白名单 + mime 后缀）；`handle_request` 拒绝非对象 `params`，`tools/call`/`prompts/get` 拒绝非对象 `arguments`，`resources/read` 拒绝非字符串/空 `uri`，均返回 `-32602`。
  - **CI 隔离**：`.github/workflows/ci.yml` 新增独立 `agent-delivery` 作业（checkout、setup-python 3.12、`rag.py build --out /tmp/rag-index.json`、`rag.py check`、交付测试、RAG 测试、S28 文档审计）；`format` 作业移除 setup-python 与 Agent 步骤，仅保留 clang-format。
  - **测试与负向**：`agent/tests/test_agent_delivery.py` 扩展为 14 项（新增 RAG 索引陈旧/缺失负向、MCP 非法 `params`/`arguments`/`uri`/未知 prompt 负向、agent/rag 结构化资源与 `check_rag_index` 独立检查；现有 MCP 用例更新为 11 tools/9 资源模式/S28 审计）；`agent/rag/tests/test_rag.py` 扩展为 11 项（索引检查一致/陈旧点名、缺失/损坏/非对象报错）；`.csiv/s28/negative_proof.py` 对临时副本执行 6 类突变均点名失败。
  - **文档/审计**：`agent/manifest.json` 更新为 S28/1.2.0/11 tools/9 资源模式/`rag_check`+S28 审计命令；`agent/README.md`、知识库 03/05/06、Skills、`AGENTS.md`、Cursor 规则同步；`.csiv/s28/doc_audit.py` 审计交付文件、manifest/server/RAG token、Skills/Rules/KB、报告/联动文档、CI 12 定义/13 运行 job 与 `agent-delivery`/`format` 步骤。
- **过程问题与纠偏**：CSIV 主目录残留 1.48.0 旧运行时文件（`.csiv/待补字段.json`、`scripts/测试与证据/结果.json`）导致 `same-version-different-content`；将旧文件移到 `E:\\Temp\\System\\csiv_stale_1.48.0\\` 后 `--mode check` 恢复 `up-to-date 1.50.1` 并记录关闭 issue。其余问题与关闭情况见 `.csiv/s28/执行报告.md` 与 `.csiv/issues.jsonl`。
- **验证**：Windows/WSL 交付 14/14、RAG 11/11；`rag.py check` → `RAG INDEX CHECK OK`；`S28 DOC AUDIT OK`；负向证明 `NEGATIVE_PROOF_OVERALL=0`（6 类）；`ctest --test-dir build/s25-zero-bench` 1/1 且 `spatialai_tests` 159 test(s), 0 failure(s)（无 C++ 改动）；设计过程 42 条（S28 6 条）check/render rc=0；事后复盘、度量、自我迭代与 state 详见 `.csiv/s28/evidence/`。
- **远程 CI**：待推送后回填连续两绿 run 与 13/13 jobs success 证据（含 `agent-delivery` 作业日志）。

'''
if '### 4.30 S28' not in text:
    marker = '## 5. 交付前验证与质量门禁'
    assert marker in text
    text = text.replace(marker, s28_section + marker, 1)

text = text.replace('S25/S26/S27 收口把前面的验证经验', 'S25/S26/S27/S28 收口把前面的验证经验')
text = text.replace('6. **CI**：推送后 `gh run view` 确认 12/12 jobs 成功，并至少连续两次全绿；保存 job 摘要与持久化基准摘录。',
                    '6. **CI**：推送后 `gh run view` 确认 13/13 jobs 成功，并至少连续两次全绿；`agent-delivery` 独立作业与 `format` 作业分别归因；保存 job 摘要、持久化基准摘录与 Agent 作业日志。')

old_sec6 = '''## 6. 当前状态与后续（2026-12-27 S27）

- **主线位置**：S0–S27 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；
  三处 ≥L1、两处 ≥L2，接缝覆盖率 60%、价值兑现率 60%、判据登记率 100%。
- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过；Agent 交付包测试 11 项（含 4 项负向突变）+ RAG 测试 9 项在 Windows/WSL 均通过。
- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；S25 在同一 86,611 机场基准上扩展平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针，`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；S26 交付 `agent/` 项目 Agent 智能体包（MCP/Skills/RAG/Rules/知识库），CI `format` 作业加入 Agent delivery 检查，C++ 源码与接口语义不变；所有「慢于 Flat」的结果如实披露，不设速度阈值、不宣称速度优势。
- **S27 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，报告 `docs/s27-agent-tools-and-negative-gates-report.md`。后续候选：MCP 增加只读 `benchmark_summary` 工具、更多结构化资源；RAG 增加可选 embedding 后端插件（默认仍离线零依赖）；Agent 检查扩展到其他 CI 作业或独立 job；负向测试扩展到 RAG/资源/MCP 参数错误；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。
'''
new_sec6 = '''## 6. 当前状态与后续（2026-12-27 S28）

- **主线位置**：S0–S28 全部收口；`PoseGraphSolver` 达 L3，`NavigationPolicy` 达 L1，`ISpatialIndex` 达 L2；
  三处 ≥L1、两处 ≥L2，接缝覆盖率 60%、价值兑现率 60%、判据登记率 100%。
- **测试计数**：全后端 170 项（零依赖 159 项）；四套构建矩阵与 `/WX` 通过；Agent 交付包测试 14 项（含 4 项资产负向突变、RAG 索引陈旧/缺失负向与 MCP 非法参数负向）+ RAG 测试 11 项在 Windows/WSL 均通过。
- **值口径**：PostGIS 三个显式后端（平面、球面 geography、WGS84 椭球）、平面/geography 持久化事务后端（S20/S22 球面与椭球）以及 S21 四类 PostGIS 后端共享进程级连接池、S23 显式 `RStarTreeBulkLoad` 外部 STR 批量装载后端均以公开 GeoNames 基准验证 parity/生命周期/构建判据；S24 在第二公开真实数据集 OurAirports 86,611 机场上以 degree/metric 两套基准验证 memory 后端 parity/查询加速/构建判据，并追加平面 PostGIS parity 对照；S25 在同一 86,611 机场基准上扩展平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/Vincenty 参考与连接池临时表隔离/复用探针，`postgis_persistent_built_rows=86611`、`postgis_geography_persistent_parity=ok`、`postgis_geography_spheroid_persistent_parity=ok`、`postgis_pool_criterion=ok`、`overall_criterion=ok`；S26 交付 `agent/` 项目 Agent 智能体包（MCP/Skills/RAG/Rules/知识库），S27 增加只读工具/结构化资源/负向突变，S28 将 Agent 检查迁入独立 `agent-delivery` CI 作业并加入 RAG 索引新鲜度 `check` 门禁与 MCP 参数加固，C++ 源码与接口语义不变；所有「慢于 Flat」的结果如实披露，不设速度阈值、不宣称速度优势。
- **S28 交付与下一步候选**：Agent 交付包入口 `agent/README.md`，清单 `agent/manifest.json`，报告 `docs/s28-agent-ci-and-rag-hardening-report.md`。后续候选：MCP 增加只读 `benchmark_summary` 工具（需先出现机器可读权威基准汇总）；RAG 增加可选 embedding 后端插件（默认仍离线零依赖）；Agent 检查扩展到其他 CI 作业；负向测试扩展到 RAG 配置/资源/提示词更多边界；S25 遗留的完整 geography 函数面、`Auto` 切换策略、外部/跨进程/异步连接池、bulk-load 查询延迟回退、新数据集/刷新与更大规模压力仍按 `docs/value-ledger.json` 评估。
'''
if old_sec6 in text:
    text = text.replace(old_sec6, new_sec6, 1)

s28_cmd = '''
# 7) S28 Agent CI 独立作业与 RAG 新鲜度加固验证（Windows 或 WSL）
python agent/rag/rag.py check
python agent/tests/test_agent_delivery.py -v
python agent/rag/tests/test_rag.py -v
python .csiv/s28/doc_audit.py
wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s28/verify.sh
'''
marker_cmd = 'wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s27/verify.sh\n```'
if '# 7) S28 Agent CI' not in text:
    assert marker_cmd in text
    text = text.replace(marker_cmd, 'wsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s27/verify.sh\n' + s28_cmd + '```', 1)

marker_ref = '  [s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)、\n  [agent/README.md](../agent/README.md)'
if '[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)' not in text.split('## 8. 参考文档')[1]:
    assert marker_ref in text
    text = text.replace(marker_ref, '  [s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)、\n  [s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)、\n  [agent/README.md](../agent/README.md)', 1)

p.write_text(text, encoding='utf-8')
print('overview patched; size=', len(text))
for token in ['S0–S28', '### 4.30 S28', '13/13', '13 个运行 job', 's28-agent-ci-and-rag-hardening-report.md', '# 7) S28']:
    print(token, token in text)