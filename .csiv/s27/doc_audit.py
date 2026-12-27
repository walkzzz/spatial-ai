#!/usr/bin/env python3
"""S27 documentation audit: agent tools/resources/negative gates/report/CI/overview consistency."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


def read(rel):
    p = ROOT / rel
    check(p.is_file(), f"missing {rel}")
    return p.read_text(encoding='utf-8') if p.is_file() else ''


# 1. deliverable files
required = [
    'AGENTS.md',
    '.cursor/rules/spatial-ai.mdc',
    'agent/README.md',
    'agent/manifest.json',
    'agent/mcp/server.py',
    'agent/rag/rag.py',
    'agent/rag/config.json',
    'agent/rag/index.json',
    'agent/rules/README.md',
    'agent/rules/rules.json',
    'agent/knowledge/manifest.json',
    'agent/knowledge/06-agent-tooling-and-mcp.md',
    'agent/skills/spatial-ai/SKILL.md',
    'agent/tests/test_agent_delivery.py',
    'agent/tests/run_agent_delivery_tests.sh',
    'docs/s27-agent-tools-and-negative-gates-report.md',
    '.csiv/s27/规格卡.md',
    '.csiv/s27/任务卡.md',
    '.csiv/s27/验证矩阵.md',
    '.csiv/s27/verify.sh',
]
for rel in required:
    p = ROOT / rel
    check(p.is_file() and p.stat().st_size > 0, f"empty or missing {rel}")

# 2. manifest paths, tools and resources
manifest = json.loads(read('agent/manifest.json'))
check(manifest.get('task_id') == 'S27-AGENT-TOOLS-AND-NEGATIVE-GATES', 'manifest task_id != S27')
check(manifest.get('version') == '1.1.0', 'manifest version != 1.1.0')
for name, rel in manifest.get('entrypoints', {}).items():
    p = ROOT / rel
    check(p.is_file(), f"manifest entrypoint missing: {name} -> {rel}")
check(len(manifest.get('skills', [])) >= 3, 'manifest skills < 3')
check(manifest.get('rules', {}).get('count') == 12, 'manifest rules count != 12')
check(len(manifest.get('knowledge', [])) >= 6, 'manifest knowledge < 6')
mcp = manifest.get('mcp', {})
tools = mcp.get('tools', [])
check(len(tools) == 10, f"manifest mcp tools != 10: {len(tools)}")
for tool in ['get_value_ledger', 'run_doc_audit']:
    check(tool in tools, f"manifest missing tool {tool}")
resources = mcp.get('resources', [])
for res in ['spatialai://knowledge/manifest.json', 'spatialai://rules/README.md',
            'spatialai://rules/rules.json', 'spatialai://ledger/value-ledger.json']:
    check(res in resources, f"manifest missing resource {res}")
check(mcp.get('server_version') == '1.1.0', 'manifest server_version != 1.1.0')

# 3. server implementation tokens
server = read('agent/mcp/server.py')
for token in ['"get_value_ledger"', '"run_doc_audit"',
              'spatialai://knowledge/manifest.json', 'spatialai://rules/README.md',
              'spatialai://rules/rules.json', 'spatialai://ledger/value-ledger.json',
              'seam not found']:
    check(token in server, f"server.py missing {token}")

# 4. skills frontmatter and names
for skill in sorted((ROOT / 'agent/skills').glob('*/SKILL.md')):
    text = skill.read_text(encoding='utf-8')
    check(text.startswith('---'), f"missing frontmatter: {skill}")
    check(re.search(r'^name:\s*\S+', text, re.M), f"missing name: {skill}")
    check(re.search(r'^description:\s*\S+', text, re.M), f"missing description: {skill}")

# 5. rules
rules = json.loads(read('agent/rules/rules.json'))
ids = [r['id'] for r in rules.get('rules', [])]
check(ids == [f'R{i}' for i in range(1, 13)], f"rules ids mismatch: {ids}")
rules_md = read('agent/rules/README.md')
for rid in ids:
    check(f'| {rid} |' in rules_md, f"rules README missing {rid}")

# 6. knowledge manifest
kb_manifest = json.loads(read('agent/knowledge/manifest.json'))
files = [d['file'] for d in kb_manifest.get('documents', [])]
actual = sorted(p.name for p in (ROOT / 'agent/knowledge').glob('*.md'))
check(sorted(files) == actual, f"knowledge manifest mismatch: {files} vs {actual}")
check(len(files) >= 6, 'knowledge docs < 6')

# 7. report and linked docs
report = read('docs/s27-agent-tools-and-negative-gates-report.md')
for token in ['S27-AGENT-TOOLS-AND-NEGATIVE-GATES', 'get_value_ledger', 'run_doc_audit',
              'spatialai://rules/rules.json', 'spatialai://rules/README.md',
              'spatialai://ledger/value-ledger.json', 'spatialai://knowledge/manifest.json',
              '负向', '11', 'agent/tests/test_agent_delivery.py']:
    check(token in report, f"report missing {token}")
overview = read('docs/design-development-process-overview.md')
for token in ['S27', 'S0–S27', '4.29']:
    check(token in overview, f"overview missing {token}")
readme = read('README.md')
check('docs/s27-agent-tools-and-negative-gates-report.md' in readme, 'README missing S27 report link')
check('agent/README.md' in readme, 'README missing agent link')
readme_zh = read('docs/README.zh-CN.md')
check('s27-agent-tools-and-negative-gates-report.md' in readme_zh, 'README.zh-CN missing S27 report link')
check('agent/README.md' in readme_zh, 'README.zh-CN missing agent link')
changelog = read('CHANGELOG.md')
check('S27-AGENT-TOOLS-AND-NEGATIVE-GATES' in changelog, 'CHANGELOG missing S27')
sprints = read('docs/sprints.md')
check('### S27' in sprints and 'S27-AGENT-TOOLS-AND-NEGATIVE-GATES' in sprints, 'sprints missing S27')
roadmap = read('docs/roadmap.md')
check('S27（2026-12-27）' in roadmap, 'roadmap missing S27')

# 8. CI config
ci = read('.github/workflows/ci.yml')
jobs = re.findall(r'^  ([a-zA-Z0-9_-]+):\s*$', ci, re.M)
jobs = [j for j in jobs if j not in ('push', 'pull_request')]
check(len(jobs) == 11, f"CI job definition count changed: {len(jobs)} -> {jobs}")
check('matrix:' in ci and 'clang++' in ci and 'g++' in ci, 'CI build-and-test matrix missing (expected 12 runtime jobs)')
check('python agent/rag/rag.py build --out /tmp/rag-index.json' in ci, 'CI missing rag build step')
check('python agent/tests/test_agent_delivery.py -v' in ci, 'CI missing agent delivery test step')
check('python agent/rag/tests/test_rag.py -v' in ci, 'CI missing rag test step')
check('python .csiv/s27/doc_audit.py' in ci, 'CI missing S27 doc_audit step')

# 9. no placeholder
for rel in ['agent/README.md', 'docs/s27-agent-tools-and-negative-gates-report.md', 'AGENTS.md',
            'agent/knowledge/06-agent-tooling-and-mcp.md', '.cursor/rules/spatial-ai.mdc']:
    text = read(rel)
    check('TODO' not in text and 'TBD' not in text, f"placeholder in {rel}")

if errors:
    print('S27 DOC AUDIT FAIL')
    for e in errors:
        print(' -', e)
    sys.exit(1)
print('S27 DOC AUDIT OK')
print('checked: 10 MCP tools, 4 structured resources, 3 skills, 12 rules, 6 knowledge docs, '
      'report/overview/README/CHANGELOG/roadmap/sprints, 11 CI job definitions / 12 runtime jobs')