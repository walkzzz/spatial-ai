import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S24-OURAIRPORTS-SECOND-DATASET'
dp = ROOT / '.csiv/设计过程.jsonl'
exists = False
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        o = json.loads(line)
        if o.get('task_id') == TASK and 'RELEASE CI 403' in o.get('decision', ''):
            exists = True
if not exists:
    args = [
        sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', 'RELEASE',
        '--decision',
        'RELEASE CI 403 修复：首轮 CI run 52069379192 的 postgis-backend 在 Fetch public OurAirports airports dataset 步骤因脚本仅用未认证 GitHub API blob 端点、共享 runner IP 返回 HTTP 403 限流而失败（其余 11 作业通过）；将 scripts/fetch_ourairports_global.sh 改为固定 commit 的三级回退链：raw.githubusercontent.com 直链 -> codeload.github.com commit tarball -> GitHub API blob（最后兜底，可选 GITHUB_TOKEN），每一步均以 SHA-256 校验通过后才落盘；本地 --verify-only 与 bash -n 通过，待新提交 CI 验证。',
        '--alternatives',
        'A：在 CI 直接注入 GITHUB_TOKEN 继续只走 API（仍需消耗 token 配额且无拉取脚本自包含能力，弃）；B：把 airports.csv vendor 进仓库（12.8MB 数据膨胀且违背 S24 不 vendor 约束，弃）；C：只在 CI 改用 wget/raw 但本地脚本仍单端点（双实现漂移，弃）；D：删掉 CI OurAirports 基准步骤以绕开失败（丢弃真实数据集持续门禁，弃）；均弃。',
        '--evidence',
        'gh run view 52069379192 --job 161000419589 --log-failed -> fetch airports.csv <- https://api.github.com/repos/davidmegginson/ourairports-data/git/blobs/91e2e52af01ed13da78b56d0bc13031e5ce194e6; curl: (22) The requested URL returned error: 403; Process completed with exit code 22；修改后 bash -n scripts/fetch_ourairports_global.sh rc=0；bash scripts/fetch_ourairports_global.sh --verify-only -> ok airports.csv ee6189b7...909a bytes=12794777 lines=86612；文档 D26/报告/过程概要同步多端点回退说明。',
        '--revisit-if',
        '若 raw/codeload/API 三个固定端点均不可达、GitHub 改变 tar 路径、或需要 bearer token 强制认证，复核回退顺序、超时/重试与 SHA-256 校验并重跑 fetch/verify；若 CI 仍失败，先读具体作业日志再定位，不静默删除基准步骤。',
    ]
    r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('release fix entry done')