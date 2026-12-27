import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S24-OURAIRPORTS-SECOND-DATASET'
dp = ROOT / '.csiv/设计过程.jsonl'
count = 0
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        obj = json.loads(line)
        if obj.get('task_id') == TASK and 'VERIFY addendum' in obj.get('decision', ''):
            count += 1
if count == 0:
    args = [
        sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', 'VERIFY',
        '--decision',
        'VERIFY addendum：首轮 verify 暴露新文件 clang-format 违规、testing-system 缺 postgis_availability_criterion token、value-ledger 缺 src/ourairports.cpp 证据、doc_audit 过宽 stale token（159 项）与 RED 日志探针不匹配等文档/格式问题后，修正格式与文档/检查器并重跑全链：VERIFY_OVERALL=0，21 项检查全部 rc=0，零依赖 159/159、全后端 170/170、doc audit OK、format 0 行；authoritative OurAirports 基准日志与文档/台账/看板数值已同步至 ourairports-public.log。',
        '--alternatives',
        'A：只放宽 doc_audit 全部探针以凑绿（会丢失格式/文档一致性门禁，弃）；B：不重跑 verify 只在报告写通过（无整链 rc=0 证据，弃）；C：修改实现或降低预登记判据（本轮无需改实现且判据未下调，弃）；D：手工只改渲染文档不改唯一持有者台账/报告（会制造双份事实，弃）；均弃。',
        '--evidence',
        'bash .csiv/s24/verify.sh -> VERIFY_OVERALL=0（verify-summary.txt 21 项全 0）；verify-postgis-tests.log -> 170 test(s), 0 failure(s)；ci-tests.log -> 159 test(s), 0 failure(s)；doc-audit.log -> DOC AUDIT OK（report refs checked: 11 files，S24 五阶段）；format-check.log -> 0 行；verify-ourairports-public.log -> airports=86611 accepted=86611 skipped=0、rstar_available=1 rstar_bulk_available=1 rstar_bulk_expected=1 parity=ok metric_parity=ok postgis_dsn=configured postgis_available=1 postgis_parity=ok overall_criterion=ok；verify-zero-ourairports-public.log -> rstar_available=0 postgis_available=0 parity=ok metric_parity=ok overall_criterion=ok；gate-report-summary.txt -> verdict=pass health=1.0 completeness=0.15。',
        '--revisit-if',
        '若 verify.sh、doc_audit.py、预登记判据、测试计数、CI 作业或固定数据集变化，重新运行 verify.sh 并核查 verify-summary 与报告/台账/设计过程追加记录。',
    ]
    r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('verify addendum done')