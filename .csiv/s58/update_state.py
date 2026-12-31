#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S58 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s58/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S58-MCP-SCHEMA-COMBINATOR-KEYWORD-SHAPE-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：组合器关键字 allOf/anyOf/oneOf/not/if/then/else 形状校验 schema-wide（allOf 必须为列表（空列表合法）且元素为 schema 对象；anyOf/oneOf 必须为非空列表且元素为 schema 对象；not/if/then/else 必须为 schema 对象），位于对象结构关键字之后、allOf 执行之前，固定顺序 allOf→anyOf→oneOf→not→if→then→else；错误文案 invalid schema for <label>: allOf must be a list、allOf values must be schema objects、anyOf must be a non-empty list、anyOf values must be schema objects、oneOf must be a non-empty list、oneOf values must be schema objects、not must be a schema object、if must be a schema object、then must be a schema object、else must be a schema object；既有组合器/条件值约束、schema 错误透传与整体错误优先级不变；MCP 1.31.0、manifest 1.32.0/S58、run_doc_audit 切 .csiv/s58/doc_audit.py；交付测试 43、RAG 26、benchmark 5、负向证明 126 类；CI agent-delivery 切 S58 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s58/规格卡.md',
    'task_card': '.csiv/s58/任务卡.md',
    'verification_matrix': '.csiv/s58/验证矩阵.md',
    'base_commit': '74d2456',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S58 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE; metrics insufficient-data; issues 184/184 closed; blocking=false)',
    'started_at': '2026-12-31',
    'finished_at': '2026-12-31',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '43/43 OK (S58 MCP schema combinator keyword schema-wide validation plus existing S57 object structure, S56 array structure, S52 object properties/required shape, S55 numeric keyword shape and earlier manifest/skills/rules/knowledge/rag freshness/embedding/eval gates/13 tools 18 resources/schema boundary tests)',
        'agent_tests_wsl': '43/43 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=83, chunks=1727, vocabulary=24184',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=83 chunks=1727 vocabulary=24184',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '126/126 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S58 DOC AUDIT OK checks=1132 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 43, benchmark 5, RAG 26, S58 doc_audit; format only clang-format',
        'cpp_baseline': 'local Git Bash has no cached ctest binary; remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S49 evidence builds recorded by collect_ci.py)',
        'verify_s58': 'VERIFY_S58_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 0, 'nit': 0},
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
