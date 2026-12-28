from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / '.csiv/复盘报告-S34-RAG-RETRIEVAL-EVAL-GATE-8ca07cb8.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S34 人工复盘结论（S34-RAG-RETRIEVAL-EVAL-GATE）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S34 人工复盘结论（S34-RAG-RETRIEVAL-EVAL-GATE）

- **交付结果**：离线 RAG 检索质量评测与门禁落地：新增 ADR-0001 与固定评测集 `agent/rag/eval_queries.json`（12 条、k=5、唯一权威来源，阈值 recall=0.90/MRR=0.55/nDCG=0.65）；`rag.py` 增加 `EVAL_VERSION=1`、`load_eval_dataset` 严格校验、`evaluate_retrieval`（Recall@k/MRR@k/nDCG@k）与 `eval` CLI（`RAG EVAL OK` rc0 / `RAG EVAL FAIL` rc1 / `RAG ERROR` rc2）；默认 BM25 基线 `recall_at_k=1.0000`、`mrr_at_k=0.6208`、`ndcg_at_k=0.7143`；不改变 BM25/分块/权重/`INDEX_VERSION=2`/默认嵌入 none/MCP 工具面与 C++ 基线。
- **测试与门禁**：RAG 测试 20→23 项、交付测试 19 项、benchmark 测试 5 项保持；负向证明 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）均点名失败 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval` 与 `validation.rag_eval`，MCP `server_version` 保持 1.7.0、`run_doc_audit` 切 `.csiv/s34/doc_audit.py`；CI `agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）。
- **问题闭环**：本轮 3 项（2 minor、1 nit：立项探针基线未含新增 ADR/报告导致最终语料 MRR/nDCG 略降；新增 ADR 后索引陈旧致 `rag_embedding_config_drift` 负向证明被 max_diffs 截断失败；doc_audit 首轮 16 项 token 未对齐）均 strict 关闭；累计 closed=135/135、blocking=false。
- **验证**：Windows/WSL RAG 23/23、交付 19/19、benchmark 5/5；`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 24/24 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S34 DOC AUDIT OK checks=404 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=58 chunks=1190 vocabulary=21914`；`embedding-info` 默认 `enabled=false active=false backend=none`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S34_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s34/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s34/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`，`loopValue.rate=0.5852 (closed=135, asseted=79)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：阈值只对默认 BM25 基线承诺，启用嵌入后端或升级索引格式需另立 ADR；评测集结构校验不接受仓库外路径或非 `.md` 来源；新增被索引文档后必须 `rag.py build` 再跑 `check/eval/负向/交付测试`；审计 token 必须能在事实源中连续匹配，文档需同步简称与测试名；文档语料变化会改变 chunk 排名，基线数字必须基于最终语料复测并如实记录两口径。
'''
p.write_text(text + section, encoding='utf-8', newline='\n')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])