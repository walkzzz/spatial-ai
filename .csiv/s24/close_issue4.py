import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
match = 'S24 CI PostGIS 作业拉取 OurAirports 触发 GitHub API 403 限流'
resolution = (
    '已修：scripts/fetch_ourairports_global.sh 由单用 GitHub API blob 改为固定 commit 的 raw 直链 -> '
    'codeload commit tarball -> GitHub API blob 三级回退链，每步仅在 SHA-256 校验通过后落盘；'
    '修复提交 36c5a75 推送后 CI run 52070512821 12/12 作业全部 success（postgis-backend 与 spatialindex-backend 的 '
    'Fetch public OurAirports airports dataset 步骤均通过，ourairports-benchmark.txt 抽取含 airports=86611 '
    'accepted=86611 skipped=0、postgis_criterion=ok、overall_criterion=ok），本地 bash -n、--verify-only 与 verify.sh 也全通过。'
    '沉淀为门禁规则与阈值：拉取脚本必须多端点回退并且每步 SHA-256/bytes/lines 阈值校验，CI 两后端作业保留 OurAirports '
    '拉取/基准/artifact 校验；doc_audit 增加 raw/codeload/api 三端点与 403 证据用例检查，禁止单端点网络假设。'
)
r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--match', match,
                    '--resolution', resolution, '--strict'],
                   cwd=ROOT, text=True, capture_output=True)
print(r.returncode, r.stdout.strip(), r.stderr.strip())
raise SystemExit(r.returncode)