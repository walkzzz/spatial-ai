#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/记录问题.py" . minor GREEN "PostGISSpatialIndex 查询方法为 const 但 exec_params 未标 const 导致 GREEN 编译失败" project .csiv/s17/evidence/issue-exec-params-const.txt
python3 "$S/记录问题.py" . minor VERIFY "WSL 会话结束后 PostgreSQL 集群停止，env 证据与 verify 首查连接失败" project .csiv/s17/evidence/issue-wsl-pg-lifecycle.txt
python3 "$S/记录问题.py" . minor VERIFY "verify.sh 文档审计用后缀匹配误判零依赖 PostGIS 日志并错误要求台账判据字面量" project .csiv/s17/evidence/issue-verify-audit-matcher.txt
python3 "$S/记录问题.py" . minor TEST "matrix-builds.sh 日志文件名重复前缀导致规范矩阵测试日志缺失" project .csiv/s17/evidence/issue-matrix-log-name.txt
tail -n 4 .csiv/issues.jsonl