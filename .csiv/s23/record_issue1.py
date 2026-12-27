import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
cli = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
r = subprocess.run(
    [sys.executable, str(cli), str(root), 'major', 'VERIFY',
     'S23 ASan 启用 libspatialindex 暴露 S15 载荷读取内存泄漏', 'project', '.csiv/s23/detail_issue1.txt'],
    cwd=root, text=True, capture_output=True,
)
print(r.returncode, r.stdout.strip(), r.stderr.strip())