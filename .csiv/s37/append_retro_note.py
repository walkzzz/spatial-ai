#!/usr/bin/env python3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / '.csiv/复盘报告-S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION-970b3fd7.md'
marker = '## S37 人工复盘结论（S37-MCP-SCHEMA-CONDITIONAL-NEGATION-VALIDATION）'
text = path.read_text(encoding='utf-8')
if marker in text:
    print('already appended')
else:
    note = f"""

{marker}

- **交付结果**：在 `agent/mcp/server.py` 的 `_validate_value_against_schema` 单点补齐 MCP 工具 schema 的 `not` 与 `if/then/else` 条件校验：`not`/`if`/`then`/`else` 必须为 schema 对象；`not` 命中返回 `<label> must not match the not schema`；`if` 命中执行 `then`、未命中执行 `else`，缺失分支放行，分支错误保留子字段错误；无 `if` 时合法 `then`/`else` 忽略；新增 `_is_schema_error` 将新关键字子 schema 的 schema 结构/引用错误（`invalid schema for `、`unsupported schema reference: `、`unresolved schema reference: `、`schema reference cycle: `）原样透传。MCP 1.10.0、`run_doc_audit` 切 `.csiv/s37/doc_audit.py`、manifest 1.11.0/S37；既有 13 工具/11 资源模式/18 资源条目/2 提示词、默认 BM25/索引格式 2/嵌入 none 与 C++ 基线不变，`ISpatialIndex` 维持 L2；不实现远程 `$ref`、元组 `items`、`patternProperties`。
- **测试与门禁**：交付测试 21→22 项（新增 `test_mcp_schema_not_and_conditional_validation`），RAG 测试 26 项、benchmark 测试 5 项保持；负向证明 32→36 类（新增 `mcp_schema_not`/`mcp_schema_if_then`/`mcp_schema_if_else`/`mcp_schema_conditional_guard`）全部点名 `NEGATIVE_PROOF_OVERALL=0`；`S37 DOC AUDIT OK checks=464 jobs=12 runtime_jobs=13`；最终语料重建 `agent/rag/index.json`（sources=62 chunks=1264 vocabulary=22480）与 `agent/rag/eval-summary.json`，`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`、`RAG EVAL SUMMARY CHECK OK`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`embedding enabled=false active=false backend=none`；CI `agent-delivery` 切 S37 审计，保持 12 job 定义/13 运行 job、`format` 仅 clang-format。
- **问题闭环**：本轮新增 2 项（1 minor：S37 首轮文档审计 6 项失败——`README.md` 与 `docs/sprints.md` 漏写 `if/then/else` 字面量，且文档更新后未重建 RAG 索引/评测摘要导致 live index 与 eval summary vocabulary 不一致；1 nit：最终语料重建时 RAG `vocabulary` 随占位符/统计收敛 22483→22481→22480，已回写实际统计并收敛）均 `--strict` 关闭；`.csiv/issues.json` 累计 `143/143 closed`、`blocking=false`。
- **验证**：Windows/WSL 交付 22/22、RAG 26/26、benchmark 5/5；`RAG INDEX CHECK OK index=agent/rag/index.json sources=62 chunks=1264 vocabulary=22480`；`RAG EVAL SUMMARY CHECK OK path=agent/rag/eval-summary.json queries=12 recall_at_k=1.0000 mrr_at_k=0.6278 ndcg_at_k=0.7201`；负向证明 36/36 `NEGATIVE_PROOF_OVERALL=0`；`S37 DOC AUDIT OK checks=464 jobs=12 runtime_jobs=13`；C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`；`verify.sh` 输出 `VERIFY_S37_OVERALL=0`。
- **远程 CI**：首绿 run `52233905232`（head `30429c1`，attempt 1）与第二绿 run `52234322711`（head `e502f0f`，attempt 1）均 13/13 jobs success；两绿证据以 `.csiv/s37/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s37/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`；`loopValue.rate=0.6084`（closed=143、asseted=87）；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：schema 校验仍只支持本地关键字，不实现远程 `$ref`、元组 `items` 或 `patternProperties`；新关键字子 schema 的 schema 结构/引用错误必须经 `_is_schema_error` 原样透传，不能被条件分支当作“未命中”吞掉；新校验关键字错误文案以校验器事实源为准；新增/修改被索引文档后必须依次 `rag.py build` → `rag.py check/eval` → `eval_summary.py build/check` → 负向/交付测试/doc_audit，当前文档指标以最终语料实测为准，不改写历史 S35/S36 基线 0.6319/0.7237。
"""
    path.write_text(text.rstrip('\n') + note, encoding='utf-8')
    print('appended', path)