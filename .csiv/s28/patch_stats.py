from pathlib import Path

ROOT = Path('/mnt/d/forWorkbuddy/spatial-ai')
files = [
    ROOT / 'docs/s28-agent-ci-and-rag-hardening-report.md',
    ROOT / 'docs/design-development-process-overview.md',
    ROOT / '.csiv/s28/执行报告.md',
    ROOT / '.csiv/s28/observation.json',
    ROOT / '.csiv/s28/update_state.py',
]
for p in files:
    t = p.read_text(encoding='utf-8')
    old = t
    t = t.replace('sources=51 chunks=1050 vocabulary=20359', 'sources=51 chunks=1051 vocabulary=20363')
    t = t.replace('51 sources/1050 chunks', '51 sources/1051 chunks')
    t = t.replace('avg_tokens=216.299', 'avg_tokens=216.206')
    t = t.replace('chunks=1050 vocabulary=20359', 'chunks=1051 vocabulary=20363')
    if t != old:
        p.write_text(t, encoding='utf-8')
        print('updated', p)
    else:
        print('unchanged', p)