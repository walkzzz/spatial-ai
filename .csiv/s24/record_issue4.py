import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
r = subprocess.run([
    sys.executable, str(CLI), str(ROOT), 'major', 'RELEASE',
    'S24 CI PostGIS 作业拉取 OurAirports 触发 GitHub API 403 限流',
    'project', str(ROOT / '.csiv/s24/detail_issue4.txt'),
], cwd=ROOT, text=True, capture_output=True)
print(r.returncode, r.stdout.strip(), r.stderr.strip())
if r.returncode != 0:
    raise SystemExit(r.returncode)