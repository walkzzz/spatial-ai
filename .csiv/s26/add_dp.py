import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S26-AGENT-INTELLIGENCE-DELIVERY'
dp = ROOT / '.csiv/设计过程.jsonl'
existing = [json.loads(l) for l in dp.read_text(encoding='utf-8').splitlines() if l.strip()]
phases = {o.get('phase') for o in existing if o.get('task_id') == TASK}

entries = [
    ('SPECIFY',
     'S26 规格锁定 Agent 智能体交付包五件套（MCP/Skills/RAG/Rules/知识库）与 7 条可验收需求；明确非目标：不改 C++ 源码、不提升 ISpatialIndex、不 vendor 数据、不做版本 bump、不引入第三方 Python 依赖；CI 保持 12 个运行 job。',
     'A：只写 Agent 使用文档不做可执行组件（无法作为智能体交付物运行与测试，弃）；B：引入外部向量数据库与 LLM API Key（违背离线/零依赖且增加部署成本，弃）；C：修改 C++ 库暴露额外 MCP 接口（超出用户交付 Agent 资产范围且引入源码风险，弃）；D：把 OurAirports 数据复制进知识库（体积大且违背不 vendor，弃）。',
     'cat .csiv/s26/规格卡.md .csiv/s26/任务卡.md .csiv/s26/验证矩阵.md -> S26-R1..R7 与 VM-2601..2608 已登记；基线 git rev-parse HEAD -> 087f8c9。',
     '若用户要求接入真实向量模型、在线 MCP 网关或修改 C++ 库 API，重新走规格评审与新增需求 ID。'),
    ('PLAN',
     '任务拆分为 T1 RAG → T2 MCP（共享 RAG）→ T3 Skills/Rules → T4 知识库/清单 → T5 测试与 CI format 作业步骤 → T6 文档与 CSIV 收口；测试文件按 vm 条目对应，索引由 rag.py build 生成并在 CI 校验新鲜度。',
     'A：先写 MCP 再写 RAG 导致两次实现（接口重复，弃）；B：把 Agent 检查作为第 12 个 YAML job（会改变既有 11 定义/12 运行 job 基线并扩大文档改动，弃）；C：手写 index.json（不可维护且与实时语料漂移，弃）；D：给 MCP 提供任意 shell 工具（安全边界过大，弃）；改为只读/白名单检查。',
     'python agent/rag/rag.py build -> sources=49 chunks=1011 vocabulary=19764；python .csiv/s26/doc_audit.py -> S26 DOC AUDIT OK（11 job definitions / 12 runtime jobs）。',
     '若后续将 Agent 检查拆为独立 CI job 或引入增量索引工具，重评计划与文档计数。'),
    ('GREEN',
     '实现零依赖 stdlib MCP（8 tools/resources/prompts）、离线 BM25 RAG（config/index/CLI/API）、3 个 Skills、R1–R12 Rules（根 AGENTS.md + Cursor 入口）与 6 篇知识库；文档/知识库头文件名以实际 modules 头文件为准修正为 geo.hpp/geonames.hpp/index.hpp/ourairports.hpp/spherical_index.hpp。',
     'A：使用 mcp Python SDK（增加第三方依赖与版本兼容面，弃）；B：用 TF-IDF 纯词频而非 BM25（长文档归一化差，弃）；C：把规则全文同时复制到 AGENTS.md 与 Cursor 规则（四处漂移风险，弃，改为摘要+单一完整目录+机器清单）；D：索引写机器绝对路径（不可跨环境移植，弃，repo_root 写 "."）。',
     'python agent/tests/test_agent_delivery.py -v -> 6/6 OK；python agent/rag/tests/test_rag.py -v -> 9/9 OK；wsl.exe -e bash agent/tests/run_agent_delivery_tests.sh -> rc=0。',
     '若 MCP 规范升级或需要兼容 Content-Length 帧、或知识库需要语义检索，再评估协议适配与可选 embedding 插件。'),
    ('VERIFY',
     '独立验证：Windows Python 与 WSL Python3 双跑交付/RAG 测试，校验 RAG 索引新鲜度、MCP 13 响应往返（含越权路径与未知方法 -32601）、doc_audit、CI 配置 11 定义/12 运行 job 与既有零依赖 C++ 基线 159 tests；4 项 minor 过程问题全部记录并 strict 关闭。',
     'A：仅跑单平台 Python（跨平台编码/路径风险未覆盖，弃）；B：不跑 C++ 基线（虽无源码改动但缺少未回归证据，弃）；C：把 ctest 1 个 target 当成 1 项测试（口径错误，弃，改为额外直接运行 spatialai_tests 验证 159 test(s), 0 failure(s)）；D：不做路径穿越负向测试（安全边界未验证，弃）。',
     'wsl.exe -e bash .csiv/s26/verify.sh -> VERIFY_S26_OVERALL=0；cpp-baseline-ctest.log 尾行 159 test(s), 0 failure(s)；doc-audit.log -> S26 DOC AUDIT OK；issues strict close 4/4。',
     '若后续修改 MCP 工具白名单、RAG 语料源或 CI workflow，必须重跑 VM-2601..2608 并更新证据。'),
    ('RELEASE',
     'S26 文档/CI/Agent 交付包按显式路径提交推送，CI 取证要求连续两次 12/12 运行 job success，重点核对 format 作业 Agent delivery package 步骤与既有 OurAirports 基准 artifact；发布不 bump 版本、不提升 ISpatialIndex。',
     'A：只提交本地不推送（缺少真实 CI 环境证据，弃）；B：git add -A（历史未跟踪文件多，易误提交 S18-S25 存档，弃）；C：放宽或跳过 CI 检查以快速收口（违背门禁预登记，弃）。',
     '待提交推送后回填：.csiv/s26/evidence/ci-two-green.json 与 gh run view <id> --json jobs -> 要求 12/12 success；format 作业 Agent delivery 步骤通过。',
     '若 CI 作业拆分为独立 agent-delivery job 或 GitHub Actions 服务镜像变更，复核运行 job 数、步骤与 artifact 断言后重新取证。'),
    ('RETRO',
     '复盘 S26：交付包本身零 C++ 源码改动、零第三方 Python 依赖，双平台测试与文档审计可复跑；过程暴露的 4 项 minor 问题（知识库头文件名、测试断言、WSL 路径硬编码、CI 作业计数口径）均以测试/门禁钉住；无 blocker/major 遗留，度量未采集项保持 insufficient-data。',
     'A：把问题只记在对话不落盘（无法审计与防复现，弃）；B：为凑完整度给未采集的度量填 0（违背 CSIV A1 口径，弃）；C：自动应用自我迭代提案（未经人工评估，弃，仅生成提案）。',
     'python3 事后复盘.py . --skill .csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering --task-id S26-AGENT-INTELLIGENCE-DELIVERY --level M -> 生成 .csiv/复盘报告-S26-...md；python3 度量.py . --input .csiv/s26/observation.json --write -> status=insufficient-data（缺项不填 0）。',
     '若后续采集到 Agent 使用率/检索命中率等真实度量，更新 observation.json 并重跑度量与复盘。'),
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
print('S26 design process helper done')