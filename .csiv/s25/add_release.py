import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S25-OURAIRPORTS-POSTGIS-BACKENDS'
dp = ROOT / '.csiv/设计过程.jsonl'
exists = False
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        o = json.loads(line)
        if o.get('task_id') == TASK and o.get('phase') == 'RELEASE':
            exists = True
if not exists:
    args = [
        sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', 'RELEASE',
        '--decision',
        'S25 发布收口：首提交 eab83dc 推送后 CI run 52078962836 12/12 jobs success；首绿记录提交 3bf4747 推送后 CI run 52079407392 再次 12/12 jobs success，达成连续两绿；spatialindex-backend 与 postgis-backend 的 OurAirports 拉取、S25 新 token 断言与 ourairports-benchmark.txt artifact 上传均通过；两后端 artifact 抽取确认 airports=86611 accepted=86611 skipped=0、postgis_persistent_built_rows/reopened_rows=86611、geography 与 geography_spheroid 持久化 built_rows/reopened_rows=86611、postgis_pool_created=1/reused=10、overall_criterion=ok，零依赖作业新 PostGIS 后端全部 available=0 expected=0 parity=ok criterion=ok；记录两绿与证据到 .csiv/s25/ci-two-green.json、执行报告与 state，保留 ISpatialIndex L2、不做版本 bump、不 vendor 数据。',
        '--alternatives',
        'A：只保留四次本地构建与本地基准、不等远程 CI 两绿（缺少真实 PostgreSQL/PostGIS 服务容器与 GitHub runner 环境证据，弃）；B：为缩短 CI 把新 PostGIS 基准步骤设为可失败或删除（丢弃持续门禁且违背预登记 C6，弃）；C：在 CI 注入 GITHUB_TOKEN 或改单端点拉取（本次固定数据拉取已稳定，额外凭据增加暴露面，弃）；D：给 PostGIS 后端加速度阈值以宣称性能优势（实测慢于进程内 Flat/RStarTree 且会制造不稳定假红，弃）；E：把 airports.csv vendor 进仓库避免拉取（12.8MB 数据膨胀且违背不 vendor 约束，弃）；均弃。',
        '--evidence',
        'gh run view 52078962836 --json databaseId,headSha,status,conclusion,jobs -> head eab83dc, completed success 12/12; gh run download 52078962836 -n spatialindex-backend/-n postgis-backend -> ci-ourairports-*-extract-run1.txt 零缺失 token；gh run view 52079407392 --json databaseId,headSha,status,conclusion,jobs -> head 3bf4747, completed success 12/12; gh run download 52079407392 -> ci-ourairports-*-extract-run2.txt 零缺失 token；证据落盘 .csiv/s25/evidence/ci-run-52078962836.json、ci-run-52079407392.json、ci-jobs-summary-run1.txt、ci-jobs-summary-run2.txt、ci-artifacts-run1/、ci-artifacts-run2/、.csiv/s25/ci-one-green.json、ci-two-green.json；本地 verify.sh VERIFY_OVERALL=0、doc_audit DOC AUDIT OK、value_dashboard --check rc=0。',
        '--revisit-if',
        '若 GitHub Actions 作业数变化、OurAirports 固定数据拉取多端点失联、PostgreSQL/PostGIS 服务容器版本漂移、或新基准 token 断言出现漂移/抖动，复核 ci_extract.py 必需 token 列表、CI 断言与固定数据校验，并重新取证两绿；不静默删除后端基准步骤或放宽阈值为 0 掩盖失败。',
    ]
    r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('release entry done')