#!/usr/bin/env bash
cd /d/forWorkbuddy/spatial-ai || exit 1
python3 -c "
import json
lines=open('.csiv/issues.jsonl',encoding='utf-8').read().splitlines()[-6:]
for l in lines:
    d=json.loads(l); print(d.get('id',''), d['severity'], d.get('stage',''), d.get('summary','')[:90])
"
grep -n "TEST(" tests/test_gis.cpp tests/test_reconstruction.cpp tests/test_slam.cpp | tail -14