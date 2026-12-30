# S42 本地问题证据

1. 新测试 `test_mcp_schema_prefix_items_and_pattern_required` 在实现前运行目标用例得 RED（`prefixItems` 尚未实现，断言失败，见 `red-target.log`）；实现后目标用例 GREEN（见 `green-target.log`），生产契约不变。
2. 文档批量同步把 `docs/sprints.md` 中 S41 历史 DoD 的指标/统计（`0.9167/0.5972/0.6769`、`sources=66 chunks=1369 vocabulary=23004`）误改为 S42 数值，已按精确字符串恢复 S41 历史基线并只保留 S42 节的新统计。
3. 文档回填 RAG 统计时词汇量发生漂移（23097→23098→23099→23096），最终以实际语料 rebuild 观测固定为 `sources=67 chunks=1395 vocabulary=23096`，已重建 `agent/rag/index.json` 与 `agent/rag/eval-summary.json` 并通过 check/eval。
4. 历史知识库模板批量替换把 S40/S41 的 `run_doc_audit` 历史路径误改为 `.csiv/s42/doc_audit.py`，已恢复为 `.csiv/s40/doc_audit.py`、`.csiv/s41/doc_audit.py`，并在 KB05 回填 S42 最终 BM25 基线 0.9167/0.5903/0.6712。
5. 本机 `wsl.exe -l -v` 无已安装发行版，`verify.sh` 在 Git Bash 以相对路径执行全链门禁；C++ 基线由远程 CI `build-and-test` 作业复核。