from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')

for rel in ['docs/s28-agent-ci-and-rag-hardening-report.md', 'docs/design-development-process-overview.md']:
    p = ROOT / rel
    t = p.read_text(encoding='utf-8')
    t = t.replace('设计过程台账 42 条（S28 6 条', '设计过程台账 43 条（S28 7 条')
    t = t.replace('设计过程 42 条（S28 6 条', '设计过程 43 条（S28 7 条')
    p.write_text(t, encoding='utf-8')

p = ROOT / 'docs/s28-agent-ci-and-rag-hardening-report.md'
t = p.read_text(encoding='utf-8')
t = t.replace('| VM-2810 | 远程 CI 连续两绿 13/13 | 待推送后回填 | `.csiv/s28/evidence/ci-two-green.json` |',
              '| VM-2810 | 远程 CI 连续两绿 13/13 | 首绿 run `52106175566` 13/13 success（attempt 1）；第二绿待收口提交后回填 | `.csiv/s28/evidence/ci-run-52106175566.json`、`ci-run-52106175566-agent-delivery.log` |')
old_ci = '''## 6. 远程 CI

待推送后回填连续两绿 run id、13/13 jobs success、`agent-delivery` 与 `format` 作业日志及一键摘要（`.csiv/s28/evidence/ci-two-green.json`）。'''
new_ci = '''## 6. 远程 CI

- 首绿：run `52106175566`（head `b18b918`，attempt 1）**13/13 jobs success**；`agent-delivery` 独立日志含 `RAG INDEX CHECK OK`、`Ran 14 tests`、`Ran 11 tests`、`S28 DOC AUDIT OK`；`format` 仅 clang-format；证据 `.csiv/s28/evidence/ci-run-52106175566.json`、`ci-jobs-summary-run52106175566.txt`、`ci-run-52106175566-agent-delivery.log`、`ci-run-52106175566-format.log`。
- 第二绿：待收口提交推送后回填 run id、13/13 jobs success 与 `.csiv/s28/evidence/ci-two-green.json`。'''
assert old_ci in t
t = t.replace(old_ci, new_ci)
p.write_text(t, encoding='utf-8')

p = ROOT / 'docs/design-development-process-overview.md'
t = p.read_text(encoding='utf-8')
t = t.replace('- **远程 CI**：待推送后回填连续两绿 run 与 13/13 jobs success 证据（含 `agent-delivery` 作业日志）。',
              '- **远程 CI**：首绿 run `52106175566`（head `b18b918`，attempt 1）13/13 jobs success（含独立 `agent-delivery` 日志与 `format` 仅 clang-format）；第二绿待收口提交后回填。')
p.write_text(t, encoding='utf-8')

print('closure docs patched')
for rel in ['docs/s28-agent-ci-and-rag-hardening-report.md', 'docs/design-development-process-overview.md']:
    t = (ROOT / rel).read_text(encoding='utf-8')
    print(rel, '43?', '43 条' in t, '7?', 'S28 7 条' in t, 'run?', '52106175566' in t)