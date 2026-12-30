#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S42 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s42/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S42-MCP-SCHEMA-PREFIX-ITEMS-AND-PATTERN-REQUIRED-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：数组 prefixItems（仅数组值生效，必须为非空 schema 对象列表，否则报 invalid schema for <label>: prefixItems must be a non-empty list of schema objects / prefixItems must contain schema objects；按位置校验前 N 个元素为 <label>[i]，首错返回；与 schema 对象 items 组合时 items 仅校验 prefixItems 之后的额外元素，与元组 items 同时声明报 prefixItems cannot be combined with tuple items，无 items 时额外元素放行；子 schema 结构/引用错误透传）；对象 patternRequired（仅对象值生效，必须为非空 regex 字符串列表，否则报 patternRequired must be a non-empty list of regex strings / patternRequired values must be regex strings / patternRequired pattern must be a valid regex；按声明顺序要求每个模式至少一个键满足 re.search，缺失报 <label> must contain a property matching pattern: <pattern>；既有逐键校验优先，结构畸形先于值错误，非对象忽略）；不实现远程 $ref、unevaluatedItems/unevaluatedProperties、$dynamicRef；MCP 1.15.0、run_doc_audit 切 .csiv/s42/doc_audit.py、manifest 1.16.0/S42；交付测试 27、RAG 26、benchmark 5、负向证明 60 类；CI agent-delivery 切 S42 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s42/规格卡.md',
    'task_card': '.csiv/s42/任务卡.md',
    'verification_matrix': '.csiv/s42/验证矩阵.md',
    'base_commit': '41f2ac8',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S42 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 161/161 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '27/27 OK (S42 MCP prefixItems/patternRequired plus manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation/oneOf and array validation/not and conditional validation/tuple items and patternProperties/additionalItems and additionalProperties/dependentRequired and propertyNames and contains validation/dependentSchemas and minContains and maxContains validation/prefixItems and patternRequired validation)',
        'agent_tests_wsl': '27/27 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=67, chunks=1395, vocabulary=23096',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=67 chunks=1395 vocabulary=23096',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '60/60 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S42 DOC AUDIT OK checks=568 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 27, benchmark 5, RAG 26, S42 doc_audit; format only clang-format',
        'cpp_baseline': 'local WSL unavailable (wsl.exe -l -v rc=-1); remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S42 evidence builds recorded by collect_ci.py)',
        'verify_s42': 'VERIFY_S42_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 3, 'nit': 1},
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