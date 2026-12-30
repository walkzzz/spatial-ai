#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S46 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s46/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S46-MCP-SCHEMA-UNEVALUATED-PROPERTIES-ITEMS',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：新增 _collect_evaluated 收集已求值对象属性键与数组下标注记（$ref、allOf、成功匹配的 anyOf/oneOf、if/then/else、触发 dependentSchemas、properties、patternProperties、显式 additionalProperties/unevaluatedProperties、prefixItems、items、additionalItems、contains 匹配下标、显式 unevaluatedItems）；实现对象 unevaluatedProperties 与数组 unevaluatedItems（仅对象/数组值生效，必须为布尔或 schema 对象，畸形分别报 invalid schema for <label>: unevaluatedProperties must be a boolean or schema object / unevaluatedItems must be a boolean or schema object）；剩余对象键按排序，schema 按 <key> 校验，false 报 unknown argument: <key>，true 放行；剩余数组下标按顺序，schema 按 <label>[i] 校验，false 报 <label> must not contain unevaluated items，true 放行；type 先于形状，既有对象/数组错误先于 unevaluated 值错误，unevaluatedProperties 在既有对象键校验之后、unevaluatedItems 在 uniqueItems 之后，const/enum 仍在其后；不实现远程 $ref 与 $dynamicRef；MCP 1.19.0、run_doc_audit 切 .csiv/s46/doc_audit.py、manifest 1.20.0/S46；交付测试 31、RAG 26、benchmark 5、负向证明 76 类；CI agent-delivery 切 S46 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s46/规格卡.md',
    'task_card': '.csiv/s46/任务卡.md',
    'verification_matrix': '.csiv/s46/验证矩阵.md',
    'base_commit': '2b59982',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S46 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 173/173 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '31/31 OK (S45 MCP schema const/enum plus S46 unevaluatedProperties/unevaluatedItems and existing manifest/skills/rules/knowledge/rag freshness/embedding/eval gates/13 tools 18 resources/schema boundary tests)',
        'agent_tests_wsl': '31/31 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=71, chunks=1501, vocabulary=23526',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=71 chunks=1501 vocabulary=23526',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '76/76 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S46 DOC AUDIT OK checks=736 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 31, benchmark 5, RAG 26, S46 doc_audit; format only clang-format',
        'cpp_baseline': 'local Git Bash has no cached ctest binary; remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S46 evidence builds recorded by collect_ci.py)',
        'verify_s46': 'VERIFY_S46_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 3, 'nit': 0},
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