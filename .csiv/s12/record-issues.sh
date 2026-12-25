#!/usr/bin/env bash
set -euo pipefail
SKILL=/mnt/d/forWorkbuddy/spatial-ai/.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
PROJ=/mnt/d/forWorkbuddy/spatial-ai
python3 "$SKILL/scripts/记录问题.py" "$PROJ" minor GREEN \
  "S12 边界测试误把非空畸形缓冲当成 InvalidArgument，首轮测试 1 项失败" project \
  "$PROJ/.csiv/s12/issue1-detail.txt"
python3 "$SKILL/scripts/记录问题.py" "$PROJ" minor GREEN \
  "bench_spherical_index_dataset 把 BruteForceIndex 传给 const ISphericalIndex& 导致编译失败" project \
  "$PROJ/.csiv/s12/issue2-detail.txt"
python3 "$SKILL/scripts/记录问题.py" "$PROJ" nit VERIFY \
  "WSL 内联命令中 PowerShell 提前处理 rc=\$? 导致构建脚本条件判断失效" project \
  "$PROJ/.csiv/s12/issue3-detail.txt"