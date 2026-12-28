#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s34/evidence/ci-two-green.json').read_text(encoding='utf-8'))
head = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, text=True).strip()

state.update({
    'task_id': 'S34-RAG-RETRIEVAL-EVAL-GATE',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '为离线 RAG 落地可复现检索质量评测与门禁：新增 ADR-0001 固化「唯一权威 expected_source 命中、k=5、Recall@k/MRR@k/nDCG@k、阈值 0.90/0.55/0.65」；新增固定评测集 agent/rag/eval_queries.json（12 条查询）与 rag.py 的 EVAL_VERSION=1、load_eval_dataset 严格校验、evaluate_retrieval 指标聚合及 eval CLI（通过 rc0/阈值失败 rc1/数据集错误 rc2 无 traceback）；RAG 测试 20→23 项、负向证明 21→24 类，交付测试 19 项、benchmark 测试 5 项保持；manifest 升 1.8.0/S34 并登记 rag.eval，MCP server_version 保持 1.7.0 且 run_doc_audit 切 .csiv/s34/doc_audit.py；CI agent-delivery 增加 rag.py eval 并切 S34 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills 与 RAG 索引同步，完成 CSIV 问题/复盘/度量/设计过程与两绿收口；不改 BM25/分块/权重/INDEX_VERSION=2/默认 embedding none 与 C++ 基线，不引入第三方依赖/联网/模型，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s34/规格卡.md',
    'task_card': '.csiv/s34/任务卡.md',
    'verification_matrix': '.csiv/s34/验证矩阵.md',
    'base_commit': '7d854aa',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S34 SPECIFY/PLAN/RED/GREEN/VERIFY/RETRO/RELEASE and VERIFY addendum; metrics insufficient-data; issues 135/135 closed; blocking=false)',
    'started_at': '2026-12-28',
    'finished_at': '2026-12-28',
    'verify': {
        'rag_tests_windows': '23/23 OK',
        'rag_tests_wsl': '23/23 OK',
        'agent_tests_windows': '19/19 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/mcp 12 tools 17 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation)',
        'agent_tests_wsl': '19/19 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': 'sources=58, chunks=1190, vocabulary=21914, avg_tokens=217.608',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=58 chunks=1190 vocabulary=21914',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '24/24 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S34 DOC AUDIT OK checks=404 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, embedding-info, benchmark check, delivery 19, benchmark 5, RAG 23, S34 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s34': 'VERIFY_S34_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': 135,
        'issues_closed': 135,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 2, 'nit': 1},
        'blocking': False,
        'retrospective': 'done',
    },
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'closed': 135,
        'total_all': 135,
        'blocking': False,
    },
})
state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('updated .csiv/state.json:', state['task_id'], state['head'], 'two_green=', state['remote_ci']['two_green'])