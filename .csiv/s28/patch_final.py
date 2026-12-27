from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')

p = ROOT / 'docs/s28-agent-ci-and-rag-hardening-report.md'
t = p.read_text(encoding='utf-8')
old = '| VM-2810 | 远程 CI 连续两绿 13/13 | 首绿 run `52106175566` 13/13 success（attempt 1）；第二绿待收口提交后回填 | `.csiv/s28/evidence/ci-run-52106175566.json`、`ci-run-52106175566-agent-delivery.log` |'
new = '| VM-2810 | 远程 CI 连续两绿 13/13 | 连续两绿 13/13：run `52106175566`（`b18b918`，attempt 1）与 `52106982930`（`89699f8`，attempt 1） | `.csiv/s28/evidence/ci-two-green.json`、`ci-run-52106175566.json`、`ci-run-52106982930.json` |'
assert old in t
t = t.replace(old, new)
old = '- 第二绿：待收口提交推送后回填 run id、13/13 jobs success 与 `.csiv/s28/evidence/ci-two-green.json`。'
new = '- 第二绿：run `52106982930`（head `89699f8`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志同样含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`；`format` 仅 clang-format；证据 `.csiv/s28/evidence/ci-run-52106982930.json`、`ci-jobs-summary-run52106982930.txt`、`ci-run-52106982930-agent-delivery.log`、`ci-run-52106982930-format.log`。汇总见 `.csiv/s28/evidence/ci-two-green.json`（`two_green=true`）。'
assert old in t
t = t.replace(old, new)
p.write_text(t, encoding='utf-8')

p = ROOT / '.csiv/s28/执行报告.md'
t = p.read_text(encoding='utf-8')
t = t.replace('| T7 CSIV 收口与两绿 | 设计过程 43 条（S28 7 条）、issues 121/121、复盘/度量/自我迭代、state、提交/CI 取证 | 首绿取证完成；第二绿 run 待本次提交推送后回填 |',
              '| T7 CSIV 收口与两绿 | 设计过程 43 条（S28 7 条）、issues 121/121、复盘/度量/自我迭代、state、提交/CI 取证 | 完成；连续两绿 run `52106175566` / `52106982930` 均 13/13 success |')
old = '- 第二绿：待本收口提交推送后回填 run id、13/13 jobs success 与 `.csiv/s28/evidence/ci-two-green.json`。'
new = '- 第二绿：run `52106982930`（head `89699f8`，attempt 1）**13/13 jobs success**；`agent-delivery` 日志含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`；`format` 仅 clang-format；证据 `.csiv/s28/evidence/ci-run-52106982930.json`、`ci-jobs-summary-run52106982930.txt`、`ci-run-52106982930-agent-delivery.log`、`ci-run-52106982930-format.log`。汇总 `.csiv/s28/evidence/ci-two-green.json`（`two_green=true`）。'
assert old in t
t = t.replace(old, new)
p.write_text(t, encoding='utf-8')

p = ROOT / 'docs/design-development-process-overview.md'
t = p.read_text(encoding='utf-8')
old = '- **远程 CI**：首绿 run `52106175566`（head `b18b918`，attempt 1）13/13 jobs success（含独立 `agent-delivery` 日志与 `format` 仅 clang-format）；第二绿待收口提交后回填。'
new = '- **远程 CI**：连续两绿 run `52106175566`（head `b18b918`，attempt 1）与 `52106982930`（head `89699f8`，attempt 1）均 **13/13 jobs success**；独立 `agent-delivery` 作业日志含 `RAG INDEX CHECK OK`、交付 14/14、RAG 11/11、`S28 DOC AUDIT OK`；`format` 仅 clang-format；汇总见 `.csiv/s28/evidence/ci-two-green.json`。'
assert old in t
t = t.replace(old, new)
p.write_text(t, encoding='utf-8')

p = ROOT / '.csiv/复盘报告-S28-AGENT-CI-AND-RAG-HARDENING-e5f48e50.md'
t = p.read_text(encoding='utf-8')
old = '第二绿 run 由后续提交触发并回填到 `.csiv/s28/evidence/ci-two-green.json` 与执行报告。'
new = '第二绿 run `52106982930`（head `89699f8`，attempt 1）同为 13/13 jobs success；两绿证据汇总 `.csiv/s28/evidence/ci-two-green.json`。'
assert old in t
t = t.replace(old, new)
p.write_text(t, encoding='utf-8')

print('final docs patched')