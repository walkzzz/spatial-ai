from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/复盘报告-S28-AGENT-CI-AND-RAG-HARDENING-e5f48e50.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S28 人工复盘结论（S28-AGENT-CI-AND-RAG-HARDENING）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S28 人工复盘结论（S28-AGENT-CI-AND-RAG-HARDENING）

- **交付结果**：新增独立 `agent-delivery` CI 作业（12 个 job 定义 / matrix 展开 13 个运行 job，`format` 仅保留 clang-format）；RAG 新增 `check` 子命令与 `compare_payloads`/`check_saved_index` 逐字段比较；MCP 升级 1.2.0 新增只读 `check_rag_index`、`spatialai://agent/manifest.json`/`agent/README.md`/`rag/config.json` Resources，并对非对象 `params`/`arguments`、非法 `uri`/资源/提示词返回 `-32602`；交付测试 14 项、RAG 测试 11 项（含 RAG 陈旧/缺失与 MCP 非法参数负向）；零 C++ 源码改动，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 2 项 minor（CSIV 1.48.0 残留运行时文件导致 `same-version-different-content` 经移走并核验恢复；`doc_audit` 初跑 3 项 token 与实现/文档字面漂移经修正并复跑）均 strict 关闭；累计 closed=121/121、blocking=false；`issues.json` 本轮 `total=0`。
- **验证**：Windows/WSL 交付 14/14、RAG 11/11；RAG 索引 `sources=51 chunks=1050 vocabulary=20359`；`RAG INDEX CHECK OK`；`S28 DOC AUDIT OK checks=87 jobs=12 runtime_jobs=13`；负向证明 6/6 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` rc=0。
- **远程 CI**：首绿 run `52106175566`（head `b18b918`，attempt 1）**13/13 jobs success**，`agent-delivery` 独立日志含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`，`format` 仅 clang-format；第二绿 run 由后续提交触发并回填到 `.csiv/s28/evidence/ci-two-green.json` 与执行报告。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）；`loopValue.rate=0.5372 (closed=121, asseted=65)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：`check_rag_index` 每次实时重建离线 BM25 索引（当前规模约十余秒），只读不写；RAG 仍是离线 BM25 无 embedding；MCP 参数校验只覆盖协议/工具入参边界，不替代鉴权；文档/Agent 资产改动后必须重建 `agent/rag/index.json` 并运行 `rag.py check`；大段中文文档替换遇 `Native execution failed` 时改用可复跑的 Python 补丁脚本并做 token 审计。
'''
p.write_text(text + section, encoding='utf-8')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])