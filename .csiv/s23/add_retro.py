import json
import subprocess
import sys
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLI = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/设计过程.py'
dp = ROOT / '.csiv/设计过程.jsonl'
phases = set()
for line in dp.read_text(encoding='utf-8').splitlines():
    if line.strip():
        obj = json.loads(line)
        if obj.get('task_id') == 'S23-RSTAR-BULK-LOAD':
            phases.add(obj.get('phase'))
if 'RETRO' not in phases:
    args = [
        sys.executable, str(CLI), str(ROOT), '--add',
        '--task-id', 'S23-RSTAR-BULK-LOAD', '--phase', 'RETRO',
        '--decision',
        'S23 复盘：交付显式 RStarTreeBulkLoad 外部 STR 批量装载后端（构建 2.98/2.81×，查询 P50 慢于逐桶 RStarTree 如实披露、不宣称查询加速），新增 2 项测试使零依赖 156/全后端 167；修复 ASan 暴露的 S15 getData 载荷泄漏与 bulk 流载荷所有权；维持 ISpatialIndex L2、不替换 Auto/RStarTree、不做版本 bump。',
        '--alternatives',
        'A：撤回/隐藏 bulk-load 能力（外部接口评估已完成且构建收益真实，不必撤回，但必须披露查询延迟）；B：宣称查询加速或删除对照后端（实测 P50 慢 1.4–2.4×，选择诚实对照）；C：把 libspatialindex 加入 ASan 矩阵但忽略泄漏（会把已知 S15 缺陷带入交付，否决）；D：应用自我迭代 --apply 修改共享 Skill（本轮只提案不应用，避免未走技能回归即改共享资产）；均弃。',
        '--evidence',
        '事后复盘.py S23-RSTAR-BULK-LOAD M -> issues=0 blocking=false closed=104/104（含 S23 新增 2 项已 --strict 关闭：ISS-issuesjsonl-745dd8ed / e6191c21），复盘报告 .csiv/复盘报告.md 与指纹存档 8717ad37；设计过程.py --check rc=0（9 条 S23 阶段齐全）、--render rc=0；度量.py observation.json -> insufficient-data rc=3（H=null，c/d/e/tau/tfb/f 未采集，loopValue.rate=0.4615，不填 0）；自我迭代.py rc=0 仅提案（PROP-025 等不 --apply）；公开基准 rstar-bulk-public.log build_speedup=2.980930112/2.805902986、overall_criterion=ok；矩阵 156/156（零依赖、Clang、ASan 无泄漏）、167/167（全后端 /WX）。',
        '--revisit-if',
        '若后续 Sprint 决定优化 bulk-load 查询延迟、接入外部文件流式/磁盘存储或改 Auto 策略，应重开 D25 并复跑 bench_spatial_index_rstar_bulk 与全回归；若自我迭代提案被采纳，须按 Skill 要求重跑全套回归后再应用。',
    ]
    r = subprocess.run(args, cwd=ROOT, text=True, capture_output=True)
    print(r.returncode, r.stdout.strip(), r.stderr.strip())
    if r.returncode != 0:
        raise SystemExit(r.returncode)

report = ROOT / '.csiv/复盘报告-S23-RSTAR-BULK-LOAD-8717ad37.md'
if report.exists():
    add = '''

## S23 人工复盘结论（自我迭代决策与教训，仅写入本次指纹存档）

- **给可选依赖跑 ASan 的收益**：S23 预登记把 libspatialindex 纳入 Debug ASan/UBSan 路径后，直接暴露 S15 起 `IData::getData` 返回调用方拥有 `new[]` 拷贝未释放（40,412 bytes/1973 allocations）与 `BulkLoader` 不接管流载荷（24 bytes/6 allocations）两处真实内存泄漏；均以 `delete[]`/`unique_ptr<uint8_t[]>` 所有权修复并由 ASan 156/156 clean + 2 项新用例钉住。教训：带 C 句柄/第三方库的后端不能只在 Release `/WX` 下验证，ASan 应覆盖可选依赖矩阵。
- **预登记与诚实披露**：构建判据只要求 parity 与不劣化（`rstar_bulk_build_ms <= rstar_build_ms`），实测构建快 2.8–3.0×，但查询 P50 慢于既有 `RStarTree` 1.4–2.4×；报告、台账、CHANGELOG、过程概要、执行报告均如实披露且不宣称查询加速，保留逐桶 `RStarTree` 与既有 `Auto` 不替换。教训：新后端的价值判据要按声明口径验收，不能把构建收益外推成查询收益。
- **流程控制**：SPECIFY 首次因 PowerShell 内联转义漏记，已记录为 minor/process、改用 `.csiv/s23/add_design_process.py` 脚本补记并保留 doc_audit 五阶段检查与 `设计过程.py --check` 门禁；`verify.sh` 的回归 helper 与 token 二次校验保留真实退出码，不重蹈 S22 的 rc 吞噬；`度量.py` 如实返回 `insufficient-data`（rc=3，H=null），不填 0；`自我迭代.py` 仅生成提案（含 PROP-025 经验库条目）不 `--apply`，避免未走共享 Skill 全套回归即改动资产。
- **问题与闭环口径**：本轮新增 2 项问题均以 `--strict` 关闭，复盘 `closed=104/104`、`blocking=false`；`loopValue.rate=0.4615`（48/104）仍偏低，后续 Sprint 应把更多项目侧问题沉淀为可执行用例/门禁而非仅改代码。修复前 ASan 原始日志已被矩阵复跑覆盖，摘要保存在 `.csiv/s23/evidence/asan-before-summary.txt`，现存 `s23-asan-tests*.log` 均为修复后 clean，报告与执行报告按此口径引用，不虚构日志。
'''
    text = report.read_text(encoding='utf-8')
    if '## S23 人工复盘结论' not in text:
        report.write_text(text.rstrip() + add, encoding='utf-8')
        print('appended manual retro conclusions to fingerprint archive')
else:
    print('fingerprint archive not found:', report)
print('retro phase/archive done')