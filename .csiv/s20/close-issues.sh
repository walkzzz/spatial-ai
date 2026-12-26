#!/usr/bin/env bash
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
S='.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts'
python3 "$S/关闭问题.py" . --match "S20 四个 C++ 文件未通过全仓 clang-format" --strict \
  --resolution "已修复并沉淀门禁检查器：S20 四个 C++ 文件经 clang-format -i 格式化，四套构建矩阵重建复测（143/154/143/143）全绿；verify.sh 在 doc-audit 前跑全仓 clang-format 并校验 format-check.log 为空，复跑 verify-summary 全部 =0、format_lines=0、doc_audit=0。" || exit 1
python3 "$S/关闭问题.py" . --match "verify.sh 对同行 token dropped=1/backend=flat/rtree" --strict \
  --resolution "已修复并沉淀门禁检查器：verify.sh 对同行 token（dropped=1、backend=flat、backend=rtree）改用 grep -q、独立行 token 保持 grep -qx；复跑 verify-summary 全部 =0（persistent_bench=0、legacy_bench=0），基准判据与 5 项 postgis_persistent 用例回归全绿。" || exit 1
python3 "$S/关闭问题.py" . --match "S20 矩阵重跑覆盖权威基准日志后文档与台账引用旧数值" --strict \
  --resolution "已修复并沉淀规则：新增 .csiv/s20/refresh-numbers.py 将文档与 value-ledger 数值同步到最新权威矩阵日志并重渲染 value-dashboard（--check rc=0）；verify.sh doc-audit 检查报告/台账链接与计数并对零依赖 143/全后端 154 回归日志校验，复跑 doc_audit=0。" || exit 1