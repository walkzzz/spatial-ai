# CSIV 受控工程流程与门禁

## 流程模型

SpatialAI 使用 CSIV（Controlled SDD/TDD/Cybernetics Engineering）闭环：

```
SPECIFY → PLAN → TASK → RED → GREEN → REFACTOR → VERIFY → RELEASE → OPERATE → RETRO → DONE
```

核心原则：先规格/预登记判据，再让目标测试真实变红（RED），最小改动转绿（GREEN），
独立验证（VERIFY），带证据发布（RELEASE），最后复盘与度量（RETRO）。

## 工程档案

| 路径 | 内容 |
|---|---|
| `.csiv/s<NN>/规格卡.md` | What/Why、需求 ID、非目标 |
| `.csiv/s<NN>/任务卡.md` | 任务拆分与边界 |
| `.csiv/s<NN>/验证矩阵.md` | VM 条目与可重跑证据 |
| `.csiv/s<NN>/verify.sh` | Sprint 全链验证脚本 |
| `.csiv/s<NN>/evidence/` | 命令日志、基准输出、CI artifact 抽取 |
| `.csiv/s<NN>/执行报告.md` | 预检、RED→GREEN、验证表、问题/复盘/度量/CI |
| `.csiv/issues.jsonl` | 发现即记录的问题台账（追加式） |
| `.csiv/设计过程.jsonl` | 设计岔路、弃案、证据、revisit 条件（单一持有） |
| `.csiv/复盘报告.md` | 滚动复盘报告；指纹存档永不覆盖 |
| `.csiv/state.json` | 当前 Sprint 状态、验证摘要、CI 状态、历史 |

## 常用工具

脚本位于 `.csiv/tools/@user_c9c99682/controlled-sdd-tdd-cybernetics-engineering/scripts/`：

```bash
python3 .csiv/tools/.../scripts/设计过程.py . --check
python3 .csiv/tools/.../scripts/设计过程.py . --render --out .csiv/设计过程.md
python3 .csiv/tools/.../scripts/设计过程.py . --add --task-id <ID> --phase <PHASE> \
  --decision "..." --alternatives "A：...；弃因：..." --evidence "命令 -> 结果" --revisit-if "..."

python3 .csiv/tools/.../scripts/事后复盘.py . --skill <skill-root> --task-id <ID> --level M
python3 .csiv/tools/.../scripts/度量.py . --input .csiv/s<NN>/observation.json --write
python3 .csiv/tools/.../scripts/自我迭代.py . --skill <skill-root>
```

S29 的 `agent/benchmark-summary.json` 由证据日志确定性提取，修改证据或汇总后需复跑 `benchmark_summary.py check`、`get_benchmark_summary` 工具相关测试与对应测试。S30 的 RAG 嵌入后端插件默认关闭（`enabled=false, backend=none`），修改 `agent/rag/config.json` 的 `embedding` 或 `agent/rag/embeddings/` 后需复跑 `rag.py embedding-info`、`rag.py check`、RAG 测试与交付测试。S31 的 MCP tool schema / prompt 参数 / resource URI 边界与 RAG config/index payload 结构校验由 `.csiv/s31/doc_audit.py`、交付测试 17 项、RAG 测试 20 项与 15 类负向证明（`python .csiv/s31/negative_proof.py`）共同门禁，修改 `agent/mcp/server.py` 或 `agent/rag/rag.py` 后必须复跑。S32 扩展 MCP 字符串 schema `minLength`/`maxLength`/`pattern` 校验（6 个字符串入参显式声明约束，错误统一 `invalid arguments for <tool>:`），由 `.csiv/s32/doc_audit.py`、交付测试 18 项、RAG 测试 20 项与 18 类负向证明（`python .csiv/s32/negative_proof.py`）门禁；修改 schema 字符串约束后必须复跑。S33 增加 MCP schema 本地 `$ref`/`allOf`/`anyOf` 组合校验与 `run_doc_audit` 描述漂移修复，由 `.csiv/s33/doc_audit.py`、交付测试 19 项、RAG 测试 20 项与 21 类负向证明（`python .csiv/s33/negative_proof.py`）门禁；修改 schema 组合关键字、引用解析或工具审计脚本路径后必须复跑。S34 增加离线 RAG 检索质量评测与门禁（固定 12 条评测集、Recall@k/MRR@k/nDCG@k 阈值 0.90/0.55/0.65、`rag.py eval` CLI），由 `.csiv/s34/doc_audit.py`、RAG 测试 23 项、交付测试 19 项与 24 类负向证明（`python .csiv/s34/negative_proof.py`）门禁；修改检索算法、分块/权重、`eval_queries.json`、阈值或文档语料后必须复跑 `rag.py eval`。S35 增加离线 RAG 评测摘要与 MCP 只读暴露（`agent/rag/eval_summary.py` + `eval-summary.json`，字段级新鲜度/实时通过门禁；只读 `get_rag_eval_summary` 与 `spatialai://rag/eval-summary.json`），由 `.csiv/s35/doc_audit.py`、RAG 测试 26 项、交付测试 20 项与 28 类负向证明（`python .csiv/s35/negative_proof.py`）门禁；修改评测集、索引、检索算法或文档语料后必须重建索引、重新 `eval_summary.py build` 并复跑 `check`。S36 扩展 MCP schema `oneOf`/数组 `items`/`minItems`/`maxItems`/`uniqueItems` 校验，由 `.csiv/s36/doc_audit.py`、交付测试 21 项、RAG 测试 26 项与 32 类负向证明（`python .csiv/s36/negative_proof.py`）门禁；修改 schema `oneOf`/数组关键字或工具审计脚本路径后必须复跑。S37 扩展 MCP schema `not` 与 `if/then/else` 条件校验（关键字形状校验、命中 `then`/未命中 `else`、分支错误保留子字段错误、`_is_schema_error` 透传 schema 结构/引用错误），由 `.csiv/s37/doc_audit.py`、交付测试 22 项、RAG 测试 26 项与 36 类负向证明（`python .csiv/s37/negative_proof.py`）门禁；修改 schema `not`/`if/then/else` 条件关键字或工具审计脚本路径后必须复跑。S38 扩展 MCP schema 元组 `items` 与 `patternProperties` 校验（元组必须为非空 schema 对象列表、按位置 `<label>[i]` 校验且越界元素不受约束；`patternProperties` 必须为对象、键须为合法正则、值须为 schema 对象，属性先按 `properties` 再按所有 `re.search` 匹配模式声明顺序叠加校验，匹配模式的键不判未知，`additionalProperties` 保持布尔语义），由 `.csiv/s38/doc_audit.py`、交付测试 23 项、RAG 测试 26 项与 40 类负向证明（`python .csiv/s38/negative_proof.py`）门禁；修改元组 `items`/`patternProperties` 关键字、正则编译或工具审计脚本路径后必须复跑。S39 扩展 MCP schema `additionalItems` 与 `additionalProperties` 校验（元组尾部 `additionalItems` 仅元组 `items` 生效：`false` 拒绝额外元素、`true`/缺省放行、schema 按 `<label>[i]` 校验额外元素；`additionalProperties` schema 对象仅对未命中 `properties`/`patternProperties` 的键按 `<key>` 校验，`false` 保持 `unknown argument`，畸形点名，子 schema 错误透传；不实现 `dependentRequired`/`propertyNames`/`contains`/远程 `$ref`），由 `.csiv/s39/doc_audit.py`、交付测试 24 项、RAG 测试 26 项与 44 类负向证明（`python .csiv/s39/negative_proof.py`）门禁；修改 `additionalItems`/`additionalProperties` 关键字或工具审计脚本路径后必须复跑。S40 扩展 MCP schema `dependentRequired`/`propertyNames`/`contains` 校验（`dependentRequired` 触发键存在时检查字符串列表依赖并报 `missing dependent required argument`；`propertyNames` 逐键按 schema 校验并报 `property name '<key>'`；`contains` 至少一元素匹配否则报 `must contain at least one matching item`；畸形点名，子 schema 错误透传；不实现远程 `$ref`/`minContains`/`maxContains`/`dependentSchemas`），由 `.csiv/s40/doc_audit.py`、交付测试 25 项、RAG 测试 26 项与 50 类负向证明（`python .csiv/s40/negative_proof.py`）门禁；修改这三个关键字或工具审计脚本路径后必须复跑。S41 扩展 MCP schema `dependentSchemas`/`minContains`/`maxContains` 校验（`dependentSchemas` 触发键存在时按触发键排序对整个对象递归执行子 schema，畸形点名、子 schema 错误透传；`minContains`/`maxContains` 仅与 `contains` 同时生效于数组，非负整数且 `min<=max`，默认 min=1，min==1 保持 `must contain at least one matching item`，min>1 报 `must contain at least N matching items`，超过 max 报 `must contain at most N matching items`，`minContains=0` 允许空数组/0 匹配，子 schema 错误透传；不实现远程 `$ref`/`prefixItems`/`unevaluatedItems`/`unevaluatedProperties`/`patternRequired`），由 `.csiv/s41/doc_audit.py`、交付测试 26 项、RAG 测试 26 项与 56 类负向证明（`python .csiv/s41/negative_proof.py`）门禁；修改这三个关键字或工具审计脚本路径后必须复跑。S42 扩展 MCP schema `prefixItems`/`patternRequired` 校验（数组 `prefixItems` 必须为非空 schema 对象列表并按位置 `<label>[i]` 校验，与 schema 对象 `items` 组合时仅校验尾部，与元组 `items` 互斥，无 `items` 时额外元素放行；对象 `patternRequired` 必须为非空 regex 字符串列表，按声明顺序要求每个模式至少有一个键满足 `re.search`，缺失报 `must contain a property matching pattern: <pattern>`，畸形/非法正则点名，非对象忽略；不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），由 `.csiv/s42/doc_audit.py`、交付测试 27 项、RAG 测试 26 项与 60 类负向证明（`python .csiv/s42/negative_proof.py`）门禁；修改这两个关键字或工具审计脚本路径后必须复跑。S44 扩展 MCP schema 数值约束 `exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 并加固 `minimum`/`maximum` 有限数值形状校验（五个关键字仅对 JSON 数值且排除 bool 生效、非数值忽略含畸形值；`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值，`multipleOf` 必须为正有限数值；数值值先按 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf` 形状校验再同序值校验首错返回；`multipleOf` 用 `math.isclose` 容差 1e-9，0 与负整倍数放行，超大整数溢出回落取模；不实现 `const`/远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），S45 扩展 MCP schema `const`/`enum` 校验（`const` 合法 JSON 值形状 + `_json_values_equal` JSON 语义相等：bool 与数值区分、`1 == 1.0`、NaN 永不相等、`None` 仅匹配 `None`、列表逐元素、对象键顺序无关，畸形报 `invalid schema for <label>: const must be a JSON value`，违约报 `<label> must equal <const>`；`enum` 非空列表且候选均为合法 JSON 值，畸形报 `enum must be a non-empty list` / `enum values must be JSON values`，值须匹配至少一候选否则 `<label> must be one of: <choices>`；`type` 先于形状、`const` 形状先于 `enum` 形状、形状先于值、既有对象/数组子校验先于值、`const` 值先于 `enum` 值且先于数值/字符串关键字），由 `.csiv/s45/doc_audit.py`、交付测试 30 项、RAG 测试 26 项与 72 类负向证明（`python .csiv/s45/negative_proof.py`）门禁（S44 时为 `.csiv/s44/doc_audit.py`、交付测试 29 项与 68 类负向证明）；修改 `const`/`enum` 或这些数值关键字或工具审计脚本路径后必须复跑。S43 扩展 MCP schema `minProperties`/`maxProperties` 校验（仅对象值生效，非对象忽略含畸形值；两者必须为非负整数且排除布尔，畸形分别报 `minProperties must be a non-negative integer`/`maxProperties must be a non-negative integer`；值违约报 `<label> must have at least N properties`/`<label> must have at most N properties`；`minProperties=0` 任意对象通过、`maxProperties=0` 仅空对象通过；同时声明分别做形状校验、不新增 min>max schema 错误，结构畸形先于值错误、`required` 优先、先 min 后 max 返回首错；不实现远程 `$ref`/`unevaluatedItems`/`unevaluatedProperties`/`$dynamicRef`），由 `.csiv/s43/doc_audit.py`、交付测试 28 项、RAG 测试 26 项与 64 类负向证明（`python .csiv/s43/negative_proof.py`）门禁；修改这两个关键字或工具审计脚本路径后必须复跑。

问题关闭使用 `关闭问题.py <root> <ID> --resolution "..."`（`--strict` 要求 resolution
含用例/规则/门禁/阈值关键词）。设计过程 `--add` 需要 decision / alternatives（含弃因）/
evidence / revisit-if。

## 质量门禁

- C++：零依赖构建、`/WX`、Clang、ASan/UBSan、clang-format、ctest 全绿。
- 文档：Sprint 的 `doc_audit.py` 校验报告引用、测试计数、token 与设计过程；S29 起 `agent/benchmark_summary.py check` 另校验基准汇总新鲜度；S30 起 `rag.py check` 同时比较 `config.embedding` 配置，发现启用/后端/权重漂移会点名字段；S31 起 `agent/mcp/server.py` 的 schema/prompt/URI 边界与 `rag.py` 的 config/index payload 校验由 S31 审计与 15 类负向证明门禁；S32 起字符串 schema 的 `pattern`/`minLength`/`maxLength` 由 S32 审计、交付测试 18 项与 18 类负向证明门禁；S33 起本地 `$ref`/`allOf`/`anyOf` 组合关键字与引用安全边界由 S33 审计、交付测试 19 项与 21 类负向证明门禁；S34 起离线 RAG 检索质量由 S34 审计、`rag.py eval`、RAG 测试 23 项与 24 类负向证明门禁（阈值 0.90/0.55/0.65）；S35 起评测摘要 `agent/rag/eval-summary.json` 由 `eval_summary.py check`、RAG 测试 26 项与 28 类负向证明门禁；S36 起 MCP `oneOf`/数组约束由 S36 审计、交付测试 21 项与 32 类负向证明门禁（最终语料默认 BM25 基线 recall=1.0、MRR≈0.6319、nDCG≈0.7237，摘要新鲜度与实时 `evaluation.passed=true` 同时校验）；S37 起 MCP `not`/`if/then/else` 条件约束由 S37 审计、交付测试 22 项与 36 类负向证明门禁（最终语料默认 BM25 基线保持 1.0000/0.6278/0.7201）；S38 起 MCP 元组 `items`/`patternProperties` 约束由 S38 审计、交付测试 23 项与 40 类负向证明门禁（最终语料默认 BM25 基线 1.0000/0.6319/0.7237，索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）；S39 起 MCP `additionalItems`/`additionalProperties` 约束由 S39 审计、交付测试 24 项与 44 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.6069/0.6842，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）；S40 起 MCP `dependentRequired`/`propertyNames`/`contains` 约束由 S40 审计、交付测试 25 项与 50 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.5903/0.6712，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）；S41 起 MCP `dependentSchemas`/`minContains`/`maxContains` 约束由 S41 审计、交付测试 26 项与 56 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.5972/0.6769，阈值 0.90/0.55/0.65 通过）；S42 起 MCP `prefixItems`/`patternRequired` 约束由 S42 审计、交付测试 27 项与 60 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.5903/0.6712，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。S43 起 MCP `minProperties`/`maxProperties` 约束由 S43 审计、交付测试 28 项与 64 类负向证明门禁（最终语料默认 BM25 基线 0.9167/0.5972/0.6769，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。S44 起 MCP 数值约束 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf` 由 S44 审计、交付测试 29 项与 68 类负向证明门禁（0.9167/0.5972/0.6769，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。S45 起 MCP `const`/`enum` 约束由 S45 审计、交付测试 30 项与 72 类负向证明门禁（0.9167/0.5972/0.6769，阈值 0.90/0.55/0.65 通过；索引与摘要刷新后由 `rag.py check`/`eval_summary.py check` 校验）。
- 价值：`scripts/value_dashboard.py --check` 验证 `docs/value-ledger.json` 与
  `docs/value-dashboard.md` 一致。
- 度量：`度量.py` 仅填写真实观测；未采集项保持 `insufficient-data`、`H=null`，
  **禁止填 0 或估造**。
- 远程 CI：常规 Sprint 要求连续两次 13/13 jobs success，收集 run JSON、作业摘要、
  artifact 抽取与 token 校验日志。

## 提交与收口

1. `git status --short` 检查；只 `git add <明确路径>`，禁止 `git add -A`。
2. `git commit`、`git push origin main`（本环境 PowerShell 执行，WSL 直接 push 可能挂起）。
3. `gh run view <id> --json status,conclusion,jobs` 检查 13/13；
   `gh run download <id> -n <artifact>` 抽取 `ourairports-benchmark.txt`。
4. 回填 `.csiv/state.json`、`执行报告.md`、`ci-two-green.json` 与设计过程 `RELEASE`。
5. 记录 issue/复盘/度量，再提交收口并推送；最终用 `present_files` 交付文档。

## 历史经验

- 公开数据拉取要 raw → codeload → API 多端点回退并每步 SHA-256 校验，避免 runner IP
  被 GitHub API 403 限流。
- token 校验区分整行与带前缀子串，避免假红；重定向日志要 flush stdout 防止 libpq
  NOTICE 交错。
- 历史未跟踪文件不可 `git add -A`；旧复盘存档不可覆盖。
- 自我迭代仅生成提案，不自动 `--apply`（除非用户明确要求并完成全套回归）。

S46 扩展 MCP schema `unevaluatedProperties`/`unevaluatedItems` 校验（仅对象/数组值生效；布尔或 schema 对象，畸形报 `invalid schema for <label>: unevaluatedProperties must be a boolean or schema object` / `unevaluatedItems must be a boolean or schema object`；`_collect_evaluated` 收集 `properties`/`patternProperties`/`additionalProperties`/`prefixItems`/`items`/`additionalItems`/`contains` 与 `$ref`/`allOf`/成功匹配的 `anyOf`/`oneOf`/`if-then-else`/触发的 `dependentSchemas` 的已求值键与下标；leftover 键 `false` 报 `unknown argument: <key>`、schema 按 `<key>` 校验，leftover 下标 `false` 报 `<label> must not contain unevaluated items`、schema 按 `<label>[i]` 校验；`type` 先于形状、既有对象/数组错误先于 unevaluated 值错误，不实现远程 `$ref`/`$dynamicRef`），由 `.csiv/s46/doc_audit.py`、交付测试 31 项、RAG 测试 26 项与 76 类负向证明（`python .csiv/s46/negative_proof.py`）门禁；修改 `unevaluatedProperties`/`unevaluatedItems` 或工具审计脚本路径后必须复跑。
S47 扩展 MCP schema `type union` 与 `null` 类型校验（合法类型集合含 `null`，`null` 仅匹配 `None`；`type` 形状错误点名非字符串/非列表、空列表、非字符串元素与未知类型名；联合类型按声明顺序匹配，失败报 `must be one of: ...`；`type` 形状/值校验先于 `const`/`enum` 形状校验，不实现远程 `$ref`/`$dynamicRef`），由 `.csiv/s47/doc_audit.py`、交付测试 32 项、RAG 测试 26 项与 80 类负向证明（`python .csiv/s47/negative_proof.py`）门禁；修改 `type`/`null` 校验或工具审计脚本路径后必须复跑。

S48 扩展 MCP schema `$anchor` 与 `#name` 本地锚点引用（`anchor_ref`：`_collect_anchor_matches` 仅遍历 schema 位置不扫描数据值；`$anchor` 非法报 `invalid schema for <label>: $anchor must be a valid anchor name`；未找到/重复/循环/非法片段分别报 `unresolved schema reference: #<name>`/`duplicate schema anchor: <name>`/`schema reference cycle: #<name>`/`unsupported schema reference: #...`；锚点目标参与 `_collect_evaluated` 与 `$ref` sibling 校验；不实现远程 `$ref`/`$dynamicRef`），由 `.csiv/s48/doc_audit.py`、交付测试 33 项、RAG 测试 26 项与 84 类负向证明（`python .csiv/s48/negative_proof.py`）门禁；修改 `$anchor`/本地引用/审计脚本路径后必须复跑。

S49 扩展 MCP schema `$defs`/`definitions` 容器与元数据关键字形状校验（固定顺序 `$defs`→`definitions`→`title`→`description`→`$comment`→`deprecated`→`readOnly`→`writeOnly`→`examples`→`default`，`$anchor` 之后、`allOf` 之前对所有实例类型生效，`$ref`/`$anchor` 错误先于本组），由 `.csiv/s49/doc_audit.py`（`S49 DOC AUDIT OK`）、交付测试 34 项、RAG 测试 26 项与 88 类负向证明（`python .csiv/s49/negative_proof.py`）门禁；修改 `$defs`/元数据/审计脚本路径后必须复跑。

S49 错误 token 对照：`invalid schema for <label>: $defs must be an object`、`$defs values must be schema objects`、`definitions must be an object`、`definitions values must be schema objects`、`title must be a string`、`description must be a string`、`$comment must be a string`、`deprecated must be a boolean`、`readOnly must be a boolean`、`writeOnly must be a boolean`、`examples must be a list`、`examples values must be JSON values`、`default must be a JSON value`。

S50（S50-MCP-SCHEMA-STRING-FORMAT-VALIDATION）：MCP 1.23.0 / manifest 1.24.0；字符串 `format` 形状与 10 种格式校验（`_SUPPORTED_FORMATS`：email/uri/date/date-time/time/ipv4/ipv6/hostname/uuid/regex），错误文案 `format must be a string`、`unknown format: <format>`、`<label> must be a valid <format>`；交付测试 35 项、负向证明 92 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s50/doc_audit.py`，报告 [s50-mcp-schema-string-format-report.md](docs/s50-mcp-schema-string-format-report.md)，`S50 DOC AUDIT OK`。

S51（S51-MCP-SCHEMA-STRING-KEYWORD-SHAPE-VALIDATION）：MCP 1.24.0 / manifest 1.25.0；为字符串长度上下界与正则关键字补齐 schema-wide 形状校验（非负整数、必须为字符串且可编译正则），固定顺序位于 format 之后、allOf 之前；值校验顺序不变；交付测试 36 项、负向证明 96 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s51/doc_audit.py`，报告 [s51-mcp-schema-string-keyword-shape-report.md](docs/s51-mcp-schema-string-keyword-shape-report.md)，`S51 DOC AUDIT OK`。

S52（S52-MCP-SCHEMA-OBJECT-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.25.0 / manifest 1.26.0；对象结构关键字 `properties`/`required` 的 schema-wide 形状校验位于字符串关键字形状校验之后、allOf 之前，固定顺序 `properties`→`required`（`properties` 必须对象且值为 schema 对象，`required` 必须为唯一字符串列表，空列表合法），既有对象实例校验与错误优先级不变；交付测试 37 项、负向证明 100 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s52/doc_audit.py`，报告 [s52-mcp-schema-object-structure-keyword-shape-report.md](docs/s52-mcp-schema-object-structure-keyword-shape-report.md)，`S52 DOC AUDIT OK`。

S53（S53-MCP-SCHEMA-STRING-CONTENT-KEYWORD-SHAPE-VALIDATION）：MCP 1.26.0 / manifest 1.27.0；字符串内容注解关键字 `contentEncoding`/`contentMediaType` 必须为字符串、`contentSchema` 必须为 schema 对象，schema-wide 形状校验位于对象结构关键字（`properties`/`required`）之后、`allOf` 之前，固定顺序 contentEncoding→contentMediaType→contentSchema，错误文案 `invalid schema for <label>: contentEncoding must be a string`、`contentMediaType must be a string`、`contentSchema must be a schema object`；交付测试 38 项、负向证明 104 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s53/doc_audit.py`，报告 [s53-mcp-schema-string-content-keyword-shape-report.md](docs/s53-mcp-schema-string-content-keyword-shape-report.md)，`S53 DOC AUDIT OK`。

S54（S54-MCP-SCHEMA-DIALECT-IDENTIFICATION-AND-ARRAY-KEYWORD-SHAPE-VALIDATION）：MCP 1.27.0 / manifest 1.28.0；方言/标识关键字 `$id`/`$schema`/`$dynamicRef` 必须为字符串、`$dynamicAnchor` 必须为合法锚点名、`$vocabulary` 必须为字符串到布尔的映射对象；数组关键字 `minItems`/`maxItems` 必须为非负整数、`uniqueItems` 必须为布尔；均为 schema-wide 形状校验，`$anchor` 之后按 `$id`→`$schema`→`$dynamicRef`→`$dynamicAnchor`→`$vocabulary` 顺序、数组关键字在 `contentSchema` 之后、`allOf` 之前按 `minItems`→`maxItems`→`uniqueItems` 顺序；交付测试 39 项、负向证明 110 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s54/doc_audit.py`，报告 [s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md](docs/s54-mcp-schema-dialect-identification-and-array-keyword-shape-report.md)，`S54 DOC AUDIT OK`。

S55（S55-MCP-SCHEMA-NUMERIC-KEYWORD-SHAPE-VALIDATION）：MCP 1.28.0 / manifest 1.29.0；数值关键字 `minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum` 必须为有限数值（非布尔、非 NaN/Inf）、`multipleOf` 必须为有限正数；均为 schema-wide 形状校验，位于数组关键字 `minItems`/`maxItems`/`uniqueItems` 之后、`allOf` 之前，固定顺序 `minimum`→`maximum`→`exclusiveMinimum`→`exclusiveMaximum`→`multipleOf`；错误文案 `minimum must be a number`、`maximum must be a number`、`exclusiveMinimum must be a number`、`exclusiveMaximum must be a number`、`multipleOf must be a positive number`；交付测试 40 项、负向证明 114 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s55/doc_audit.py`，报告 [s55-mcp-schema-numeric-keyword-shape-report.md](docs/s55-mcp-schema-numeric-keyword-shape-report.md)，`S55 DOC AUDIT OK`。
S56（S56-MCP-SCHEMA-ARRAY-STRUCTURE-KEYWORD-SHAPE-VALIDATION）：MCP 1.29.0 / manifest 1.30.0；数组结构关键字 `items`/`prefixItems`/`additionalItems`/`unevaluatedItems`/`contains`/`minContains`/`maxContains` 形状校验 schema-wide（`items` 必须 schema 对象或非空元组；`prefixItems` 必须非空 schema 对象列表且不得与元组 `items` 组合；`additionalItems`/`unevaluatedItems` 必须布尔或 schema 对象；`contains` 必须 schema 对象；`minContains`/`maxContains` 必须非负整数且 `minContains` 不得大于 `maxContains`），位于数值关键字（`minimum`/`maximum`/`exclusiveMinimum`/`exclusiveMaximum`/`multipleOf`）之后、`allOf` 之前，固定顺序 `items`→`prefixItems`→冲突检查→`additionalItems`→`unevaluatedItems`→`contains`→`minContains`→`maxContains`→`minContains must not exceed maxContains`；错误文案 `items must be a schema object`、`items tuple must be a non-empty list of schema objects`、`items tuple must contain schema objects`、`prefixItems must be a non-empty list of schema objects`、`prefixItems must contain schema objects`、`prefixItems cannot be combined with tuple items`、`additionalItems must be a boolean or schema object`、`unevaluatedItems must be a boolean or schema object`、`contains must be a schema object`、`minContains must be a non-negative integer`、`maxContains must be a non-negative integer`、`minContains must not exceed maxContains`；交付测试 41 项、负向证明 118 类、RAG 26 项、benchmark 5 项；`run_doc_audit` 切 `.csiv/s56/doc_audit.py`，报告 [s56-mcp-schema-array-structure-keyword-shape-report.md](docs/s56-mcp-schema-array-structure-keyword-shape-report.md)，`S56 DOC AUDIT OK`。
