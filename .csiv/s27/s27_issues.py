import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
EV = ROOT / '.csiv/s27/evidence'
issues_jsonl = ROOT / '.csiv/issues.jsonl'


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, (r.stdout + r.stderr).strip()[:500])
    return r


records = [
    (
        'minor', 'GREEN', 'S27: rules 负向校验诊断未点名缺失的 R12', 'rules 负向校验诊断',
        'negative-validator-message.txt',
        'agent/tests/test_agent_delivery.py 首次 RED 运行 test_negative_rules_missing_rule_id 失败：'
        'validate_rules 仅输出 rules ids mismatch: [R1..R11]，未点名缺失的 R12，负向用例无法直接证明门禁指出坏项；'
        '改为 missing_ids = [rid for rid in expected if rid not in ids] 并在错误文案追加 missing={missing_ids}。',
        '已修复 validate_rules 错误文案点名缺失规则 ID（missing=[R12]）；规则 R12 要求在 S27 中为负向证明保留'
        '点名失败项，门禁用例 test_negative_rules_missing_rule_id 与 .csiv/s27/negative_proof.py 钉住；'
        '阈值=负向测试 4/4、交付测试 11/11、S27 DOC AUDIT OK。',
    ),
    (
        'minor', 'RELEASE', 'S27: 首次 CI run 的 Ceres 作业 apt 安装停滞超 13 分钟', 'Ceres 作业 apt 安装停滞',
        'ci-ceres-stall.txt',
        'run 52092962400 attempt 1 中 clang-format 等 11 个 job 已完成，仅 Ceres backend job 161075815650 '
        '停留在 Install Ceres and Ninja 超过 13 分钟（历史 S26 同作业约 40s）；取消 run 后 rerun attempt 2，'
        'Ceres 47s 通过且整轮 12/12 success（证据 ci-run-52092962400.json attempt=2）。',
        '已通过 gh api cancel + gh run rerun 重跑，attempt 2 的 Ceres 作业 47s 通过且整轮 12/12 success；'
        '规则 R8/R11 要求真实 CI 结论才能收口，门禁 .csiv/s27/evidence/ci-run-52092962400.json 与 format log 的 '
        'S27 DOC AUDIT OK 钉住；阈值=两连绿 12/12 jobs success。',
    ),
]

for severity, stage, summary, match_key, detail_name, detail, resolution in records:
    existing_text = issues_jsonl.read_text(encoding='utf-8') if issues_jsonl.exists() else ''
    if summary not in existing_text:
        detail_path = EV / detail_name
        detail_path.write_text(detail + '\n', encoding='utf-8')
        r = run([sys.executable, str(SKILL / '记录问题.py'), str(ROOT), severity, stage, summary, 'project', str(detail_path)])
        if r.returncode != 0:
            raise SystemExit(r.returncode)
    r = run([sys.executable, str(SKILL / '关闭问题.py'), str(ROOT), '--match', match_key, '--resolution', resolution, '--strict'])
    if r.returncode not in (0, 3):
        raise SystemExit(r.returncode)

print('S27 issue helper done')