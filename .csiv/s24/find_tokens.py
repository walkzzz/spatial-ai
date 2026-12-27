from pathlib import Path
p = Path('/mnt/d/forWorkbuddy/spatial-ai/docs/testing-system.md')
for i, line in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
    for t in ('airports=86611', 'rstar_bulk_expected=1', 'postgis_availability_criterion=ok', 'overall_criterion=ok', 'postgis_criterion=ok'):
        if t in line:
            print(i, t, len(line))
            print(line[max(0, line.find(t)-160):line.find(t)+160])
            break