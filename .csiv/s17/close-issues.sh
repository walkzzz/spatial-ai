#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/关闭问题.py" . --match "exec_params 未标 const" --strict \
  --resolution "已修复并沉淀回归用例：exec_params 改为 const 成员；tests/test_gis.cpp 的 postgis_matches_reference / postgis_metric_parity 两个回归用例在 const ISpatialIndex 接口上执行查询并钉住与 Flat parity；verify.sh doc-audit 门禁检查器校验 141/141 测试日志与 PostGIS 公开基准日志。" || exit 1
python3 "$S/关闭问题.py" . --match "WSL 会话结束后 PostgreSQL" --strict \
  --resolution "已修复并沉淀规则与检查器：verify.sh 开头通过 pg_ctlcluster/wsl root 启动集群并等待 20 秒 pg_isready，结果记入 verify-summary.txt 的 postgres_ready 检查项，非 0 则门禁失败；scripts/setup_postgis_test_db.sh 可重复执行；env-versions.log 重采为 online + PostGIS 3.4 实测；CI 使用 postgis/postgis:16-3.4 service 容器。" || exit 1
python3 "$S/关闭问题.py" . --match "verify.sh 文档审计用后缀匹配" --strict \
  --resolution "已修复并沉淀门禁检查器：verify.sh doc-audit 改为精确文件名比较并分别校验权威 PostGIS 与零依赖日志 token，台账判据检查改为 S17 附加/postgis_available=1/PostGIS；对应 issue-verify-audit-matcher.txt 记录复跑结果，verify.sh 全链 rc=0 通过、verify-summary.txt 中 doc_audit=0。" || exit 1
python3 "$S/关闭问题.py" . --match "matrix-builds.sh 日志文件名重复前缀" --strict \
  --resolution "已修复并沉淀规则与检查器：matrix-builds.sh 改为写 \$EV/\$tag-tests.log；重命名/补齐 s17-zero-bench/clang/asan/postgis 测试日志；verify.sh doc-audit 门禁检查器逐个读取四份日志并断言末尾 130/130 或 141/141 与 0 failure。" || exit 1