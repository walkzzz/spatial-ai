# -*- coding: utf-8 -*-
"""Append an extra S9 issue: CSIV nested copy vanished mid-round, auto upgrade reported verify-failed
while actually installing 1.4.21."""
import json
import pathlib

path = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\issues.jsonl")
entry = {
    "severity": "minor",
    "stage": "RETRO",
    "summary": "嵌套 CSIV 1.4.18 副本在收口中途变为空目录（疑并发行/清理），sync_publish --mode auto 从规范副本升级到 1.4.21 时返回 status=verify-failed，但嵌套目录实际已写入 1.4.21 且 doctor PASS",
    "detail": "运行 retro.sh 时 1.4.18 副本的 scripts/事后复盘.py 不存在（dir 显示嵌套目录为空）；从规范副本执行 sync_publish.py --mode auto 返回 {\"local\":\"1.4.14\",\"remote\":\"1.4.21\",\"status\":\"verify-failed\"}，随后检查嵌套目录已含完整 1.4.21 文件与 关闭问题.py，重跑 doctor.sh 输出 DOCTOR PASS。按 1.4.21 SKILL.md 重读后继续复盘流程。",
    "target": "skill",
    "fix_hint": "共用 Skill 目录存在并发会话互相覆盖/清空风险；sync 后若报 verify-failed 应复核目标目录 _meta.json 版本与 doctor，再决定是否重试。",
    "at": "2026-12-25T07:05:00Z",
}
with path.open("a", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended 1 line; total =", len(path.read_text(encoding="utf-8").splitlines()))