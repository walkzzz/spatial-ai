#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai
SK="/mnt/c/Users/Administrator/AppData/Local/Doubao/User Data/Profile 4/.doubao/agent_mode/workspace/.user_skills/controlled-sdd-tdd-cybernetics-engineering"
python3 "$SK/scripts/设计过程.py" /mnt/d/forWorkbuddy/spatial-ai --add \
  --task-id S23-RSTAR-BULK-LOAD --phase PLAN \
  --decision 'RStarTreeBulkLoad 复用 S16 自适应分桶与桶内精确过滤，仅把桶目录写入从逐桶 insertData 改为 IDataStream + createAndBulkLoadNewRTree(BLM_STR, RV_RSTAR)。' \
  --alternatives 'A：对原始点直接 bulk-load 为点级树（弃因：改变 RStarTree 自适应分桶与精确过滤语义，无法保证与 S16 parity）；B：接入外部磁盘 IDataStream/持久化树（弃因：超出 S23 非目标且引入临时文件生命周期）。' \
  --evidence '.csiv/s23/evidence/red-build.log -> tests/test_gis.cpp:445/463 error: RStarTreeBulkLoad is not a member; 现有 RStarTree 逐桶构造位于 modules/gis/src/spatial_index_backends.cpp' \
  --revisit-if '若 BLM_STR 桶目录装载无法通过 ASan/UBSan 或公开基准 build_speedup < 1.00，则回退逐桶路径并保留评估结论。'