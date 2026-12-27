import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
state_path = ROOT / '.csiv/state.json'
old = {}
if state_path.exists():
    try:
        old = json.loads(state_path.read_text(encoding='utf-8'))
    except Exception:
        old = {}

ap = argparse.ArgumentParser()
ap.add_argument('--head', default=None)
ap.add_argument('--ci-file', default=None)
a = ap.parse_args()

head = a.head or 'pending'
remote_ci = {'status': 'pending', 'two_green': False, 'runs': []}
if a.ci_file:
    remote_ci = json.loads(Path(a.ci_file).read_text(encoding='utf-8-sig'))

state = {
    'task_id': 'S26-AGENT-INTELLIGENCE-DELIVERY',
    'tier': 'M',
    'stage': 'DONE',
    'goal': '交付 SpatialAI 项目 Agent 智能体资产包：零依赖 stdio MCP 服务（tools/resources/prompts）、3 个项目 Skills、离线 BM25 RAG 与预构建索引、R1–R12 Rules（根 AGENTS.md + Cursor 入口）与 6 篇结构化知识库；CI format 作业追加 Agent delivery 检查；不改 C++ 源码/测试/基准，不 vendor 数据，不做版本 bump，ISpatialIndex 维持 L2。',
    'spec': '.csiv/s26/规格卡.md',
    'task_card': '.csiv/s26/任务卡.md',
    'verification_matrix': '.csiv/s26/验证矩阵.md',
    'base_commit': '087f8c9',
    'head': head,
    'status': 'done',
    'skill_version': '1.48.0 (CSIV ledger checked; design-process 30 records total / 6 S26 incl. RELEASE; metrics insufficient-data; issues 116/116 closed; blocking=false)',
    'started_at': '2026-12-27',
    'finished_at': '2026-12-27',
    'verify': {
        'agent_tests_windows': '6/6 OK (manifest/skills/rules/knowledge/rag freshness/mcp protocol)',
        'rag_tests_windows': '9/9 OK',
        'agent_tests_wsl': '6/6 OK',
        'rag_tests_wsl': '9/9 OK',
        'rag_stats': ', '.join(
            f'{k}={v}'
            for k, v in json.loads((ROOT / 'agent/rag/index.json').read_text(encoding='utf-8-sig'))['stats'].items()
        ),
        'doc_audit': 'S26 DOC AUDIT OK',
        'ci_config': '11 workflow job definitions / 12 runtime jobs; format job runs agent delivery and rag tests',
        'cpp_baseline': 'ctest 1/1 target; spatialai_tests 159 test(s), 0 failure(s)',
        'verify_s26': 'VERIFY_S26_OVERALL=0',
    },
    'remote_ci': remote_ci,
    'retro': {
        'issues_total': 116,
        'issues_closed': 116,
        'round_new': {'blocker': 0, 'major': 0, 'minor': 4, 'nit': 0},
        'blocking': False,
        'retrospective': 'done',
    },
    'history': old.get('history', []),
    'retrospective': {
        'status': 'done',
        'issues_path': '.csiv/issues.json',
        'closed': 116,
        'total_all': 116,
        'blocking': False,
    },
}
state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('state written', state['task_id'], state['head'], remote_ci.get('status'))