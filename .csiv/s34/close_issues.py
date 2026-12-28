#!/usr/bin/env python3
import subprocess
from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
CLOSE = ROOT / '.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/关闭问题.py'
items = [
    ('评测基线探针语料未含新增 ADR',
     '已修：在 ADR-0001/规格卡/验证矩阵同时记录立项探针 0.6278/0.7201 与最终语料实测 0.6208/0.7143；回归用例为 test_rag_eval_dataset_passes_and_cli_reports_metrics、test_rag_eval_fails_on_missing_source_and_threshold_breach；规则为评测基线必须基于最终语料实测且阈值不得用于掩盖退化；门禁为 rag.py eval 与 S34 doc_audit；阈值 recall_at_k=0.90、mrr_at_k=0.55、ndcg_at_k=0.65，实测 1.0000/0.6208/0.7143。'),
    ('rag_embedding_config_drift 因新增 ADR 后索引陈旧失败',
     '已修：新增被索引文档后先执行 rag.py build，再复跑负向证明得 24/24 PASS；回归用例为 rag_eval_missing_source/rag_eval_threshold_breach/rag_eval_malformed_dataset 与 24 类 negative_proof；规则为文档/Agent 资产变更后必须 rag.py build→check→eval→负向/交付测试；门禁为 rag.py check 与 negative_proof.py；阈值 NEGATIVE_PROOF_OVERALL=0 且 RAG INDEX CHECK OK sources=58 chunks=1190。'),
    ('doc_audit 首轮 16 项 token 未对齐',
     '已修：审计断言改为实际拆分 token 并同步 ADR/报告/README/agent README 的简称、测试名与 1.8.0 说明；回归用例为 python .csiv/s34/doc_audit.py 与 S34 报告/ADR 断言；规则为审计 token 必须可在事实源中连续匹配且文档同步简称与测试名；门禁为 S34 doc_audit；阈值 0 error 且 S34 DOC AUDIT OK checks=404 jobs=12 runtime_jobs=13。'),
]
for keyword, resolution in items:
    proc = subprocess.run(
        ['python3', str(CLOSE), str(ROOT), '--match', keyword, '--resolution', resolution, '--strict'],
        cwd=str(ROOT), text=True, capture_output=True,
    )
    print(proc.stdout.strip())
    if proc.stderr.strip():
        print(proc.stderr.strip())
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)
print('closed S34 issues')