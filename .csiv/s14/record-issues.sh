#!/usr/bin/env bash
set -euo pipefail
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
SKILL=.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering
export CSIV_FOUND_AT=pre-release
TMPD=$(mktemp -d "${TMPDIR:-/tmp}/s14-issues.XXXXXX")
trap 'rm -rf "$TMPD"' EXIT
rec() {
  local sev=$1 stage=$2 summary=$3 target=$4 detail=$5
  printf '%s' "$detail" > "$TMPD/detail.txt"
  python3 "$SKILL/scripts/记录问题.py" . "$sev" "$stage" "$summary" "$target" "$TMPD/detail.txt"
}
rec minor SPECIFY "H3 只读配置遗漏 CMAKE_PREFIX_PATH 导致 h3_available=0" project \
"H3 真库位于 /home/dev/h3-local/usr（无系统级 libh3-dev）；首次 build/s14-h3 配置未传 -DCMAKE_PREFIX_PATH=/home/dev/h3-local/usr，基准输出 h3 available=0。修复：h3-iterate.sh 显式传 CMAKE_PREFIX_PATH=/home/dev/h3-local/usr，重配后 H3=ON、公开基准 h3_available=1。"
rec major TASK "RED 基准首次错误复用了 build/s12 新源码目标，未证明旧实现失败" project \
"扩展 bench_spherical_index_dataset.cpp 后直接重建 build/s12 的基准目标，因源文件已是新代码，输出不代表 HEAD 旧 H3 实现。修复：red.sh 备份新源码、恢复 git HEAD 旧 H3 源码、重建并运行得到旧加速比 0.33x/0.94x/1.02x 与 criterion=fail，再由 trap 恢复新源码；red-criterion-bench.log 留存。"
rec minor TASK "WSL 内联命令经 PowerShell 双引号展开导致 rc=True 假回显" project \
"PowerShell 向 wsl.exe -e bash -c 传双引号命令时 \$? 被外层展开为真值字符串，脚本打印 dual_bench_rc=True；改用落盘 .sh（tr -d '\r' | bash）后 rc 为真实整数 0/1。后续所有 rc 采集都走脚本文件。"
rec minor TASK "H3 几何探针编译因 TMPDIR=/tmp 不可用失败" project \
"WSL 内 g++ 编译 probe 时 assembler 因临时目录不可写失败；脚本内显式 mkdir -p \"\$HOME/tmp\"; export TMPDIR=\"\$HOME/tmp\" 后 probe 与全量构建成功。"
rec major TASK "H3 bbox 球冠与 nearest 倍增剪枝收益不足且尾延迟离群" project \
"首版 bbox 走保守球冠候选、nearest 走半径倍增：公开基准 bbox 仅 0.74x（未达预登记 >=3x），nearest P95 出现离群值。改为 0.25 度（720 条）纬度带辅助桶剪枝：bbox 只扫覆盖纬度带、nearest 按南北纬带大圆下界扩带，均保留精确谓词/距离与最小 id tie-break；实测 bbox 5.17-6.00x、nearest 101-162x，parity=ok。"
rec minor VERIFY "1000km 半径加速比首测 5.99x 贴近预登记 5x 阈值，余量不足" project \
"1.0 倍平均边长 +2 环 pitch 时 1000km P50 0.94ms、加速 5.99x，余量约 20%。经 H3 ring probe（res9/6/3，k=5..30）测得安全覆盖/环数约 1.2-1.55 倍边长，将公式改为 k=ceil(radius/(1.3*edge))+2（并保留 +2 环与公开 parity 复跑），1000km P50 降至 0.43-0.50ms、加速 11.1-13.1x，所有判据仍 parity=ok criterion=ok。"
rec minor VERIFY "PowerShell Get-Content 读取中文文档乱码，不能据此编辑文档" project \
"PowerShell 默认编码读取 docs/*.md 出现乱码/截断（如 README 与 roadmap）；改用 Read/Edit（UTF-8）以及 WSL python3 读写文档后再核对，禁止依据乱码输出判断文档内容。"
echo "ISSUES_RECORDED"