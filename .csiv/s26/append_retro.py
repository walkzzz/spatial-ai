from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/复盘报告-S26-AGENT-INTELLIGENCE-DELIVERY-f7f74a7a.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S26 人工复盘结论（S26-AGENT-INTELLIGENCE-DELIVERY）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S26 人工复盘结论（S26-AGENT-INTELLIGENCE-DELIVERY）

- **交付结果**：`agent/` 下交付零第三方 Python 依赖的 MCP stdio 服务（8 tools/resources/prompts）、3 个 Skills、离线 BM25 RAG + 预构建 `index.json`、R1–R12 Rules（根 `AGENTS.md` + Cursor 入口）与 6 篇结构化知识库；CI `format` 作业追加 Agent delivery/RAG 测试步骤（11 个 job 定义、matrix 展开 12 个运行 job 不变）；零 C++ 源码改动，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮记录并 `--strict` 关闭 4 项 minor（知识库 GIS 头文件名与模块实际头文件不一致、MCP 单测错误断言 `spatial_index.hpp`、`doc_audit.py` 硬编码 WSL 路径、CI 作业计数把 matrix 展开数当 YAML 定义数）；累计 closed=116/116，blocking=false。
- **验证**：Windows/WSL 交付测试 6/6 + RAG 测试 9/9；`rag.py build` 刷新索引 `sources=49 chunks=1011 vocabulary=19764`；`S26 DOC AUDIT OK`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 退出 0。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）；`loopValue.rate=0.5172 (closed=116, asseted=60)`；`自我迭代.py` 仅生成提案（34 条），未 `--apply`。
- **限制与教训**：RAG 是确定性 BM25 关键词检索而非语义向量检索；文档/知识库变更后必须重建索引，否则 CI freshness 门禁失败；知识库引用模块头文件前必须与 `modules/*/include` 实际目录核对，不能凭印象写路径。
'''
p.write_text(text + section, encoding='utf-8')
print('tail ok:', p.read_text(encoding='utf-8').splitlines()[-6:][0][:60])
print('contains backticks:', '`agent/`' in p.read_text(encoding='utf-8'))