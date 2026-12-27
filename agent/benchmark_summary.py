#!/usr/bin/env python3
"""S29 machine-readable benchmark summary built only from committed evidence logs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

AGENT_DIR = Path(__file__).resolve().parent
REPO_ROOT = AGENT_DIR.parent
if str(AGENT_DIR / "rag") not in sys.path:
    sys.path.insert(0, str(AGENT_DIR / "rag"))

from rag import compare_payloads  # noqa: E402

DEFAULT_SUMMARY = AGENT_DIR / "benchmark-summary.json"
SCHEMA_VERSION = 1
SPRINT = "S29-AGENT-BENCHMARK-SUMMARY"

SOURCES = [
    {
        "id": "s14-geonames-h3",
        "path": ".csiv/s14/evidence/global-index-bench-h3.log",
        "suite": "geonames-geodesic-h3-s14",
    },
    {
        "id": "s15-geonames-rstar",
        "path": ".csiv/s15/evidence/rstar-public.log",
        "suite": "geonames-flat-vs-rstar-s15",
    },
    {
        "id": "s25-ourairports-rstar-bulk",
        "path": ".csiv/s25/evidence/ci-ourairports-rstar-benchmark-extract-run2.txt",
        "suite": "ourairports-rstar-bulk-s25",
    },
    {
        "id": "s25-ourairports-postgis",
        "path": ".csiv/s25/evidence/ci-ourairports-postgis-benchmark-extract-run2.txt",
        "suite": "ourairports-postgis-s25",
    },
]

_INT_RE = re.compile(r"^-?\d+$")
_FLOAT_RE = re.compile(r"^-?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?$")


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _kv(line: str) -> dict:
    out = {}
    for token in line.strip().split():
        if "=" not in token:
            continue
        key, value = token.split("=", 1)
        if _INT_RE.match(value):
            out[key] = int(value)
        elif _FLOAT_RE.match(value) and any(c in value for c in ".eE"):
            out[key] = float(value)
        else:
            out[key] = value
    return out


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _first_kv(lines: list[str], prefix: str) -> dict:
    for line in lines:
        if line.startswith(prefix):
            return _kv(line)
    raise ValueError(f"missing evidence line starting with {prefix!r}")


def _dataset(kv: dict, name: str, record_key: str) -> dict:
    return {
        "name": name,
        "records": kv[record_key],
        "queries": kv["queries"],
    }


def _parse_s14_geonames(text: str, source_path: str) -> dict:
    lines = _lines(text)
    first = _kv(lines[0])
    backends = {}
    highlights = {}
    criteria = {}
    for line in lines[1:]:
        row = _kv(line)
        if "backend" in row:
            backends[row["backend"]] = {k: v for k, v in row.items() if k != "backend"}
        elif line.startswith("h3_") and "speedup" in line:
            key = line.split("=", 1)[0]
            highlights[key] = row[key]
        elif "parity" in row:
            criteria["parity"] = row["parity"]
        elif "criterion" in row:
            criteria["criterion"] = row["criterion"]
    return {
        "suite": "geonames-geodesic-h3-s14",
        "source": source_path,
        "dataset": _dataset(first, "GeoNames cities1000", "cities"),
        "backends": backends,
        "highlights": highlights,
        "criteria": criteria,
    }


def _parse_s15_geonames(text: str, source_path: str) -> dict:
    lines = _lines(text)
    first = _kv(lines[0])
    backends = {}
    highlights = {}
    criteria = {}
    highlight_keys = {"radius1deg_speedup", "bbox2deg_speedup", "nearest_speedup", "build_slowdown"}
    for line in lines[1:]:
        row = _kv(line)
        if "backend" in row:
            backends[row["backend"]] = {k: v for k, v in row.items() if k != "backend"}
            continue
        for key in highlight_keys:
            if key in row:
                highlights[key] = row[key]
        if "parity" in row:
            criteria["parity"] = row["parity"]
        elif "criterion" in row:
            criteria["criterion"] = row["criterion"]
    return {
        "suite": "geonames-flat-vs-rstar-s15",
        "source": source_path,
        "dataset": _dataset(first, "GeoNames cities1000", "cities"),
        "backends": backends,
        "highlights": highlights,
        "criteria": criteria,
    }


def _parse_s25_ourairports_rstar(text: str, source_path: str) -> dict:
    lines = _lines(text)
    first = _kv(lines[0])
    backends = {"degree": {}, "metric": {}}
    highlights = {}
    criteria = {}
    raw_highlight_map = {
        "rstar_build_ms": "rstar_build_ms",
        "rstar_bulk_build_ms": "rstar_bulk_build_ms",
        "build_speedup": "degree_build_speedup",
        "radius_speedup": "degree_radius_speedup",
        "bbox_speedup": "degree_bbox_speedup",
        "metric_rstar_build_ms": "metric_rstar_build_ms",
        "metric_rstar_bulk_build_ms": "metric_rstar_bulk_build_ms",
        "metric_build_speedup": "metric_build_speedup",
        "metric_radius_speedup": "metric_radius_speedup",
        "metric_bbox_speedup": "metric_bbox_speedup",
    }
    for line in lines[1:]:
        if line.startswith("postgis_dsn="):
            break
        row = _kv(line)
        if line.startswith("metric_backend="):
            backends["metric"][row["metric_backend"]] = {
                k: v for k, v in row.items() if k != "metric_backend"
            }
            continue
        if line.startswith("backend="):
            backends["degree"][row["backend"]] = {
                k: v for k, v in row.items() if k != "backend"
            }
            continue
        for raw_key, out_key in raw_highlight_map.items():
            if raw_key in row:
                highlights[out_key] = row[raw_key]
        for key, value in row.items():
            if key in ("parity", "criterion") or key.endswith("_parity") or key.endswith("_criterion"):
                criteria[key] = value
    return {
        "suite": "ourairports-rstar-bulk-s25",
        "source": source_path,
        "dataset": _dataset(first, "OurAirports airports", "airports"),
        "backends": backends,
        "highlights": highlights,
        "criteria": criteria,
    }


def _parse_s25_ourairports_postgis(text: str, source_path: str) -> dict:
    lines = _lines(text)
    first = _kv(lines[0])
    backends = {}
    pool = {}
    criteria = {}
    backend_prefixes = [
        "postgis_geography_spheroid_persistent_backend=",
        "postgis_geography_spheroid_backend=",
        "postgis_geography_persistent_backend=",
        "postgis_geography_backend=",
        "postgis_persistent_backend=",
        "postgis_backend=",
    ]
    for line in lines[1:]:
        matched_prefix = next((p for p in backend_prefixes if line.startswith(p)), None)
        if matched_prefix is not None:
            row = _kv(line)
            tag_key = matched_prefix[:-1]
            name = row[tag_key]
            backends[name] = {k: v for k, v in row.items() if k != tag_key}
            continue
        if line.startswith("postgis_pool_"):
            for key, value in _kv(line).items():
                pool[key[len("postgis_pool_"):]] = value
            continue
        row = _kv(line)
        for key, value in row.items():
            if key == "overall_criterion" or key.startswith("postgis_") and (
                key.endswith("_parity") or key.endswith("_criterion") or key.endswith("_reopen_count_ok")
            ):
                criteria[key] = value
    return {
        "suite": "ourairports-postgis-s25",
        "source": source_path,
        "dataset": _dataset(first, "OurAirports airports", "airports"),
        "backends": backends,
        "pool": pool,
        "criteria": criteria,
    }


_PARSERS = {
    "geonames-geodesic-h3-s14": _parse_s14_geonames,
    "geonames-flat-vs-rstar-s15": _parse_s15_geonames,
    "ourairports-rstar-bulk-s25": _parse_s25_ourairports_rstar,
    "ourairports-postgis-s25": _parse_s25_ourairports_postgis,
}


def build_summary(repo_root: Path | str = REPO_ROOT) -> dict:
    root = Path(repo_root).resolve()
    sources = []
    suites = []
    for source in SOURCES:
        path = root / source["path"]
        if not path.is_file():
            raise FileNotFoundError(f"benchmark evidence not found: {source['path']}")
        text = path.read_text(encoding="utf-8")
        parser = _PARSERS[source["suite"]]
        suite = parser(text, source["path"])
        sources.append(
            {
                "id": source["id"],
                "path": source["path"],
                "sha256": _sha256(path),
            }
        )
        suites.append(suite)
    return {
        "schema_version": SCHEMA_VERSION,
        "sprint": SPRINT,
        "generated_by": "agent/benchmark_summary.py",
        "sources": sources,
        "suites": suites,
    }


def _display_path(path: Path, root: Path) -> str:
    try:
        return str(path.resolve().relative_to(root.resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def check_saved_summary(summary_path: Path | str = DEFAULT_SUMMARY, repo_root: Path | str = REPO_ROOT) -> dict:
    root = Path(repo_root).resolve()
    path = Path(summary_path)
    display = _display_path(path, root)
    base = {
        "check": "benchmark-summary",
        "passed": False,
        "path": display,
        "suites": 0,
        "sources": 0,
        "mismatches": [],
        "error": None,
    }
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        base["error"] = f"benchmark summary not found: {display}"
        return base
    try:
        saved = json.loads(text)
    except json.JSONDecodeError as exc:
        base["error"] = f"invalid benchmark summary JSON: {exc}"
        return base
    if not isinstance(saved, dict):
        base["error"] = "invalid benchmark summary JSON: expected JSON object"
        return base
    live = build_summary(root)
    mismatches = compare_payloads(live, saved)
    base["suites"] = len(live["suites"])
    base["sources"] = len(live["sources"])
    base["mismatches"] = mismatches
    base["passed"] = not mismatches
    return base


def write_summary(out_path: Path | str, repo_root: Path | str = REPO_ROOT) -> dict:
    payload = build_summary(repo_root)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check SpatialAI machine-readable benchmark summary")
    sub = parser.add_subparsers(dest="command", required=True)
    build_p = sub.add_parser("build", help="extract evidence logs into benchmark-summary.json")
    build_p.add_argument("--out", default=str(DEFAULT_SUMMARY))
    check_p = sub.add_parser("check", help="verify saved summary matches evidence logs")
    check_p.add_argument("--file", default=str(DEFAULT_SUMMARY))
    args = parser.parse_args(argv)

    if args.command == "build":
        payload = write_summary(args.out)
        print(
            f"benchmark summary written: {_display_path(Path(args.out), REPO_ROOT)} "
            f"suites={len(payload['suites'])} sources={len(payload['sources'])}"
        )
        return 0

    result = check_saved_summary(args.file, REPO_ROOT)
    if result["error"]:
        print(f"BENCHMARK SUMMARY CHECK FAIL path={result['path']} error={result['error']}")
        return 2
    if not result["passed"]:
        print(f"BENCHMARK SUMMARY CHECK FAIL path={result['path']} mismatches={len(result['mismatches'])}")
        for item in result["mismatches"]:
            print(f"  - {item}")
        return 1
    print(f"BENCHMARK SUMMARY CHECK OK suites={result['suites']} sources={result['sources']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())