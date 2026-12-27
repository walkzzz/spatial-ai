from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/复盘报告-S27-AGENT-TOOLS-AND-NEGATIVE-GATES-f297720c.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S27 人工复盘结论（S27-AGENT-TOOLS-AND-NEGATIVE-GATES）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S27 人工复盘结论（S27-AGENT-TOOLS-AND-NEGATIVE-GATES）

- **交付结果**：在 S26 Agent 包上新增只读 MCP 工具 `get_value_ledger`（支持 seam 精确过滤与未知 seam 报错）与 `run_doc_audit`（固定执行 `.csiv/s27/doc_audit.py`），新增 `spatialai://knowledge/manifest.json`、`spatialai://rules/README.md`、`spatialai://rules/rules.json`、`spatialai://ledger/value-ledger.json` 结构化 Resources；交付测试 6→11 项（含 4 项临时副本负向突变）；manifest/README/KB/Skill/AGENTS/Cursor 同步；CI `format` 作业追加 S27 doc audit；零 C++ 源码改动，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 3 项 minor（CSIV 自动升级嵌套 namespace 路径、`validate_rules` 负向诊断未点名 R12、首次 CI run Ceres 作业依赖安装停滞经取消重跑解决）全部 strict 关闭；累计 closed=119/119、blocking=false。
- **验证**：Windows/WSL 交付 11/11、RAG 9/9；RAG 索引 `sources=50 chunks=1030 vocabulary=20065`；`S27 DOC AUDIT OK`；负向证明 `NEGATIVE_PROOF_OVERALL=0`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` rc=0。
- **远程 CI**：run `52092962400`（head `987990a`，attempt 2）与 `52095044198`（head `2a5b2bb`，attempt 1）均 12/12 jobs success；format 作业含 RAG build、交付 11/11、RAG 9/9、`S27 DOC AUDIT OK`。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）；`loopValue.rate=0.5294 (closed=119, asseted=63)`；`自我迭代.py` 仅生成 34 条提案，未 `--apply`。
- **限制与教训**：`get_value_ledger` 只读不改台账，`run_doc_audit` 仅执行固定脚本并截取输出尾部；RAG 仍为离线 BM25；文档/Agent 资产改动后必须重建 `agent/rag/index.json`，否则 CI freshness 门禁失败；CI runner 依赖安装偶发停滞时保留证据并重跑，不跳过矩阵。
'''
p.write_text(text + section, encoding='utf-8')
print('tail ok:', p.read_text(encoding='utf-8').splitlines()[-6:][0][:60])
print('contains backticks:', '`agent/`' in p.read_text(encoding='utf-8'))
print('written:', p)