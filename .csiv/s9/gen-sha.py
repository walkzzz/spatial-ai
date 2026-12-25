# -*- coding: utf-8 -*-
"""Regenerate .csiv/s9/sha256-manifest.txt for S9 key deliverables."""
import hashlib
import pathlib

ROOT = pathlib.Path(r"D:\forWorkbuddy\spatial-ai")
paths = [
    "modules/slam/include/spatialai/slam/g2o.hpp",
    "modules/slam/src/g2o.cpp",
    "modules/slam/src/pose_graph_backends.cpp",
    "benchmarks/bench_pose_graph_dataset.cpp",
    "tests/test_g2o.cpp",
    "tests/data/tiny_se2.g2o",
    "scripts/fetch_g2o_datasets.sh",
    "docs/s9-pose-g2o-report.md",
]
lines = []
for rel in paths:
    p = ROOT / rel
    if not p.exists():
        raise SystemExit(f"MISSING {rel}")
    lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
out = ROOT / ".csiv/s9/sha256-manifest.txt"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))