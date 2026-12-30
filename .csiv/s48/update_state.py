#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S47 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s48/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S48-MCP-SCHEMA-ANCHOR-LOCAL-REF-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：新增 _ANCHOR_NAME_RE 校验 $anchor 形状（非法报 invalid schema for <label>: $anchor must be a valid anchor name）；新增 _collect_anchor_matches 仅遍历 schema 位置（properties/patternProperties/dependentSchemas/$defs/definitions、allOf/anyOf/oneOf/prefixItems/元组 items、items/additionalItems/additionalProperties/unevaluatedItems/unevaluatedProperties/contains/propertyNames/if/then/else/not），不遍历 const/enum/default/examples 数据值；_resolve_local_ref 支持 # 根、#/... JSON Pointer、#<anchor> 本地锚点，其余报 unsupported schema reference；重复锚点报 duplicate schema anchor: <name>、缺失报 unresolved schema reference: #<name>、循环沿用 ref_stack 报 schema reference cycle: #<name>；锚点目标参与 _collect_evaluated；不实现远程 $ref/$dynamicRef；MCP 1.21.0、manifest 1.22.0/S48、run_doc_audit 切 .csiv/s48/doc_audit.py；交付测试 33、RAG 26、benchmark 5、负向证明 84 类；CI agent-delivery 切 S48 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s48/规格卡.md',
    'task_card': '.csiv/s48/任务卡.md',
    'verification_matrix': '.csiv/s48/验证矩阵.md',
    'base_commit': '1a7e4ec',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S48 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 176/176 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '33/33 OK (S48 MCP schema $anchor and local anchor refs plus existing S47 type union/null and earlier manifest/skills/rules/knowledge/rag freshness/embedding/eval gates/13 tools 18 resources/schema boundary tests)',
        'agent_tests_wsl': '33/33 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=73, chunks=1546, vocabulary=23767',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=73 chunks=1546 vocabulary=23767',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '84/84 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S48 DOC AUDIT OK checks=851 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 33, benchmark 5, RAG 26, S48 doc_audit; format only clang-format',
        'cpp_baseline': 'local Git Bash has no cached ctest binary; remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S48 evidence builds recorded by collect_ci.py)',
        'verify_s48': 'VERIFY_S48_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': total,
        'issues_closed': closed,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 1, 'nit': 0},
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
