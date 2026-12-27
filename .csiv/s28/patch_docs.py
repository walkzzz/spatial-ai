from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')

# roadmap
p = ROOT / 'docs/roadmap.md'
t = p.read_text(encoding='utf-8')
t = t.replace('S1–S25 见 sprints 记录', 'S1–S28 见 sprints 记录')
t = t.replace(
    '；默认零依赖、H3/空间索引/PostGIS 可选',
    '；S26–S28 落地项目 Agent 智能体交付包（MCP/Skills/RAG/Rules/知识库）、只读工具/结构化资源/负向门禁、独立 agent-delivery CI 作业与 RAG 新鲜度门禁；默认零依赖、H3/空间索引/PostGIS 可选',
    1,
)
p.write_text(t, encoding='utf-8')
print('roadmap ok:', 'S28-AGENT-CI-AND-RAG-HARDENING' in t and 'S1–S28' in t)

# sprints
p = ROOT / 'docs/sprints.md'
t = p.read_text(encoding='utf-8')
marker = '## 5. 回溯案例对照（来自理论第 12 章）'
s28 = '''### S28（2026-12-27，S28-AGENT-CI-AND-RAG-HARDENING）
- **上游信号**：S27 后续候选明确列出「Agent 检查扩展到独立 CI job」「负向测试扩展到 RAG/资源/MCP 参数错误」「更多结构化资源」；用户要求继续按 CSIV 无阻塞推进下一 Sprint。
- **Delivery**：`.github/workflows/ci.yml` 新增独立 `agent-delivery` 作业（checkout + setup-python 3.12：RAG `build --out /tmp/rag-index.json`、RAG `check`、交付测试 14 项、RAG 测试 11 项、`S28 DOC AUDIT OK`），`format` 作业仅保留 clang-format（12 个 job 定义 / matrix 展开 13 个运行 job）✅；`agent/rag/rag.py` 新增 `compare_payloads`/`check_saved_index`/`check` 子命令（一致退 0 `RAG INDEX CHECK OK`、陈旧退 1 点名差异字段、缺失/损坏退 2）✅；`agent/mcp/server.py` 升级 1.2.0，新增只读 `check_rag_index` 工具、`spatialai://agent/manifest.json`/`agent/README.md`/`rag/config.json` Resources，非对象 `params`/`arguments`/`uri` 与非法资源/提示词返回 `-32602` ✅；交付测试 14 项、RAG 11 项、负向证明 6 类 ✅；`agent/manifest.json` 同步 S28/1.2.0/11 tools/9 资源模式；更新 Agent README/KB 03/05/06/Skills/AGENTS/Cursor 与报告/overview/roadmap/README/README.zh/CHANGELOG；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 11/11（Windows/WSL）✅、交付 14/14（Windows/WSL）✅、负向证明 6 类点名失败 `NEGATIVE_PROOF_OVERALL=0` ✅、`RAG INDEX CHECK OK` ✅、`S28 DOC AUDIT OK` ✅、CI 配置 12 定义/13 运行 job 且 `agent-delivery` 含 build/check/tests/audit、`format` 仅 clang-format ✅、既有 `spatialai_tests` 159 test(s), 0 failure(s) ✅、设计过程 42 条（S28 6 条）check/render rc=0、问题 strict 关闭、度量 `insufficient-data` 不填 0、自我迭代仅提案；远程 CI 两绿回填 ✅。
- **结果摘要**：Agent 交付检查与 C++ 格式检查在 CI 中独立归因；RAG 索引新鲜度具备可独立复跑的 CLI 与 MCP 只读工具；MCP 参数边界显式返回 `-32602`，负向测试覆盖 RAG 索引陈旧/缺失、MCP 非法参数与越权资源。
- **Θ 修订**：确立「Agent 检查使用独立 `agent-delivery` CI 作业，不混入 clang-format；RAG 索引检查函数在 `rag.py` 单一持有，CLI/MCP/交付测试共用；MCP 协议入参类型错误返回 `-32602`、工具级非法参数返回 `isError`；负向测试只操作临时副本/内存夹具并必须点名坏项」口径。

'''
assert marker in t
if '### S28（2026-12-27' not in t:
    t = t.replace(marker, s28 + marker, 1)
p.write_text(t, encoding='utf-8')
print('sprints ok:', 'S28-AGENT-CI-AND-RAG-HARDENING' in t)

# README
p = ROOT / 'README.md'
t = p.read_text(encoding='utf-8')
t = t.replace('S0–S27', 'S0–S28')
s27_line = '- [S27 Agent tools and negative gates report](docs/s27-agent-tools-and-negative-gates-report.md)'
lines = t.splitlines()
if not any('docs/s28-agent-ci-and-rag-hardening-report.md' in l for l in lines):
    out = []
    inserted = False
    for l in lines:
        out.append(l)
        if l.startswith(s27_line):
            out.append('- [S28 Agent CI and RAG hardening report](docs/s28-agent-ci-and-rag-hardening-report.md) — isolates Agent delivery checks into a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs), adds RAG `check` subcommand and `check_rag_index` MCP tool, structured `spatialai://agent/*` and `spatialai://rag/config.json` resources, strict `-32602` JSON-RPC params validation, 14 delivery + 11 RAG tests with RAG index stale/missing and MCP invalid-parameter negatives; no C++ changes (`ISpatialIndex` stays L2)')
            inserted = True
    assert inserted
    t = '\n'.join(out) + ('\n' if t.endswith('\n') else '')
p.write_text(t, encoding='utf-8')
print('README ok:', 's28-agent-ci-and-rag-hardening-report.md' in t and 'S0–S28' in t)

# README.zh-CN
p = ROOT / 'docs/README.zh-CN.md'
t = p.read_text(encoding='utf-8')
t = t.replace('S0–S27', 'S0–S28')
s27_ref = '[s27-agent-tools-and-negative-gates-report.md](s27-agent-tools-and-negative-gates-report.md)'
lines = t.splitlines()
if not any('s28-agent-ci-and-rag-hardening-report.md' in l for l in lines):
    out = []
    inserted = False
    for l in lines:
        out.append(l)
        if l.startswith(s27_ref):
            out.append('[s28-agent-ci-and-rag-hardening-report.md](s28-agent-ci-and-rag-hardening-report.md)（S28：独立 `agent-delivery` CI 作业、RAG `check` 索引新鲜度门禁与 `check_rag_index` MCP 工具、`spatialai://agent/*`/`spatialai://rag/config.json` 结构化 Resources、非对象参数 `-32602` 加固，交付测试 14 项 + RAG 测试 11 项，不改 C++ 源码，`ISpatialIndex` 维持 L2）、')
            inserted = True
    assert inserted
    t = '\n'.join(out) + ('\n' if t.endswith('\n') else '')
p.write_text(t, encoding='utf-8')
print('README.zh ok:', 's28-agent-ci-and-rag-hardening-report.md' in t and 'S0–S28' in t)

# CHANGELOG
p = ROOT / 'CHANGELOG.md'
t = p.read_text(encoding='utf-8')
if 'S28: project-local Agent CI and RAG hardening' not in t:
    s28_line = ('- S28: project-local Agent CI and RAG hardening (`S28-AGENT-CI-AND-RAG-HARDENING`) — '
                'adds a dedicated `agent-delivery` CI job (12 job definitions / 13 runtime jobs after matrix expansion) '
                'and leaves `format` as pure clang-format; RAG gains `check` plus `compare_payloads`/`check_saved_index` '
                '(0 match / 1 stale with field paths / 2 missing or corrupt); MCP 1.2.0 adds read-only `check_rag_index`, '
                '`spatialai://agent/manifest.json`/`agent/README.md`/`rag/config.json` resources, and `-32602` validation '
                'for non-object `params`/`arguments` and invalid `uri`; delivery tests 14 and RAG tests 11 include RAG stale/missing '
                'and MCP invalid-parameter negatives; no C++ changes, no third-party dependencies, `ISpatialIndex` stays L2. '
                'Report `docs/s28-agent-ci-and-rag-hardening-report.md`.')
    t = t.rstrip('\n') + '\n' + s28_line + '\n'
p.write_text(t, encoding='utf-8')
print('CHANGELOG ok:', 'S28-AGENT-CI-AND-RAG-HARDENING' in t)