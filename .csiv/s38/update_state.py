#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S38 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s38/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S38-MCP-SCHEMA-TUPLE-ITEMS-PATTERN-PROPERTIES-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：数组 items 支持元组形式（非空 list 且每项为 schema 对象，按位置校验并允许额外元素）；对象 patternProperties 须为对象、键为合法正则、值为 schema 对象，匹配键在 properties 校验后按声明顺序叠加校验且不判未知；新增对应错误文案并保留子 schema 结构/引用错误透传；MCP 1.11.0、run_doc_audit 切 .csiv/s38/doc_audit.py、manifest 1.12.0/S38；交付测试 23、RAG 26、benchmark 5、负向证明 40 类；CI agent-delivery 切 S38 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s38/规格卡.md',
    'task_card': '.csiv/s38/任务卡.md',
    'verification_matrix': '.csiv/s38/验证矩阵.md',
    'base_commit': 'b8f2983',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S38 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 146/146 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK',
        'agent_tests_windows': '23/23 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation/oneOf and array validation/not and conditional validation/tuple items and patternProperties validation)',
        'agent_tests_wsl': '23/23 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': 'sources=63, chunks=1290, vocabulary=22650',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=63 chunks=1290 vocabulary=22650',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '40/40 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S38 DOC AUDIT OK checks=480 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 23, benchmark 5, RAG 26, S38 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s38': 'VERIFY_S38_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 1, 'nit': 2},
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