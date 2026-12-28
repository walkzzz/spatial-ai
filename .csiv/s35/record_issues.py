#!/usr/bin/env python3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py'
issues = [
    ('minor', 'SPECIFY',
     'S35 摘要立项基线 0.6250/0.7180 未含全部 S35 文档，最终语料为 0.6319/0.7237',
     'project',
     '立项与首次生成 eval-summary.json 时仅新增 ADR-0002/部分文档，实测 RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6250 ndcg_at_k=0.7180；完成 overview §4.37、报告、roadmap/sprints/README/CHANGELOG/KB/Skills 等全部 S35 文档同步并重建索引后，最终语料实测为 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237。已按最终语料重新生成 agent/rag/eval-summary.json 并回写全部当前 S35 文档，S34 历史基线 0.6208/0.7143 文档未改；阈值 0.90/0.55/0.65 保持不变且仍有余量，未放宽阈值。'),
    ('minor', 'VERIFY',
     'S35 doc_audit 首轮 3 项 token 未对齐（evaluation.passed 字面量、Skills 缺 26 项、ADR 缺 NEGATIVE_PROOF_OVERALL=0）',
     'project',
     '首跑 python .csiv/s35/doc_audit.py 报 3 errors：eval_summary.py 实际断言为 evaluation["passed"] 而非字符串 "evaluation.passed"；agent/skills/spatial-ai/SKILL.md 摘要段未写 RAG 测试 26 项；docs/adr-0002-rag-eval-summary-mcp.md 验证段未写 NEGATIVE_PROOF_OVERALL=0。修正 doc_audit 断言为实际事实源 token，并补齐 Skill 测试计数与 ADR 负向证明 token；重建索引/摘要后复跑输出 S35 DOC AUDIT OK checks=477 jobs=12 runtime_jobs=13。'),
    ('nit', 'VERIFY',
     'S35 文档同步脚本首轮 3 处锚点与现状不匹配',
     'project',
     'S35 sync_docs.py 首轮因 overview §3 S34 表格行措辞与脚本假设不一致失败；第二次因 agent/README.md 并无 | RAG | 组件表格行失败；第三次因 spatial-ai-release SKILL.md 写“独立执行”而非“独立作业执行”失败。逐项以真实文件内容校正锚点并保留 CRLF，补充脚本对已同步文件的幂等跳过与 Skill/README 实际行后一次通过；未覆盖任何历史存档。'),
]
for sev, stage, summary, target, detail in issues:
    detail_file = ROOT / '.csiv/s35/evidence' / f'issue-{sev}-{stage}-detail.txt'
    detail_file.write_text(detail, encoding='utf-8')
    proc = subprocess.run(
        [sys.executable, str(SKILL), str(ROOT), sev, stage, summary, target, str(detail_file)],
        cwd=str(ROOT), text=True, capture_output=True, encoding='utf-8',
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('recorded 3 S35 issues')