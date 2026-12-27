#!/usr/bin/env python3
"""S26 documentation audit: report/manifests/skills/rules/KB/CI/overview consistency."""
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
    'agent/tests/test_agent_delivery.py',
    'agent/tests/run_agent_delivery_tests.sh',
    'docs/s26-agent-intelligence-delivery-report.md',
]
for rel in required:
    p = ROOT / rel
    check(p.is_file() and p.stat().st_size > 0, f"empty or missing {rel}")

# 2. manifest paths
manifest = json.loads(read('agent/manifest.json'))
for name, rel in manifest.get('entrypoints', {}).items():
    p = ROOT / rel
    check(p.is_file(), f"manifest entrypoint missing: {name} -> {rel}")
check(len(manifest.get('skills', [])) >= 3, 'manifest skills < 3')
check(manifest.get('rules', {}).get('count') == 12, 'manifest rules count != 12')
check(len(manifest.get('knowledge', [])) >= 6, 'manifest knowledge < 6')
check(len(manifest.get('mcp', {}).get('tools', [])) >= 8, 'manifest mcp tools < 8')

# 3. skills frontmatter and names
for skill in sorted((ROOT / 'agent/skills').glob('*/SKILL.md')):
    text = skill.read_text(encoding='utf-8')
    check(text.startswith('---'), f"missing frontmatter: {skill}")
    check(re.search(r'^name:\s*\S+', text, re.M), f"missing name: {skill}")
    check(re.search(r'^description:\s*\S+', text, re.M), f"missing description: {skill}")

# 4. rules
rules = json.loads(read('agent/rules/rules.json'))
ids = [r['id'] for r in rules.get('rules', [])]
check(ids == [f'R{i}' for i in range(1, 13)], f"rules ids mismatch: {ids}")
rules_md = read('agent/rules/README.md')
for rid in ids:
    check(f'| {rid} |' in rules_md, f"rules README missing {rid}")

# 5. knowledge manifest
kb_manifest = json.loads(read('agent/knowledge/manifest.json'))
files = [d['file'] for d in kb_manifest.get('documents', [])]
actual = sorted(p.name for p in (ROOT / 'agent/knowledge').glob('*.md'))
check(sorted(files) == actual, f"knowledge manifest mismatch: {files} vs {actual}")
check(len(files) >= 6, 'knowledge docs < 6')

# 6. report and overview
report = read('docs/s26-agent-intelligence-delivery-report.md')
for token in ['S26-AGENT-INTELLIGENCE-DELIVERY', 'agent/mcp/server.py', 'agent/rag/rag.py',
              'agent/skills', 'agent/rules/README.md', 'agent/knowledge', 'agent/tests/test_agent_delivery.py']:
    check(token in report, f"report missing {token}")
overview = read('docs/design-development-process-overview.md')
check('S26' in overview, 'overview missing S26')
check('S0–S26' in overview or 'S0-S26' in overview, 'overview missing S0–S26')
readme = read('README.md')
check('agent/README.md' in readme or 'Agent' in readme, 'README missing agent link')
check((ROOT / 'docs/README.zh-CN.md').read_text(encoding='utf-8').count('agent/README.md') >= 1, 'README.zh-CN missing agent link')

# 7. CI config
ci = read('.github/workflows/ci.yml')
jobs = re.findall(r'^  ([a-zA-Z0-9_-]+):\s*$', ci, re.M)
# top-level push/pull_request are event names, not jobs
jobs = [j for j in jobs if j not in ('push', 'pull_request')]
check(len(jobs) == 11, f"CI job definition count changed: {len(jobs)} -> {jobs}")
check('matrix:' in ci and 'clang++' in ci and 'g++' in ci, 'CI build-and-test matrix missing (expected 12 runtime jobs)')
check('python agent/tests/test_agent_delivery.py -v' in ci, 'CI missing agent delivery test step')
check('python agent/rag/tests/test_rag.py -v' in ci, 'CI missing rag test step')

# 8. no placeholder
for rel in ['agent/README.md', 'docs/s26-agent-intelligence-delivery-report.md', 'AGENTS.md']:
    text = read(rel)
    check('TODO' not in text and 'TBD' not in text, f"placeholder in {rel}")

if errors:
    print('S26 DOC AUDIT FAIL')
    for e in errors:
        print(' -', e)
    sys.exit(1)
print('S26 DOC AUDIT OK')
print('checked: manifests, 3 skills, 12 rules, 6 knowledge docs, report/overview/README, 11 CI job definitions / 12 runtime jobs')