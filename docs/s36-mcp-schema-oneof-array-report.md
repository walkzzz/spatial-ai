# S36 — MCP 工具 Schema `oneOf` 与数组约束校验

- 任务编号：`S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION`
- 日期：2026-12-28
- 档位：M
- 基线：`6f793af8e414717541b92789eaf049c13113f361`（S35 收口）
- 规格/任务/矩阵：`.csiv/s36/规格卡.md`、`.csiv/s36/任务卡.md`、`.csiv/s36/验证矩阵.md`
- 执行报告：`.csiv/s36/执行报告.md`

## 1. 背景与目标

S31–S33 已将 MCP 工具 `tools/call` 的参数校验收口到 `TOOLS[*].inputSchema` 单一事实源，支持必填/未知字段/类型/enum/数值范围、字符串 `minLength`/`maxLength`/`pattern`、同一 schema 内本地 `$ref`/`allOf`/`anyOf`，但 schema 校验器仍缺少 `oneOf` 与数组约束。S35 收口候选明确列出「MCP 新工具契约测试与 `oneOf`/远程 `$ref`/数组约束」。本 Sprint 仅扩展本地 schema 校验器，使 `oneOf`、数组 `items`、`minItems`/`maxItems`、`uniqueItems` 具备明确契约、错误文案与可证伪负向证明；不新增工具/资源/提示词，不引入远程 `$ref`、`not`、`if`/`then`/`else` 或元组 `items`。

## 2. 实现

### 2.1 `oneOf` 校验

- `agent/mcp/server.py` 在 `_validate_value_against_schema` 增加 `oneOf`：
  - schema 形状：`oneOf` 必须为非空列表，否则返回 `invalid schema for <label>: oneOf must be a non-empty list`；
  - 值校验：对每个子 schema 递归调用校验，仅当恰好 1 个子 schema 通过时合法；0 个或多个匹配返回 `<label> must match exactly one oneOf schema`。
- 子 schema 校验复用既有 `$ref`/`allOf`/`anyOf`/对象/字符串/数值/数组逻辑，错误只在恰好 1 个失败时吞掉（正常通过），不改变其他关键字的首错返回语义。

### 2.2 数组 `items`、`minItems`/`maxItems` 与 `uniqueItems`

- 数组值（`isinstance(value, list)`）校验时先检查关键字形状，再校验值：
  - `items`：必须为 schema 对象，否则 `invalid schema for <label>: items must be a schema object`；逐元素递归校验，元素错误定位为 `<label>[i]`（例如 `tags[0] must be string`）；
  - `minItems`/`maxItems`：必须为非负整数（布尔值拒绝），否则 `invalid schema for <label>: minItems must be a non-negative integer` / `invalid schema for <label>: maxItems must be a non-negative integer`；长度不足/超出分别返回 `<label> must have at least N items` / `<label> must have at most N items`；
  - `uniqueItems`：必须为布尔值，否则 `invalid schema for <label>: uniqueItems must be a boolean`；为 `true` 时用 `json.dumps(item, sort_keys=True, separators=(",", ":"))` 做 JSON 规范序列化判重，重复返回 `<label> must contain unique items`；为 `false` 时允许重复；`true` 与 `1` 序列化不同（`true` / `1`），不会误判重复。
- 上述错误沿用 `invalid arguments for <tool>:` 前缀并以 `isError=true` 工具结果返回；协议层非法 `params`/`arguments` 仍返回 `-32602`。

### 2.3 版本、审计路径与清单

- `SERVER_VERSION` 升至 `1.9.0`；`run_doc_audit` 描述与固定脚本切至 `.csiv/s36/doc_audit.py`；既有 13 个工具、11 个资源模式、18 条资源、2 个提示词与默认 RAG 检索行为不变。
- `agent/manifest.json` 升至 `1.10.0` / `S36-MCP-SCHEMA-ONEOF-ARRAY-VALIDATION`，`mcp.server_version=1.9.0`，`validation.doc_audit="python .csiv/s36/doc_audit.py"`；`rag.eval.summary.sprint` 保持 `S35-RAG-EVAL-SUMMARY-MCP` 不改写历史。

### 2.4 测试、负向证明与 CI

- 交付测试 20→21 项：新增 `test_mcp_schema_oneof_and_array_validation`，覆盖 `oneOf` 合法/零匹配/多匹配/畸形 schema、`items` 递归与畸形、`minItems`/`maxItems` 边界与畸形、`uniqueItems` `true`/`false`/布尔与整数区分/畸形、server 版本与描述路径；其余版本/路径断言同步 S36/1.9.0/1.10.0。
- RAG 测试 26 项、benchmark 测试 5 项保持；负向证明 28→32 类：新增 `mcp_schema_oneof`、`mcp_schema_array_items`、`mcp_schema_array_length`、`mcp_schema_array_unique`，全部点名失败且 `NEGATIVE_PROOF_OVERALL=0`。
- CI `agent-delivery` 保持执行 RAG build/check/eval、`eval_summary.py check`、`embedding-info`、`benchmark_summary.py check`、交付 21 项/benchmark 5 项/RAG 26 项测试，并切至 `.csiv/s36/doc_audit.py`；维持 12 个 job 定义/13 个运行 job，`format` 仅 clang-format。

## 3. 文档与资产同步

- 新增本报告、`.csiv/s36/` 规格/任务/矩阵/审计/负向证明/验证/执行报告。
- 更新 `docs/design-development-process-overview.md`（§4.38、S0–S36）、`docs/roadmap.md`、`docs/sprints.md`、`README.md`、`docs/README.zh-CN.md`、`CHANGELOG.md`、`agent/README.md`、`AGENTS.md`、`.cursor/rules/spatial-ai.mdc`、知识库 03/05/06 与项目 Skills；重跑 S36 文档审计、重建 `agent/rag/index.json` 并重新生成 `agent/rag/eval-summary.json`。

## 4. 验证摘要

- `python agent/tests/test_agent_delivery.py -v`：21/21；`python agent/rag/tests/test_rag.py -v`：26/26；`python agent/tests/test_benchmark_summary.py -v`：5/5；
- `python agent/rag/rag.py build` / `check` / `eval`：`RAG INDEX CHECK OK`、`RAG EVAL OK queries=12 k=5 recall_at_k=1.0000 mrr_at_k=0.6319 ndcg_at_k=0.7237`；
- `python agent/rag/eval_summary.py build` / `check`：`RAG EVAL SUMMARY BUILT/CHECK OK`；
- `python .csiv/s36/negative_proof.py`：32/32 PASS，`NEGATIVE_PROOF_OVERALL=0`；
- `python .csiv/s36/doc_audit.py`：`S36 DOC AUDIT OK checks=... jobs=12 runtime_jobs=13`；`python agent/benchmark_summary.py check`：`BENCHMARK SUMMARY CHECK OK suites=4 sources=4`；`embedding-info` 默认 `enabled=false active=false backend=none`；
- `.csiv/s36/verify.sh`（WSL）与 Windows 侧日志输出 `VERIFY_S36_OVERALL=0`，C++ 基线 `spatialai_tests 159 test(s), 0 failure(s)`；远程 CI 两绿证据见 `.csiv/s36/evidence/ci-two-green.json` 与 `.csiv/s36/执行报告.md`。

## 5. 非目标与边界

- 不实现远程 `$ref`、`not`、`if`/`then`/`else`、元组 `items` 或新增工具/资源/提示词；
- 不改变既有工具 schema 形状、默认 RAG 检索行为、评测集/阈值、索引格式 `INDEX_VERSION=2` 或默认嵌入 `none`；
- 不修改 C++ 源码/项目版本号，不引入第三方依赖/网络/模型，不提升成熟度等级（`ISpatialIndex` 维持 L2），不改变 CI job 结构（12 个 job 定义/13 个运行 job）。