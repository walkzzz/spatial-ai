import json
import pathlib

path = pathlib.Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/issues.jsonl")
entries = [
    {
        "severity": "major",
        "stage": "INIT",
        "summary": "sync_publish.py --mode auto 自动升级 1.4.18 时装到嵌套目录 @user_c9c99682/<slug>，规范目录仍为 1.4.14 → status=verify-failed",
        "detail": "命令：python3 scripts/sync_publish.py --mode auto --project-root /d/forWorkbuddy/spatial-ai；输出 local=1.4.14 remote=1.4.18 action=upgrade status=verify-failed actual=1.4.14；detail 中 targetDir=<.user_skills>/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering（1.4.18 完整副本，doctor PASS、heal verify 一致 32/0 漂移）。规范目录 controlled-sdd-tdd-cybernetics-engineering 仍 1.4.14（12-24 21:43），其它会话仍会加载旧版。处置：不改动共享规范目录（§8.2），改用嵌套 1.4.18 副本作为本轮 skill root 完成 S7 流程。",
        "target": "skill",
        "fix_hint": "升级链应把安装目标解析为当前加载的规范 skill 根，或把嵌套 @namespace/<slug> 目录识别为合法 skill root 并回读其版本复核。",
        "at": "2026-12-25T10:05:00Z",
    },
    {
        "severity": "major",
        "stage": "GREEN",
        "summary": "GeohashSphericalIndex 前缀枚举用 lopitch+0.5*pitch 采样漏格，半径/包围盒 parity 21 项失败",
        "detail": "tests/spatialai_tests 96 项 / 21 CHECK 失败（chengdu radius 0 未命中中心点；global parity 半径与 bbox 缺项）。根因：collect_prefixes 以 lat_lo+(i+0.5)*pitch 采样，当 lat_lo 在某格内偏移 >0.5 格时首个样本落入下一格，漏掉包含 lat_lo 的格。修复：改为 lat_lo+i*pitch（保持同相偏移）+ 尾部多一样本覆盖终点跨格情形。复验 96/96、两后端 global parity 与 contract 全过。",
        "target": "project",
        "fix_hint": "格网枚举采样保持同相偏移并留尾部余量；用暴力参考 parity 测试守住漏格。",
        "at": "2026-12-25T10:20:00Z",
    },
    {
        "severity": "minor",
        "stage": "DISCOVER",
        "summary": "Ubuntu libh3-dev 4.1.0 头文件在 include 根（h3api.h）而非 h3/ 子目录，且本机 WSL 无免密 sudo",
        "detail": "sudo -n true → password required；apt-cache policy libh3-dev 候选 4.1.0-2build1。处置：apt-get download libh3-dev libh3-1 libh3-bin + dpkg-deb -x ~/h3-local，-DCMAKE_PREFIX_PATH=$HOME/h3-local/usr 探测通过；源码/代码侧 find_path 同时接受 h3/h3api.h 与 h3api.h，cpp 用 __has_include 双布局包含；CI 用 apt install libh3-dev。H3=ON 构建 96/96、7 点格网锚定一致。",
        "target": "project",
        "fix_hint": "可选依赖探测与包含均兼容发行版与源码两种头文件布局；无 sudo 环境记录用户前缀解包法。",
        "at": "2026-12-25T10:25:00Z",
    },
]
with path.open("a", encoding="utf-8", newline="\n") as f:
    for e in entries:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("appended", len(entries), "lines; total =", len(path.read_text(encoding="utf-8").splitlines()))