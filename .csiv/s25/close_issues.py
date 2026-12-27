import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('S25 基准首次构建失败：RangeSnapshot 漏声明 nearest_ms 字段',
     '已修：在 benchmarks/bench_spatial_index_airports.cpp 的 RangeSnapshot 补齐 double nearest_ms = 0.0; 并在 run_geo_queries 填充；build/s25-postgis 重编通过、基准 token 全过。沉淀为门禁规则：verify.sh 与矩阵构建以 /WX 全量编译并校验基准输出 token，check_tokens.py --mode postgis 将 nearest_ms_p50 数值纳入 token/数值门禁，防止字段缺失回归。'),
    ('S25 libpq NOTICE 与未 flush 的 stdout 交错打断持久化基准 token 行',
     '已修：在三个持久化测量入口（平面、geography 球面、geography 椭球持久化）调用前执行 std::cout.flush()；重跑后 NOTICE 独立成行，ourairports-public.log 109 行 token 完整，check_tokens.py --mode postgis tokens=62 missing=0。沉淀为门禁规则：verify.sh 用 check_tokens.py 对基准日志逐 token 严格校验，CI 两个后端作业以 grep -qx 校验独立行 token，NOTICE 不得混入数据行。'),
    ('S25 check_tokens 初版对 dataset 行 token 整行匹配造成假红',
     '已修：check_tokens.py 新增 SUBSTRING_TOKENS 规则，对 dataset 行内的 airports=86611 accepted=86611 skipped=0 与 reference_backend= 改用子串校验，其余独立 token 保持整行精确匹配；重跑 postgis tokens=62 zero tokens=50 均 missing=0。沉淀为门禁规则：verify.sh 与 doc_audit.py 统一调用 check_tokens.py，区分整行 token 与行内 token，避免对带前缀输出假红。'),
]
for match, resolution in items:
    r = subprocess.run([sys.executable, str(CLI), str(ROOT), '--match', match,
                        '--resolution', resolution, '--strict'],
                       cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())