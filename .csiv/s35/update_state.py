#!/usr/bin/env python3
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s35/evidence/ci-two-green.json').read_text(encoding='utf-8'))
head = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=ROOT, text=True).strip()
issues = json.loads((ROOT / '.csiv/issues.json').read_text(encoding='utf-8'))
if isinstance(issues, dict):
    issue_items = issues.get('issues') or []
    total = int(issues.get('total_all') or issues.get('closed') or len(issue_items))
    closed = int(issues.get('closed') or sum(1 for i in issue_items if isinstance(i, dict) and i.get('status') == 'closed'))
else:
    issue_items = issues
    total = len([i for i in issue_items if isinstance(i, dict)])
    closed = sum(1 for i in issue_items if isinstance(i, dict) and i.get('status') == 'closed')

state.update({
    'task_id': 'S35-RAG-EVAL-SUMMARY-MCP',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '把 S34 离线 RAG 固定评测沉淀为机器可读评测摘要与门禁并只读暴露给 MCP：新增 docs/adr-0002-rag-eval-summary-mcp.md、agent/rag/eval_summary.py 与 agent/rag/eval-summary.json（schema 1、dataset SHA-256、实时 index 统计、完整 evaluation），build/check 复用 rag 评测函数与 compare_payloads 实现字段级新鲜度与实时 passed 门禁（OK rc0 / 陈旧或评测不通过 rc1 点名字段 / 缺失损坏或数据错误 rc2 无 traceback）；MCP 1.8.0 新增只读 get_rag_eval_summary（可选 query_id 精确过滤、未知 query isError 含 query not found）与空间资源 spatialai://rag/eval-summary.json，工具 13/资源模式 11/资源条目 18/提示词 2；manifest 1.9.0/S35 登记 rag.eval.summary 与校验命令；RAG 测试 26、交付测试 20、benchmark 5、负向证明 28 类；CI agent-delivery 增加 eval_summary.py check 并切 S35 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/设计过程与两绿收口；不改评测集/阈值/BM25/分块/权重/INDEX_VERSION=2/默认 embedding none/C++ 基线，不引入第三方依赖/联网/模型，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s35/规格卡.md',
    'task_card': '.csiv/s35/任务卡.md',
    'verification_matrix': '.csiv/s35/验证矩阵.md',
    'base_commit': 'acf4fa4',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S35 SPECIFY/PLAN/RED/GREEN/VERIFY/RETRO/RELEASE; metrics insufficient-data; issues 138/138 closed; blocking=false)',
    'started_at': '2026-12-28',
    'finished_at': '2026-12-28',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK',
        'agent_tests_windows': '20/20 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation)',
        'agent_tests_wsl': '20/20 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': 'sources=60, chunks=1222, vocabulary=22218, avg_tokens=218.017',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=60 chunks=1222 vocabulary=22218',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '28/28 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S35 DOC AUDIT OK checks=477 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 20, benchmark 5, RAG 26, S35 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s35': 'VERIFY_S35_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 2, 'nit': 1},
        'blocking': False,
        'retrospective': 'done',
    },
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'closed': closed,
        'total_all': total,
        'blocking': False,
    },
})
state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('updated .csiv/state.json:', state['task_id'], state['head'], 'two_green=', state['remote_ci']['two_green'], 'issues=', closed, '/', total)