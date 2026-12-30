#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S41 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s41/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S41-MCP-SCHEMA-DEPENDENT-SCHEMAS-MIN-MAX-CONTAINS-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：对象 dependentSchemas（值必须为对象且值为 schema 对象，否则报 invalid schema for <label>: dependentSchemas must be an object / dependentSchemas values must be schema objects；对象值存在触发键时按排序顺序对整个对象递归执行对应子 schema，错误标签保持原 <label>，首错返回，子 schema 结构/引用错误透传；仅含该关键字对对象值生效，非对象忽略）；数组 contains 计数边界 minContains/maxContains（仅在 schema 含 contains 时对数组值生效，必须为非负整数且排除布尔，否则 minContains must be a non-negative integer / maxContains must be a non-negative integer；两者同时且 min>max 报 minContains must not exceed maxContains；默认 min=1，min==1 保持 <label> must contain at least one matching item，min>1 报 <label> must contain at least {min} matching items，超过 max 报 <label> must contain at most {max} matching items；minContains=0 允许空数组/零匹配，无 contains 忽略畸形值，子 schema 错误透传）；不实现远程 $ref、prefixItems/unevaluatedItems/unevaluatedProperties、patternRequired；MCP 1.14.0、run_doc_audit 切 .csiv/s41/doc_audit.py、manifest 1.15.0/S41；交付测试 26、RAG 26、benchmark 5、负向证明 56 类；CI agent-delivery 切 S41 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s41/规格卡.md',
    'task_card': '.csiv/s41/任务卡.md',
    'verification_matrix': '.csiv/s41/验证矩阵.md',
    'base_commit': '39ac8a8',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S41 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 157/157 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '26/26 OK (S41 MCP dependentSchemas/minContains/maxContains plus manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation/oneOf and array validation/not and conditional validation/tuple items and patternProperties/additionalItems and additionalProperties/dependentRequired and propertyNames and contains validation/dependentSchemas and minContains and maxContains validation)',
        'agent_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=66, chunks=1369, vocabulary=23004',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=66 chunks=1369 vocabulary=23004',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '56/56 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S41 DOC AUDIT OK checks=558 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 26, benchmark 5, RAG 26, S41 doc_audit; format only clang-format',
        'cpp_baseline': 'local WSL unavailable (wsl.exe -l -v rc=-1); remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S41 evidence builds recorded by collect_ci.py)',
        'verify_s41': 'VERIFY_S41_OVERALL=0',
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