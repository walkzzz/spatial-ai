#!/usr/bin/env bash
set -euo pipefail
SKILL=/mnt/d/forWorkbuddy/spatial-ai/.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
PROJ=/mnt/d/forWorkbuddy/spatial-ai
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-2ba62958 \
  --resolution "测试改为 nullptr,1 断言 InvalidArgument，并新增非空畸形缓冲返回空且 skipped=1 的用例断言；GeoNames 解析用例 4 项锁定边界，零依赖 122/122 回归通过。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-86a1b9ce \
  --resolution "run_radius/run_bbox 模板化为 template<typename IndexT>，暴力参考与索引共用同一查询路径；双后端 /WX 构建 127/127 回归通过。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-f61e4b7f \
  --resolution "S12 构建/验证脚本固化落盘 .csiv/s12/*.sh 经 wsl bash 执行（检查器口径：不经 PowerShell 内联传 rc），verify.sh 规则一条命令复跑全绿。" --strict