#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/记录问题.py" . minor PREFLIGHT "S19 probe-explain.sh 的 EXPLAIN (ANALYZE BUFFERS) 漏逗号导致 psql 语法报错" project .csiv/s19/evidence/issue-explain-comma.txt
python3 "$S/记录问题.py" . minor PREFLIGHT "PowerShell Set-Content UTF8 给 WSL bash 脚本加 BOM 导致 shebang 失败" project .csiv/s19/evidence/issue-sh-bom.txt
python3 "$S/记录问题.py" . nit VERIFY "WSL 长命令自动转后台后未 TaskStop 导致后续 Bash 报 Native execution failed" project .csiv/s19/evidence/issue-wsl-taskstop.txt
python3 "$S/记录问题.py" . minor VERIFY "S19 verify.sh doc-audit 在 clang-format 生成 format-check.log 之前运行导致首跑误报失败" project .csiv/s19/evidence/issue-verify-format-order.txt
tail -n 4 .csiv/issues.jsonl