#!/usr/bin/env python3
import subprocess
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
issues = [
    ('minor', 'SPECIFY',
     'S34 RAG 评测基线探针语料未含新增 ADR/报告，入库后 MRR/nDCG 略降',
     'project',
     '立项探针 .csiv/s34/probe_eval.py 在新增 docs/adr-0001-rag-retrieval-eval-gate.md 与 S34 报告/overview 前测得 mrr≈0.6278/ndcg≈0.7201；文档入库后 python agent/rag/rag.py eval 实测 RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143（chunk 排名 rag_index_payload 3→4）。已在 ADR/规格卡/验证矩阵同时记录立项探针与最终语料两口径，阈值 0.90/0.55/0.65 保持不变且仍有裕量，未放宽阈值掩盖退化。'),
    ('minor', 'VERIFY',
     'S34 负向证明 rag_embedding_config_drift 因新增 ADR 后索引陈旧失败',
     'project',
     '新增 docs/adr-0001-rag-retrieval-eval-gate.md 后未重建 agent/rag/index.json，运行 python .csiv/s34/negative_proof.py 时第 9 类 rag_embedding_config_drift 因 chunks: length 1164 != 1157 等差异耗尽 max_diffs=50，未列出 config.embedding.enabled/backend 而 FAIL；先执行 python agent/rag/rag.py build 重建索引到 sources=58 chunks=1190 vocabulary=21914，再复跑 negative_proof.py 得 24/24 PASS NEGATIVE_PROOF_OVERALL=0。'),
    ('nit', 'VERIFY',
     'S34 doc_audit 首轮 16 项 token 未对齐（错误文案跨行/简称/测试名缺失）',
     'project',
     '首跑 python .csiv/s34/doc_audit.py 报 16 errors：rag.py 中 expected_source 错误文案跨 f-string 换行导致连续 token 断言失败、RAG EVAL OK/FAIL/RAG ERROR 带引号断言不匹配；ADR/报告未写 Recall@k/MRR@k/nDCG@k 简称与 3 个测试名；README 缺 RAG EVAL 文案、agent README 缺 1.8.0。修正审计断言为实际拆分 token 并同步 ADR/报告/README/agent README 后复跑输出 S34 DOC AUDIT OK checks=404 jobs=12 runtime_jobs=13。'),
]
for sev, stage, summary, target, detail in issues:
    detail_file = ROOT / '.csiv/s34/evidence' / f'issue-{sev}-{stage}-detail.txt'
    detail_file.write_text(detail, encoding='utf-8')
    proc = subprocess.run(
        ['python3', str(SKILL), str(ROOT), sev, stage, summary, target, str(detail_file)],
        cwd=str(ROOT), text=True, capture_output=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('recorded 3 S34 issues')