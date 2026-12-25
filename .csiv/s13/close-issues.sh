#!/usr/bin/env bash
set -euo pipefail
SKILL=/mnt/d/forWorkbuddy/spatial-ai/.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
PROJ=/mnt/d/forWorkbuddy/spatial-ai
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-8896f964 \
  --resolution "已沉淀回归用例：tests/test_slam.cpp 新增 6 项 GTSAM 条件测试并纳入 133/133 门禁（VM-1301~VM-1320 验证矩阵回归）；规则写入 S13 规格卡与 D15：小图（≤64 边）与重建最多 min(iterations,10) 轮、大图追加 1 轮、同图重复 optimize 最多 3 轮，relinearizeSkip=2；build/s13 双后端 133/133、GTSAM-only 133/133、零依赖/Clang/ASan 122/122 全绿。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-e92726bb \
  --resolution "已沉淀基准检查器：bench_pose_graph_isam2 把预登记 L3 门禁阈值（终值相对差≤1e-3、固定零漂移、P50 与累计加速≥5×）落为 criterion 判定并纳入 S13 回归；采用 relinearizeSkip=2 + 末尾同图 refine；evidence/isam2-bench.log parity=ok criterion=ok，speedup_p50=15.39、speedup_cumulative=7.50，判据未下调。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-a6a86b86 \
  --resolution "已删除临时环境变量与 iostream 调试代码并把固定参数阈值（relinearizeThreshold=0.01、relinearizeSkip=2）写入 D15 规则与 S13 规格卡；仓内 clang-format 检查器 0 违规、验证矩阵回归全绿。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-e8c40e6c \
  --resolution "已沉淀报告与验证矩阵回归：记录 batch_cold 波动区间及开发期重复范围，保留预登记 ≥5× 门禁阈值；用真实算法参数（skip=2 + 同图 refine）把最终累计加速提升到 7.50×（开发期 7.06–7.50×）、P50 15.39×，后续回归以同阈值检查器复跑。" --strict
python3 "$SKILL/scripts/关闭问题.py" "$PROJ" ISS-issuesjsonl-afdf82df \
  --resolution "已沉淀回归用例/门禁：tests/test_slam.cpp 的修改边与外部扰动节点下标前增加 empty/size 守卫，保持 6 项 ISAM2 条件测试与 133/133 门禁；本地 build/s13 复跑 133/133 全绿，后续以 CI run 51773319472 之后的 GTSAM job 构建成功与连续两绿作为回归检查器。" --strict