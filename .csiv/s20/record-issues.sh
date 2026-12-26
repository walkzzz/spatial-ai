#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/记录问题.py" . minor VERIFY "S20 四个 C++ 文件未通过全仓 clang-format 导致 verify doc-audit 首跑失败" project .csiv/s20/evidence/issue-format.txt
python3 "$S/记录问题.py" . minor VERIFY "S20 verify.sh 对同行 token dropped=1/backend=flat/rtree 误用 grep -qx 导致基准 rc 假红" project .csiv/s20/evidence/issue-grep-inline.txt
python3 "$S/记录问题.py" . nit VERIFY "S20 矩阵重跑覆盖权威基准日志后文档与台账引用旧数值不一致" project .csiv/s20/evidence/issue-numbers-refresh.txt
tail -n 3 .csiv/issues.jsonl