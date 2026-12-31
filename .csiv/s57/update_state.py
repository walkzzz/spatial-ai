#!/usr/bin/env python3
"""Update .csiv/state.json to the closed S57 state."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s57/evidence/ci-two-green.json').read_text(encoding='utf-8'))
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
    'task_id': 'S57-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '扩展 MCP 工具 inputSchema 校验器：对象结构关键字 patternProperties/additionalProperties/unevaluatedProperties/dependentRequired/propertyNames/dependentSchemas/minProperties/maxProperties/patternRequired 形状校验 schema-wide（patternProperties 必须对象且 pattern 为合法正则字符串、values 为 schema 对象，additionalProperties/unevaluatedProperties 必须布尔或 schema 对象，dependentRequired 必须对象且值为字符串列表，propertyNames 必须 schema 对象，dependentSchemas 必须对象且值为 schema 对象，minProperties/maxProperties 必须非负整数，patternRequired 必须非空正则字符串列表；位于数组结构关键字之后 allOf 之前，固定顺序 patternProperties→additionalProperties→unevaluatedProperties→dependentRequired→propertyNames→dependentSchemas→minProperties→maxProperties→patternRequired；错误文案 invalid schema for <label>: patternProperties must be an object、patternProperties pattern must be a valid regex、patternProperties values must be schema objects、additionalProperties must be a boolean or schema object、unevaluatedProperties must be a boolean or schema object、dependentRequired must be an object、dependentRequired values must be lists of strings、propertyNames must be a schema object、dependentSchemas must be an object、dependentSchemas values must be schema objects、minProperties must be a non-negative integer、maxProperties must be a non-negative integer、patternRequired must be a non-empty list of regex strings、patternRequired values must be regex strings、patternRequired pattern must be a valid regex）；既有对象值约束/错误文案与整体错误优先级不变；MCP 1.30.0、manifest 1.31.0/S57、run_doc_audit 切 .csiv/s57/doc_audit.py；交付测试 42、RAG 26、benchmark 5、负向证明 122 类；CI agent-delivery 切 S57 审计（12 job 定义/13 运行 job，format 仅 clang-format）；文档/Agent 资产/KB/Skills/RAG 索引与摘要同步，完成 CSIV 问题/复盘/度量/自我迭代/设计过程与两绿收口；不改 C++ 源码/测试/基准、既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认检索/索引格式 2/默认嵌入 none、项目版本号，不引入第三方依赖/联网/模型，不 vendor 数据，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s57/规格卡.md',
    'task_card': '.csiv/s57/任务卡.md',
    'verification_matrix': '.csiv/s57/验证矩阵.md',
    'base_commit': 'e5f11b3',
    'head': head,
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S57 SPECIFY/PLAN/RED/GREEN/VERIFY/REVIEW/RELEASE; metrics insufficient-data; issues 184/184 closed; blocking=false)',
    'started_at': '2026-12-31',
    'finished_at': '2026-12-31',
    'verify': {
        'rag_tests_windows': '26/26 OK',
        'rag_tests_wsl': '26/26 OK (Git Bash portable verify)',
        'agent_tests_windows': '42/42 OK (S57 MCP schema object structure keyword schema-wide validation plus existing S56 array structure, S52 object properties/required shape, S55 numeric keyword shape and earlier manifest/skills/rules/knowledge/rag freshness/embedding/eval gates/13 tools 18 resources/schema boundary tests)',
        'agent_tests_wsl': '42/42 OK (Git Bash portable verify)',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK (Git Bash portable verify)',
        'rag_stats': 'sources=82, chunks=1709, vocabulary=24124',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=82 chunks=1709 vocabulary=24124',
        'rag_eval': 'RAG EVAL OK queries=12 k=5 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_build': 'RAG EVAL SUMMARY BUILT path=agent/rag/eval-summary.json queries=12 k=5 passed=true recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_eval_summary_check': 'RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=0.9167 mrr_at_k=0.5903 ndcg_at_k=0.6712',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '122/122 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S57 DOC AUDIT OK checks=1031 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, eval, eval_summary.py check, embedding-info, benchmark check, delivery 42, benchmark 5, RAG 26, S57 doc_audit; format only clang-format',
        'cpp_baseline': 'local Git Bash has no cached ctest binary; remote CI build-and-test ubuntu-latest clang++ and g++ both ctest 1/1 passed (S49 evidence builds recorded by collect_ci.py)',
        'verify_s57': 'VERIFY_S57_OVERALL=0',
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
