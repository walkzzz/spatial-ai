# -*- coding: utf-8 -*-
"""Append S9 process issues to .csiv/issues.jsonl."""
import json
import pathlib

path = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\issues.jsonl")
entries = [
    {
        "severity": "minor",
        "stage": "BUILD",
        "summary": "g2o.cpp 初版用 std::istreambuf_iterator 读文件，在 GCC 13 -Werror=/WX 下触发 null-dereference 假阳性导致构建失败",
        "detail": "双后端与 ci 构建在 -DSPATIALAI_WARNINGS_AS_ERRORS=ON 下对 load_g2o_pose_graph 的 istreambuf_iterator 读取报 -Werror=null-dereference（GCC 13 已知流迭代器假阳性）。改为 4KB 分块 std::ifstream::read() 循环组装字符串后 /WX 零告警通过。",
        "target": "project",
        "fix_hint": "/WX 工程读文件用显式 read() 缓冲循环，不用 istreambuf_iterator / 流迭代器构造。",
        "at": "2026-12-25T06:10:00Z",
    },
    {
        "severity": "minor",
        "stage": "VERIFY",
        "summary": "tests/test_g2o.cpp 的 SE3 21 元上三角信息矩阵下标两次写错（I_g(4,2)=14、(5,2)=15、(3,4)=17），测试断言失败",
        "detail": "g2o EDGE_SE3:QUAT 信息矩阵为 [tx,ty,tz,rx,ry,rz] 上三角 21 元；测试断言两次因上三角扁平下标写错失败，最终按上三角顺序逐项核对（I_g(4,2)=14、I_g(5,2)=15、I_g(3,4)=17）后 10/10 g2o 用例通过（双后端 106/106）。",
        "target": "project",
        "fix_hint": "上三角扁平下标用显式 index(i,j) 或注释顺序表生成，不手算；测试夹具先打印/核对索引再断言。",
        "at": "2026-12-25T06:20:00Z",
    },
    {
        "severity": "minor",
        "stage": "DISCOVER",
        "summary": "公开 SE2 reduced 数据集 victoriaPark/cityTrees 为纯里程计链（无回环），在生成树初始化下初值残差为 0，不能作为优化收益证据",
        "detail": "加载统计显示 victoriaPark_reduced_1k.g2o（999 边 + LANDMARK2 606）与 cityTrees_reduced_1k.g2o（999 边 + LANDMARK2 406）只含连续边，多源 BFS 生成树初值即零残差，三个 backend 终值都在 1e-24 量级、reduction=n/a。处置：只将其作为隐式顶点/千节点规模/延迟证据，主证据改用含回环的 pose2example.txt（11 顶点/12 边）与 parking-garage.g2o（SE3:QUAT，1661 顶点/6275 边，初值 16725.44 → 1.268388），并在报告 §5 与 D11 明确声明。",
        "target": "project",
        "fix_hint": "数据集纳入基准前先检查边是否构成回环、初值残差是否非零；初值已为 0 的数据集不得计入 reduction/优化收益。",
        "at": "2026-12-25T06:30:00Z",
    },
    {
        "severity": "nit",
        "stage": "DISCOVER",
        "summary": "parking-garage.g2o 经默认 curl 拉取超时（MOLA 镜像较慢），fetch 脚本需放宽 --max-time 到 120",
        "detail": "scripts/fetch_g2o_datasets.sh 初版对 parking-garage.g2o 使用默认短超时导致下载中断；改为 --max-time 120 并落盘后校验 sha256 3ac0a31b…6527，--verify-only 4 文件 ok。",
        "target": "project",
        "fix_hint": "公开数据集拉取脚本对单文件下载设充足超时并始终做固定 sha256 校验。",
        "at": "2026-12-25T06:35:00Z",
    },
    {
        "severity": "minor",
        "stage": "TASK",
        "summary": "PowerShell 5.1 双引号内 $? 被展开为 True、wsl.exe -e bash -c 内嵌管道与引号被拆坏；Git Bash cmake 不能操作 WSL 生成的 build/ci",
        "detail": "PowerShell 双引号字符串里 `$?` 被当成自动变量展开，且 `wsl.exe -e bash -c \"... | ...\"` 的引号/管道被 PowerShell 拆坏，命令偶发行为错误；Git Bash 侧 cmake 因路径映射不一致无法复用 WSL 生成的 build/ci。处置：全部操作落盘为 .csiv/s9/*.sh，用 `wsl.exe -e bash /mnt/d/.../script.sh` 执行；构建统一在 WSL 内完成。",
        "target": "project",
        "fix_hint": "不在 PowerShell 内联多语句 bash；WSL 命令只传脚本绝对路径；构建工具链固定在同一环境（WSL）内。",
        "at": "2026-12-25T06:40:00Z",
    },
    {
        "severity": "minor",
        "stage": "VERIFY",
        "summary": "首次 verify.sh 得 format=1（95 行 clang-format 违规，g2o.hpp 注释对齐等）",
        "detail": "verify-summary 显示 format=1，format-check.log 95 行全部来自新增/改动 C++ 文件（g2o.hpp 注释对齐、g2o.cpp/test_g2o.cpp/bench_pose_graph_dataset.cpp 换行）。对 5 个文件执行 clang-format -i 后重跑 verify.sh：format=0，其余项仍全 0；并重跑 dual-build.sh 保持双后端证据与格式化后代码一致。",
        "target": "project",
        "fix_hint": "新增/改动 C++ 文件在跑 verify 前先 clang-format -i，format 检查失败属可自动修复项。",
        "at": "2026-12-25T06:45:00Z",
    },
    {
        "severity": "nit",
        "stage": "VERIFY",
        "summary": "WSL2 虚拟机调度抖动导致双后端基准小图 P85/P95 延迟离群（Ceres P95 2014 ms、GTSAM P95 742 ms）",
        "detail": "首轮 bench_pose_graph 中 Ceres P95 2014.83 ms、GTSAM P95 742.37 ms，而 P50 仅 0.0463/0.3695 ms（同轮出现百毫秒–秒级离群）；dataset 基准 min/max 延迟跨度也达数十倍。处置：报告以 P50 为主并保留原始 log 与抖动说明，不改写离群值。",
        "target": "project",
        "fix_hint": "虚拟机内延迟对照用 P50 + 多次重复为主证据；P85/P95 必须标注环境抖动并保留原始输出。",
        "at": "2026-12-25T06:50:00Z",
    },
]
with path.open("a", encoding="utf-8", newline="\n") as f:
    for e in entries:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("appended", len(entries), "lines; total =", len(path.read_text(encoding="utf-8").splitlines()))