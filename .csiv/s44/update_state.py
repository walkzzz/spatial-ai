#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S44 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s44/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S44-MCP-SCHEMA-NUMERIC-CONSTRAINTS-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器数值分支：minimum/maximum 增加有限数值形状校验（排除 bool/NaN/Inf，畸形报 invalid schema for <label>: minimum must be a number / maximum must be a number）；新增 exclusiveMinimum/exclusiveMaximum（必须有限数值且排除 bool，畸形报 exclusiveMinimum must be a number / exclusiveMaximum must be a number；value <= exclusiveMinimum 报 <label> must be > X，value >= exclusiveMaximum 报 <label> must be < X）与 multipleOf（必须有限数值、排除 bool 且 >0，畸形报 invalid schema for <label>: multipleOf must be a positive number；用 quotient=value/multipleOf 与 math.isclose(quotient, round(quotient), rel_tol=1e-9, abs_tol=1e-9) 判定，0 与负整倍数放行，超大整数除法溢出回落整数取模，违约报 <label> must be a multiple of X）；五个关键字仅对 JSON 数值值（int/float 且排除 bool）生效，非数值值忽略全部数值关键字及畸形值；数值值先按 minimum→maximum→exclusiveMinimum→exclusiveMaximum→multipleOf 校验五个形状再做值校验并返回首错，type 错误先于数值关键字，不新增跨关键字 min>max schema 错误，子 schema 错误透传；不实现 const、远程 $ref、unevaluatedItems/unevaluatedProperties、$dynamicRef；MCP 1.17.0、run_doc_audit 切 .csiv/s44/doc_audit.py、manifest 1.18.0/S44；交付测试 29、RAG 26、benchmark 5、负向证明 68 类；CI agent-delivery 切 S44 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s44/规格卡.md',
    'task_card': '.csiv/s44/任务卡.md',
    'verification_matrix': '.csiv/s44/验证矩阵.md',
    'base_commit': '2912080',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S44 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO; metrics insufficient-data; issues 167/167 closed; blocking=false)',
    'started_at': '2026-12-30',
    'finished_at': '2026-12-30',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '29/29 OK (S44 MCP schema numeric constraints exclusiveMinimum/exclusiveMaximum/multipleOf and minimum/maximum shape hardening plus manifest/skills/rules/knowledge/rag freshness/rag embedding default/rag eval gate/rag eval summary/mcp 13 tools 18 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation/oneOf and array validation/not and conditional validation/tuple items and patternProperties/additionalItems and additionalProperties/dependentRequired and propertyNames and contains validation/dependentSchemas and minContains and maxContains validation/prefixItems and patternRequired validation/minProperties and maxProperties validation/numeric constraints validation)',
        'agent_tests_wsl': '29/29 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=69, chunks=1449, vocabulary=23252',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=69 chunks=1449 vocabulary=23252',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5972 ndcg_at_k=0.6769',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '68/68 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S44 DOC AUDIT OK checks=668 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 29, benchmark 5, RAG 26, S44 doc_audit; format only clang-format',
        'cpp_baseline': 'local Git Bash has no cached ctest binary; remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S44 evidence builds recorded by collect_ci.py)',
        'verify_s44': 'VERIFY_S44_OVERALL=0',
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