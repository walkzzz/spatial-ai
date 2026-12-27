from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/复盘报告-S29-AGENT-BENCHMARK-SUMMARY-75afa3ce.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S29 人工复盘结论（S29-AGENT-BENCHMARK-SUMMARY）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S29 人工复盘结论（S29-AGENT-BENCHMARK-SUMMARY）

- **交付结果**：新增纯标准库 `agent/benchmark_summary.py` 与机器可读 `agent/benchmark-summary.json`，从 S14/S15/S25 四份已提交公开基准证据确定性提取 4 个 suite（GeoNames 135,233 / OurAirports 86,611，含 H3/flat/R*Tree/R*TreeBulkLoad/PostGIS 持久化/geography/spheroid/连接池指标与来源 SHA-256）；CLI `build`/`check` 一致/陈旧/缺失/损坏语义明确；MCP 升级 1.3.0 新增第 12 工具 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`（资源条目 17，manifest 10 资源模式）；交付测试 15 项、benchmark 测试 5 项、负向证明 7 类；零 C++ 源码改动，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 2 项 minor（CSIV `sync_publish --mode auto` 返回 `same-version-different-content` 但 `--mode check` 为 `up-to-date` 且 doctor PASS，按规则不重发同号并留证；`doc_audit.py` server token 死分支与报告 `checks=<N>` 占位已清理并复跑）均 strict 关闭；累计 closed=123/123、blocking=false；`issues.json` 本轮 `total=0`。
- **验证**：Windows/WSL benchmark 5/5、交付 15/15、RAG 11/11；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 7/7 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13`；RAG 索引 `sources=52 chunks=1071 vocabulary=20577` 且 `RAG INDEX CHECK OK`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S29_OVERALL=0`。
- **远程 CI**：首绿 run `52111107129`（head `2c8daf5`，attempt 1）**13/13 jobs success**，`agent-delivery` 独立日志含 `RAG INDEX CHECK OK index=agent/rag/index.json sources=52 chunks=1071 vocabulary=20577`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 15 tests`、`Ran 5 tests`、`Ran 11 tests`、`S29 DOC AUDIT OK checks=223 jobs=12 runtime_jobs=13`，`format` 仅 clang-format；第二绿 run 由后续提交触发并回填到 `.csiv/s29/evidence/ci-two-green.json` 与执行报告。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）；`loopValue.rate=0.5447 (closed=123, asseted=67)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：汇总只覆盖已提交的 S14/S15/S25 四份证据日志，不新增数据集、不重跑基准、不改速度判据；`schema_version=1` 为手工版本号，字段升级需同步测试/doc_audit/文档；RAG 仍为离线 BM25；MCP 校验只覆盖协议/工具入参边界，不替代鉴权；日志解析需显式处理证据文件分段边界（rstar 遇 `postgis_dsn=` 即 break），CLI 失败信息与测试契约统一输出流；文档/Agent 资产改动后必须重建 RAG 索引并运行 check。
'''
p.write_text(text + section, encoding='utf-8')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])