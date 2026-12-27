import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('S24 矩阵复跑继承旧 build 缓存导致配置漂移与测试计数错误',
     '已修：停止错误任务并删除 build/s24-{zero-bench,postgis,clang,asan} 后重新配置，matrix-builds.sh 在非复用路径配置前 rm -rf；重跑四套为 159/159、170/170、159/159、159/159 且 matrix-console.log matrix_overall=0。沉淀为门禁规则：.csiv/s24/matrix-builds.sh 明确配置前清理与 REUSE_BUILD 控制，verify.sh 独立配置零依赖 ci 构建并以 159 用例计数校验。'),
    ('S24 矩阵脚本 dataset token 用 grep -qx 误判正确基准输出为失败',
     '已修：matrix-builds.sh 中 dataset token（带 dataset=... 前缀的整行）改用 grep -q，其余独立行保留 grep -qx；重跑后 matrix-console.log 输出 matrix_overall=0，ourairports-public.log/zero-ourairports-public.log 校验通过。沉淀为门禁规则：verify.sh 对 airports=86611 accepted=86611 skipped=0 使用 grep -q 子串校验并由基准用例 token 共同门禁。'),
    ('S24 看板 JSON 已更新但 value-dashboard.md 未重新生成仍显示 S23',
     '已修：运行 python3 scripts/value_dashboard.py 重新生成 docs/value-dashboard.md（显示 S24-OURAIRPORTS-SECOND-DATASET），再运行 --check 输出 VALUE-DASHBOARD CHECK OK；verify.sh 把看板 --check 作为门禁，doc_audit 校验 docs/value-dashboard.md 含 s24 报告链接的用例级检查。'),
]
for match, resolution in items:
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--match', match,
                        '--resolution', resolution, '--strict'],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())