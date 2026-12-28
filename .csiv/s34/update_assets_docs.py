from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]


def load(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


def save(rel, text):
    (ROOT / rel).write_text(text, encoding="utf-8")


def rep(text, old, new, count=1, label=""):
    if old not in text:
        raise SystemExit(f"missing replacement anchor [{label or old[:60]}]: {old[:120]!r}")
    return text.replace(old, new, count)


# --- agent/mcp/server.py: switch fixed doc audit path/description to S34, keep version 1.7.0 ---
p = "agent/mcp/server.py"
t = load(p)
t = rep(
    t,
    '"description": "Run the fixed S33 documentation/manifest audit script (.csiv/s33/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
    '"description": "Run the fixed S34 documentation/manifest audit script (.csiv/s34/doc_audit.py) and return its exit code and output tail. Read-only for repository sources.",',
    label="server doc audit description",
)
t = rep(t, 'script = REPO_ROOT / ".csiv" / "s33" / "doc_audit.py"', 'script = REPO_ROOT / ".csiv" / "s34" / "doc_audit.py"', label="server doc audit path")
save(p, t)

# --- agent/manifest.json ---
p = "agent/manifest.json"
t = load(p)
t = rep(t, '"version": "1.7.0"', '"version": "1.8.0"', label="manifest version")
t = rep(t, '"task_id": "S33-MCP-SCHEMA-COMBINATOR-VALIDATION"', '"task_id": "S34-RAG-RETRIEVAL-EVAL-GATE"', label="manifest task")
t = rep(
    t,
    '"description": "SpatialAI 项目 Agent 交付包：MCP 服务、项目 Skills、离线 RAG、Rules 与知识库（S33 MCP 工具 schema 本地 $ref/allOf/anyOf 组合关键字校验、安全引用边界与 run_doc_audit 描述漂移修复，负向证明扩展至 21 类）。"',
    '"description": "SpatialAI 项目 Agent 交付包：MCP 服务、项目 Skills、离线 RAG、Rules 与知识库（S34 离线 RAG 固定评测集、Recall@k/MRR@k/nDCG@k 指标、阈值门禁、rag.py eval CLI 与 ADR-0001，负向证明扩展至 24 类）。"',
    label="manifest description",
)
t = rep(
    t,
    '    "rag_config": "agent/rag/config.json",',
    '    "rag_config": "agent/rag/config.json",\n    "rag_eval_dataset": "agent/rag/eval_queries.json",\n    "rag_eval_adr": "docs/adr-0001-rag-retrieval-eval-gate.md",',
    label="manifest entrypoints eval",
)
t = rep(
    t,
    '    "sources": [\n',
    '''    "eval": {
      "dataset": "agent/rag/eval_queries.json",
      "adr": "docs/adr-0001-rag-retrieval-eval-gate.md",
      "version": 1,
      "k": 5,
      "metrics": ["recall_at_k", "mrr_at_k", "ndcg_at_k"],
      "thresholds": {
        "recall_at_k": 0.9,
        "mrr_at_k": 0.55,
        "ndcg_at_k": 0.65
      },
      "command": "python agent/rag/rag.py eval"
    },
    "sources": [
''',
    label="manifest rag eval",
)
t = rep(
    t,
    '    "rag_embedding_info": "python agent/rag/rag.py embedding-info",\n    "doc_audit": "python .csiv/s33/doc_audit.py",',
    '    "rag_embedding_info": "python agent/rag/rag.py embedding-info",\n    "rag_eval": "python agent/rag/rag.py eval",\n    "doc_audit": "python .csiv/s34/doc_audit.py",',
    label="manifest validation",
)
save(p, t)

# --- agent/tests/test_agent_delivery.py: update manifest/S34 audit assertions only ---
p = "agent/tests/test_agent_delivery.py"
t = load(p)
t = t.replace('self.assertEqual(manifest["task_id"], "S33-MCP-SCHEMA-COMBINATOR-VALIDATION")', 'self.assertEqual(manifest["task_id"], "S34-RAG-RETRIEVAL-EVAL-GATE")')
t = t.replace('self.assertEqual(agent_manifest["task_id"], "S33-MCP-SCHEMA-COMBINATOR-VALIDATION")', 'self.assertEqual(agent_manifest["task_id"], "S34-RAG-RETRIEVAL-EVAL-GATE")')
t = t.replace('self.assertEqual(manifest["version"], "1.7.0")', 'self.assertEqual(manifest["version"], "1.8.0")')
t = t.replace('self.assertEqual(agent_manifest["version"], "1.7.0")', 'self.assertEqual(agent_manifest["version"], "1.8.0")')
t = t.replace('self.assertIn("S33 DOC AUDIT OK", audit_data["output_tail"])', 'self.assertIn("S34 DOC AUDIT OK", audit_data["output_tail"])')
t = t.replace('self.assertIn(".csiv/s33/doc_audit.py", description)', 'self.assertIn(".csiv/s34/doc_audit.py", description)')
t = t.replace('self.assertNotIn("s31", description.lower())', 'self.assertNotIn("s31", description.lower())\n        self.assertNotIn("s33", description.lower())')
save(p, t)

# --- CI ---
p = ".github/workflows/ci.yml"
t = load(p)
t = rep(t, "      - name: Agent delivery, schema combinators and S33 doc audit", "      - name: Agent delivery, RAG eval gate and S34 doc audit", label="CI step name")
t = rep(
    t,
    "          python agent/rag/rag.py check\n          python agent/rag/rag.py embedding-info",
    "          python agent/rag/rag.py check\n          python agent/rag/rag.py eval\n          python agent/rag/rag.py embedding-info",
    label="CI rag eval",
)
t = rep(t, "          python .csiv/s33/doc_audit.py", "          python .csiv/s34/doc_audit.py", label="CI doc audit")
save(p, t)

# --- new S34 report ---
report = '''# S34 — 离线 RAG 检索质量评测与门禁（`S34-RAG-RETRIEVAL-EVAL-GATE`）

- **日期**：2026-12-28
- **档位**：M
- **基线**：`7d854aa`（S33 收口，MCP 1.7.0 / 交付测试 19 项 / RAG 测试 20 项 / 负向证明 21 类）
- **范围**：仅 `agent/rag/rag.py`、`agent/rag/eval_queries.json`、`agent/rag/tests/test_rag.py`、`agent/rag/index.json`、`agent/mcp/server.py`（仅 `run_doc_audit` 固定脚本切 S34，`SERVER_VERSION` 保持 1.7.0）、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`（仅版本/审计断言）、`.csiv/s34/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与过程概要；不改 `modules/`、`apps/`、`tests/`、`benchmarks/`、`scripts/` 的 C++ 源码/测试/基准，不引入第三方 Python 依赖，不联网/不下载模型/不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2。

## 1. 上游信号与问题

S30–S33 为 Agent 交付包增加了可选嵌入插件、RAG 配置结构与索引载荷校验、MCP schema 字符串与组合关键字校验，但检索质量本身没有机器可裁判据：

1. `rag.py` 只有 `query/build/stats/check/embedding-info`，无法量化固定查询集的排序质量；
2. 现有 RAG 测试只断言少量查询返回某个路径，不能拦截多条查询掉出 top-k 或权威来源排名大幅下滑；
3. 检索算法/分块/权重/文档演进缺少回归基线，也无法在 CI 中形成质量门禁。

## 2. 规格与设计（S34-R1..R5）

- **S34-R1（ADR 与口径）**：新增 `docs/adr-0001-rag-retrieval-eval-gate.md`，定义相关性为「命中该查询唯一权威 `expected_source`」、`k=5`、按返回顺序取唯一 `path` 并定位 `expected_source`；指标 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`；默认 BM25 配置下首轮基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143；阈值 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`。
- **S34-R2（评测集与校验）**：新增 `agent/rag/eval_queries.json`（version 1、k 5、thresholds 三指标、12 条查询，覆盖 PostGIS/空间数据、RAG 嵌入与边界、MCP schema、CSIV 与基准汇总）；`load_eval_dataset(path)` 严格校验 JSON 对象、version==1、k∈[1,20]、thresholds 三键为 [0,1] 数值、queries 数量 10..100、id 唯一非空、query 非空、expected_source 为仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
- **S34-R3（指标与阈值）**：`evaluate_retrieval(index, dataset)` 对每条查询调用现有 `index.search(query, k)`，按返回顺序定位 `expected_source` 的 chunk rank：命中则 `recall=1`、`mrr=1/rank`、`ndcg=1/log2(rank+1)`，否则均 0；聚合均值并输出 `passed`、`failures`（形如 `recall_at_k=0.9167 < 0.9500`）与逐查询 `hit_rank`/`top_sources`（按路径去重保留首次出现顺序）；全部指标 ≥ 阈值才通过。
- **S34-R4（CLI 与 CI）**：`rag.py eval [--dataset ...] [--index ...] [--json]`：通过输出 `RAG EVAL OK queries=12 k=5 recall_at_k=... mrr_at_k=... ndcg_at_k=...` 返回 0；阈值失败输出 `RAG EVAL FAIL ... failures=N` 与逐项失败返回 1；数据集错误返回 2。CI `agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 `.csiv/s34/doc_audit.py`，保持 12 个 job 定义 / 13 个运行 job，`format` 仅 clang-format。
- **S34-R5（测试/负向/清单/文档/CSIV）**：RAG 测试 20→23 项（新增评测通过+CLI JSON、缺失来源/阈值违约失败+CLI 返回 1、数据集结构校验错误+CLI 返回 2）；交付测试保持 19 项、benchmark 测试保持 5 项；`.csiv/s34/negative_proof.py` 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）；`agent/manifest.json` 升至 `1.8.0` / `S34-RAG-RETRIEVAL-EVAL-GATE` 并登记 `rag.eval` 数据集/指标/阈值、`validation.rag_eval` 与 `validation.doc_audit=.csiv/s34/doc_audit.py`；MCP `server_version` 保持 `1.7.0`；更新 S34 报告、overview §4.36、roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills，重建 `agent/rag/index.json`，完成 CSIV 复盘/度量/两绿收口。

### 2.1 指标口径

| 指标 | 单查询定义 | 聚合 | 门禁阈值 |
|---|---|---|---|
| `recall_at_k` | 命中 top-k 为 1，否则 0 | 均值 | `0.90` |
| `mrr_at_k` | 命中为 `1/rank`，否则 0 | 均值 | `0.55` |
| `ndcg_at_k` | 命中为 `1/log2(rank+1)`，否则 0 | 均值 | `0.65` |

## 3. TDD 过程

- **RED**：先在 `agent/rag/tests/test_rag.py` 新增 `TestRagRetrievalEval` 3 项（共 23 项），实现前定向运行 `python agent/rag/tests/test_rag.py TestRagRetrievalEval -v` 得 `RED_RC=1`，3 项均因 `load_eval_dataset`/`evaluate_retrieval` 尚未实现而 `ImportError` 失败；证据 `.csiv/s34/evidence/red-rag.log`。
- **GREEN**：实现 `EVAL_VERSION=1`、`DEFAULT_EVAL`、`load_eval_dataset`、`evaluate_retrieval` 与 `eval` CLI 后，定向运行 `Ran 3 tests ... OK`（`TARGET_RC=0`），`python agent/rag/rag.py eval` 输出 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`；证据 `.csiv/s34/evidence/green-rag-eval-targeted.log`。
- **覆盖范围**：新增 3 项覆盖合法评测集与 CLI JSON、缺失来源/阈值违约失败与 CLI 返回 1、11 组数据集结构错误（非法 JSON、非对象、version、k、thresholds 缺键/越界、查询数不足、重复 id、空 query、`..` 来源、非 `.md` 来源）与缺失文件/CLI 返回 2 且无 traceback。

## 4. 实现摘要

- `agent/rag/rag.py`：新增 `EVAL_VERSION = 1`、`DEFAULT_EVAL`、`load_eval_dataset(path, repo_root)`、`evaluate_retrieval(index, dataset)` 与 `eval` 子命令；不改变 `search()`/BM25/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`，原有 `query/build/stats/check/embedding-info` 输出兼容。
- `agent/rag/eval_queries.json`：version 1、k=5、三阈值与 12 条唯一权威来源查询；`docs/adr-0001-rag-retrieval-eval-gate.md` 固化口径、阈值、校验、CLI、CI 与非目标。
- `agent/tests/test_rag.py` 23 项（既有 20 项回归保持）；`agent/tests/test_agent_delivery.py` 保持 19 项（仅同步 manifest 1.8.0/S34 与 `S34 DOC AUDIT OK`/`.csiv/s34/doc_audit.py` 断言）；benchmark 测试保持 5 项。
- `.csiv/s34/negative_proof.py`：S33 21 类 + `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset` 共 24 类，全部点名失败 `NEGATIVE_PROOF_OVERALL=0`。
- `agent/manifest.json`：`version=1.8.0`、`task_id=S34-RAG-RETRIEVAL-EVAL-GATE`、`rag.eval` 元数据、`validation.rag_eval=python agent/rag/rag.py eval`、`validation.doc_audit=python .csiv/s34/doc_audit.py`；`mcp.server_version=1.7.0`、12 工具/10 资源模式/2 提示词保持不变。
- `agent/mcp/server.py`：仅将 `run_doc_audit` 固定脚本/描述切到 `.csiv/s34/doc_audit.py`，`SERVER_VERSION="1.7.0"` 不变。
- `.github/workflows/ci.yml`：`agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 `.csiv/s34/doc_audit.py`；12 个 job 定义 / 13 个运行 job，`format` 仅 clang-format。
- 文档与 Agent 资产：新增本报告与 ADR-0001，更新 `docs/design-development-process-overview.md`（§4.36）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、`agent/README.md`、KB 03/05/06、`agent/skills/spatial-ai/SKILL.md`、`agent/skills/spatial-ai-release/SKILL.md`，并重建 `agent/rag/index.json`。

## 5. 本地验证

| 检查 | 结果 |
|---|---|
| 交付测试（Windows/WSL） | 19 项通过 |
| RAG 测试（Windows/WSL） | 23 项通过 |
| benchmark 汇总测试（Windows/WSL） | 5 项通过 |
| RAG 检索评测 | `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143` |
| 负向证明 | 24 类通过，`NEGATIVE_PROOF_OVERALL=0` |
| RAG 索引 | `RAG INDEX CHECK OK`，默认 `embedding enabled=false active=false backend=none` |
| 基准汇总 | `BENCHMARK SUMMARY CHECK OK suites=4 sources=4` |
| S34 文档审计 | `S34 DOC AUDIT OK jobs=12 runtime_jobs=13` |
| C++ 基线 | `spatialai_tests 159 test(s), 0 failure(s)` |
| WSL 全链 | `VERIFY_S34_OVERALL=0` |

## 6. CI 与收口

- **CI 结构**：12 个 job 定义 / 13 个运行 job；`agent-delivery` 执行 RAG build/check、`rag.py eval`、`embedding-info`、benchmark check、交付 19 项、benchmark 5 项、RAG 23 项与 `.csiv/s34/doc_audit.py`；`format` 仅 clang-format。
- **两绿证据**：见 `.csiv/s34/evidence/ci-two-green.json` 与 `.csiv/s34/执行报告.md` §6（收口时回填 run id）。
- **设计过程与复盘**：`.csiv/设计过程.jsonl` 含 S34 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 记录与 VERIFY addendum；复盘报告与度量按 `insufficient-data` 口径，不填 0、不估造。
- **结论**：S34 在不改变检索算法、索引格式、默认嵌入配置、MCP 工具/资源/提示词与 C++ 基线的前提下，为离线 RAG 建立可复现评测集、指标、阈值、CLI 与 CI 门禁，以 23 项 RAG 测试、19 项交付测试与 24 类负向证明钉住。
'''
save("docs/s34-rag-retrieval-eval-gate-report.md", report)

# --- docs/sprints.md ---
p = "docs/sprints.md"
t = load(p)
s34_sprint = '''### S34（2026-12-28，S34-RAG-RETRIEVAL-EVAL-GATE）
- **上游信号**：S33 收口候选「RAG 检索质量与索引格式演进（需 ADR 与基准判据）」；同时 S30–S33 后检索质量缺少机器可裁判据，无法在演进中拦截排序退化。
- **Delivery**：新增 ADR-0001 与固定评测集 `agent/rag/eval_queries.json`（12 条、k=5、单权威来源，阈值 recall=0.90/MRR=0.55/nDCG=0.65）；`rag.py` 增加 `EVAL_VERSION=1`、`load_eval_dataset`（严格结构/阈值/来源路径校验）、`evaluate_retrieval`（Recall@5/MRR@5/nDCG@5）与 `eval` CLI（`RAG EVAL OK` rc0 / `RAG EVAL FAIL` rc1 / `RAG ERROR` rc2），不改变 BM25/索引格式 2/默认嵌入 none；RAG 测试 20→23 项，交付测试 19 项、benchmark 5 项保持；负向证明 21→24 类（新增 `rag_eval_missing_source`/`rag_eval_threshold_breach`/`rag_eval_malformed_dataset`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`，MCP `server_version` 保持 1.7.0、仅切 `run_doc_audit` 到 `.csiv/s34/doc_audit.py`；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；新增 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md) 与 overview §4.36，roadmap/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB/Skills 同步并重建 RAG 索引；不改 C++ 源码/测试/基准，不引入第三方依赖，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2 ✅。
- **DoD**：RAG 测试 23/23、交付测试 19/19、benchmark 测试 5/5、`RAG EVAL OK`、`RAG INDEX CHECK OK`、`S34 DOC AUDIT OK`、24 类负向证明 `NEGATIVE_PROOF_OVERALL=0`、CI 12 定义/13 运行 job 且 `agent-delivery` 含 `rag.py eval`/S34 audit、既有 `spatialai_tests` 159 test(s), 0 failure(s)、本地 `VERIFY_S34_OVERALL=0`、设计过程/复盘/度量/自我迭代/state 详证据；远程 CI 连续两绿见 `.csiv/s34/evidence/ci-two-green.json`（`two_green=true`，均 13/13 jobs success）。
- **结果摘要**：离线 RAG 具备固定评测集、可手算指标、阈值判定与 CI 门禁；默认 BM25 检索行为、索引格式、MCP 工具面与 C++ 基线不变。
- **Θ 修订**：确立「检索质量以单权威来源二值相关性、k=5、chunk rank 定位、Recall@k/MRR@k/nDCG@k 三指标与阈值门禁为口径；评测集结构错误必须点名并 rc2；任何检索/文档有意变更需重跑 eval，不得直接放宽阈值掩盖退化」口径。

'''
marker = "## 5. 回溯案例对照"
t = rep(t, marker, s34_sprint + marker, label="sprints insert")
save(p, t)

# --- docs/roadmap.md ---
p = "docs/roadmap.md"
t = load(p)
t = t.replace("S1–S33", "S1–S34").replace("S0–S33", "S0–S34")
s33_line_start = t.index("S33（2026-12-28）：")
s33_line_end = t.index("\n", s33_line_start)
s34_roadmap = "\nS34（2026-12-28）：`S34-RAG-RETRIEVAL-EVAL-GATE`——离线 RAG 检索质量评测与门禁：新增 [adr-0001-rag-retrieval-eval-gate.md](adr-0001-rag-retrieval-eval-gate.md) 与固定评测集 `agent/rag/eval_queries.json`（12 条、k=5、唯一权威来源，阈值 recall=0.90/MRR=0.55/nDCG=0.65）；`rag.py` 新增 `load_eval_dataset`/`evaluate_retrieval` 与 `eval` CLI（`RAG EVAL OK` rc0 / `RAG EVAL FAIL` rc1 / `RAG ERROR` rc2），不改变 BM25/索引格式 2/默认嵌入 none；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明（新增 `rag_eval_missing_source`/`rag_eval_threshold_breach`/`rag_eval_malformed_dataset`）；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`，MCP `server_version` 保持 1.7.0、`run_doc_audit` 切 `.csiv/s34/doc_audit.py`；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码与版本号，`ISpatialIndex` 维持 L2；文档新增 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)。"
t = t[:s33_line_end] + s34_roadmap + t[s33_line_end:]
old_chain = "S31 加固 MCP 工具 schema/提示词参数/资源 URI 边界与 RAG 配置结构/索引载荷校验并扩展 15 类负向证明（1.5.0）、S32 扩展字符串 schema `minLength`/`maxLength`/`pattern` 约束（1.6.0）、S33 扩展本地 `$ref`/`allOf`/`anyOf` 组合校验并修复 `run_doc_audit` 描述漂移（1.7.0）"
new_chain = old_chain + "、S34 增加离线 RAG 检索质量评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`，1.8.0）"
if old_chain in t:
    t = t.replace(old_chain, new_chain, 1)
save(p, t)

# --- docs/design-development-process-overview.md ---
p = "docs/design-development-process-overview.md"
t = load(p)
t = t.replace("S0–S33", "S0–S34").replace("S1–S33", "S1–S34")
t = rep(t, "更新日期：2026-12-28（S33 收口，覆盖 S0–S34 逐版本设计过程）", "更新日期：2026-12-28（S34 收口，覆盖 S0–S34 逐版本设计过程）", label="overview date")
t = rep(
    t,
    "[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33）、",
    "[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34）、[s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)（S33）、",
    label="overview report link",
)
s33_row_start = t.index("| S33 | 2026-12-28 |")
s33_row_end = t.index("\n", s33_row_start)
s34_row = "\n| S34 | 2026-12-28 | 离线 RAG 检索质量评测与门禁 | ADR-0001 + 固定 12 条评测集（k=5、单权威来源）；`load_eval_dataset`/`evaluate_retrieval`/`rag.py eval` 计算 Recall@k/MRR@k/nDCG@k（阈值 0.90/0.55/0.65，默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143）；RAG 测试 23 项 + 交付测试 19 项 + benchmark 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP server_version 保持 1.7.0；CI `agent-delivery` 增加 `rag.py eval` 并切 S34 审计（12 job 定义/13 运行 job，`format` 仅 clang-format）；不改 C++ 源码，`ISpatialIndex` 维持 L2 |"
t = t[:s33_row_end] + s34_row + t[s33_row_end:]

s34_section = '''### 4.36 S34 — 离线 RAG 检索质量评测与门禁（2026-12-28，S34-RAG-RETRIEVAL-EVAL-GATE）
- **上游信号**：S33 收口候选「RAG 检索质量与索引格式演进（需 ADR 与基准判据）」；S30–S33 已有嵌入插件、配置/索引校验与 MCP schema 校验，但检索质量缺少机器可裁判据，无法量化排序退化。
- **范围限定**：仅改 `agent/rag/rag.py`、`agent/rag/eval_queries.json`、`agent/rag/tests/test_rag.py`、`agent/rag/index.json`、`agent/mcp/server.py`（仅 `run_doc_audit` 固定脚本切 S34，`SERVER_VERSION` 保持 1.7.0）、`agent/manifest.json`、`agent/tests/test_agent_delivery.py`（仅版本/审计断言）、`.csiv/s34/**`、`.github/workflows/ci.yml`、ADR/Agent README/KB/Skills、根文档与过程概要；不改 C++ 源码/测试/基准，不引入第三方依赖/网络/模型，不 vendor 数据，不做项目版本 bump，`ISpatialIndex` 维持 L2；不改变 BM25 公式/分块/权重/`INDEX_VERSION=2`/默认 `embedding.enabled=false backend="none"`/MCP 12 工具/10 资源模式/2 提示词；CI 维持 **12 个 job 定义/13 个运行 job**，`format` 仅 clang-format。
- **规格/预登记**：`.csiv/s34/规格卡.md` 锁定 S34-R1..R5 与不变式；`任务卡.md` 拆分 T1–T5；`验证矩阵.md` 登记 VM-3401..3409；`docs/adr-0001-rag-retrieval-eval-gate.md` 固化指标、阈值、校验、CLI、CI 与非目标；设计过程记录 SPECIFY/PLAN/RED/GREEN/VERIFY/RELEASE/RETRO 与 VERIFY addendum。
- **实现**：
  - **评测集**：`agent/rag/eval_queries.json` 含 version 1、k=5、阈值 0.90/0.55/0.65 与 12 条查询（PostGIS 连接池、H3、OurAirports、CSIV、MCP 组合/字符串约束、RAG 嵌入/索引、benchmark summary、PostGIS 椭球、R* bulk load、公开数据集），每条唯一 `expected_source`。
  - **数据集校验**：`load_eval_dataset` 校验 JSON 对象、version==1、k 1..20、thresholds 三键为 [0,1] 数值、queries 10..100、id 唯一非空、query 非空、expected_source 仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
  - **指标与 CLI**：`evaluate_retrieval` 调用现有 `index.search(query, k)`，以 `expected_source` chunk rank 计算逐查询 `recall/mrr/ndcg`（`ndcg=1/log2(rank+1)`）与 `hit_rank/top_sources`，聚合均值并比较阈值输出 `passed/failures`；`rag.py eval --dataset --index --json` 通过 `RAG EVAL OK` rc0、阈值失败 `RAG EVAL FAIL ... failures=N` rc1、数据集错误 rc2；首轮默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
  - **测试/负向/清单/CI**：RAG 测试 20→23 项（新增 `test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`）；交付测试 19 项、benchmark 测试 5 项保持；`.csiv/s34/negative_proof.py` 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）全点名 `NEGATIVE_PROOF_OVERALL=0`；`agent/manifest.json` 升 1.8.0/S34 并登记 `rag.eval`、`validation.rag_eval` 与 `validation.doc_audit=.csiv/s34/doc_audit.py`；`run_doc_audit` 切 S34 审计（MCP 服务版本保持 1.7.0）；CI `agent-delivery` 增加 `python agent/rag/rag.py eval` 并切 S34 审计。
  - **文档**：新增本 §4.36 与 [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、ADR-0001，roadmap/sprints/README/README.zh/CHANGELOG/AGENTS/Cursor/Agent README/KB 03/05/06/Skills 同步并重建 RAG 索引。
- **验证**：本地全链 `verify.sh`：`RAG 23/23`、`交付 19/19`、`benchmark 5/5`、`RAG EVAL OK`、负向证明 24/24 `NEGATIVE_PROOF_OVERALL=0`、`RAG INDEX CHECK OK`、`embedding-info` 默认 disabled/none、`S34 DOC AUDIT OK jobs=12 runtime_jobs=13`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`、`VERIFY_S34_OVERALL=0`。
- **远程 CI**：两绿与最终 HEAD 证据见 `.csiv/s34/evidence/ci-two-green.json`、`.csiv/s34/执行报告.md` §6；`agent-delivery` 日志包含 `RAG INDEX CHECK OK`、`RAG EVAL OK`、`embedding enabled=false active=false backend=none`、`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`、`Ran 19 tests`/`Ran 5 tests`/`Ran 23 tests`、`S34 DOC AUDIT OK`，`format` 仅 clang-format。

'''
marker5 = "## 5. 交付前验证与质量门禁"
t = rep(t, marker5, s34_section + marker5, label="overview insert 4.36")
t = rep(t, "S25/S26/S27/S28/S29/S30/S31/S32/S33 收口", "S25/S26/S27/S28/S29/S30/S31/S32/S33/S34 收口", label="overview section5 intro")
ci_bullet_old = "S32 起 MCP 字符串参数按 `inputSchema` 的 `minLength`/`maxLength`/`pattern` 校验并扩展至 18 类负向证明，交付测试 18 项；S33 起 MCP 校验器支持本地 `$ref`/`allOf`/`anyOf` 并拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移，负向证明 21 类、交付测试 19 项，保存 job 摘要、持久化基准摘录与 Agent 作业日志。"
ci_bullet_new = "S32 起 MCP 字符串参数按 `inputSchema` 的 `minLength`/`maxLength`/`pattern` 校验并扩展至 18 类负向证明，交付测试 18 项；S33 起 MCP 校验器支持本地 `$ref`/`allOf`/`anyOf` 并拒绝外部/缺失/循环引用与畸形组合关键字，修复 `run_doc_audit` 描述漂移，负向证明 21 类、交付测试 19 项；S34 起 `rag.py eval` 以固定 12 条评测集计算 Recall@k/MRR@k/nDCG@k 并执行阈值门禁（默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143），RAG 测试 23 项、负向证明 24 类，保存 job 摘要、持久化基准摘录与 Agent 作业日志。"
t = rep(t, ci_bullet_old, ci_bullet_new, label="overview ci bullet")
t = rep(t, "## 6. 当前状态与后续（2026-12-28 S33）", "## 6. 当前状态与后续（2026-12-28 S34）", label="overview section6 heading")
t = rep(t, "Agent 交付包测试 19 项 + benchmark 汇总测试 5 项 + RAG 测试 20 项在 Windows/WSL 均通过、负向证明 21 类。", "Agent 交付包测试 19 项 + benchmark 汇总测试 5 项 + RAG 测试 23 项在 Windows/WSL 均通过、负向证明 24 类。", label="overview counts")
chain_old = "S32 将 MCP 工具字符串参数约束收口到 `inputSchema` 单一事实源（`minLength`/`maxLength`/`pattern`，6 个字符串入参显式声明，处理器移除重复形状检查），S33 为同一 `inputSchema` 增加本地 `$ref`/`allOf`/`anyOf` 组合校验与外部/缺失/循环引用拒绝、修复 `run_doc_audit` 描述 S31 漂移，交付测试 19 项、负向证明 21 类（C++ 源码与接口语义仍不变）"
chain_new = chain_old + "，S34 为离线 RAG 增加固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（`rag.py eval`、ADR-0001），RAG 测试 23 项、负向证明 24 类（C++ 源码与接口语义仍不变）"
t = rep(t, chain_old, chain_new, label="overview chain")
t = rep(t, "**S32/S33 交付与下一步候选**", "**S33/S34 交付与下一步候选**", label="overview candidates heading")
t = rep(
    t,
    "报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`。后续候选：Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束（如需引入须另立规格与测试）；RAG 检索质量与索引格式演进（需 ADR 与基准判据）；",
    "报告 `docs/s31-agent-boundary-hardening-report.md`、`docs/s32-mcp-schema-constraint-extension-report.md`、`docs/s33-mcp-schema-combinator-validation-report.md`、`docs/s34-rag-retrieval-eval-gate-report.md`。后续候选：Agent 检查扩展到其他 CI 作业（保持 `format` 纯 clang-format）；MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束（如需引入须另立规格与测试）；RAG 索引格式演进与真实可离线向量后端接入（须另立 ADR 与延迟/质量基准）；",
    label="overview candidates text",
)
old_cmd = "python .csiv/s33/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s33/verify.sh\n```"
new_cmd = old_cmd[:-3] + "\n\n# 18) S34 离线 RAG 检索质量评测与门禁验证（Windows 或 WSL）\npython agent/rag/rag.py eval\npython agent/rag/tests/test_rag.py -v\npython agent/tests/test_agent_delivery.py -v\npython .csiv/s34/negative_proof.py\npython .csiv/s34/doc_audit.py\nwsl.exe -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s34/verify.sh\n```"
t = rep(t, old_cmd, new_cmd, label="overview repro S34")
t = rep(
    t,
    "  [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、",
    "  [s33-mcp-schema-combinator-validation-report.md](s33-mcp-schema-combinator-validation-report.md)、\n  [s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)、",
    label="overview references S34",
)
save(p, t)

# --- README.md ---
p = "README.md"
t = load(p)
s34_bullet = "- [S34 offline RAG retrieval eval gate report](docs/s34-rag-retrieval-eval-gate-report.md) — ADR-0001 fixed 12-query set (k=5, single expected source), Recall@k/MRR@k/nDCG@k with thresholds 0.90/0.55/0.65, `rag.py eval` CLI (OK/Fail/Error exit 0/1/2), RAG tests 23 + delivery tests 19 + benchmark 5 + 24-class negative proof, manifest 1.8.0/S34; no C++ changes (`ISpatialIndex` stays L2)\n"
marker_b33 = "- [S33 MCP schema combinators report]"
t = rep(t, marker_b33, s34_bullet + marker_b33, label="README S34 bullet")
t = t.replace("S0–S33", "S0–S34")
save(p, t)

# --- docs/README.zh-CN.md ---
p = "docs/README.zh-CN.md"
t = load(p)
s34_zh = "[s34-rag-retrieval-eval-gate-report.md](s34-rag-retrieval-eval-gate-report.md)（S34：ADR-0001 固定 12 条评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁（0.90/0.55/0.65），`rag.py eval` CLI 返回 0/1/2；RAG 测试 23 项 + 交付测试 19 项 + benchmark 测试 5 项 + 24 类负向证明；manifest 1.8.0/S34，MCP 服务版本保持 1.7.0；不改 C++ 源码，`ISpatialIndex` 维持 L2）、\n"
marker_zh33 = "[s33-mcp-schema-combinator-validation-report.md]"
t = rep(t, marker_zh33, s34_zh + marker_zh33, label="README.zh S34 bullet")
t = t.replace("S0–S33", "S0–S34")
save(p, t)

# --- CHANGELOG.md ---
p = "CHANGELOG.md"
t = load(p)
s34_changelog = "- S34: Offline RAG retrieval quality evaluation gate (`S34-RAG-RETRIEVAL-EVAL-GATE`) — ADR-0001 fixes a 12-query eval set (`agent/rag/eval_queries.json`, k=5, single expected source), defines Recall@k / MRR@k / nDCG@k (gain `1/log2(rank+1)`) and thresholds `recall_at_k=0.90`, `mrr_at_k=0.55`, `ndcg_at_k=0.65` (default BM25 baseline recall=1.0, MRR≈0.6208, nDCG≈0.7143); `rag.py` adds `load_eval_dataset` strict validation (JSON object, version 1, k 1..20, thresholds in [0,1], 10..100 unique queries, repo-relative `.md` expected_source without `..`), `evaluate_retrieval` and `eval` CLI (`RAG EVAL OK` exit 0 / `RAG EVAL FAIL` exit 1 / `RAG ERROR` exit 2) without changing BM25, `INDEX_VERSION=2` or default embedding `none`; RAG tests 23 + delivery tests 19 + benchmark tests 5 + 24 类负向证明 (24-class negative proof, `NEGATIVE_PROOF_OVERALL=0`); manifest 1.8.0/S34 registers `rag.eval`, MCP `server_version` stays 1.7.0 and `run_doc_audit` switches to `.csiv/s34/doc_audit.py`; `agent-delivery` CI adds `rag.py eval` and switches to S34 audit (12 job definitions / 13 runtime jobs, `format` clang-format only); no C++ changes, no third-party dependencies, no project version bump, `ISpatialIndex` stays L2. Report `docs/s34-rag-retrieval-eval-gate-report.md`.\n"
marker_ch = "- S33: MCP tool schema combinators"
t = rep(t, marker_ch, s34_changelog + marker_ch, label="CHANGELOG S34")
save(p, t)

# --- agent/README.md ---
p = "agent/README.md"
t = load(p)
t = rep(
    t,
    "Rules 与知识库**（S33 为 MCP 工具 schema 增加本地 `$ref`/`allOf`/`anyOf` 组合校验并修复 `run_doc_audit` 描述漂移）。",
    "Rules 与知识库**（S34 为离线 RAG 增加固定评测集、Recall@k/MRR@k/nDCG@k 指标、阈值门禁与 `rag.py eval` CLI）。",
    label="agent README intro",
)
t = rep(t, "RAG 单测（20 项，含配置结构与索引载荷边界）", "RAG 单测（23 项，含检索评测门禁、配置结构与索引载荷边界）", label="agent README tree test count")
t = rep(t, "| `run_doc_audit` | 执行固定 S33 文档/清单/CI 审计脚本 `.csiv/s33/doc_audit.py` |", "| `run_doc_audit` | 执行固定 S34 文档/清单/CI 审计脚本 `.csiv/s34/doc_audit.py` |", label="agent README tool row")
t = rep(t, "以及 S32 配置结构与损坏索引载荷边界；S33 补齐 schema 组合关键字契约。", "以及 S32 配置结构与损坏索引载荷边界；S33 补齐 schema 组合关键字契约；S34 增加固定 12 条评测集与 `rag.py eval` 检索质量门禁（Recall@k/MRR@k/nDCG@k，阈值 0.90/0.55/0.65）。", label="agent README rag note")
t = rep(t, "- 负向证明在 S32 阶段扩至 18 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 + S32 字符串 `minLength`/`maxLength`/`pattern` 三类）；S33 再扩至 21 类。", "- 负向证明在 S32 阶段扩至 18 类（S30 9 类 + 提示词未知参数、非字符串 `goal`、资源 URI 严格性、工具 schema 违约、RAG 非法顶层配置、RAG 损坏索引载荷 + S32 字符串 `minLength`/`maxLength`/`pattern` 三类）；S33 再扩至 21 类；S34 增至 24 类（新增 RAG eval 缺来源/阈值违约/畸形数据集）。", label="agent README negative history")
s34_agent_section = '''### 11. 离线 RAG 检索质量评测与门禁（S34）

- ADR-0001 固化口径：固定 12 条评测查询（`agent/rag/eval_queries.json`，version 1、k=5、单权威 `expected_source`），`evaluate_retrieval` 按 `index.search(query, 5)` 的 chunk rank 计算 `recall_at_k`、`mrr_at_k`、`ndcg_at_k=1/log2(rank+1)`；阈值 `recall_at_k=0.90`、`mrr_at_k=0.55`、`ndcg_at_k=0.65`，默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
- `load_eval_dataset` 严格校验 JSON 对象、version==1、k 1..20、thresholds 三键 [0,1] 数值、queries 10..100、id 唯一非空、query 非空、expected_source 仓库相对 `.md` 且无 `..`；错误抛 `ValueError`，CLI 输出 `RAG ERROR` 返回 2 且无 traceback。
- `rag.py eval [--dataset ...] [--index ...] [--json]`：通过输出 `RAG EVAL OK ...` 返回 0；阈值失败输出 `RAG EVAL FAIL ... failures=N` 与逐项 `metric=actual < threshold` 返回 1；数据集/IO 错误返回 2。默认实时构建索引，`--index` 使用已保存索引。
- RAG 测试 20→23 项（新增 `test_rag_eval_dataset_passes_and_cli_reports_metrics`、`test_rag_eval_fails_on_missing_source_and_threshold_breach`、`test_rag_eval_dataset_validation_errors`），交付测试 19 项、benchmark 测试 5 项保持；负向证明 21→24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`），全部点名失败 `NEGATIVE_PROOF_OVERALL=0`；不改 BM25/分块/权重/索引格式 2/默认嵌入 none，MCP 12 工具/10 资源模式/2 提示词与 `SERVER_VERSION=1.7.0` 不变。

'''
marker_agent_test = "## 测试与验收"
t = rep(t, marker_agent_test, s34_agent_section + marker_agent_test, label="agent README S34 section")
t = t.replace("python .csiv/s33/doc_audit.py", "python .csiv/s34/doc_audit.py")
t = t.replace("测试覆盖（交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项）：", "测试覆盖（交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项）：")
t = t.replace("交付 19 项 + benchmark 5 项 + RAG 20 项测试、S33 文档审计", "交付 19 项 + benchmark 5 项 + RAG 23 项测试、S34 文档审计")
t = t.replace("- 负向门禁（21 类）：", "- 负向门禁（24 类）：")
t = t.replace("交付 19 项 + benchmark 5 项 + RAG 20 项测试、S33 文档审计；`format` 作业只做 clang-format。", "交付 19 项 + benchmark 5 项 + RAG 23 项测试、S34 文档审计；`format` 作业只做 clang-format。")
t = t.replace("交付 19 项 + benchmark 5 项 + RAG\n  20 项测试、S33 文档审计", "交付 19 项 + benchmark 5 项 + RAG\n  23 项测试、S34 文档审计")
save(p, t)

# --- KB 03 ---
p = "agent/knowledge/03-build-test-and-ci.md"
t = load(p)
t = rep(
    t,
    "- `agent-delivery` 独立作业：RAG `build`/`check`、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项、`S33 DOC AUDIT OK`；S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 21 类；",
    "- `agent-delivery` 独立作业：RAG `build`/`check`、`rag.py eval`（S34 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁）、`embedding-info`（S30 可选嵌入后端）、`benchmark_summary.py check`（S29）、交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项、`S34 DOC AUDIT OK`；S34 检索质量评测门禁、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移测试、S32 `minLength`/`maxLength`/`pattern` 约束与 S31 提示词/URI/RAG config/index payload 边界测试覆盖，负向证明 24 类；",
    label="KB03 bullet",
)
save(p, t)

# --- KB 05 ---
p = "agent/knowledge/05-csiv-workflow-and-gates.md"
t = load(p)
s33_sentence_end = "修改 schema 组合关键字、引用解析或工具审计脚本路径后必须复跑。"
t = rep(
    t,
    s33_sentence_end,
    s33_sentence_end + "S34 增加离线 RAG 检索质量评测与门禁（固定 12 条评测集、Recall@k/MRR@k/nDCG@k 阈值 0.90/0.55/0.65、`rag.py eval` CLI），由 `.csiv/s34/doc_audit.py`、RAG 测试 23 项、交付测试 19 项与 24 类负向证明（`python .csiv/s34/negative_proof.py`）门禁；修改检索算法、分块/权重、`eval_queries.json`、阈值或文档语料后必须复跑 `rag.py eval`。",
    label="KB05 S34 paragraph",
)
t = rep(
    t,
    "S33 起本地 `$ref`/`allOf`/`anyOf` 组合关键字与引用安全边界由 S33 审计、交付测试 19 项与 21 类负向证明门禁。",
    "S33 起本地 `$ref`/`allOf`/`anyOf` 组合关键字与引用安全边界由 S33 审计、交付测试 19 项与 21 类负向证明门禁；S34 起离线 RAG 检索质量由 S34 审计、`rag.py eval`、RAG 测试 23 项与 24 类负向证明门禁（默认 BM25 基线 recall=1.0、MRR≈0.6208、nDCG≈0.7143，阈值 0.90/0.55/0.65）。",
    label="KB05 quality line",
)
save(p, t)

# --- KB 06 ---
p = "agent/knowledge/06-agent-tooling-and-mcp.md"
t = load(p)
t = rep(t, "执行仓库固定脚本 `.csiv/s33/doc_audit.py`", "执行仓库固定脚本 `.csiv/s34/doc_audit.py`", label="KB06 doc audit path")
t = rep(t, "- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；当前审计 `.csiv/s33/doc_audit.py`。", "- 测试：S32 阶段交付 18 项、RAG 20 项、负向证明 18 类；S33 阶段交付 19 项、负向证明 21 类；S34 阶段 RAG 23 项、交付 19 项、负向证明 24 类；当前审计 `.csiv/s34/doc_audit.py`。", label="KB06 S31 line")
s34_kb = '''### 离线 RAG 检索质量评测与门禁（S34）

- 固定评测集 `agent/rag/eval_queries.json`（version 1、k=5、阈值 `recall_at_k=0.90` / `mrr_at_k=0.55` / `ndcg_at_k=0.65`、12 条单权威来源查询）；`load_eval_dataset` 严格校验结构并在错误时抛 `ValueError`（CLI `RAG ERROR` 返回 2）。
- `evaluate_retrieval` 按现有 `KnowledgeIndex.search(query, k)` 返回顺序定位 `expected_source` chunk rank，计算 `recall_at_k`、`mrr_at_k=1/rank`、`ndcg_at_k=1/log2(rank+1)` 并输出 `passed/failures/queries(hit_rank, top_sources)`；默认 BM25 基线 `RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6208 ndcg_at_k=0.7143`。
- `rag.py eval [--dataset ...] [--index ...] [--json]`：通过 `RAG EVAL OK` rc0、阈值失败 `RAG EVAL FAIL ... failures=N` rc1、数据集/IO 错误 `RAG ERROR` rc2；不改 BM25/索引格式 2/默认嵌入 none/MCP 工具面。
- RAG 测试 23 项（新增 3 项评测门禁用例）、交付测试 19 项、benchmark 测试 5 项；负向证明 24 类（新增 `rag_eval_missing_source`、`rag_eval_threshold_breach`、`rag_eval_malformed_dataset`）。

'''
marker_kb = "### MCP 工具 Schema 字符串约束扩展（S32）"
t = rep(t, marker_kb, s34_kb + marker_kb, label="KB06 S34 section")
t = t.replace("`python .csiv/s33/doc_audit.py`", "`python .csiv/s34/doc_audit.py`")
t = t.replace("交付测试 19 项、benchmark 测试 5 项、RAG 测试 20 项与\n  `S33 DOC AUDIT OK`", "交付测试 19 项、benchmark 测试 5 项、RAG 测试 23 项与\n  `S34 DOC AUDIT OK`")
save(p, t)

# --- Skills ---
p = "agent/skills/spatial-ai/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s33/doc_audit.py", "python .csiv/s34/doc_audit.py").replace("python .csiv/s33/negative_proof.py", "python .csiv/s34/negative_proof.py")
t = rep(
    t,
    "python agent/benchmark_summary.py check\npython .csiv/s34/doc_audit.py",
    "python agent/benchmark_summary.py check\npython agent/rag/rag.py eval\npython .csiv/s34/doc_audit.py",
    label="skill spatial eval command",
)
t = rep(t, "- `run_doc_audit`：执行固定 S33 文档/清单/CI 审计脚本并返回退出码与输出尾部。", "- `run_doc_audit`：执行固定 S34 文档/清单/CI 审计脚本并返回退出码与输出尾部。", label="skill spatial doc audit")
t = rep(
    t,
    "- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。",
    "- RAG 检索评测（S34）：`rag.py eval [--dataset ...] [--index ...] [--json]` 读取固定 12 条评测集，输出 Recall@k/MRR@k/nDCG@k 并按阈值（0.90/0.55/0.65）返回 0/1，数据集错误 `RAG ERROR` 返回 2；不改 BM25/索引格式与默认嵌入配置。\n- `check_rag_index`：只读比对 `agent/rag/index.json` 与实时构建，返回 `passed/stats/mismatches`。",
    label="skill spatial eval contract",
)
save(p, t)

p = "agent/skills/spatial-ai-release/SKILL.md"
t = load(p)
t = t.replace("python .csiv/s33/negative_proof.py", "python .csiv/s34/negative_proof.py").replace("python .csiv/s33/doc_audit.py", "python .csiv/s34/doc_audit.py")
t = rep(
    t,
    "交付 19 项/benchmark 5 项/RAG 20 项测试与 S33 文档审计（含 `hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 21 类负向证明）",
    "交付 19 项/benchmark 5 项/RAG 23 项测试与 S34 文档审计（含 `rag.py eval` 固定评测集与 Recall@k/MRR@k/nDCG@k 阈值门禁、`hashed_ngram` 可选嵌入混合检索、`get_benchmark_summary` 工具、S33 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与描述漂移修复、S32 字符串 `minLength`/`maxLength`/`pattern` 约束、S31 prompt/URI 与 RAG config/index payload 边界校验及 24 类负向证明）",
    label="skill release CI line",
)
t = rep(
    t,
    "python agent/benchmark_summary.py check`、`python .csiv/s34/negative_proof.py`、`python .csiv/s34/doc_audit.py` 与相关 C++ 测试。",
    "python agent/benchmark_summary.py check`、`python agent/rag/rag.py eval`、`python .csiv/s34/negative_proof.py`、`python .csiv/s34/doc_audit.py` 与相关 C++ 测试。",
    label="skill release precheck",
)
save(p, t)

# --- AGENTS.md ---
p = "AGENTS.md"
t = load(p)
t = t.replace(".csiv/s33/doc_audit.py", ".csiv/s34/doc_audit.py")
t = rep(
    t,
    "python agent/benchmark_summary.py check\npython agent/rag/rag.py query",
    "python agent/benchmark_summary.py check\npython agent/rag/rag.py eval\npython agent/rag/rag.py query",
    label="AGENTS commands eval",
)
t = rep(
    t,
    "   `python agent/rag/rag.py embedding-info`、`python agent/benchmark_summary.py check`\n   与 `python .csiv/s34/doc_audit.py`（刷新 `agent/rag/index.json`）。",
    "   `python agent/rag/rag.py eval`、`python agent/rag/rag.py embedding-info`、\n   `python agent/benchmark_summary.py check` 与 `python .csiv/s34/doc_audit.py`（刷新 `agent/rag/index.json`）。",
    label="AGENTS hard rule 9",
)
t = rep(
    t,
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。",
    "- `agent/mcp/server.py`：stdio MCP 服务（tools/resources/prompts；含只读 `get_benchmark_summary` 与 `spatialai://benchmarks/summary.json`；`search_knowledge` 支持可选嵌入混合检索；S34 固定审计脚本切 `.csiv/s34/doc_audit.py`，S33 工具 schema 本地 `$ref`/`allOf`/`anyOf` 组合校验、S32 字符串 `minLength`/`maxLength`/`pattern` 校验与提示词/资源 URI 边界校验，MCP 1.7.0）。\n- `agent/rag/eval_queries.json`：S34 固定 12 条检索评测集（k=5、单权威来源，阈值 0.90/0.55/0.65），由 `python agent/rag/rag.py eval` 执行。",
    label="AGENTS mcp/rag map",
)
save(p, t)

# --- Cursor ---
p = ".cursor/rules/spatial-ai.mdc"
t = load(p)
t = t.replace(".csiv/s33/doc_audit.py", ".csiv/s34/doc_audit.py")
t = rep(
    t,
    "run `python agent/benchmark_summary.py check`, and run `python .csiv/s34/doc_audit.py` (S33 doc audit, MCP 1.7.0; schema validation covers local `$ref`/`allOf`/`anyOf`, string `minLength`/`maxLength`/`pattern`, prompts/resources boundaries and RAG config/index payload; delivery tests 19, negative proof 21).",
    "run `python agent/benchmark_summary.py check`, run `python agent/rag/rag.py eval`, and run `python .csiv/s34/doc_audit.py` (S34 doc audit, ADR-0001 RAG retrieval eval gate: 12 queries, Recall@k/MRR@k/nDCG@k thresholds 0.90/0.55/0.65; MCP 1.7.0 schema validation; RAG tests 23, delivery tests 19, negative proof 24).",
    label="cursor S34",
)
save(p, t)

print("updated S34 assets, docs and agent knowledge")