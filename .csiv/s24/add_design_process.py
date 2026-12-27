import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S24-OURAIRPORTS-SECOND-DATASET'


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
print('existing S24 phases:', sorted(existing))

entries = [
    ('SPECIFY',
     'S24 选定 OurAirports public domain airports.csv 作为第二公开真实数据集：范围限定为零依赖 RFC4180 CSV 解析器（ourairports.hpp/cpp）+ 固定 commit/blob/SHA-256/bytes/lines 拉取脚本 + 86,611 机场公开基准（Flat/RStarTree/RStarTreeBulkLoad，可选平面 PostGIS parity）+ 3 项测试（零依赖/Clang/ASan 159，全后端 /WX 170）+ CI 两作业步骤/artifact；不改任何后端实现与 Auto、不 vendor 数据、不做版本 bump、ISpatialIndex 维持 L2。',
     'A：用 OSM POI 数据（Overpass/巨大可变文件、许可与固定校验复杂，弃）；B：把 airports.csv vendor 进仓库（12.8MB 数据膨胀且需同步，弃）；C：只在报告里引用第二数据集而不落地可复跑解析器/拉取脚本/基准（无法复现，弃）；D：同时扩展到 geography/spheroid/persistent/pool 第二数据集对照（超出本轮范围，留作 gap，弃）；均弃。',
     '规格卡/任务卡/验证矩阵 .csiv/s24/{规格卡.md,任务卡.md,验证矩阵.md} 已锁定 S24-R1..R4、T1–T3、VM-2401..2409；docs/value-ledger.json ISpatialIndex.next_action 首项“扩展第二公开真实数据集（如 OSM POI）对照”；RED 证据 .csiv/s24/evidence/red-build.log 显示 ourairports.hpp: No such file or directory。',
     '若 OurAirports 许可/结构变化、需要第二数据集覆盖 geography/persistent/pool 后端、或固定 commit/SHA-256 更新，重开 D26 并复跑基准与回归。'),
    ('PLAN',
     'PLAN 确定解析器按 RFC4180 状态机处理引号逗号/双引号转义/引号内换行/CRLF/LF/BOM/空行并按表头名映射必需列，畸形行计 skipped、缺列/未闭合引号 INVALID_ARGUMENT、文件缺失 NOT_FOUND；拉取脚本固定 GitHub API immutable blob 端点（避开实测超时的 raw.githubusercontent.com）并校验 SHA-256/bytes/lines；基准固定种子 20261227、80 机场+20 全球均匀查询、degree 与 ×10,000 metric 两套，预登记 radius P50 加速 >=2x、bbox >=5x、build_speedup>=1，PostGIS 仅 parity/availability 不设速度阈值。',
     'A：简单按逗号切分（真实数据含引号内逗号/换行会错列，弃）；B：引入第三方 CSV 库（违背零依赖基线，弃）；C：从 raw.githubusercontent.com 直接拉取（WSL 实测超时挂起，弃）；D：对 PostGIS 设速度阈值或宣称快于内存后端（本机 TCP 抖动且本轮仅补第二数据集 parity，弃）；E：只测一遍不设固定种子/校验和（结果不可复现，弃）；均弃。',
     '.csiv/s24/evidence/fetch-ourairports-verify.log -> ok airports.csv ee6189b7f993f706271d5b12b9b8fd867c5676bb1d9d33b992a04985a71e909a bytes=12794777 lines=86612；.csiv/s24/evidence/ourairports-public.log -> airports=86611 accepted=86611 skipped=0 queries=100 airport_queries=80 uniform_queries=20；.csiv/s24/evidence/zero-ourairports-public.log -> 零依赖回退。',
     '若真实数据出现解析器未覆盖的合法 CSV 形态、CI runner 网络端点不可达或查询生成/阈值需变更，调整实现或判据并重跑 fetch/benchmark。'),
    ('GREEN',
     'GREEN 落地零依赖解析器与拉取脚本，新增 3 项测试与 bench_spatial_index_airports，CI spatialindex-backend/postgis-backend 接入拉取、基准与 artifact；解析器实现 RFC4180 状态机与表头映射，完整 OurAirports 解析 86,611 accepted/0 skipped；既有后端实现与 Auto 零修改。',
     'A：修改/扩展现有 GeoNames 解析器以兼容两种 CSV（耦合两数据集并可能回归既有基准，弃）；B：在库代码里发起网络下载（引入网络依赖与不可控失败面，弃）；C：把基准只放本地脚本不接 CI（无法持续防回退，弃）；均弃。',
     '.csiv/s24/evidence/s24-zero-bench-tests.log -> 159 test(s), 0 failure(s)；s24-postgis-tests.log -> 170 test(s), 0 failure(s)；s24-clang-tests.log -> 159 test(s), 0 failure(s)；s24-asan-tests.log -> 159 test(s), 0 failure(s)；四套均含 3 项 ourairports_* [PASS]。',
     '若解析器/SQL/基准或 CI 作业结构变化，重跑四套构建、ASan 与两套 OurAirports 基准。'),
    ('VERIFY',
     'VERIFY 维持预登记判据不下调：四套构建 159/159、170/170、159/159、159/159 且 ASan 无泄漏；OurAirports 两套 memory 后端 parity/availability/query/build/criterion 与整体 overall_criterion=ok，PostGIS+DSN 追加平面 parity/availability 判据，零依赖/无 DSN available=0 expected=0 判据 ok；S23 bulk-load、S16 dataset、S22 geography 持久化回归不回退；如实披露实测数值而非仅宣称通过。',
     'A：PostGIS 平面设速度阈值或宣称优于内存后端（弃）；B：零依赖构建配置默认开启 PostGIS/SpatialIndex 以便测试（违背零依赖基线，弃）；C：只看测试数不看基准 token/回归日志（可能静默回退，弃）；D：只重生成 ledger 不重新生成 value-dashboard.md 就宣称看板更新（已作为 nit 记录并修正，弃）；均弃。',
     '.csiv/s24/evidence/ourairports-public.log -> degree build Flat 0.991763/RStarTree 10.510834/Bulk 4.072628 ms，build_speedup=2.580848042，radius_speedup=12.32588348，bbox_speedup=16.17453064；metric build_speedup=2.706752337，radius_speedup=22.6431631，bbox_speedup=12.00565135；postgis_available=1 postgis_parity=ok postgis_criterion=ok overall_criterion=ok；zero-ourairports-public.log -> rstar_available=0 postgis_available=0 parity=ok metric_parity=ok postgis_parity=ok criterion=ok overall_criterion=ok。',
     '若 CI 运行环境或固定数据导致阈值/parity 失败，复核预登记判据与文档披露，不静默放宽阈值。'),
]
for phase, decision, alternatives, evidence, revisit in entries:
    if phase in existing:
        continue
    run(['--add', '--task-id', TASK, '--phase', phase,
         '--decision', decision, '--alternatives', alternatives,
         '--evidence', evidence, '--revisit-if', revisit])
print('add_design_process done (RETRO added separately)')