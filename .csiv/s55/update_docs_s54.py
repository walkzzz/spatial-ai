from pathlib import Path
root=Path('.')
para=("S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）：MCP 1.24.0 / manifest 1.28.0；字符串约束关键字 `minLength`/`maxLength` 非负整数、`pattern` 字符串且可编译正则，schema-wide 形状校验位于 format 之后、allOf 之前，固定顺序 minLength→maxLength→pattern，错误文案 `invalid schema for <label>: minLength/maxLength must be a non-negative integer`、`pattern must be a string`、`pattern must be a valid regex`；值校验顺序 minLength→maxLength→pattern→format 不变；交付测试 36 项、负向证明 96 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`，报告 [s51-mcp-schema-string-keyword-shape-report.md](docs/s51-mcp-schema-string-keyword-shape-report.md)，`S51 DOC AUDIT OK`。")
files=['README.md','docs/README.zh-CN.md','CHANGELOG.md','docs/roadmap.md','docs/sprints.md','agent/README.md','AGENTS.md','agent/knowledge/03-build-test-and-ci.md','agent/knowledge/05-csiv-workflow-and-gates.md','agent/knowledge/06-agent-tooling-and-mcp.md','agent/skills/spatial-ai/SKILL.md','agent/skills/spatial-ai-release/SKILL.md','.cursor/rules/spatial-ai.mdc']
for f in files:
    p=root/f; s=p.read_text(encoding='utf-8')
    if 'S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）' not in s:
        s=s.rstrip()+'\n\n'+para+'\n'
    if f in ('README.md','docs/README.zh-CN.md','CHANGELOG.md','docs/roadmap.md','docs/sprints.md'):
        s=s.replace('S0–S50','S0–S51').replace('S1–S50','S1–S51')
    p.write_text(s,encoding='utf-8')
# overview
p=root/'docs/design-development-process-overview.md'; s=p.read_text(encoding='utf-8')
s=s.replace('S0–S50','S0–S51').replace('（S49 收口，覆盖 S0–S51 逐版本设计过程）','（S51 收口，覆盖 S0–S51 逐版本设计过程）')
s=s.replace('S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47/S48/S49/S50 收口','S25/S26/S27/S28/S29/S30/S31/S32/S33/S34/S35/S36/S37/S38/S39/S40/S41/S42/S43/S44/S45/S46/S47/S48/S49/S50/S51 收口')
s=s.replace('- **主线位置**：S0–S51 全部收口；','- **主线位置**：S0–S51 全部收口；')
sec='''### 4.53 S51 — MCP 工具 Schema 字符串约束关键字形状校验（2026-12-30，S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）
- **上游信号**：S50 复核校验器时发现 `minLength`/`maxLength`/`pattern` 只有值校验、没有 schema 形状校验：非法 `minLength` 会触发未捕获 `TypeError`，无效正则 `pattern` 触发 `PatternError`，非字符串 `pattern` 被静默忽略；据此新增 S51 规格。
- **范围限定**：仅改 `agent/mcp/server.py`、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`、`.csiv/s51/**`、`.github/workflows/ci.yml`、Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变默认 RAG 检索/评测集/阈值/索引格式 2/默认嵌入 none；CI 维持 12 job 定义/13 运行 job，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s51/规格卡.md` 锁定 S51-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 映射 V1–V10；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO。
- **实现**：`SERVER_VERSION=1.24.0`，manifest `1.28.0/S51`；在 `format` 形状校验之后、`allOf` 之前加入 schema-wide 字符串关键字形状校验：`minLength`/`maxLength` 必须为非负整数（拒绝 bool/负值/浮点/其它类型），错误文案 `invalid schema for <label>: minLength must be a non-negative integer` / `maxLength must be a non-negative integer`；`pattern` 必须为字符串且可编译为正则，错误文案 `pattern must be a string` / `pattern must be a valid regex`；三关键字固定顺序 `minLength`→`maxLength`→`pattern`；值校验顺序 `minLength`→`maxLength`→`pattern`→`format` 与既有错误优先级不变；交付测试 36 项、负向证明 96 类（新增 `mcp_schema_string_keyword_shapes`/`mcp_schema_string_keyword_shapes_guard`/`mcp_schema_string_keyword_patterns`/`mcp_schema_string_keyword_values_guard`）；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`；报告 [s51-mcp-schema-string-keyword-shape-report.md](s51-mcp-schema-string-keyword-shape-report.md)。
- **验证**：本地全链 `VERIFY_S51_OVERALL=0`；交付 36/36、RAG 26/26、benchmark 5/5、负向 96/96 `NEGATIVE_PROOF_OVERALL=0`、`S51 DOC AUDIT OK`；默认 embedding `none`；RAG 统计与评测以 `.csiv/s51/执行报告.md` 为准。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s51/evidence/ci-two-green.json` 与 `.csiv/s51/执行报告.md` §6；两绿默认 13/13 success。

'''
marker='## 5. 交付前验证与质量门禁'
assert marker in s and '### 4.53 S51' not in s
s=s.replace(marker, sec+marker,1)
p.write_text(s,encoding='utf-8')
# cursor line 5
p=root/'.cursor/rules/spatial-ai.mdc'; lines=p.read_text(encoding='utf-8').splitlines()
for i,l in enumerate(lines):
    if l.startswith('5. After changing Agent assets'):
        lines[i]="5. After changing Agent assets, run `python agent/tests/test_agent_delivery.py`, refresh the RAG index with `python agent/rag/rag.py build`, verify with `python agent/rag/rag.py check`, inspect optional embedding config with `python agent/rag/rag.py embedding-info`, run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, rebuild/verify the RAG eval summary with `python agent/rag/eval_summary.py build` and `python agent/rag/eval_summary.py check`, and run `python .csiv/s51/doc_audit.py` (S51 doc audit: schema-wide string keyword shapes `minLength`/`maxLength` non-negative integers and `pattern` string/valid regex after `format` shape and before `allOf` in fixed order minLength -> maxLength -> pattern; S50 `format`, S49 `$defs`/metadata, S48 `$anchor`/`anchor_ref`, S47 `type union`/`null`, S46 `unevaluatedProperties`/`unevaluatedItems` and S45 `const`/`enum` remain implemented; remote `$ref`/`$dynamicRef` remain out of scope; MCP 1.24.0, manifest 1.28.0; RAG tests 26, delivery tests 36, negative proof 96)."
p.write_text('\n'.join(lines)+'\n',encoding='utf-8')
