#!/usr/bin/env python3
"""Measure the SpatialAI test system's state vector and health score.

This script operationalises docs/testing-system.md (derived from
"测试系统理论" v1.2). It reads what the build already produces -- a CTest
JUnit report and gcov coverage data -- and computes:

    S(t) = ( p, c_delta, d, e, tau, t_fb, f )
    H    = 0.15*p + 0.25*c_delta - 0.15*d_hat - 0.25*e_hat
           - 0.10*tau_hat - 0.05*t_fb_hat - 0.05*f_hat

Normalisation constants (theory section 11.3):

    d_hat = min(d/10, 1)      e_hat = min(e/0.20, 1)
    tau_hat = min(tau/72, 1)  t_fb_hat = min(t_fb/60, 1)
    f_hat = min(f/0.05, 1)

Only p and c_delta are auto-collected; d/e/tau/t_fb/f are supplied via CLI
flags because they require defect-tracker data. Missing components are
reported as null and excluded from H (with a warning), never silently zeroed.

No third-party Python packages required. Pure stdlib.

Examples
--------
  python3 scripts/quality_metrics.py --junit build/Testing/Temporary/ctest-junit.xml \
      --gcov-dir build --source-root modules \
      --escaped 0.06 --feedback-min 8 --flaky 0.009 \
      --output quality-report.json

  python3 scripts/quality_metrics.py --self-test
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Normalisation constants -- keep in lockstep with docs/testing-system.md §2.2.
# ---------------------------------------------------------------------------
NORM_DIVISOR = {
    "d": 10.0,        # defects per 1k LOC -> 10 is "worst acceptable"
    "e": 0.20,        # escape rate 20%
    "tau": 72.0,      # MTTR 72 hours
    "t_fb": 60.0,     # feedback 60 minutes
    "f": 0.05,        # flaky 5%
}
WEIGHTS = {
    "p": 0.15,
    "c_delta": 0.25,
    "d": -0.15,
    "e": -0.25,
    "tau": -0.10,
    "t_fb": -0.05,
    "f": -0.05,
}
HEALTHY = 0.18
WATCH = 0.10


@dataclass
class StateVector:
    """S(t) -- values are fractions/rates/hours/minutes, all already normalised
    in meaning but NOT normalised to [0,1] (that happens in health_score)."""

    p: Optional[float] = None              # pass rate, 0..1
    c_delta: Optional[float] = None        # diff coverage, 0..1
    d: Optional[float] = None              # defect density per 1k LOC
    e: Optional[float] = None              # escape rate 0..1
    tau: Optional[float] = None            # MTTR hours
    t_fb: Optional[float] = None           # feedback minutes
    f: Optional[float] = None              # flaky rate 0..1
    source: Dict[str, str] = field(default_factory=dict)  # per-component provenance


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def health_score(s: StateVector) -> Tuple[Optional[float], Dict[str, float], List[str]]:
    """Return (H, normalised-components, warnings).

    H uses the theory's fixed weights. A component that is None is excluded
    from the sum and its weight is redistributed proportionally among the
    present components, so H always stays on the same 0..1-ish scale and a
    missing signal never masquerades as a healthy zero.
    """
    normalised: Dict[str, float] = {}
    warnings: List[str] = []

    for name, w in WEIGHTS.items():
        raw = getattr(s, name)
        if raw is None:
            warnings.append(
                f"component '{name}' unavailable; excluded from H "
                f"(weight redistributed)"
            )
            continue
        if name in ("p", "c_delta"):
            val = _clamp01(float(raw))
        else:
            val = _clamp01(float(raw) / NORM_DIVISOR[name])
        normalised[name] = val

    if not normalised:
        return None, {}, warnings + ["no components available; H undefined"]

    present_weight = sum(abs(WEIGHTS[n]) for n in normalised)
    # Redistribute to keep H comparable: scale = original total / present total.
    # WEIGHTS already carries the sign (negative for cost components).
    scale = sum(abs(w) for w in WEIGHTS.values()) / present_weight
    h = sum(WEIGHTS[n] * normalised[n] for n in normalised) * scale
    return round(h, 4), {k: round(v, 4) for k, v in normalised.items()}, warnings


def classify(h: Optional[float]) -> str:
    if h is None:
        return "unknown"
    if h >= HEALTHY:
        return "healthy"
    if h >= WATCH:
        return "watch"
    return "alert"


# ---------------------------------------------------------------------------
# Collection: CTest JUnit -> pass rate p
# ---------------------------------------------------------------------------
def parse_junit(path: Path) -> Tuple[Optional[float], Dict[str, int]]:
    """Parse a CTest --output-junit file into (pass_rate, counts).

    Skipped tests are excluded from the denominator (theory §11.1: "跳过、
    阻塞不计入分母"). Failures/errors count as executed-but-failed.
    """
    if not path.is_file():
        return None, {}
    tree = ET.parse(path)
    root = tree.getroot()
    suites = root.findall(".//testsuite") or ([root] if root.tag == "testsuite" else [])
    passed = failed = skipped = 0
    for suite in suites:
        for tc in suite.findall("testcase"):
            if tc.find("skipped") is not None:
                skipped += 1
            elif tc.find("failure") is not None or tc.find("error") is not None:
                failed += 1
            else:
                passed += 1
    executed = passed + failed
    p = (passed / executed) if executed else None
    return p, {"passed": passed, "failed": failed, "skipped": skipped, "executed": executed}


# ---------------------------------------------------------------------------
# Collection: gcov -> line coverage + diff coverage c_delta
# ---------------------------------------------------------------------------
def _gcov_coverage(
    gcov_dir: Path, source_root: Path
) -> Tuple[Dict[str, Dict[int, bool]], Dict[str, Any]]:
    """Run `gcov` over every .gcda found under gcov_dir and parse .gcov files.

    Returns ({relative_source_path: {line_number: is_covered}}, stats).
    Only sources under source_root are counted (system headers are excluded);
    non-executable lines ('=====', '-') and line 0 are ignored.

    gcov is invoked with ABSOLUTE paths from a temp working directory -- with
    relative paths it silently finds nothing (a subtle cross-platform trap).
    """
    gcda_files = list(gcov_dir.rglob("*.gcda"))
    stats: Dict[str, Any] = {"gcda_found": len(gcda_files)}
    if not gcda_files:
        return {}, stats

    cwd = Path.cwd()
    repo_root = cwd.resolve()
    src_abs = (cwd / source_root).resolve()
    result: Dict[str, Dict[int, bool]] = {}
    import tempfile

    with tempfile.TemporaryDirectory(prefix="spatialai-gcov-") as tmp:
        for gcda in gcda_files:
            gcda_abs = gcda.resolve()
            try:
                subprocess.run(
                    ["gcov", "-p", "-o", str(gcda_abs.parent), str(gcda_abs)],
                    cwd=tmp,
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=120,
                )
            except (OSError, subprocess.SubprocessError):
                continue

        for gcov_file in Path(tmp).glob("*.gcov"):
            text = gcov_file.read_text(encoding="utf-8", errors="replace")
            source: Optional[str] = None
            lines: Dict[int, bool] = {}
            for raw_line in text.splitlines():
                parts = raw_line.split(":", 2)
                if len(parts) < 3:
                    continue
                count_str, lineno_str, _ = parts
                count_str = count_str.strip()
                if count_str == "-" and lineno_str.strip() == "0":
                    m = re.search(r"Source:(.*)$", raw_line)
                    if m:
                        source = m.group(1).strip()
                    continue
                if count_str.startswith("="):   # non-executable
                    continue
                try:
                    lineno = int(lineno_str.strip())
                except ValueError:
                    continue
                if lineno <= 0:
                    continue
                if count_str.startswith("#") or count_str in ("0", "0*"):
                    lines[lineno] = False
                else:
                    lines[lineno] = True
            if not (source and lines):
                continue
            # Filter out standard-library / third-party headers.
            try:
                src_path = Path(source).resolve()
                src_path.relative_to(src_abs)
            except (ValueError, OSError):
                continue
            try:
                rel = os.path.relpath(source, repo_root).replace("\\", "/")
            except ValueError:
                rel = source.replace("\\", "/")
            if rel not in result:
                result[rel] = {}
            result[rel].update(lines)
    stats["source_files"] = len(result)
    return result, stats


def _changed_lines(repo_root: Path, base: str) -> Dict[str, set]:
    """Return {relative_path: set(line_numbers_added_or_modified)} from git diff."""
    out: Dict[str, set] = {}
    try:
        name_out = subprocess.run(
            ["git", "diff", "--name-only", base, "--", "*.cpp", "*.hpp", "*.h", "*.cc"],
            cwd=repo_root, check=True, capture_output=True, text=True, timeout=60,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return out

    for rel in name_out.splitlines():
        rel = rel.strip()
        if not rel:
            continue
        try:
            diff = subprocess.run(
                ["git", "diff", "-U0", base, "--", rel],
                cwd=repo_root, check=True, capture_output=True, text=True, timeout=60,
            ).stdout
        except (OSError, subprocess.SubprocessError):
            continue
        added: set = set()
        for line in diff.splitlines():
            m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", line)
            if not m:
                continue
            start = int(m.group(1))
            count = int(m.group(2) or "1")
            if count == 0:
                continue
            added.update(range(start, start + count))
        if added:
            out[rel.replace("\\", "/")] = added
    return out


def collect_coverage(
    gcov_dir: Path, repo_root: Path, source_root: Path, diff_base: str
) -> Tuple[Optional[float], Optional[float], Dict[str, Any]]:
    """Return (full_line_coverage, diff_coverage, detail)."""
    coverage, stats = _gcov_coverage(gcov_dir, source_root)
    detail: Dict[str, Any] = dict(stats)

    if not coverage:
        detail["coverage_note"] = "no project sources with gcov data found"
        return None, None, detail

    all_cov = sum(1 for lines in coverage.values() for v in lines.values() if v)
    all_total = sum(len(lines) for lines in coverage.values())
    full = (all_cov / all_total) if all_total else None
    detail["full_line_coverage"] = round(full, 4) if full is not None else None
    detail["covered_lines"] = all_cov
    detail["total_lines"] = all_total

    changed = _changed_lines(repo_root, diff_base)
    if not changed:
        detail["diff_note"] = "no C/C++ changes since base; c_delta undefined"
        return full, None, detail

    hit = miss = 0
    src_prefix = str(source_root).replace("\\", "/").rstrip("/")
    for rel, lines in changed.items():
        # gcov may report paths like "modules/core/src/x.cpp" or "/abs/...".
        candidates = [rel]
        for k in coverage:
            if k == rel or k.endswith("/" + rel):
                candidates.append(k)
            if src_prefix and src_prefix in k and k.endswith("/" + Path(rel).name):
                candidates.append(k)
        key = next((c for c in candidates if c in coverage), None)
        if not key:
            continue
        cov_lines = coverage[key]
        for ln in lines:
            if ln in cov_lines:
                if cov_lines[ln]:
                    hit += 1
                else:
                    miss += 1
    denom = hit + miss
    c_delta = (hit / denom) if denom else None
    detail["diff_changed_lines"] = denom
    detail["diff_covered_lines"] = hit
    if c_delta is None:
        detail["diff_note"] = "changed lines not found in gcov output; c_delta undefined"
    return full, c_delta, detail


# ---------------------------------------------------------------------------
# Gate evaluation
# ---------------------------------------------------------------------------
def _parse_date(value: Any) -> Optional[_dt.date]:
    try:
        return _dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def evaluate_gates(
    s: StateVector,
    h: Optional[float],
    gates: Dict[str, Any],
    exemptions: Optional[List[Dict[str, Any]]] = None,
    today: Optional[Any] = None,
) -> Dict[str, Any]:
    """Compare S(t) and H against thresholds. Returns a machine-readable verdict.

    Policy (S8):
      * ``enforce=false`` -> warn mode: nothing blocks.
      * ``enforce=true`` with an ``enforce_gates`` list -> only listed gates are
        enforced (others stay advisory/warn).
      * ``enforce=true`` without ``enforce_gates`` -> legacy behaviour: every
        gate is enforced.
      * An enforced gate that fails is downgraded to ``exempt`` when an
        exemption for that gate is still valid (``today <= expires``). Expired
        or malformed exemptions provide no protection; they are reported in
        ``expired_exemptions`` and the gate blocks as usual.
    """
    checks: List[Dict[str, Any]] = []

    def add(name: str, actual: Optional[float], op: str, limit: float, ok: bool) -> None:
        checks.append({
            "gate": name,
            "actual": round(actual, 4) if actual is not None else None,
            "threshold": limit,
            "op": op,
            "status": "pass" if ok else ("fail" if actual is not None else "unknown"),
        })

    add("min_pass_rate", s.p, ">=", gates["min_pass_rate"],
        s.p is not None and s.p >= gates["min_pass_rate"])
    add("min_diff_coverage", s.c_delta, ">=", gates["min_diff_coverage"],
        s.c_delta is not None and s.c_delta >= gates["min_diff_coverage"])
    add("max_escape_rate", s.e, "<=", gates["max_escape_rate"],
        s.e is not None and s.e <= gates["max_escape_rate"])
    add("max_feedback_minutes", s.t_fb, "<=", gates["max_feedback_minutes"],
        s.t_fb is not None and s.t_fb <= gates["max_feedback_minutes"])
    add("max_flaky_rate", s.f, "<=", gates["max_flaky_rate"],
        s.f is not None and s.f <= gates["max_flaky_rate"])
    add("min_health", h, ">=", gates["min_health"],
        h is not None and h >= gates["min_health"])

    enforce = bool(gates.get("enforce", False))
    listed = gates.get("enforce_gates")
    enforce_all = listed is None
    enforced_set = set(listed or [])
    for check in checks:
        check["enforced"] = bool(enforce and (enforce_all or check["gate"] in enforced_set))

    if today is None:
        today_date = _dt.date.today()
    elif isinstance(today, _dt.date):
        today_date = today
    else:
        parsed = _parse_date(today)
        if parsed is None:
            raise ValueError(f"invalid --today value: {today!r}")
        today_date = parsed

    by_gate: Dict[str, List[Dict[str, Any]]] = {}
    for ex in exemptions or []:
        if isinstance(ex, dict) and ex.get("gate"):
            by_gate.setdefault(str(ex["gate"]), []).append(ex)

    blocking: List[str] = []
    exempted: List[str] = []
    expired: List[str] = []
    for check in checks:
        if check["status"] != "fail" or not check["enforced"]:
            continue
        candidates = by_gate.get(check["gate"], [])
        active: Optional[Dict[str, Any]] = None
        for ex in candidates:
            expires = _parse_date(ex.get("expires"))
            if expires is not None and expires >= today_date:
                active = ex
                break
        if active is not None:
            check["status"] = "exempt"
            check["exemption"] = {
                "owner": active.get("owner"),
                "expires": active.get("expires"),
                "reason": active.get("reason"),
            }
            exempted.append(check["gate"])
        else:
            blocking.append(check["gate"])
            if candidates:
                expired.append(check["gate"])

    failures = [c for c in checks if c["status"] == "fail"]
    unknowns = [c for c in checks if c["status"] == "unknown"]
    return {
        "mode": "enforce" if enforce else "warn",
        "verdict": "block" if blocking else ("warn" if failures else "pass"),
        "policy": "all" if enforce_all else "listed",
        "enforce_gates": sorted(enforced_set) if not enforce_all else "all",
        "checks": checks,
        "failed": [c["gate"] for c in failures],
        "blocking": blocking,
        "exempted": exempted,
        "expired_exemptions": expired,
        "unknown": [c["gate"] for c in unknowns],
    }


# ---------------------------------------------------------------------------
# Self-test: pin the calculation to the theory's worked example (section 11.3)
# ---------------------------------------------------------------------------
def self_test() -> int:
    # Theory §11.3 example, week 1: H should be 0.184 (healthy).
    w1 = StateVector(p=0.96, c_delta=0.82, d=3.1, e=0.07, tau=9.0, t_fb=8.0, f=0.012)
    h1, norm1, _ = health_score(w1)
    assert h1 == 0.1838, f"week-1 H mismatch: {h1}"
    assert classify(h1) == "healthy"

    # Theory §11.3 example, week 4: H should be 0.065 (alert).
    w4 = StateVector(p=0.94, c_delta=0.71, d=3.6, e=0.12, tau=14.0, t_fb=11.0, f=0.021)
    h4, _, _ = health_score(w4)
    assert h4 == 0.0649, f"week-4 H mismatch: {h4}"
    assert classify(h4) == "alert"

    # Normalisation mid-points.
    mid = StateVector(e=0.20)  # e_hat == 1.0
    _, norm_mid, _ = health_score(mid)
    assert norm_mid["e"] == 1.0

    # Missing components are excluded, never mistaken for healthy zeros.
    partial = StateVector(p=1.0, c_delta=1.0)
    hp, _, warns = health_score(partial)
    assert hp is not None and hp > 0.9
    assert len(warns) == 5, warns

    # Gate logic: warn mode never blocks; enforce mode blocks on failure.
    gates = {
        "min_pass_rate": 1.0, "min_diff_coverage": 0.8, "max_escape_rate": 0.08,
        "max_feedback_minutes": 10, "max_flaky_rate": 0.02, "min_health": 0.18,
        "enforce": False,
    }
    verdict_warn = evaluate_gates(w4, h4, gates)
    assert verdict_warn["verdict"] == "warn", verdict_warn
    gates["enforce"] = True
    verdict_enforce = evaluate_gates(w4, h4, gates)
    assert verdict_enforce["verdict"] == "block", verdict_enforce

    # S8 per-gate enforcement: enforce=true but only listed gates block.
    pg = dict(gates)
    pg["enforce_gates"] = ["min_pass_rate", "min_health"]
    v_pg = evaluate_gates(w4, h4, pg, today="2026-12-25")
    assert v_pg["verdict"] == "block", v_pg
    assert sorted(v_pg["blocking"]) == ["min_health", "min_pass_rate"], v_pg["blocking"]
    # A failure confined to a non-enforced gate must warn, never block.
    w5 = StateVector(p=1.0, c_delta=0.5)
    h5, _, _ = health_score(w5)
    v_warn = evaluate_gates(w5, h5, pg, today="2026-12-25")
    assert v_warn["verdict"] == "warn", v_warn
    assert v_warn["failed"] == ["min_diff_coverage"], v_warn
    assert v_warn["blocking"] == [], v_warn["blocking"]
    # Active exemptions downgrade enforced failures; expired ones do not.
    ex_all = [
        {"gate": "min_pass_rate", "owner": "repo-maintainer",
         "expires": "2027-01-31", "reason": "self-test"},
        {"gate": "min_health", "owner": "repo-maintainer",
         "expires": "2027-01-31", "reason": "self-test"},
    ]
    v_ex = evaluate_gates(w4, h4, pg, exemptions=ex_all, today="2026-12-25")
    assert v_ex["verdict"] == "warn", v_ex
    assert v_ex["blocking"] == [], v_ex["blocking"]
    assert sorted(v_ex["exempted"]) == ["min_health", "min_pass_rate"], v_ex
    v_exp = evaluate_gates(w4, h4, pg, exemptions=ex_all, today="2027-02-01")
    assert v_exp["verdict"] == "block", v_exp
    assert sorted(v_exp["blocking"]) == ["min_health", "min_pass_rate"], v_exp
    assert sorted(v_exp["expired_exemptions"]) == ["min_health", "min_pass_rate"], v_exp
    # Legacy config (no enforce_gates key) keeps all-gates blocking semantics.
    legacy = dict(gates)
    v_legacy = evaluate_gates(w5, h5, legacy, today="2026-12-25")
    assert v_legacy["verdict"] == "block", v_legacy
    assert v_legacy["blocking"] == ["min_diff_coverage"], v_legacy

    # Pass-rate parsing excludes skipped tests from the denominator.
    import tempfile
    xml = """<?xml version="1.0"?><testsuites><testsuite name="spatialai">
      <testcase name="a"/><testcase name="b"/>
      <testcase name="c"><failure message="boom"/></testcase>
      <testcase name="d"><skipped/></testcase>
    </testsuite></testsuites>"""
    with tempfile.TemporaryDirectory() as td:
        jf = Path(td) / "junit.xml"
        jf.write_text(xml, encoding="utf-8")
        p, counts = parse_junit(jf)
        assert p == 2 / 3, (p, counts)
        assert counts["skipped"] == 1 and counts["failed"] == 1

    print("SELF-TEST OK: health formula, classification, gate modes/policy/exemptions, JUnit parsing")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Compute the SpatialAI test-system state vector and health score."
    )
    p.add_argument("--junit", type=Path, help="CTest JUnit XML (ctest --output-junit ...)")
    p.add_argument("--gcov-dir", type=Path, help="build directory containing .gcda files")
    p.add_argument("--repo-root", type=Path, default=Path("."))
    p.add_argument("--source-root", type=Path, default=Path("modules"))
    p.add_argument("--diff-base", default="HEAD", help="git base for diff coverage")
    p.add_argument("--pass-rate", type=float, help="override p (else read --junit)")
    p.add_argument("--diff-coverage", type=float, help="override c_delta (else read gcov)")
    p.add_argument("--defects", type=float, help="d: defects per 1k LOC")
    p.add_argument("--escaped", type=float, help="e: escape rate 0..1")
    p.add_argument("--mttr", type=float, help="tau: MTTR in hours")
    p.add_argument("--feedback-min", type=float, help="t_fb: feedback minutes")
    p.add_argument("--flaky", type=float, help="f: flaky rate 0..1")
    p.add_argument("--gates", type=Path, help="gates JSON (default scripts/quality_gates.json)")
    p.add_argument("--exemptions", type=Path,
                   help="gate exemption ledger JSON (default: gate_exemptions.json next to gates)")
    p.add_argument("--today", help="override today's date (YYYY-MM-DD) for exemption expiry checks")
    p.add_argument("--output", type=Path, help="write full JSON report here")
    p.add_argument("--self-test", action="store_true", help="verify calculation, then exit")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        return self_test()

    s = StateVector()
    collection: Dict[str, Any] = {}

    # p -- pass rate
    if args.pass_rate is not None:
        s.p = args.pass_rate
        s.source["p"] = "cli"
    elif args.junit:
        s.p, counts = parse_junit(args.junit)
        collection["ctest"] = counts
        s.source["p"] = str(args.junit)
    else:
        s.source["p"] = "unavailable"

    # c_delta -- diff coverage
    if args.diff_coverage is not None:
        s.c_delta = args.diff_coverage
        s.source["c_delta"] = "cli"
    elif args.gcov_dir:
        full, c_delta, detail = collect_coverage(
            args.gcov_dir, args.repo_root, args.source_root, args.diff_base
        )
        collection["coverage"] = detail
        if full is not None:
            collection["full_line_coverage"] = round(full, 4)
        s.c_delta = c_delta
        s.source["c_delta"] = str(args.gcov_dir)
    else:
        s.source["c_delta"] = "unavailable"

    # Organisation-level components supplied via CLI.
    for attr, value, label in (
        ("d", args.defects, "defects"), ("e", args.escaped, "escaped"),
        ("tau", args.mttr, "mttr"), ("t_fb", args.feedback_min, "feedback-min"),
        ("f", args.flaky, "flaky"),
    ):
        if value is not None:
            setattr(s, attr, value)
            s.source[attr] = "cli"

    h, normalised, warnings = health_score(s)

    # Completeness: how much of H's weight is backed by real measurements.
    # A low value means H is an estimate over partial evidence -- report it
    # explicitly so a missing high-weight component is not read as "quality
    # collapsed".
    total_weight = sum(abs(w) for w in WEIGHTS.values())
    observed_weight = sum(
        abs(WEIGHTS[name]) for name in WEIGHTS if getattr(s, name) is not None
    )
    completeness = round(observed_weight / total_weight, 4)
    if completeness < 0.8:
        warnings.append(
            f"health estimate based on only {completeness:.0%} of gate weight; "
            f"treat H as provisional until missing components are instrumented"
        )

    gates_path = args.gates or (Path(__file__).parent / "quality_gates.json")
    try:
        gates = json.loads(gates_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"warning: cannot read gates ({exc}); using defaults", file=sys.stderr)
        gates = {
            "min_pass_rate": 1.0, "min_diff_coverage": 0.8, "max_escape_rate": 0.08,
            "max_feedback_minutes": 10, "max_flaky_rate": 0.02, "min_health": 0.18,
            "enforce": False,
        }

    exemptions: List[Dict[str, Any]] = []
    exh_path = args.exemptions or (gates_path.parent / "gate_exemptions.json")
    if exh_path.exists():
        try:
            exh_raw = json.loads(exh_path.read_text(encoding="utf-8"))
            exemptions = exh_raw.get("exemptions", exh_raw) if isinstance(exh_raw, dict) else exh_raw
            if not isinstance(exemptions, list):
                raise ValueError("exemptions must be a list")
            collection["exemptions_file"] = str(exh_path)
        except (OSError, ValueError) as exc:
            print(f"warning: cannot read exemptions ({exc}); ignoring", file=sys.stderr)
            exemptions = []
    elif args.exemptions:
        print(f"warning: exemptions file not found: {exh_path}", file=sys.stderr)

    verdict = evaluate_gates(s, h, gates, exemptions=exemptions, today=args.today)
    report = {
        "state_vector": asdict(s),
        "normalised": normalised,
        "health": h,
        "classification": classify(h),
        "completeness": completeness,
        "collection": collection,
        "warnings": warnings,
        "gates": verdict,
    }

    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)

    # Exit code: non-zero only when an enforced gate blocks.
    return 2 if verdict["verdict"] == "block" else 0


if __name__ == "__main__":
    raise SystemExit(main())
