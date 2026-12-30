#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S40 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s40/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S40-MCP-SCHEMA-DEPENDENT-REQUIRED-PROPERTY-NAMES-CONTAINS-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：对象 dependentRequired 必须为对象且值为字符串列表（触发键存在时按排序顺序检查依赖，缺失报 missing dependent required argument: <dep>，空列表合法，畸形报 invalid schema for <label>: dependentRequired must be an object / dependentRequired values must be lists of strings；仅含该关键字对对象值生效，非对象忽略）；对象 propertyNames 必须为 schema 对象（逐键按字符串值校验，错误标签 property name \'<key>\'，子 schema 结构/引用错误透传；仅含该关键字对对象值生效，非对象忽略）；数组 contains 必须为 schema 对象（至少一元素匹配否则报 <label> must contain at least one matching item，空数组失败，子 schema 结构/引用错误透传；仅含该关键字对数组值生效，非数组忽略）；不实现远程 $ref、minContains/maxContains、dependentSchemas；MCP 1.13.0、run_doc_audit 切 .csiv/s40/doc_audit.py、manifest 1.14.0/S40；交付测试 25、RAG 26、benchmark 5、负向证明 50 类；CI agent-delivery 切 S40 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s40/规格卡.md',
    'task_card': '.csiv/s40/任务卡.md',
    'verification_matrix': '.csiv/s40/验证矩阵.md',
    'base_commit': '16c4c65',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S40 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 153/153 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '25/25 OK (S40 MCP dependentRequired/propertyNames/contains plus manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation/oneOf and array validation/not and conditional validation/tuple items and patternProperties/additionalItems and additionalProperties/dependentRequired and propertyNames and contains validation)',
        'agent_tests_wsl': '25/25 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=65, chunks=1344, vocabulary=22908',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=65 chunks=1344 vocabulary=22908',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '50/50 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S40 DOC AUDIT OK checks=538 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 25, benchmark 5, RAG 26, S40 doc_audit; format only clang-format',
        'cpp_baseline': 'local WSL unavailable (wsl.exe -l -v rc=-1); remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S40 evidence ci-run-52658692438-build-*.txt, ci-run-52659043874-build-*.txt)',
        'verify_s40': 'VERIFY_S40_OVERALL=0',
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