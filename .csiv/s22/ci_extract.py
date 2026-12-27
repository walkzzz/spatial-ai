import json
import re
import sys
from pathlib import Path

ev = Path("/mnt/d/forWorkbuddy/spatial-ai/.csiv/s22/evidence")
run_id = sys.argv[1]
suffix = sys.argv[2] if len(sys.argv) > 2 else ""

run_json = ev / f"ci-run-{run_id}.json"
d = json.loads(run_json.read_text(encoding="utf-8-sig"))
jobs = d["jobs"]
ok = sum(1 for j in jobs if j["conclusion"] == "success")
lines = [
    f"run={d['databaseId']} head={d['headSha']} status={d['status']} "
    f"conclusion={d['conclusion']} jobs_total={len(jobs)} jobs_success={ok}"
]
for j in jobs:
    lines.append(
        f"{j['name']} | id={j['databaseId']} | status={j['status']} | conclusion={j['conclusion']}"
    )
summary = ev / f"ci-jobs-summary{suffix}.txt"
summary.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(summary)
print("\n".join(lines[:2]))

raw = ev / f"ci-run-{run_id}-postgis.log"
if raw.exists():
    text = raw.read_text(encoding="utf-8-sig", errors="replace")
    ansi = re.compile(r"\x1b\[[0-9;]*m")
    keep_prefix = (
        "dataset=",
        "geography_persistent_backend=",
        "geography_reference_backend=",
        "geography_spheroid_persistent_backend=",
        "geography_spheroid_reference_backend=",
        "geography_persistent_available=",
        "geography_spheroid_persistent_available=",
        "geography_persistent_expected=",
        "geography_spheroid_persistent_expected=",
        "sphere_parity=",
        "spheroid_parity=",
        "reopen_count_ok=",
        "parity=",
        "availability_criterion=",
        "criterion=",
    )
    uniq = []
    seen = set()
    for raw_line in text.splitlines():
        if "PostGIS geography persistent" not in raw_line and "geography_persistent_backend=" not in raw_line:
            continue
        line = ansi.sub("", raw_line)
        body = line.split("\t")[-1].strip()
        body = re.sub(r"^\d{4}-\d{2}-\d{2}T\S+\s+", "", body)
        if not body.startswith(keep_prefix):
            continue
        if body in seen:
            continue
        seen.add(body)
        uniq.append(body)
    extract = ev / f"ci-geography-persistent-benchmark-extract{suffix}.txt"
    extract.write_text("\n".join(uniq) + "\n", encoding="utf-8")
    print(extract)
    print("\n".join(uniq))