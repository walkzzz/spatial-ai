#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
mkdir -p "$HOME/tmp"; export TMPDIR="$HOME/tmp"
SK=".csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts"
python3 "$SK/关闭问题.py" . --strict --match "首轮公开平面基准 bbox" --resolution "已修并沉淀回归用例与门禁检查器：新增独立 RStarTreeSpatialIndex（RV_RSTAR 目录索引 1 坐标单位桶 + 桶内精确闭区间过滤 + nearest 桶概览/±D 精化）；tests/test_gis.cpp 新增 rstar_tree_matches_reference 与 spatial_index_rstar_backend_selection 用例钉住 parity/回退；bench_spatial_index_dataset 预登记阈值 radius>=2x、bbox>=5x 未下调，公开基准 parity=ok criterion=ok（13.33x/17.17x/10.87x）；verify.sh doc-audit 检查器校验通过。" || exit 1
python3 "$SK/关闭问题.py" . --strict --match "价值台账 sprint" --resolution "已修并固化门禁检查器：docs/value-ledger.json sprint 更新为 S15-RSTAR-L2-PUBLIC，ISpatialIndex 升 L2 并追加 S15 判据/实测/evidence；重生成 docs/value-dashboard.md；scripts/value_dashboard.py --check 退出 0，verify.sh doc-audit 检查器校验 sprint/level/报告链接通过。" || exit 1
python3 "$SK/关闭问题.py" . --strict --match "后台 shell 配额" --resolution "已处置并固化流程规则：每个转后台的 Bash 任务在 TaskOutput 等待完成后立即 TaskStop 回收；复杂命令落盘 .csiv/s15/*.sh 单次执行；S15 verify 全链复跑与收口任务均及时回收，配额恢复正常。" || exit 1
echo "=== triage after close ==="
python3 "$SK/关闭问题.py" . --triage