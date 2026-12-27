import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S25-OURAIRPORTS-POSTGIS-BACKENDS'
dp = ROOT / '.csiv/设计过程.jsonl'
existing = set()
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        o = json.loads(line)
        if o.get('task_id') == TASK:
            existing.add(o.get('phase'))
if 'RETRO' not in existing:
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', 'RETRO',
                        '--decision', 'S25 复盘：交付 OurAirports 第二数据集 PostGIS 后端对照基准（平面持久化、geography 球面/椭球临时与持久化、独立 Haversine/WGS84 Vincenty 参考、连接池临时表隔离/复用），仅改基准/CI/文档，不改库实现/Auto/不 vendor/不 bump；3 项过程问题（major 1：libpq NOTICE 与未 flush stdout 交错；minor 2：RangeSnapshot::nearest_ms 漏声明、check_tokens dataset 行整行匹配假红）全部修复并 --strict 关闭，累计 issues 112/112 closed、blocking=false；度量因 c/d/e/τ/tfb/f 未采集保持 H=null（incident: insufficient-data，rc=3 属口径预期），loopValue 0.50；自我迭代仅生成提案（含经验库记录 S25 问题）未应用；D27 记录球面/Vincenty 独立参考、ticks 表名、不设 PostGIS 速度阈值与 revisit trigger。',
                        '--alternatives', 'A：把未采集度量填 0 或估造（伪造观测、使 H 失真，弃）；B：为凑 CI/复盘而放宽 check_tokens/判据（改需求，弃）；C：手工改设计过程渲染件 .csiv/设计过程.md（违反单一持有，弃）；D：自动应用自我迭代提案（未跑全套回归，弃）。',
                        '--evidence', '.csiv/复盘报告.md 与 .csiv/issues.json（closed=112 total_all=112 blocking=false）；.csiv/s25/evidence/{retro.log,metrics.log,self-iter.log,design-process-check.log}；python3 .csiv/tools/.../scripts/度量.py . --input .csiv/s25/observation.json --write -> H=null status=insufficient-data rc=3；设计过程 --check 0、--render 更新 .csiv/设计过程.md。',
                        '--revisit-if', '若补齐 cΔ/逃逸率/反馈延迟/flaky/缺陷密度等度量采集、验证失败或复盘新增 major/blocker，重跑度量/复盘并复核 D27 判据。'],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)
print('RETRO appended')