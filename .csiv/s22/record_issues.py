import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
cli = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
items = [
    ('minor', 'TEST', 'S22 T4 事务用例 nearest 断言笔误在 RED 自检修正', '.csiv/s22/detail_issue1.txt'),
    ('nit', 'VERIFY', 'S22 verify.sh run_regression_bench 吞掉返回码', '.csiv/s22/detail_issue2.txt'),
    ('nit', 'VERIFY', 'S22 doc_audit 将零依赖 154 项误判为旧全量计数', '.csiv/s22/detail_issue3.txt'),
]
for sev, stage, summary, detail in items:
    r = subprocess.run(
        [sys.executable, str(cli), str(root), sev, stage, summary, 'project', detail],
        cwd=root, text=True, capture_output=True,
    )
    print(r.returncode, r.stdout.strip(), r.stderr.strip())