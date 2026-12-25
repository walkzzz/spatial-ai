# -*- coding: utf-8 -*-
"""Append the S9 CI clang++ failure issue."""
import json
import pathlib

path = pathlib.Path(r"D:\forWorkbuddy\spatial-ai\.csiv\issues.jsonl")
entry = {
    "severity": "minor",
    "stage": "VERIFY",
    "summary": "远端 CI 首轮 clang++ 硬门禁失败：tests/test_g2o.cpp 的 kSqrtHalf 未使用触发 -Werror,-Wunused-const-variable；本地 verify 只构建了 GCC（ci preset 默认），未本地跑 clang++ 门",
    "detail": "run 51721359965：ubuntu-latest / g++ 通过（106/106），ubuntu-latest / clang++ 在 Build 步骤失败（/home/runner/.../tests/test_g2o.cpp:15:18: error: unused variable 'kSqrtHalf' [-Werror,-Wunused-const-variable]）；其余 10 作业 success。处置：删除未使用的 kSqrtHalf；新增 .csiv/s9/clang-build.sh 在 WSL 用 clang++ 18.1.3 + /WX 构建 build/s9-clang，结果 clang_build_rc=0、106 test(s), 0 failure(s)；随后重推并等待 CI。",
    "target": "project",
    "fix_hint": "verify.sh/收口前应在本地同时跑 g++ 与 clang++ 两套 /WX 构建（CI 双硬门），只跑 GCC 会漏掉 clang 独有告警（如 unused-const-variable）。",
    "at": "2026-12-25T07:30:00Z",
}
with path.open("a", encoding="utf-8", newline="\n") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
print("appended 1 line; total =", len(path.read_text(encoding="utf-8").splitlines()))