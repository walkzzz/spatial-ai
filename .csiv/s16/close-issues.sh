#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/关闭问题.py" . --match "Flat::nearest 最近 id" --strict \
  --resolution "已修复并沉淀回归用例：Flat::nearest 改用 bool found 判定，找到即写回 *distance；tests/test_gis.cpp 的 rstar_adaptive_metric_parity 回归用例覆盖负 id/重复 id 并与 RStarTree 做 id/距离 parity；verify.sh doc-audit 门禁检查器校验测试与基准日志。" || exit 1
python3 "$S/关闭问题.py" . --match "S16 新增测试初始 nearest" --strict \
  --resolution "已修复并沉淀回归用例：tests/test_gis.cpp 删除 nearest >= 0 的错误假设，改为两后端 id 相等且最小距离在 1e-9 容差内（允许并列），由 rstar_adaptive_metric_parity 回归用例与 verify.sh 检查器持续校验。" || exit 1