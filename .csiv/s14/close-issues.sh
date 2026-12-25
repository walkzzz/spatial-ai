#!/usr/bin/env bash
set -o pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
SKILL=.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
close() {
  python3 "$SKILL/scripts/关闭问题.py" . --match "$1" --resolution "$2" --strict
}
close "H3 只读配置" "已沉淀构建规则与检查器：.csiv/s14/h3-iterate.sh 与 full-builds.sh 显式传 -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr，重配后 H3=ON；公开基准 h3_available=1 parity=ok criterion=ok，回归纳入 S14 验证矩阵 VM-1408。"
close "RED 基准首次错误复用" "已沉淀 RED 回归检查器：.csiv/s14/red.sh 备份新源码→恢复 HEAD 旧源码→重建/运行→trap 恢复，旧加速比 0.33x 与 criterion=fail 留证；验证矩阵 VM-1402 钉住 RED 门禁。"
close "PowerShell 双引号展开" "已沉淀脚本规则：所有 rc 采集落盘 .sh 后用 tr -d '\\r' | bash 执行，禁止内联 \$?；.csiv/s14/*.sh 与 verify-summary.txt 为检查器，回归 dual_bench_rc=0、verify 各项 rc 全 0。"
close "TMPDIR" "已沉淀构建规则：h3-iterate.sh、full-builds.sh、verify.sh、red.sh 统一 mkdir -p \$HOME/tmp; export TMPDIR=\$HOME/tmp；探针与五套构建回归均通过。"
close "球冠与 nearest 倍增" "已沉淀回归用例与基准检查器：0.25° 720 纬度带剪枝落地，tests/test_gis.cpp h3_multilevel_large_radius_and_nearest_parity 与 bench_spherical_index_dataset 判据钉住 bbox>=3x/nearest>=5x/parity=ok；实测 bbox 4.2x、nearest 137.2x，回归全绿。"
close "5.99x" "已沉淀阈值余量规则与几何检查器：h3-ring-probe 探测 9 档×k 安全覆盖，采用 k=ceil(radius/(1.3*edge))+2（+2 环）；公开基准 1000 km 加速 11.0–13.1x、criterion=ok；D16 规则规定改 pitch/档位必须复跑探针与基准。"
close "Get-Content 读取中文" "已沉淀文档编辑规则：中文 docs 一律 Read/Edit（UTF-8）或 WSL python3 读写，禁止依据 PowerShell 乱码判断；verify.sh doc-audit 检查 123/134/D16/§18/报告链接全部命中。"
echo "CLOSE_ISSUES_DONE"