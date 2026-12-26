#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/关闭问题.py" . --match "EXPLAIN (ANALYZE BUFFERS) 漏逗号" --strict \
  --resolution "已修复并沉淀检查器：probe-explain.sh 改为 EXPLAIN (ANALYZE, BUFFERS)，env-explain.log 证明 ST_DWithin(..., true) 使用 geog && _st_expand GiST 索引；verify.sh doc-audit 检查器校验 env-explain.log 含 _st_expand，S19 椭球基准与 149/138 测试回归全绿。" || exit 1
python3 "$S/关闭问题.py" . --match "Set-Content UTF8 给 WSL bash 脚本加 BOM" --strict \
  --resolution "已修复并沉淀规则：S19 .sh 辅助脚本统一由 Write 以无 BOM UTF-8 写入，经 wsl bash -lc 执行产出 env-explain.log；verify.sh 文档检查器校验 env-explain.log 证据，执行报告记录该规则。" || exit 1
python3 "$S/关闭问题.py" . --match "未 TaskStop 导致后续 Bash" --strict \
  --resolution "已修复并沉淀操作规则：WSL 长命令经 TaskOutput 完成后必须 TaskStop 对应 task id，S19 verify 两轮复跑后 git status 与后续命令正常；verify.sh 全链 rc=0 与执行报告记录该检查规则。" || exit 1
python3 "$S/关闭问题.py" . --match "doc-audit 在 clang-format 生成 format-check.log 之前" --strict \
  --resolution "已修复并沉淀门禁检查器：verify.sh 在 doc-audit 前增加全仓 clang-format --dry-run --Werror 预检查生成 format-check.log；复跑 verify-summary 全部 =0、format_lines=0、doc_audit=0，149/138 回归通过。" || exit 1