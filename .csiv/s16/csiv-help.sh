#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
for name in 记录问题.py 关闭问题.py 事后复盘.py 度量.py 自我迭代.py; do
  echo "===== $name ====="
  python3 "$S/$name" --help 2>&1 | head -60
done