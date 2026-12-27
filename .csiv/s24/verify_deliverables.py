import subprocess
import sys
from pathlib import Path

verifier = Path(r'C:\Users\Administrator\AppData\Local\Doubao\User Data\Profile 4\.doubao\agent_mode\workspace\.skills\verifier-hub\bin\verifier')
root = Path(r'D:\forWorkbuddy\spatial-ai')
files = [
    root / 'docs' / 's24-ourairports-second-dataset-report.md',
    root / '.csiv' / 's24' / '执行报告.md',
    root / 'docs' / 'design-development-process-overview.md',
]
for f in files:
    r = subprocess.run([sys.executable, str(verifier), 'rubric', 'check-file-format', str(f),
                        '--expected-ext', '.md'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print(r.stdout.strip() or r.stderr.strip())
for f, term in [(files[0], '连续两绿'), (files[1], 'VERIFY_OVERALL=0'),
                (files[2], '4.26 S24')]:
    r = subprocess.run([sys.executable, str(verifier), 'text', 'must-contain',
                        '--file', str(f), '--terms', term], capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    print(r.stdout.strip() or r.stderr.strip())