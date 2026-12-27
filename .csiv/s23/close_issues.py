import json
import subprocess
import sys
from pathlib import Path

root = Path('/mnt/d/forWorkbuddy/spatial-ai')
jl = root / '.csiv/issues.jsonl'
seen = set()
kept = []
for line in jl.read_text(encoding='utf-8').splitlines():
    s = line.strip()
    if not s:
        continue
    obj = json.loads(s)
    if 'S23' not in obj.get('summary', ''):
        kept.append(s)
        continue
    key = (obj.get('severity'), obj.get('stage'), obj.get('summary'), obj.get('detail'))
    if key in seen:
        continue
    seen.add(key)
    kept.append(s)
jl.write_text('\n'.join(kept) + '\n', encoding='utf-8', newline='\n')
print('jsonl rows after S23 dedupe:', len(kept))

cli = root / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('S23 ASan 启用 libspatialindex 暴露 S15 载荷读取内存泄漏',
     '已修：read_payload/read_cell_payload 对 IData::getData 返回的调用方拥有 new[] 拷贝在 memcpy 后无条件 delete[]；BucketBulkStream 以 std::vector<std::unique_ptr<uint8_t[]>> payloads_ 持有同步 bulk load 载荷（BulkLoader 不接管释放）。证据：ASAN_OPTIONS=detect_leaks=1 build/s23-asan/tests/spatialai_tests -> 156 test(s), 0 failure(s) 且无 LeakSanitizer（.csiv/s23/evidence/s23-asan-tests.log、s23-asan-tests-after-leakfix.log）；修复前实测 40,412 bytes/1973 allocations 与随后 24 bytes/6 allocations（修复前日志被矩阵复跑覆盖，摘要见 .csiv/s23/evidence/asan-before-summary.txt）。沉淀：2 项 rstar_bulk_load_* 用例与既有 spatial_index_contract_all_backends 钉住读取路径；ASan 矩阵覆盖 libspatialindex 路径。'),
    ('S23 设计过程 SPECIFY 条目首次因 PowerShell 转义漏记',
     '已补记 SPECIFY（标注补记）并改用 .csiv/s23/add_design_process.py 脚本调用 设计过程.py --add 追加 GREEN/VERIFY/RETRO；doc_audit.py 校验 S23 五阶段存在，verify.sh 调 设计过程.py --check 门禁。'),
]
for match, res in items:
    args = [sys.executable, str(cli), str(root), '--match', match, '--resolution', res, '--strict']
    r = subprocess.run(args, cwd=root, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())