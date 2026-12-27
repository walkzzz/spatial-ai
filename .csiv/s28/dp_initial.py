import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S28-AGENT-CI-AND-RAG-HARDENING'

entries = [
    ('SPECIFY',
     'S28 规格锁定 Agent CI 独立作业与 RAG 新鲜度加固：新增独立 agent-delivery CI 作业（12 个 job 定义 / matrix 展开 13 个运行 job）、format 作业仅保留 clang-format；RAG 新增 check 子命令与结构化索引比较；MCP 升级 1.2.0 新增 check_rag_index 只读工具与 agent/rag 结构化 Resources，并加固 params/arguments/uri/prompt 参数校验；负向测试覆盖索引陈旧/缺失与 MCP 非法参数；不改 C++ 源码/测试/基准，不引入第三方依赖、不 vendor 数据、不做项目版本 bump、ISpatialIndex 维持 L2。',
     'A：继续在 format 作业内堆 Agent 步骤（Agent 失败与格式失败混淆且无独立日志，弃）；B：直接加入 embedding/向量检索后端（需模型/依赖/联网，违背离线零依赖，弃）；C：新增 benchmark_summary 工具读取未采集的基准数据（缺少机器可读权威数据源，易伪造/漂移，弃，改为可验证的 check_rag_index）；D：直接改 C++ GIS geography 函数面（与本轮 Agent 资产延续性弱且范围过大，弃）。',
     'cat .csiv/s28/规格卡.md .csiv/s28/任务卡.md .csiv/s28/验证矩阵.md -> S28-R1..R7、VM-2801..2810 已登记；成熟度.py -> M1 gate_fit=有效；基线 git rev-parse HEAD -> ce2ee91；sync_publish.py --mode check -> up-to-date 1.50.1；doctor.sh -> DOCTOR PASS；设计过程 --check -> 36 条 rc=0。',
     '若用户要求向量检索、修改 C++ 源码、改动 value-ledger 或要求不新增 CI 作业，重开规格评审并更新 S28 需求。'),
    ('PLAN',
     '任务拆分为 T1 规格与 RED 测试 -> T2 RAG check 子命令/检查函数 -> T3 MCP check_rag_index/Resources/参数加固 -> T4 CI 独立 agent-delivery 作业与 format 拆分 -> T5 manifest/README/KB/Skills/AGENTS/Cursor 同步 -> T6 S28 doc audit/报告/过程文档/RAG 索引 -> T7 CSIV 收口、提交推送与 CI 两绿；测试先红后绿，且 RAG 索引检查函数作为唯一实现被 CLI、MCP 与交付测试共用。',
     'A：先改生产代码再补测试（无法证明 RED 因目标行为缺失，弃）；B：CLI、MCP、交付测试各写一套索引比较逻辑（三处事实源必然漂移，弃，以 rag.py 检查函数为单一所有者）；C：新 CI 作业继续重复 format 内的 Agent 步骤（职责重叠且失败归因不清，弃，迁移后 format 仅跑 clang-format）；D：负向测试直接改真实仓库索引或资产（污染/并发风险，弃，使用临时副本与内存 payload 突变）。',
     'Test List 已写入 .csiv/s28/任务卡.md；基线交付测试 11 项、RAG 测试 9 项、MCP 10 tools、6 资源模式、CI 11 定义/12 运行 job；计划交付 14 项、RAG 11 项、MCP 11 tools、9 资源模式、CI 12 定义/13 运行 job。',
     '若 MCP 协议、CI 作业结构或 RAG index schema 变化导致检查口径/资源 URI 不再适用，重评计划与测试夹具。'),
]

dp = ROOT / '.csiv/设计过程.jsonl'
existing = [l for l in dp.read_text(encoding='utf-8').splitlines() if l.strip()]
phases = {__import__('json').loads(l).get('phase') for l in existing if __import__('json').loads(l).get('task_id') == TASK}
for phase, decision, alternatives, evidence, revisit in entries:
    if phase in phases:
        print(phase, 'exists; skip')
        continue
    r = subprocess.run([
        sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', phase,
        '--decision', decision, '--alternatives', alternatives, '--evidence', evidence,
        '--revisit-if', revisit,
    ], cwd=ROOT, text=True, capture_output=True)
    print(phase, r.returncode, (r.stdout + r.stderr).strip()[:400])
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('S28 SPECIFY/PLAN recorded')