import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'


def run(args, check=True):
    r = subprocess.run([sys.executable, str(CLI), str(ROOT)] + args,
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if check and r.returncode != 0:
        raise SystemExit(r.returncode)
    return r


# Record the process issue first, then add the missing SPECIFY entry.
cli_record = ROOT / '.csiv/s23/../tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
r = subprocess.run([
    sys.executable, str(cli_record), str(ROOT), 'minor', 'SPECIFY',
    'S23 设计过程 SPECIFY 条目首次因 PowerShell 转义漏记，已补记并脚本化',
    'project', '.csiv/s23/detail_issue2.txt',
], cwd=ROOT, text=True, capture_output=True)
print(r.returncode, r.stdout.strip(), r.stderr.strip())

existing = set()
dp = ROOT / '.csiv/设计过程.jsonl'
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        obj = json.loads(line)
        if obj.get('task_id') == 'S23-RSTAR-BULK-LOAD':
            existing.add(obj.get('phase'))
print('existing S23 phases:', sorted(existing))

entries = [
    ('SPECIFY',
     'S23（补记）选定显式 RStarTreeBulkLoad 外部 STR 批量装载为 S23 范围：上游为 ISpatialIndex L2 next_action 的「评估 libspatialindex 外部 bulk-load 接口」，只新增显式后端并复用 S16 自适应分桶，不改 Auto、不替换 RStarTree、不做版本 bump；预登记零依赖/Clang/ASan 156、全后端 167，公开 GeoNames 基准两套 parity=ok 且 build 不劣化，ASan 覆盖 libspatialindex 路径。',
     'A：直接替换 RStarTree 为 bulk load（改变既有后端性能画像且丢失逐桶对照）；B：Auto 自动切换新后端（改变 Auto 既有语义且查询 P50 未验证）；C：接入外部文件/磁盘流式 bulk load（超出 L2 范围）；D：把新能力藏进 RStarTree 布尔开关而不暴露公开枚举（接口不可发现）；以上均弃。',
     '补记依据：实测 S16 RStarTree build_ms≈12–14（真实 135,233 城市）；docs/value-ledger.json ISpatialIndex.next_action 含 bulk-load；.csiv/s23/规格卡.md、任务卡.md、验证矩阵.md 已锁定预登记判据；RED 证据 .csiv/s23/evidence/red-build.log 显示 RStarTreeBulkLoad 未声明。',
     '若 libspatialindex 主版本/接口或桶策略变化，或需把 bulk load 扩展为磁盘/外部文件流式索引，重开规格并复跑公开基准。'),
    ('GREEN',
     'GREEN 采用显式 RStarTreeBulkLoad(false/true 构造) + BucketBulkStream 外部流式桶目录 + createAndBulkLoadNewRTree(BLM_STR, 0.7, 16, 16, 2, RV_RSTAR)，保留 RStarTree 逐桶路径与 Auto；read_payload/read_cell_payload 释放 getData 调用方拥有拷贝，流持有 unique_ptr<uint8_t[]> 载荷；新增 2 项测试并修复 ASan 暴露的 S15 泄漏。',
     'A：让 BulkLoader 释放流载荷（实测不释放导致 24 bytes/6 allocations 泄漏）；B：按桶逐点 insertData（S16 既有慢路径）；C：仅改 Auto 不建显式后端（不可对照）；均弃。',
     '.csiv/s23/evidence/green-tests.log 与 s23-postgis-tests.log -> 167 test(s), 0 failure(s)，2 项 rstar_bulk_load_* [PASS]；build/s23-zero-bench、s23-clang、s23-asan -> 156 test(s), 0 failure(s)；s23-asan-tests.log 与 s23-asan-tests-after-leakfix.log 均无 LeakSanitizer；.csiv/s23/evidence/red-build.log 为 RED 编译失败证据。',
     '若修改桶尺寸/占用、换 libspatialindex 主版本或改为磁盘存储管理器，重跑 ASan+libspatialindex 与公开基准。'),
    ('VERIFY',
     'VERIFY 维持预登记判据不下调：零依赖 156/156、全后端 /WX 167/167、Clang 18+PostGIS 156/156、ASan/UBSan+libspatialindex 156/156 无泄漏；公开基准 degree/metric 两套 parity=ok availability_criterion=ok criterion=ok 且 build_speedup>=1（实测 2.98/2.81）；零依赖/无库 available=0 expected=0 parity=ok criterion=ok；如实披露查询 P50 慢于既有 RStarTree，不宣称查询加速。',
     'A：对查询延迟设加速阈值或宣称查询优势（实测 P50 慢 1.4–2.4×）；B：对 build_speedup 设更紧阈值（CI 抖动风险）；C：只看编译/单测不看零依赖与 S16/S22 回归；D：忽略 ASan 泄漏（预登记要求覆盖 bulk 路径）；均弃。',
     '.csiv/s23/evidence/rstar-bulk-public.log -> cities=135233 accepted=135233 skipped=0 queries=100；build_speedup=2.980930112（12.878882 -> 4.320424 ms）/metric_build_speedup=2.805902986（12.599262 -> 4.490270 ms）；overall_criterion=ok；zero-rstar-bulk-public.log -> rstar_available=0 rstar_bulk_available=0 rstar_bulk_expected=0 parity=ok criterion=ok；rstar-regression-zero.log 与 rstar-regression-postgis.log -> parity=ok criterion=ok；s22-geo-persist-regression.log -> sphere_parity=ok spheroid_parity=ok reopen_count_ok=ok parity=ok criterion=ok；matrix-summary.txt 记录矩阵结果。',
     '若公开基准环境或固定数据 SHA-256 变化、libspatialindex 版本升级、或查询延迟成为优化目标，重新评估判据并复跑 verify.sh。'),
]
for phase, decision, alternatives, evidence, revisit in entries:
    if phase in existing:
        continue
    run(['--add', '--task-id', 'S23-RSTAR-BULK-LOAD', '--phase', phase,
         '--decision', decision, '--alternatives', alternatives,
         '--evidence', evidence, '--revisit-if', revisit])

# RETRO entry is added after retrospective is generated; placeholder not allowed.
print('add_design_process done (RETRO added separately)')