import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S25-OURAIRPORTS-POSTGIS-BACKENDS'


def run(args, check=True):
    r = subprocess.run([sys.executable, str(CLI), str(ROOT)] + args,
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if check and r.returncode != 0:
        raise SystemExit(r.returncode)
    return r


existing = set()
dp = ROOT / '.csiv/设计过程.jsonl'
if dp.exists():
    for line in dp.read_text(encoding='utf-8').splitlines():
        if line.strip():
            obj = json.loads(line)
            if obj.get('task_id') == TASK:
                existing.add(obj.get('phase'))
print('existing S25 phases:', sorted(existing))

entries = [
    ('SPECIFY',
     'S25 在 S24 OurAirports 第二公开数据集基准上扩展 PostGIS 后端对照：保留既有 degree/metric Flat/RStarTree/RStarTreeBulkLoad 与平面 PostGIS 判据，追加平面 PostGISPersistent 重开生命周期、PostGISGeography 与 PostGISGeographySpheroid 对独立 Haversine/WGS84 Vincenty 参考的 parity、postgis_geography_persistent 与 postgis_geography_spheroid_persistent 重开 parity、以及连接池配置/复用/临时隔离对照；仅改 benchmarks/bench_spatial_index_airports.cpp、CI、文档与 CSIV，不改库生产代码/解析器/后端实现/Auto，不 vendor 数据，不做版本 bump，ISpatialIndex 维持 L2，测试计数维持零依赖/Clang/ASan 159、全后端 /WX 170。',
     'A：新增独立 OurAirports PostGIS 基准可执行文件并在 CMake/CI 增加新目标（增加构建面与 CI 作业复杂度，弃）；B：修改库后端实现或在基准中放宽/绕过既有判据（掩盖真实语义差异，弃）；C：对 PostGIS 后端设置速度阈值或宣称快于内存后端（本机 TCP 抖动且本轮仅补后端语义/生命周期对照，弃）；D：vendor OurAirports 数据进仓库（12.8MB 数据膨胀并需同步，弃）；E：把 PostGIS 步骤加入零依赖/Clang/ASan 构建（违背零依赖基线，弃）；F：只测一遍或不设固定参考容差（不可复现或误判边界，弃）；均弃。',
     '.csiv/s25/{规格卡.md,任务卡.md,验证矩阵.md} 已锁定 S25-R1..R4、T1–T3、VM-2501..2507；docs/value-ledger.json ISpatialIndex.next_action 指向第二公开数据集扩展；docs/decisions.md D26 revisit trigger 要求在 OurAirports 上覆盖 geography/spheroid/persistent/pool 时另开 ADR；RED 证据 .csiv/s25/evidence/red-tokens-postgis.log (mode=postgis tokens=53 missing=36) 与 red-tokens-zero.log (mode=zero tokens=40 missing=23)。',
     '若 OurAirports 数据/后端口径变化、新增 PostGIS 后端需进入第二数据集基准、或连接池配置/持久化表名规则变化，重开 D27 并更新判据与证据。'),
    ('PLAN',
     'PLAN 确定在 bench_spatial_index_airports 内按固定顺序执行：连接池默认配置与临时隔离探针，临时 Flat/RStarTree/RStarTreeBulkLoad（维持 S24 判据），平面临时 PostGIS 与平面持久化 PostGISPersistent（唯一表 spatialai_bench_airport_persist_<pid>_<epoch>，86,611 行、销毁同名重开、校验 built_rows=reopened_rows=86611、与 Flat parity、结束 drop_table），球面 PostGISGeography 与椭球 PostGISGeographySpheroid（临时表，vs 独立 Haversine(R=6371008.8m)/WGS84 Vincenty 暴力参考，nearest 容差分别 max(1e-3,1e-9*max) 与 max(1e-2,1e-9*max)），球面/椭球持久化重开 parity，最后输出连接池统计；配置 DSN 时必须 available=1 expected=1 parity=ok reopen_count_ok=ok dropped=1 criterion=ok，无 DSN/零依赖 allow available=0 expected=0 parity=ok criterion=ok；仅报告 P50/P85/P95 不设速度阈值，token 由 .csiv/s25/check_tokens.py 严格校验。',
     'A：在基准里按表名复用固定表名（残留冲突/并发冲突，弃）；B：持久化验收只看行数不重开查询 parity（无法证明表持久化语义，弃）；C：sphere 用平面近似或 spheroid 复用球面参考（参考模型不一致，弃）；D：池验收只看 created 不看 in_use==0 与临时隔离（泄漏/隔离回退不可见，弃）；E：输出精确小数浮点值作为判据（跨平台不稳定，改为 tolerance 下 parity=ok 判据，弃）；F：按轮次跳过可用性 expected 判定（会掩盖 DSN 配置后后端不可用，弃）；均弃。',
     'RED 证据 .csiv/s25/evidence/red-benchmark-postgis.log 与 red-benchmark-zero.log 为 S24 构建旧输出；.csiv/s25/check_tokens.py --mode postgis/zero 当前分别缺 36/23 个目标 token（red-tokens-postgis.log / red-tokens-zero.log）；S24 基线基准与测试命令见 .csiv/s24/verify.sh。',
     '若 OurAirports 86,611 行在 PostGIS geography/spheroid/persistent 上运行时间过长、连接池统计口径与 S21 不一致、或独立 Vincenty/Haversine 参考与后端 tolerance 不符，需复核实现/公式并重跑 RED 与四套构建。'),
]

for phase, decision, alternatives, evidence, revisit in entries:
    if phase in existing:
        continue
    run(['--add', '--task-id', TASK, '--phase', phase,
         '--decision', decision, '--alternatives', alternatives,
         '--evidence', evidence, '--revisit-if', revisit])
print('add_design_process S25 SPECIFY/PLAN done')