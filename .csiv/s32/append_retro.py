from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / '.csiv/复盘报告-S32-MCP-SCHEMA-CONSTRAINT-EXTENSION-510e60c2.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S32 人工复盘结论（S32-MCP-SCHEMA-CONSTRAINT-EXTENSION）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S32 人工复盘结论（S32-MCP-SCHEMA-CONSTRAINT-EXTENSION）

- **交付结果**：Agent 交付包完成 MCP 工具 schema 字符串约束扩展：`_validate_tool_arguments` 对字符串执行 `minLength`/`maxLength`/`pattern`（`re.search`），6 个字符串入参显式声明约束并移除处理器重复形状检查；MCP/清单升至 1.6.0，交付测试 18 项、RAG 测试 20 项、benchmark 测试 5 项、负向证明 18 类；CI `agent-delivery` 切到 `.csiv/s32/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 2 项（1 minor、1 nit：CHANGELOG 缺中文 `18 类` token 致 doc_audit 首轮失败；overview 尾部插入遗留重复 §8 标题且 PowerShell 内联反引号转义失败）均 strict 关闭；累计 closed=129/129、blocking=false。
- **验证**：Windows/WSL RAG 20/20、交付 18/18、benchmark 5/5；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 18/18 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S32 DOC AUDIT OK checks=268 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=55 chunks=1136 vocabulary=21358`；`embedding-info` 默认 `enabled=false active=false backend=none`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S32_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s32/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s32/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`，`loopValue.rate=0.5659 (closed=129, asseted=73)`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：schema 字符串校验只覆盖当前 6 个字符串入参实际使用的 `minLength`/`maxLength`/`pattern`，不实现 `allOf`/`anyOf`/`$ref`，不新增数组/嵌套对象校验；`pattern` 使用 `re.search` 语义且 `path` 仍保留仓库范围/后缀/存在性等语义检查；文本编辑多行替换在 Windows/PowerShell 环境下容易因换行/反引号转义失败，应改用单行锚点或落盘脚本；文档被 RAG 索引，任何文档改动后必须重建索引并复跑 `check`/`doc_audit`/交付测试；审计 token 需与实现真实错误文案和文档实际表述保持一致。
'''
p.write_text(text + section, encoding='utf-8')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])