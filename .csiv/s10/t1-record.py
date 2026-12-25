# -*- coding: utf-8 -*-
"""S10 T1: record the shared CSIV directory wipe incident into .csiv/issues.jsonl."""
import json
from pathlib import Path

root = Path(r"D:\forWorkbuddy\spatial-ai")
issues = root / ".csiv" / "issues.jsonl"
entry = {
    "severity": "minor",
    "stage": "INIT",
    "summary": "共享嵌套 CSIV 目录再次被并发升级 rmtree 清空（WinError 32），sync_publish --mode auto 失败；改用 skillhub install --dir 安装私有 1.4.23 副本",
    "detail": (
        "S10 开工读取嵌套副本 1.4.21 后执行 sync_publish.py --mode auto：remote 1.4.23，"
        "status=failed，shutil.rmtree(target_dir) 报 PermissionError WinError 32（另一进程占用），"
        "嵌套目录 @user_c9c99682/controlled-sdd-tdd-cybernetics-engineering 被清空为空目录（与 S9 复盘第 51 行同一故障模式复发）。"
        "处置：skillhub install controlled-sdd-tdd-cybernetics-engineering --namespace user_c9c99682 --force --dir . "
        "安装私有副本到 .csiv/tools/@user_c9c99682/...（_meta.json 1.4.23），重读 SKILL.md，doctor.sh 输出 DOCTOR PASS；"
        ".csiv/tools/ 已加入 .gitignore 不提交入库。"
    ),
    "target": "skill",
    "fix_hint": "共用 Skill 目录升级前先确认无并发会话占用；失败后检查目标目录是否被清空并用 --dir 安装私有副本继续。",
    "at": "2026-12-25T08:10:00Z",
}
with issues.open("a", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended issue, total lines:", sum(1 for _ in issues.open(encoding="utf-8")))