from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
p = ROOT / '.csiv/复盘报告-S31-AGENT-BOUNDARY-HARDENING-b2ac22b9.md'
text = p.read_text(encoding='utf-8')
marker = '\n## S31 人工复盘结论（S31-AGENT-BOUNDARY-HARDENING）'
if marker in text:
    text = text.split(marker)[0].rstrip() + '\n'
section = '''

## S31 人工复盘结论（S31-AGENT-BOUNDARY-HARDENING）

- **交付结果**：Agent 交付包完成 MCP 工具 schema、提示词参数、资源 URI 与 RAG 配置结构/索引载荷边界加固；MCP/清单升至 1.5.0，RAG 测试 20 项、交付测试 17 项、负向证明 15 类；CI `agent-delivery` 切到 `.csiv/s31/doc_audit.py`（12 job 定义/13 运行 job，`format` 仅 clang-format）；不引入第三方依赖/网络/模型，不改 C++ 源码/测试/基准，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。
- **问题闭环**：本轮 2 项（1 minor、1 nit：doc_audit 首次 3 个 token 漂移；PowerShell 使用 `||` 语法错误）均 strict 关闭；累计 closed=127/127、blocking=false。
- **验证**：Windows/WSL RAG 20/20、交付 17/17、benchmark 5/5；`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；负向证明 15/15 点名失败 `NEGATIVE_PROOF_OVERALL=0`；`S31 DOC AUDIT OK checks=276 jobs=12 runtime_jobs=13`；`RAG INDEX CHECK OK index=agent/rag/index.json sources=54 chunks=1114 vocabulary=21134`；`embedding-info` 默认 `enabled=false active=false backend=none`；`spatialai_tests` 159 test(s), 0 failure(s)；`verify.sh` 输出 `VERIFY_S31_OVERALL=0`。
- **远程 CI**：两绿证据以 `.csiv/s31/evidence/ci-two-green.json`、`ci-run-*.json` 与 `.csiv/s31/执行报告.md` §6 为准。
- **度量口径**：`度量.py` 返回 `status=insufficient-data`（缺 c/d/e/τ/tfb/f，未填 0）、`H=null`；`自我迭代.py` 仅生成提案，未 `--apply`。
- **限制与教训**：schema 校验只覆盖当前 12 工具实际使用的关键字（required/additionalProperties/type/enum/minimum/maximum），不引入 jsonschema；资源 URI 对 `;` 路径参数与 query/fragment 一并拒绝；RAG 默认配置缺省兼容 S30 索引格式（INDEX_VERSION=2）；文档被 RAG 索引，任何文档改动后必须重建索引并复跑 `check`/`doc_audit`/交付测试；审计 token 应对齐实现真实字符串（如 f-string 模板）与文档实际表述。
'''
p.write_text(text + section, encoding='utf-8')
print('written:', p)
print('tail:', p.read_text(encoding='utf-8').splitlines()[-3:])