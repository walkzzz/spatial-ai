from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / '.csiv/复盘报告-S33-MCP-SCHEMA-COMBINATOR-VALIDATION-36e3f3db.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S33 人工复盘结论（S33-MCP-SCHEMA-COMBINATOR-VALIDATION）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S33 人工复盘结论（S33-MCP-SCHEMA-COMBINATOR-VALIDATION）

- **交付结果**：Agent 交付包完成 MCP schema 组合关键字扩展：`_validate_tool_arguments` 递归支持同一 `inputSchema` 本地 `$ref`（`#`/`#/$defs`/`#/definitions`/`~0`/`~1`/数组下标）、`allOf` 与 `anyOf`，拒绝外部/缺失/循环引用与畸形组合关键字；无 `type` 子 schema 的字符串长度/模式与数值范围按值类型生效；修复 `run_doc_audit` 描述仍写 S31 的漂移并统一指 `.csiv/s33/doc_audit.py`；MCP/清单升至 1.7.0，交付测试 19 项、RAG 测试 20 项、benchmark 测试 5 项、负向证明 21 类；CI `agent-delivery` 切到 `.csiv/s33/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 3 项（2 minor、1 nit：S32 遗留 `run_doc_audit` 描述 S31 漂移；Windows 全量测试先于 RAG 索引重建致 3 项索引新鲜度失败；生成 shell 脚本 CRLF 致 WSL `set -o pipefail` 失败）均 strict 关闭；累计 closed=132/132、blocking=false。
- **验证**：Windows/WSL RAG 20/20、交付 19/19、benchmark 5/5；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 21/21 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S33 DOC AUDIT OK checks=297 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=56 chunks=1157 vocabulary=21592`；`embedding-info` 默认 `enabled=false active=false backend=none`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S33_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s33/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s33/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`，`loopValue.rate=0.5758 (closed=132, asseted=76)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：schema 组合校验只支持同一 `inputSchema` 本地 `$ref`、`allOf`、`anyOf`，不实现 `oneOf`/`not`/`if`/`then`/`else`、远程 `$ref`、数组约束与新增嵌套对象校验；`anyOf` 全部失败返回统一文案而不逐分支展开；`run_doc_audit` 描述必须与处理器脚本路径同步并纳入断言；WSL shell 脚本必须 LF 换行；文档与 Agent 资产变更后必须先重建 RAG 索引再跑交付测试与审计，且 `agent-delivery` 的 build→check→tests 顺序不可颠倒。
'''
p.write_text(text + section, encoding='utf-8', newline='\n')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])