#!/usr/bin/env python3
"""Append S5 in-process issues to CSIV issue ledgers (UTF-8 JSONL)."""
import datetime
import json
import pathlib

ROOT = pathlib.Path("D:/forWorkbuddy/spatial-ai")
ISSUES = [
    {
        "severity": "minor",
        "stage": "TASK",
        "target": "project",
        "summary": "Git Bash->WSL 内联 bash -lc 单引号命令中 $? 被外层展开为空，后续条件分支未执行",
        "detail": (
            "命令: wsl -d Ubuntu -- bash -lc '... cmake --build ...; rc=$?; if [ \"$rc\" -eq 0 ]; then ctest ...; fi'\n"
            "输出: GREEN_BUILD_RC= (空) 与 bash: line 1: [: : integer expression expected；构建实际成功但 ctest 未执行。\n"
            "处置: 改为可复现脚本 .csiv/s5/verify.sh 并通过 MSYS_NO_PATHCONV=1 调用。"
        ),
        "fix_hint": "Windows->WSL 多步验证一律落盘 .sh 脚本并禁用 MSYS 路径转换，不用内联 $? 传参。",
    },
    {
        "severity": "minor",
        "stage": "TASK",
        "target": "project",
        "summary": "MSYS 路径转换把 /mnt/d/... 误拼到 PortableGit 前缀，verify.sh 找不到",
        "detail": (
            "命令: wsl -d Ubuntu -- bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s5/verify.sh\n"
            "输出: bash: D:/Program Files/WorkBuddy/.../PortableGit/mnt/d/forWorkbuddy/spatial-ai/.csiv/s5/verify.sh: No such file or directory\n"
            "处置: 加 MSYS_NO_PATHCONV=1 后通过。"
        ),
        "fix_hint": "调用 WSL 内 /mnt/d 路径时统一加 MSYS_NO_PATHCONV=1。",
    },
    {
        "severity": "minor",
        "stage": "VERIFY",
        "target": "project",
        "summary": "SLAT 二进制解码器首版在长度校验时提前推进游标到末尾，导致特征读取越界",
        "detail": (
            "现象: 57 项中 6 项 decode 失败、example 报 OUT_OF_RANGE: truncated SLAT features。\n"
            "根因: decode_structured_latent_payload 先执行 offset += feature_count*8 做长度核对，再从 offset 读取 u64 特征。\n"
            "处置: 分离长度校验与读取游标 cursor，补 u32->int 上界校验；6 项测试与示例复验通过。"
        ),
        "fix_hint": "编解码实现规约: 长度校验不得改变读取游标；所有解码路径须有 roundtrip+特殊浮点夹具覆盖。",
    },
    {
        "severity": "major",
        "stage": "VERIFY",
        "target": "project",
        "summary": "全仓 clang-format 18.1.8 存量 403 处违规，CI format 作业失败（S5 前已存在）",
        "detail": (
            "命令: clang-format --dry-run --Werror $(find modules apps examples tests benchmarks -type f ...)\n"
            "输出: 403 处 [-Wclang-format-violations]，涉及 modules/core/include/spatialai/core/config.hpp 等存量文件；"
            ".csiv/s4/evidence/format-check.log 仅记录 format_rc=0，与全仓现状不一致。\n"
            "处置: S5 仅格式化自身触及的 5 个 C++ 文件并通过 dry-run，未越界改写其他模块；登记为已知限制。"
        ),
        "fix_hint": "对存量违规做一次性基线格式化或分模块治理；CI format 作业应落明细而不只报 rc。",
    },
]


def main() -> None:
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for target in [ROOT / ".csiv/issues.jsonl", ROOT / ".csiv/s5/retro/issues.jsonl"]:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8", newline="\n") as fh:
            for item in ISSUES:
                row = dict(item)
                row["at"] = ts
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print("appended", len(ISSUES), "to", target)


if __name__ == "__main__":
    main()
