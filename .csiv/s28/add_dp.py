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
    ('GREEN',
     '实现 RAG 索引新鲜度门禁（agent/rag/rag.py 新增 compare_payloads/check_saved_index 与 check 子命令：一致退 0 输出 RAG INDEX CHECK OK、陈旧退 1 点名 chunks[i].text 等点路径、缺失/损坏退 2）；'
     'MCP 升级 1.2.0 新增只读 check_rag_index、run_doc_audit 固定 .csiv/s28/doc_audit.py、新增 spatialai://agent/manifest.json、agent/README.md、rag/config.json 资源，拒绝非对象 params/arguments 与非字符串空 uri 返回 -32602；'
     'CI 新增独立 agent-delivery 作业执行 RAG build/check、交付 14 项、RAG 11 项、S28 doc audit，format 仅保留 clang-format（12 定义/13 运行 job）；交付测试 14 项、RAG 测试 11 项；manifest/README/KB/Skills/AGENTS/Cursor 同步。',
     'A：把 Agent 检查继续塞在 format 作业（与 clang-format 归因混杂，弃）；B：在 MCP 内重复实现索引比较（两份判据必漂，弃，复用 rag.check_saved_index）；C：允许 check_rag_index/run_doc_audit 接受任意路径或命令（扩大安全面，弃，固定路径）；'
     'D：MCP 参数错误进程内抛异常断开 stdio（协议错误应以 JSON-RPC -32602 返回，弃）；E：check 自动覆盖陈旧索引（门禁应只报告不修改，弃）。',
     'python agent/rag/tests/test_rag.py -v -> 11/11 OK；python agent/tests/test_agent_delivery.py -v -> 14/14 OK；python agent/rag/rag.py check -> RAG INDEX CHECK OK sources=51 chunks=1050 vocabulary=20359；python .csiv/s28/doc_audit.py -> S28 DOC AUDIT OK checks=87 jobs=12 runtime_jobs=13；wsl.exe -e bash .csiv/s28/verify.sh -> VERIFY_S28_OVERALL=0。',
     '若 RAG 索引 schema 变更、MCP 新增工具/资源或 CI matrix 调整，必须同步 compare_payloads/server/manifest/测试/doc_audit 并重跑 14+11 项测试。'),
    ('VERIFY',
     '独立验证 Windows 与 WSL 双环境：交付 14/14、RAG 11/11；negative_proof 6 类突变（Skills front matter、Rules 缺 R12、KB 清单缺文件、manifest 缺入口、RAG 索引 chunks[0].text 陈旧、缺失索引路径）均点名失败并输出 NEGATIVE_PROOF_OVERALL=0；'
     'doc_audit 检查交付文件、manifest 1.2.0/11 tools/9 资源、server/RAG token、Skills/Rules/KB、报告/概要/README/README.zh/CHANGELOG/roadmap/sprints、CI 12 定义/13 运行 job 与步骤；既有 ctest 1/1 与 spatialai_tests 159 项无回归；两项 minor 问题 strict 关闭。',
     'A：只跑单元测试不跑负向证明（无法确认坏项被点名，弃）；B：只跑 Windows 不跑 WSL/CI（路径/环境差异风险，弃）；C：不跑 C++ 基线（虽无 C++ 改动但缺未回归证据，弃）；D：度量缺项填 0 或估计值（违背 A1，弃，保持 insufficient-data）。',
     'python agent/tests/test_agent_delivery.py -v -> Ran 14 tests OK；python agent/rag/tests/test_rag.py -v -> Ran 11 tests OK；python .csiv/s28/negative_proof.py -> 6/6 PASS NEGATIVE_PROOF_OVERALL=0；wsl.exe -e bash .csiv/s28/verify.sh -> VERIFY_S28_OVERALL=0；cpp-baseline-ctest.log -> 159 test(s), 0 failure(s)。',
     '若后续修改测试夹具、资源白名单、负向证明或文档审计断言，必须重跑 VM-2801..2809 并刷新 .csiv/s28/evidence/。'),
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
print('S28 design process GREEN/VERIFY helper done')