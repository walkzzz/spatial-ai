import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
skill = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering'
rec = skill / 'scripts/记录问题.py'
cls = skill / 'scripts/关闭问题.py'
summary = 'S23 verify 首跑 doc_audit 因 environment-matrix 缺 createAndBulkLoadNewRTree token 失败'
r = subprocess.run([
    sys.executable, str(rec), str(root), 'nit', 'VERIFY', summary,
    'project', '.csiv/s23/detail_issue3.txt',
], cwd=root, text=True, capture_output=True)
print('record', r.returncode, r.stdout.strip(), r.stderr.strip())
resolution = ('environment-matrix §27 结论补齐 `RTree::createAndBulkLoadNewRTree(BLM_STR, ...)` 精确 token 后，'
              '单独复跑 python3 .csiv/s23/doc_audit.py -> DOC AUDIT OK 退出 0（report refs checked: 11 files）；'
              '重跑 .csiv/s23/verify.sh 全链 verify-summary 全 0（doc_audit=0、VERIFY_OVERALL=0）。'
              '沉淀：doc_audit.py 保留 createAndBulkLoadNewRTree/BLM_STR token 门禁与 S23 五阶段设计过程存在检查。')
r = subprocess.run([
    sys.executable, str(cls), str(root), '--match', summary,
    '--resolution', resolution, '--strict',
], cwd=root, text=True, capture_output=True)
print('close', r.returncode, r.stdout.strip(), r.stderr.strip())