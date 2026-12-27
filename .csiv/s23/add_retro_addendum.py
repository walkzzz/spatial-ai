import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
report = ROOT / '.csiv/复盘报告-S23-RSTAR-BULK-LOAD-a7fe3185.md'
add = '''

## S23 人工复盘结论（自我迭代决策与教训，仅写入本次指纹存档）

- **给可选依赖跑 ASan 的收益**：S23 预登记把 libspatialindex 纳入 Debug ASan/UBSan 路径后，直接暴露 S15 起 `IData::getData` 返回调用方拥有 `new[]` 拷贝未释放（40,412 bytes/1973 allocations）与 `BulkLoader` 不接管流载荷（24 bytes/6 allocations）两处真实内存泄漏；均以 `delete[]`/`unique_ptr<uint8_t[]>` 所有权修复并由 ASan 156/156 clean + 2 项新用例钉住。教训：带 C 句柄/第三方库的后端不能只在 Release `/WX` 下验证，ASan 应覆盖可选依赖矩阵。
- **预登记与诚实披露**：构建判据只要求 parity 与不劣化（`rstar_bulk_build_ms <= rstar_build_ms`），矩阵实测构建快 2.8–3.0×，但查询 P50 慢于既有 `RStarTree` 1.4–2.4×；verify 复跑亦略慢（degree P50 0.0103975/0.0136615/0.0136335 vs 0.0085045/0.0100575/0.009128 ms；metric 0.009558/0.0109695/0.011819 vs 0.009237/0.0088035/0.0103035 ms）。报告、台账、CHANGELOG、过程概要、执行报告均如实披露且不宣称查询加速，保留逐桶 `RStarTree` 与既有 `Auto` 不替换。教训：新后端的价值判据要按声明口径验收，不能把构建收益外推成查询收益。
- **流程控制**：SPECIFY 首次因 PowerShell 内联转义漏记，已记录为 minor/process、改用 `.csiv/s23/add_design_process.py` 脚本补记并保留 doc_audit 五阶段检查与 `设计过程.py --check` 门禁；verify 首跑 doc_audit 因 environment-matrix 缺 `createAndBulkLoadNewRTree` 精确 token 失败（nit/VERIFY，ISS-issuesjsonl-91bfb772），补 token 后 doc_audit OK 并重跑 verify.sh 至 VERIFY_OVERALL=0；`verify.sh` 的回归 helper 与 token 二次校验保留真实退出码，不重蹈 S22 的 rc 吞噬；`度量.py` 如实返回 `insufficient-data`（rc=3，H=null），不填 0；`自我迭代.py` 仅生成提案（含 PROP-025 经验库条目）不 `--apply`，避免未走共享 Skill 全套回归即改动资产。
- **问题与闭环口径**：本轮新增 3 项问题（1 major、1 minor、1 nit）均以 `--strict` 关闭，复盘 `closed=105/105`、`blocking=false`；`loopValue.rate=0.4667`（49/105）仍偏低，后续 Sprint 应把更多项目侧问题沉淀为可执行用例/门禁而非仅改代码。修复前 ASan 原始日志已被矩阵复跑覆盖，摘要保存在 `.csiv/s23/evidence/asan-before-summary.txt`，现存 `s23-asan-tests*.log` 均为修复后 clean，报告与执行报告按此口径引用，不虚构日志。
'''
if report.exists():
    body = report.read_text(encoding='utf-8')
    if '## S23 人工复盘结论' not in body:
        report.write_text(body.rstrip() + add, encoding='utf-8')
        print('appended conclusions to a7fe3185')
else:
    print('latest fingerprint archive missing')

args = [
    sys.executable, str(CLI), str(ROOT), '--add',
    '--task-id', 'S23-RSTAR-BULK-LOAD', '--phase', 'RETRO',
    '--decision',
    'S23 复盘补记（第 2 条 RETRO）：verify 首跑 doc_audit 发现 environment-matrix §27 缺 createAndBulkLoadNewRTree 精确 token（nit/VERIFY，ISS-issuesjsonl-91bfb772），已将环境矩阵结论补齐并通过 doc_audit.py -> DOC AUDIT OK、重跑 verify.sh 全链 VERIFY_OVERALL=0；复盘计数更新为 closed=105/105、blocking=false，loopValue.rate=0.4667（49/105），人工结论写入最新指纹存档 a7fe3185，前一指纹存档 8717ad37 保留不覆盖。',
    '--alternatives',
    'A：不记录 doc_audit 失败仅改文档（违反 issue 落盘纪律）；B：降低 doc_audit token 检查以放行（放宽判据=改需求）；C：覆盖旧指纹存档 (违反 v1.12 永不覆盖)；D：用 0 填充缺失度量项（禁止，保持 insufficient-data）；均弃。',
    '--evidence',
    'record_close_issue3.py -> ISS-issuesjsonl-91bfb772 recorded/closed --strict；python3 .csiv/s23/doc_audit.py -> DOC AUDIT OK；.csiv/s23/verify.sh -> VERIFY_OVERALL=0（verify-summary.txt 全 0，含 doc_audit=0、postgis_tests=0、rstar_bulk_bench=0、zero_rstar_bulk_bench=0、回归=0）；retro-metrics.sh -> closed=105/105 blocking=false；metrics -> insufficient-data rc=3 loopValue.rate=0.4667；指纹存档 .csiv/复盘报告-S23-RSTAR-BULK-LOAD-a7fe3185.md。',
    '--revisit-if',
    '若后续 verify 复跑再出现 doc_audit/基准 token 失败，记录新 issue 并复跑全链；若阈值/度量补齐 cΔ/e/tfb，重算 H 并更新执行报告与 state。',
]
r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
print(r.returncode, r.stdout.strip(), r.stderr.strip())