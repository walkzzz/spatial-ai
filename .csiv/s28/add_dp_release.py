import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S28-AGENT-CI-AND-RAG-HARDENING'
dp = ROOT / '.csiv/设计过程.jsonl'
existing = [json.loads(l) for l in dp.read_text(encoding='utf-8').splitlines() if l.strip()]
phases = {o.get('phase') for o in existing if o.get('task_id') == TASK}

entries = [
    ('RELEASE',
     'S28 按显式路径提交 b18b9185ee992c8aa75ceb9a0a831659c2d9ec4b 并推送 main；远程 CI run 52106175566（head b18b918，attempt 1）13/13 jobs success，'
     'agent-delivery 作业独立通过（RAG build/check、交付 14 项、RAG 11 项、S28 DOC AUDIT OK），format 仅 clang-format；本提交后续触发第二轮 run 以完成两连绿取证；不 bump 项目版本、不提升 ISpatialIndex。',
     'A：只本地验证不推送（缺真实 CI 证据，弃）；B：git add -A（仓库历史未跟踪存档多，会误提交，弃，显式路径）；C：保留 Agent 检查在 format 作业（归因混杂，弃）；D：为让作业变少跳过 C++/PostGIS 矩阵（削弱验证，弃）。',
     'git rev-parse HEAD -> b18b9185ee992c8aa75ceb9a0a831659c2d9ec4b；gh run view 52106175566 -> completed success attempt=1 jobs=13/13；.csiv/s28/evidence/ci-run-52106175566.json；ci-run-52106175566-agent-delivery.log 含 S28 DOC AUDIT OK/Ran 14 tests/Ran 11 tests/RAG INDEX CHECK OK；format 日志无 Agent 步骤。',
     '若后续调整 CI matrix、作业依赖或 Agent 检查命令，重新核对 12 定义/13 运行 job 与两绿证据口径并更新 .csiv/s28/evidence/。'),
    ('RETRO',
     '复盘 S28：独立 agent-delivery 作业与真 RAG 新鲜度门禁落地，MCP 1.2.0 新增 check_rag_index 与 agent/rag 结构化资源并对协议入参错误返回 -32602；交付 14 项、RAG 11 项、负向证明 6 类在 Windows/WSL/CI 均通过；两项 minor 问题（CSIV 残留 1.48.0 运行时文件导致 same-version-different-content；doc_audit 初跑 3 项 token 与实现/文档字面漂移）均 strict 关闭；未采集度量保持 insufficient-data，自我迭代仅提案。',
     'A：只记对话不写 issues.jsonl（无法审计，弃）；B：未采集度量填 0 或估计值（违背 A1，弃）；C：自动应用自我迭代提案（未经评估，弃，仅生成提案）；D：忽略 doc_audit 初跑失败直接改断言放行（会让判据变弱，弃，按实际实现修正 token 并保留负向证明）。',
     'python3 scripts/设计过程.py . --check -> rc=0；事后复盘 -> .csiv/复盘报告-S28-AGENT-CI-AND-RAG-HARDENING-*.md；度量.py --input .csiv/s28/observation.json --write -> insufficient-data（未填 0）；自我迭代.py -> 仅提案；issues strict 关闭。',
     '若后续采集到 MCP 工具调用量/检索命中率/diff coverage/escape rate/flaky rate 等真实度量，更新 observation.json 后重跑复盘与度量。'),
]

for phase, decision, alternatives, evidence, revisit in entries:
    if phase in phases:
        print(phase, 'exists; skip')
        continue
    r = subprocess.run([
        sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', phase,
        '--decision', decision, '--alternatives', alternatives, '--evidence', evidence,
        '--revisit-if', revisit,
    ], cwd=ROOT, text=True, capture_output=True)
    print(phase, r.returncode, (r.stdout + r.stderr).strip()[:300])
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('S28 design process RELEASE/RETRO helper done')