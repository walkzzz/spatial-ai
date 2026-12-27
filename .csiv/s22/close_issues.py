import json
import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
jl = root / '.csiv/issues.jsonl'
seen = set()
kept = []
for line in jl.read_text(encoding='utf-8').splitlines():
    s = line.strip()
    if not s:
        continue
    obj = json.loads(s)
    key = (obj.get('severity'), obj.get('stage'), obj.get('summary'), obj.get('detail'))
    if key in seen:
        continue
    seen.add(key)
    kept.append(s)
jl.write_text('\n'.join(kept) + '\n', encoding='utf-8', newline='\n')
print('deduped jsonl rows:', len(kept))

cli = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('S22 T4 事务用例 nearest 断言笔误在 RED 自检修正',
     '已在实现前修正断言为 nearest != 5 并以 6 项 geography 持久化/事务用例作为回归门禁用例钉住事务内 size/rollback/commit 语义；165/165 与 154/154 全绿。'),
    ('S22 verify.sh run_regression_bench 吞掉返回码',
     '已修复 helper 返回真实 rc，并保留 check_log 二次校验规则与 verify-summary 全 0 门禁检查器；复跑全链全部 =0。'),
    ('S22 doc_audit 将零依赖 154 项误判为旧全量计数',
     '已修复 doc_audit.py stale token 检查器：以负向先行正则排除零依赖 154 项，并保留全量旧 token 门禁；复跑 DOC AUDIT OK。'),
]
for match, res in items:
    args = [sys.executable, str(cli), str(root), '--match', match, '--resolution', res, '--strict']
    r = subprocess.run(args, cwd=root, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())