import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S24-OURAIRPORTS-SECOND-DATASET'
dp = ROOT / '.csiv/设计过程.jsonl'
phases = set()
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        obj = json.loads(line)
        if obj.get('task_id') == TASK:
            phases.add(obj.get('phase'))
if 'RETRO' not in phases:
    args = [
        sys.executable, str(CLI), str(ROOT), '--add',
        '--task-id', TASK, '--phase', 'RETRO',
        '--decision',
        'S24 复盘：交付 OurAirports 第二公开真实数据集零依赖 RFC4180 CSV 解析器、固定 commit/blob/SHA-256/bytes/lines 拉取脚本与 86,611 机场公开基准（Flat/RStarTree/RStarTreeBulkLoad + 可选平面 PostGIS parity），新增 3 项测试使零依赖/Clang/ASan 159、全后端 /WX 170；既有后端与 Auto 零修改、数据缓存不 vendor、不做版本 bump、ISpatialIndex 维持 L2。',
        '--alternatives',
        'A：把 OurAirports 扩展为 geography/spheroid/persistent/pool 第二数据集对照（超出本轮与 S24-R3 范围，登记为剩余 gap，弃）；B：把 12.8MB airports.csv vendor 进仓库（膨胀仓库且需同步，弃）；C：PostGIS 平面设速度阈值或宣称快于内存后端（本机 TCP 抖动且本轮仅 parity，弃）；D：应用自我迭代 --apply 修改共享 Skill（本轮只提案不应用，避免未走技能回归即改共享资产，弃）；均弃。',
        '--evidence',
        '事后复盘.py S24-OURAIRPORTS-SECOND-DATASET M -> issues=0 blocking=false closed=108/108，复盘报告 .csiv/复盘报告.md 与指纹存档 .csiv/复盘报告-S24-OURAIRPORTS-SECOND-DATASET-f29a1f9d.md；设计过程.py --check rc=0（15 条总记录，S24 五阶段齐全）、--render rc=0；度量.py observation.json -> insufficient-data rc=3（H=null，c/d/e/tau/tfb/f 未采集，loopValue.rate=0.4815，不填 0）；自我迭代.py rc=0 仅提案（PROP-026 等不 --apply）；公开基准 ourairports-public.log airports=86611 accepted=86611 skipped=0、overall_criterion=ok、postgis_criterion=ok；四套构建 159/159、170/170、159/159、159/159 且 ASan 无泄漏。',
        '--revisit-if',
        '若后续 Sprint 决定在 OurAirports 上扩展 geography/spheroid/persistent/pool 后端、更新固定 commit/SHA-256、修改查询生成/阈值或把未采集的覆盖率/e/Δ 反馈纳入度量，应重开 D26 并复跑 bench_spatial_index_airports、四套矩阵与回归；若自我迭代提案被采纳，须按 Skill 要求重跑全套回归后再应用。',
    ]
    r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('retro phase done')