import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
items = [
    ('minor', 'VERIFY',
     'S25 基准首次构建失败：RangeSnapshot 漏声明 nearest_ms 字段',
     '.csiv/s25/detail_issue1.txt'),
    ('major', 'VERIFY',
     'S25 libpq NOTICE 与未 flush 的 stdout 交错打断持久化基准 token 行',
     '.csiv/s25/detail_issue2.txt'),
    ('minor', 'VERIFY',
     'S25 check_tokens 初版对 dataset 行 token 整行匹配造成假红',
     '.csiv/s25/detail_issue3.txt'),
]
for sev, stage, summary, detail in items:
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), sev, stage, summary,
                        'project', str(ROOT / detail)],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)