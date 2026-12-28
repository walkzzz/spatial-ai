#!/usr/bin/env python3
import subprocess
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLOSE = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('ISS-issuesjsonl-1d12d593',
     '已修：CHANGELOG S32 条目同步 18 类负向证明与 18-class negative proof，重建 RAG 索引并复跑；规则为审计 token 与文档一致；门禁为 python .csiv/s32/doc_audit.py 与 RAG 索引 check；阈值 doc_audit 0 error 输出 S32 DOC AUDIT OK checks=268；回归用例为 test_agent_delivery.py 与 S32 doc_audit。'),
    ('ISS-issuesjsonl-c73a5d0a',
     '已修：overview §8 标题用 .csiv/s32/fix_overview.py 修正并通过 doc_audit；规则为编辑文档后复跑审计；门禁为 S32 doc_audit 与 RAG check；阈值 0 error / RAG INDEX CHECK OK；回归用例为交付测试 18 项与 S32 负向证明 18 类。'),
]
for issue_id, resolution in items:
    proc = subprocess.run(
        ['python3', str(CLOSE), str(ROOT), issue_id, '--resolution', resolution, '--strict'],
        cwd=str(ROOT), text=True, capture_output=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('closed S32 issues')