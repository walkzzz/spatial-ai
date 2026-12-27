import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
items = [
    ('major', 'VERIFY',
     'S24 矩阵复跑继承旧 build 缓存导致配置漂移与测试计数错误',
     '.csiv/s24/detail_issue1.txt'),
    ('minor', 'VERIFY',
     'S24 矩阵脚本 dataset token 用 grep -qx 误判正确基准输出为失败',
     '.csiv/s24/detail_issue2.txt'),
    ('nit', 'VERIFY',
     'S24 看板 JSON 已更新但 value-dashboard.md 未重新生成仍显示 S23',
     '.csiv/s24/detail_issue3.txt'),
]
for sev, stage, summary, detail in items:
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), sev, stage, summary,
                        'project', str(ROOT / detail)],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)