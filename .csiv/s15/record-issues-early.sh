#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
TR=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/记录问题.py"
python3 "$TR" . major VERIFY "首轮公开平面基准 bbox 加速 2.49x 未达预登记 5x 判据" project "build/s15-rstar bench_spatial_index_dataset: flat bbox P50=0.150979 ms, rstar P50=0.0606735 ms (2.488x), radius 2.581x, nearest 2.418x, parity=ok; criterion=fail rc=1; leafCapacity=100 on clustered 135233 cities likely yields many false-positive candidates" "诊断 R*-tree 叶容量/候选过滤开销，优化实现使 bbox>=5x，不降低预登记阈值" || true
python3 "$TR" . minor DOC "价值台账 sprint 字段仍为 S13，S14 收口时未更新看板标题" project "docs/value-ledger.json sprint=S13-POSE-ISAM2-L3; docs/value-dashboard.md header still says 冲刺 S13-POSE-ISAM2-L3 after S14" "S15 更新 sprint 为 S15-RSTAR-L2-PUBLIC 并重生成看板" || true
tail -n 3 .csiv/issues.jsonl