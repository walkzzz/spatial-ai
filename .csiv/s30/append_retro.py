from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
p = ROOT / '.csiv/复盘报告-S30-AGENT-RAG-EMBEDDING-PLUGIN-1ab5de2d.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S30 人工复盘结论（S30-AGENT-RAG-EMBEDDING-PLUGIN）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S30 人工复盘结论（S30-AGENT-RAG-EMBEDDING-PLUGIN）

- **交付结果**：为离线 RAG 增加可选嵌入后端插件接缝（`agent/rag/embeddings/`：`none` 默认 + 确定性 `hashed_ngram` 特征哈希），`config.json` 新增默认关闭的 `embedding` 块，`INDEX_VERSION=2`，启用时混合打分 `bm25 + weight * cosine * 10 * chunk.weight` 且纯嵌入候选需达 `min_similarity`，默认关闭时 BM25 排序/分数与 S29 逐项一致；新增 `embedding-info` CLI、配置校验与逐字段漂移门禁、MCP 1.4.0、manifest 元数据、RAG 18 项/交付 16 项测试、9 类负向证明、CI 与文档；不引入第三方包/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 2 项 minor（`doc_audit.py` 必检 RAG 测试路径笔误导致首次审计 8 error 且交付 1 项失败；`negative_proof.py` 动态加载 `rag.py` 未先写入 `sys.modules` 导致 Python 3.12 dataclass 报错）均 strict 关闭；累计 closed=125/125、blocking=false，`issues.json` 本轮 `total=0`。
- **验证**：Windows/WSL RAG 18/18、交付 16/16、benchmark 5/5；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 9/9 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S30 DOC AUDIT OK checks=277 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=53`；`embedding-info` 默认 `enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S30_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s30/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s30/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`；`loopValue.rate=0.552 (closed=125, asseted=69)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：`hashed_ngram` 是词面子特征哈希嵌入，不宣称学习型语义模型；默认保持离线纯 BM25，真实向量后端需另立 ADR（依赖/索引格式/延迟基准）；文档本身被 RAG 索引，修改文档后必须重建索引并复跑 `check`/`doc_audit`/交付测试；Python 3.12 `dataclass` 动态加载需先注册 `sys.modules`；审计路径必须与真实测试位置一致并保留用例级 token 门禁。
'''
p.write_text(text + section, encoding='utf-8')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])