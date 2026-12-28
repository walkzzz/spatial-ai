#!/usr/bin/env python3
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
state = json.loads(state_path.read_text(encoding='utf-8'))

two_green = json.loads((ROOT / '.csiv/s33/evidence/ci-two-green.json').read_text(encoding='utf-8'))

state.update({
    'task_id': 'S33-MCP-SCHEMA-COMBINATOR-VALIDATION',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '为 Agent MCP 工具入参 schema 增加同一 inputSchema 本地 $ref/allOf/anyOf 组合关键字校验并拒绝外部/缺失/循环引用与畸形组合关键字，无 type 子 schema 的字符串长度/模式与数值范围按值类型生效；修复 run_doc_audit 描述仍写 S31 的漂移并统一指 .csiv/s33/doc_audit.py；交付测试 19 项、RAG 测试 20 项、benchmark 测试 5 项与 21 类负向证明；MCP/清单升至 1.7.0，CI 切 S33 审计，文档/Agent 资产与 RAG 索引同步，完成 CSIV 两绿收口；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s33/规格卡.md',
    'task_card': '.csiv/s33/任务卡.md',
    'verification_matrix': '.csiv/s33/验证矩阵.md',
    'base_commit': '1add8b0',
    'head': 'c8633a4',
    'status': 'done',
    'skill_version': '1.50.1 (CSIV ledger checked; design-process records include S33 SPECIFY/PLAN/RED/GREEN/VERIFY/RETRO/RELEASE and VERIFY addendum; metrics insufficient-data; issues 132/132 closed; blocking=false)',
    'started_at': '2026-12-28',
    'finished_at': '2026-12-28',
    'verify': {
        'rag_tests_windows': '20/20 OK',
        'rag_tests_wsl': '20/20 OK',
        'agent_tests_windows': '19/19 OK (manifest/skills/rules/knowledge/rag freshness/rag embedding default/mcp 12 tools 17 resources/boundary schema prompts resources/rag config index payload negatives/schema string constraints/schema combinator validation)',
        'agent_tests_wsl': '19/19 OK',
        'benchmark_tests_windows': '5/5 OK',
        'benchmark_tests_wsl': '5/5 OK',
        'rag_stats': 'sources=56, chunks=1157, vocabulary=21592, avg_tokens=217.95',
        'rag_check': 'RAG INDEX CHECK OK index=agent/rag/index.json sources=56 chunks=1157 vocabulary=21592',
        'rag_embedding_info': 'embedding enabled=false active=false backend=none weight=0.5 min_similarity=0.15 kind=none; available=hashed_ngram,none',
        'benchmark_summary_check': 'BENCHMARK SUMMARY CHECK OK suites=4 sources=4',
        'negative_proof': '21/21 PASS NEGATIVE_PROOF_OVERALL=0',
        'doc_audit': 'S33 DOC AUDIT OK checks=297 jobs=12 runtime_jobs=13',
        'ci_config': '12 workflow job definitions / 13 runtime jobs; agent-delivery runs RAG build/check, embedding-info, benchmark check, delivery 19, benchmark 5, RAG 20, S33 doc_audit; format only clang-format',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s33': 'VERIFY_S33_OVERALL=0',
    },
    'remote_ci': two_green,
    'retro': {
        'issues_total': 132,
        'issues_closed': 132,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 2, 'nit': 1},
        'blocking': False,
        'retrospective': 'done',
    },
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'closed': 132,
        'total_all': 132,
        'blocking': False,
    },
})
state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('updated .csiv/state.json:', state['task_id'], state['head'], 'two_green=', state['remote_ci']['two_green'])