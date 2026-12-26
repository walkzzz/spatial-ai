#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/记录问题.py" . minor VERIFY "Flat::nearest 最近 id 为负时不写回距离（与负 id 合法契约不一致）" project .csiv/s16/evidence/issue-flat-nearest-detail.txt
python3 "$S/记录问题.py" . minor TEST "S16 新增测试初始 nearest >= 0 断言与负 id 合法契约冲突" project .csiv/s16/evidence/issue-test-assert-detail.txt
tail -n 2 .csiv/issues.jsonl