import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
TASK = 'S25-OURAIRPORTS-POSTGIS-BACKENDS'
dp = ROOT / '.csiv/设计过程.jsonl'
existing = set()
if dp.exists():
    for line in dp.read_text(encoding='utf-8').splitlines():
        if line.strip():
            o = json.loads(line)
            if o.get('task_id') == TASK:
                existing.add(o.get('phase'))
print('existing:', sorted(existing))


def add(phase, decision, alternatives, evidence, revisit):
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--add', '--task-id', TASK, '--phase', phase,
                        '--decision', decision, '--alternatives', alternatives,
                        '--evidence', evidence, '--revisit-if', revisit],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)


if 'GREEN' not in existing:
    add('GREEN',
        'GREEN 在 bench_spatial_index_airports.cpp 落地 S25 七类扩展并保持库生产代码/解析器/后端/Auto 零改动：平面 PostGISPersistent 表名前缀由 PLAN 草稿 persist_<pid>_<epoch> 调整为 spatialai_bench_airport_p_<ticks>（同时 geography 持久化采用 spatialai_bench_airport_gp_<ticks> / _gpe_<ticks>），用单调 ticks 后缀在 58 字节白名单内保证唯一并与 PID 复用解耦；新增独立 Haversine（R=6371008.8 m）与 WGS84 Vincenty inverse 暴力参考、临时 geography parity、持久化 geography 重开 parity、连接池默认配置/重置/临时表隔离探针；对首次构建漏声明 RangeSnapshot::nearest_ms、libpq NOTICE 与 stdout 交错、check_tokens dataset 行整行匹配三项过程问题即时修复并记录。',
        'A：沿用 PLAN 草稿 table 名 persist_<pid>_<epoch>（PID 可复用且长度更长，弃）；B：在库内新增/修改持久化 API 以方便基准（超出 S25 范围，弃）；C：用固定表名避免 ticks（并发/残留冲突，弃）；D：把 NOTICE 重定向丢弃而非 flush stdout（会隐藏服务端提示且依赖 stderr 顺序，弃）；E：对缺失 token 放宽整行校验而非修 check_tokens（降低门禁强度，弃）。',
        'benchmarks/bench_spatial_index_airports.cpp 新增 624 行（已 clang-format）；.csiv/s25/evidence/ourairports-public.log 显示 table=spatialai_bench_airport_p_63912152622665 / spatialai_bench_airport_gp_63923294787173 / spatialai_bench_airport_gpe_63929585664954，四套矩阵测试 159/159、170/170、159/159、159/159，matrix_overall=0。',
        '若表名规则/白名单长度变化、ticks 并发冲突或基准再次与库表命名约定冲突，重开 D27 并复跑四套矩阵。')
if 'VERIFY' not in existing:
    add('VERIFY',
        'VERIFY 维持预登记判据不下调：四套构建 159/159（零依赖+bench）、170/170（PostGIS+Ceres+GTSAM+libspatialindex /WX+bench+DSN）、159/159（Clang 18+PostGIS）、159/159（ASan/UBSan+libspatialindex 无泄漏），3 项 ourairports_* 用例全 PASS；公开 OurAirports 基准 memory 两套判据保持 ok，PostGIS 平面临时/持久化、geography 球面/椭球临时/持久化全部 available=1 expected=1 parity=ok reopen_count_ok=ok dropped=1 criterion=ok，独立参考 reference_backend=bruteforce_spherical|bruteforce_wgs84_vincenty，连接池 created=1 reused=10 in_use=0 temp_isolation_ok=ok reuse_ok=ok criterion=ok，overall_criterion=ok；零依赖/无 DSN 全部新后端 available=0 expected=0 parity=ok criterion=ok 且 overall_criterion=ok；check_tokens postgis 62 / zero 50 token 全过；S23/S16/S22 回归 rc=0；文档链与 doc_audit、看板 --check 均通过。',
        'A：为让 PostGIS 指标好看而降低/取消 parity 判据或改参考容差（改需求，弃）；B：只跑 PostGIS 矩阵不跑零依赖/Clang/ASan（缺少回退与内存安全证据，弃）；C：用历史 S24 日志冒充 S25（不可审计，弃）；D：把未采集的 CSIV 度量填 0（伪造观测，弃）。',
        '.csiv/s25/evidence/{s25-postgis-tests.log,s25-zero-bench-tests.log,s25-clang-tests.log,s25-asan-tests.log,ourairports-public.log,zero-ourairports-public.log,ourairports-tokens.log,zero-ourairports-tokens.log,ourairports-metrics.json}；verify-summary.txt 由 verify.sh 生成后回填；issues 3 项已 --strict 关闭（issues.jsonl/issues.json 同步）。',
        '若 OurAirports 数据版本、PostGIS/libpq/libspatialindex 主版本、查询生成器或阈值变化，重跑 S25 verify 与 D27 回归并更新证据。')
print('append_dp GREEN/VERIFY done')