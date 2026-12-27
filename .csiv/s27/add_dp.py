import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S27-AGENT-TOOLS-AND-NEGATIVE-GATES'
dp = ROOT / '.csiv/设计过程.jsonl'
existing = [json.loads(l) for l in dp.read_text(encoding='utf-8').splitlines() if l.strip()]
phases = {o.get('phase') for o in existing if o.get('task_id') == TASK}

entries = [
    ('SPECIFY',
     'S27 规格锁定 Agent 只读工具增强与负向门禁：新增 get_value_ledger、run_doc_audit 两个只读 MCP 工具，扩展 rules/knowledge manifest/ledger 结构化 Resources，新增 4 个 Skills/Rules/KB/Manifest 负向突变测试，并把 S27 doc audit 接入 CI format 作业；不修改 C++ 源码、不改变 12 个运行 job、不引入第三方依赖。',
     'A：直接推进 C++ GIS geography 函数面（范围大且与刚交付的 Agent 包延续性弱，弃）；B：新增向量 embedding RAG 后端（需要模型/网络/依赖，违背默认离线零依赖，弃）；C：为 Agent 检查单独新建 CI job（改变既有 11 定义/12 运行 job 基线与文档计数，弃）；D：只加工具不加负向测试（无法证伪校验门禁，弃）。',
     'cat .csiv/s27/规格卡.md .csiv/s27/任务卡.md .csiv/s27/验证矩阵.md -> S27-R1..R7、VM-2701..2708 已登记；成熟度.py -> M1 gate_fit=有效；基线 git rev-parse HEAD -> d65ce0e；sync_publish --mode check -> up-to-date 1.50.1；doctor.sh -> DOCTOR PASS。',
     '若用户要求语义向量检索、修改 C++ 源码或把 Agent 检查拆为独立 CI job，重开规格评审并更新 S27 需求。'),
    ('PLAN',
     '任务拆分为 T1 规格与 RED 测试 -> T2 MCP 工具/资源 -> T3 校验函数重构与负向测试 -> T4 清单/README/知识库/Skills/Rules 入口同步 -> T5 S27 doc audit/CI/文档 -> T6 CSIV 收口与远程 CI 两绿；测试先用临时副本突变验证校验器能点名失败，再以真实资产复核。',
     'A：先改生产代码再补测试（无法证明测试因目标缺失而红，弃）；B：在测试中直接修改真实仓库资产做负向用例（有污染/并发风险，弃，改为 tempfile 复制突变）；C：让 run_doc_audit 接受任意命令或脚本路径（扩大安全面，弃，固定执行 .csiv/s27/doc_audit.py）；D：在多个文件重复维护资源 URI 列表（漂移风险，弃，以 server 单处常量为准并由测试断言）。',
     'Test List 已写入 .csiv/s27/任务卡.md；既定测试文件 agent/tests/test_agent_delivery.py 当前 6 项、计划增至 11 项；MCP TOOLS 当前 8、计划 10；resources 当前 2 类、计划新增 manifest/rules/ledger。',
     '若 MCP 协议或项目目录结构变化导致固定资源 URI/脚本路径不再适用，重评计划与测试夹具。'),
    ('GREEN',
     '实现 MCP 1.1.0：get_value_ledger 读取 docs/value-ledger.json 并支持 seam 精确过滤与未知 seam 报错；run_doc_audit 固定执行 .csiv/s27/doc_audit.py 返回 rc/passed/output_tail；Resources 新增 knowledge/manifest.json、rules/README.md、rules/rules.json、ledger/value-ledger.json（按后缀给 mime，未知资源 -32602）；交付测试扩展为 11 项并包含 4 项临时副本负向突变；manifest/README/KB/Skill/AGENTS/Cursor 同步。',
     'A：run_doc_audit 接受任意命令或脚本参数（存在命令执行安全面，弃，固定脚本）；B：让 get_value_ledger 直接返回原始 JSON 不分层（缺少证据计数与稳定摘要契约，弃）；C：把规则 README 与 rules.json 资源直接映射到 docs 路径（实际在 agent/rules，路径错位，弃，按 agent/rules 白名单）；D：负向测试直接改真实仓库文件后还原（污染与并发风险，弃，临时副本突变）。',
     'python agent/tests/test_agent_delivery.py -v -> 11/11 OK（Windows/WSL）；python agent/rag/tests/test_rag.py -v -> 9/9 OK；python .csiv/s27/doc_audit.py -> S27 DOC AUDIT OK；wsl.exe -e bash .csiv/s27/verify.sh -> VERIFY_S27_OVERALL=0。',
     '若未来新增 MCP 工具/资源或改变 value-ledger schema，必须同步 server、manifest、测试与 doc_audit 并重跑 11 项测试。'),
    ('VERIFY',
     '独立验证：Windows Python 与 WSL Python3 双跑交付 11 项与 RAG 9 项；S27 负向证明脚本对临时副本做 4 类突变并输出点名错误；doc_audit 检查 10 tools/4 类结构化资源/文档/CI；既有 ctest 与 spatialai_tests 159 项无回归；CSIV 1.50.1 升级路径异常与负向诊断缺 ID 两项 minor 问题均 strict 关闭。',
     'A：只跑测试不跑负向证明脚本（只看到测试绿无法确认错误文案点名坏项，弃）；B：只跑 WSL 不跑 Windows（路径/编码差异风险，弃）；C：不跑 C++ 基线（虽无源码改动但缺少未回归证据，弃）；D：把未采集的度量填 0（违背 A1，弃，保持 insufficient-data）。',
     'python .csiv/s27/negative_proof.py -> NEGATIVE_PROOF_OVERALL=0；.csiv/s27/evidence/agent-delivery-windows.log -> 11 tests OK；doc-audit.log -> S27 DOC AUDIT OK；cpp-baseline-ctest.log 尾行 159 test(s), 0 failure(s)；issues 两项 strict 关闭。',
     '若后续修改测试夹具、资源白名单或文档审计断言，重跑 VM-2701..2707 并更新证据。'),
    ('RELEASE',
     'S27 按显式路径分三次提交推送：交付提交 987990a -> 首绿取证提交 2a5b2bb -> 最终两绿回填提交；远程 CI run 52092962400（head 987990a，attempt 2）与 52095044198（head 2a5b2bb，attempt 1）均 12/12 jobs success；format 作业包含 RAG build sources=50、交付 11 项、RAG 9 项与 S27 DOC AUDIT OK；不 bump 版本、不提升 ISpatialIndex。',
     'A：只提交本地不推送（缺少真实 CI 证据，弃）；B：git add -A（历史未跟踪存档多，易误提交，弃，显式路径）；C：首次 run 中 Ceres 作业 apt 安装停滞时直接跳过 CI（违背门禁，弃，取消后 rerun attempt 2 成功）；D：为让首轮变绿改 workflow 跳过依赖安装（改需求且削弱矩阵，弃）。',
     'gh run view 52092962400 -> success attempt=2，12/12 jobs；gh run view 52095044198 -> success attempt=1，12/12 jobs；.csiv/s27/evidence/ci-two-green.json two_green=true；format log 含 Ran 11 tests / Ran 9 tests / S27 DOC AUDIT OK。',
     '若后续把 Agent 检查拆为独立 job、变更 CI matrix 或 GitHub Actions 基础镜像，重评作业计数与两绿证据口径。'),
    ('RETRO',
     '复盘 S27：只读 MCP 工具与结构化 Resources 按规格落地，交付测试 11 项（含 4 项临时副本负向突变）在 Windows/WSL 与 CI 均通过；S27 doc_audit 接入 format 作业；三项 minor 问题（CSIV 自动升级嵌套 namespace 路径、rules 负向诊断未点名 R12、首次 CI Ceres 作业依赖安装停滞后重跑）均 strict 关闭，累计 119/119、blocking=false；未采集度量保持 insufficient-data，自我迭代仅提案。',
     'A：只记对话不写 issues.jsonl（无法审计，弃）；B：未采集度量填 0 或估计值（违背 A1/A2，弃）；C：自动应用自我迭代提案（未经评估，弃，仅生成提案）；D：忽略 CI 首轮 Ceres 停滞不记（教训无法沉淀，弃，记录并以重跑证据关闭）。',
     'python3 scripts/设计过程.py . --check -> rc=0；python3 scripts/事后复盘.py . --task-id S27-AGENT-TOOLS-AND-NEGATIVE-GATES --level M -> .csiv/issues.json total_all=119 closed=119；python3 scripts/度量.py . --input .csiv/s27/observation.json --write -> status=insufficient-data（缺项不填 0）；python3 scripts/自我迭代.py -> 仅提案。',
     '若后续采集到 MCP 工具使用次数/检索命中率/变更覆盖率等真实度量，更新 observation.json 后重跑复盘与度量。'),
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
print('S27 design process helper done')