import subprocess, sys
from pathlib import Path
ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S28-AGENT-CI-AND-RAG-HARDENING'
r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', 'RED',
 '--decision', '先让目标测试真实失败：RAG 测试导入 check_saved_index/compare_payloads 失败，交付测试同样因缺失 check_saved_index 失败；红灯期间不改生产代码，后续按最小改动补齐 RAG 检查函数、MCP 工具/资源/参数校验、CI 作业与文档。',
 '--alternatives', 'A：跳过 RED 直接实现（无法证明测试因目标行为缺失而红，弃）；B：用旧测试绕过新 API（削弱判据且掩盖缺失行为，弃）；C：在测试内 mock 检查函数（不验证真实实现，弃）。',
 '--evidence', 'python agent/rag/tests/test_rag.py -v -> rc=1 ImportError: cannot import name check_saved_index; python agent/tests/test_agent_delivery.py -v -> rc=1 ImportError: cannot import name check_saved_index; .csiv/s28/evidence/red-tests.log',
 '--revisit-if', '如果红灯不是由目标行为缺失造成（环境/语法/夹具错误）或测试在旧实现下已通过，则先修正测试与夹具并重跑 RED。'], cwd=ROOT, text=True, capture_output=True)
print(r.returncode, (r.stdout+r.stderr).strip()[:500])
raise SystemExit(r.returncode)
