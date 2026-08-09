#!/usr/bin/env python3
"""
build_daily_test_report.py — Aggregate one day's test-run records into a
single daily rollup record.

Lissa 2026-07-27 directive: "I would like it for each day to have a test
report with test results with key data showing how we made decisions and
why. what the tests proved or didn't prove. I would like all this put
into a report and executive summary daily."

This script is stage 1+2 of the daily test-report pipeline. It reads all
record JSON files from ~/.hermes/test-reports/<DATE>/ and aggregates them
into ONE daily record with:
  - summary: total runs, total tests, pass/fail counts, pass rate
  - runs: list of each run with label, started_at, duration, passed/failed
  - failures_deduped: unique failures across runs (some are repeated)
  - decisions: list of decision-rationale bullets (from the day's rail
    receipts + the assistant's prose)
  - proved: list of "what tests proved today" bullets
  - did_not_prove: list of "what we still don't know" bullets

The decision-rationale / proved / did_not_prove content is sourced from
the rail receipts at ~/.hermes/board/audit-trail/<date>* AND from
the daily-experiment-log.jsonl (see ~/.hermes/state/daily-experiments/).
If neither exists, those sections are empty arrays + a note in the
operator-shape HTML saying "no decision-rationale recorded today."

Stage 3 (render) lives at render_daily_briefing.py.
Stage 4 (Presentation Engine deploy + email) lives at
deploy_daily_briefing.py.

Usage:
  python3 build_daily_test_report.py [--date 2026-07-27] [--output PATH]

Default date is yesterday (Phoenix local). Default output is
~/.hermes/test-reports/<date>/daily-report-<ts>.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone, timedelta
from pathlib import Path

REPORTS_DIR = Path.home() / ".hermes" / "test-reports"
AUDIT_DIR = Path.home() / ".hermes" / "board" / "audit-trail"
DAILY_EXP_DIR = Path.home() / ".hermes" / "state" / "daily-experiments"

PHOENIX_TZ_OFFSET = -7  # MST (no DST)


def list_records_for_date(date_str: str) -> list[Path]:
    """Return all *-<label>.json records (not -briefing.html, not -self-test) for a date."""
    d = REPORTS_DIR / date_str
    if not d.exists():
        return []
    records = []
    for f in sorted(d.iterdir()):
        # Exclude self-test files and briefing files
        if f.suffix != ".json":
            continue
        if "-self-test" in f.name:
            continue
        if "-briefing" in f.name:
            continue
        records.append(f)
    return records


def aggregate_summary(records: list[dict]) -> dict:
    """Aggregate pass/fail counts across all runs."""
    total_tests = 0
    total_passed = 0
    total_failed = 0
    total_errored = 0
    total_skipped = 0
    durations = []
    runs_with_failures = 0

    for r in records:
        s = r.get("summary", {})
        total_tests += s.get("total", 0)
        total_passed += s.get("passed", 0)
        total_failed += s.get("failed", 0)
        total_errored += s.get("errored", 0)
        total_skipped += s.get("skipped", 0)
        durations.append(s.get("duration_seconds", 0))
        if s.get("failed", 0) > 0 or s.get("errored", 0) > 0:
            runs_with_failures += 1

    pass_rate = total_passed / total_tests if total_tests else 0.0
    return {
        "total_runs": len(records),
        "total_tests": total_tests,
        "total_passed": total_passed,
        "total_failed": total_failed,
        "total_errored": total_errored,
        "total_skipped": total_skipped,
        "pass_rate": round(pass_rate, 4),
        "total_duration_seconds": round(sum(durations), 2),
        "runs_with_failures": runs_with_failures,
    }


def aggregate_runs(records: list[dict]) -> list[dict]:
    """Per-run rollup."""
    out = []
    for r in records:
        s = r.get("summary", {})
        out.append({
            "run_id": r.get("run_id"),
            "label": r.get("label"),
            "started_at": r.get("started_at_utc"),
            "total": s.get("total"),
            "passed": s.get("passed"),
            "failed": s.get("failed"),
            "errored": s.get("errored"),
            "skipped": s.get("skipped"),
            "duration_seconds": s.get("duration_seconds"),
            "exit_code": s.get("exit_code"),
        })
    return out


def dedup_failures(records: list[dict]) -> list[dict]:
    """Unique failure node_ids with first-seen / last-seen across runs."""
    seen: dict[str, dict] = {}
    for r in records:
        for t in r.get("tests", []):
            if t.get("status") in ("failed", "errored"):
                nid = t.get("node_id")
                if nid not in seen:
                    seen[nid] = {
                        "node_id": nid,
                        "file": t.get("file"),
                        "name": t.get("name"),
                        "status": t.get("status"),
                        "first_seen_run": r.get("run_id"),
                        "first_seen_label": r.get("label"),
                        "occurrences": 0,
                        "messages": [],
                    }
                seen[nid]["occurrences"] += 1
                msg = t.get("message")
                if msg and msg not in seen[nid]["messages"]:
                    seen[nid]["messages"].append(msg)
    # Sort by occurrences desc (most-recurring first)
    return sorted(seen.values(), key=lambda x: -x["occurrences"])


def collect_decision_rationale(date_str: str) -> list[dict]:
    """Pull decision-rationale bullets from the audit trail + daily-experiment log.

    Heuristic: a JSON line/file with a 'rationale', 'why', or 'decision' field,
    or any kanban/decision card written on this date.
    """
    out: list[dict] = []

    # Audit trail receipts (JSONL files dated for this date)
    if AUDIT_DIR.exists():
        for f in sorted(AUDIT_DIR.iterdir()):
            # Filenames like 2026-07-27-something.json OR 2026-07-27-something.jsonl
            if date_str in f.name and f.suffix in (".json", ".jsonl"):
                try:
                    content = f.read_text()
                    if f.suffix == ".jsonl":
                        for line in content.splitlines():
                            line = line.strip()
                            if not line:
                                continue
                            try:
                                obj = json.loads(line)
                                if isinstance(obj, dict) and ("rationale" in obj or "why" in obj):
                                    out.append({
                                        "source": f.name,
                                        "kind": obj.get("kind", "audit"),
                                        "rationale": obj.get("rationale") or obj.get("why"),
                                    })
                            except json.JSONDecodeError:
                                pass
                    else:
                        obj = json.loads(content)
                        if isinstance(obj, dict) and ("rationale" in obj or "why" in obj):
                            out.append({
                                "source": f.name,
                                "kind": obj.get("kind", "audit"),
                                "rationale": obj.get("rationale") or obj.get("why"),
                            })
                except (OSError, json.JSONDecodeError):
                    pass

    # Daily-experiment log
    exp_file = DAILY_EXP_DIR / f"{date_str}.jsonl"
    if exp_file.exists():
        for line in exp_file.read_text().splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    out.append({
                        "source": exp_file.name,
                        "kind": obj.get("kind", "experiment"),
                        "rationale": obj.get("rationale") or obj.get("why") or obj.get("decision"),
                        "proved": obj.get("proved"),
                        "did_not_prove": obj.get("did_not_prove"),
                    })
            except json.JSONDecodeError:
                pass

    return out


def split_proved_did_not_prove(decisions: list[dict]) -> tuple[list[str], list[str]]:
    """Pull proved / did_not_prove from the daily-experiment log entries."""
    proved: list[str] = []
    did_not: list[str] = []
    for d in decisions:
        if d.get("proved"):
            proved.append(d["proved"])
        if d.get("did_not_prove"):
            did_not.append(d["did_not_prove"])
    return proved, did_not


def build_daily_record(date_str: str) -> dict:
    """Build the full daily report record."""
    records = list_records_for_date(date_str)
    parsed = []
    for path in records:
        try:
            parsed.append(json.loads(path.read_text()))
        except (OSError, json.JSONDecodeError) as e:
            print(f"WARN: could not parse {path.name}: {e}", file=sys.stderr)

    decisions = collect_decision_rationale(date_str)
    proved, did_not = split_proved_did_not_prove(decisions)

    return {
        "schema": "daily-test-report-v1",
        "date": date_str,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "summary": aggregate_summary(parsed),
        "runs": aggregate_runs(parsed),
        "failures_deduped": dedup_failures(parsed),
        "decisions": decisions,
        "proved": proved,
        "did_not_prove": did_not,
        "sources": [str(p.relative_to(REPORTS_DIR.parent)) for p in records],
    }


def yesterday_phoenix() -> str:
    """Return yesterday's date in Phoenix MST as YYYY-MM-DD."""
    utc_now = datetime.now(timezone.utc)
    phx_now = utc_now + timedelta(hours=PHOENIX_TZ_OFFSET)
    phx_yesterday = phx_now - timedelta(days=1)
    return phx_yesterday.strftime("%Y-%m-%d")


def main():
    parser = argparse.ArgumentParser(description="Build a daily test-report rollup")
    parser.add_argument("--date", default=None, help="Date (YYYY-MM-DD); default = yesterday Phoenix")
    parser.add_argument("--output", "-o", default=None, help="Output JSON path; default = test-reports/<date>/daily-report-<ts>.json")
    parser.add_argument("--self-test", action="store_true", help="Run with synthetic data to verify the pipeline end-to-end")
    args = parser.parse_args()

    if args.self_test:
        return _self_test()

    date_str = args.date or yesterday_phoenix()
    if args.output:
        out_path = Path(args.output)
    else:
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        out_path = REPORTS_DIR / date_str / f"daily-report-{ts}.json"

    record = build_daily_record(date_str)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(record, indent=2))

    s = record["summary"]
    print(f"Daily report written: {out_path}")
    print(f"  date: {date_str}")
    print(f"  runs: {s['total_runs']}")
    print(f"  tests: {s['total_tests']} ({s['total_passed']} passed, {s['total_failed']} failed)")
    print(f"  pass rate: {s['pass_rate']*100:.1f}%")
    print(f"  failures deduped: {len(record['failures_deduped'])}")
    print(f"  decision-rationale entries: {len(record['decisions'])}")
    print(f"  proved: {len(record['proved'])}, did_not_prove: {len(record['did_not_prove'])}")
    return 0


def _self_test() -> int:
    """Two-fixture self-test per Rule 65: GREEN (synthetic data with decisions) + RED (empty day)."""
    import tempfile
    import shutil

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        # Build a synthetic day directory with 2 runs
        day_dir = tmp_path / "test-reports" / "2099-01-01"
        day_dir.mkdir(parents=True)

        run_a = {
            "schema": "test-run-record-v1",
            "run_id": "2099-01-01_120000-abc123_test_alpha",
            "started_at_utc": "2099-01-01T19:00:00+00:00",
            "ended_at_utc": "2099-01-01T19:00:05+00:00",
            "label": "test_alpha",
            "summary": {"total": 4, "passed": 3, "failed": 1, "errored": 0, "skipped": 0, "duration_seconds": 5.0, "exit_code": 1},
            "tests": [
                {"node_id": "t/a::p1", "file": "t/a", "name": "p1", "status": "passed", "duration_ms": 1, "message": None},
                {"node_id": "t/a::p2", "file": "t/a", "name": "p2", "status": "passed", "duration_ms": 1, "message": None},
                {"node_id": "t/a::p3", "file": "t/a", "name": "p3", "status": "passed", "duration_ms": 1, "message": None},
                {"node_id": "t/a::f1", "file": "t/a", "name": "f1", "status": "failed", "duration_ms": 2, "message": "FAIL: expected 1 got 0"},
            ],
        }
        run_b = {
            "schema": "test-run-record-v1",
            "run_id": "2099-01-01_121000-def456_test_beta",
            "started_at_utc": "2099-01-01T19:10:00+00:00",
            "ended_at_utc": "2099-01-01T19:10:03+00:00",
            "label": "test_beta",
            "summary": {"total": 2, "passed": 2, "failed": 0, "errored": 0, "skipped": 0, "duration_seconds": 3.0, "exit_code": 0},
            "tests": [
                {"node_id": "t/b::p1", "file": "t/b", "name": "p1", "status": "passed", "duration_ms": 1, "message": None},
                {"node_id": "t/b::p2", "file": "t/b", "name": "p2", "status": "passed", "duration_ms": 1, "message": None},
            ],
        }
        (day_dir / "run_a.json").write_text(json.dumps(run_a))
        (day_dir / "run_b.json").write_text(json.dumps(run_b))

        # Build with sandbox dir as HOME
        sandbox_home = tmp_path
        orig_home = Path.home()

        # We need to monkey-patch REPORTS_DIR + AUDIT_DIR + DAILY_EXP_DIR
        import build_daily_test_report as self_module
        orig_reports = self_module.REPORTS_DIR
        orig_audit = self_module.AUDIT_DIR
        orig_daily = self_module.DAILY_EXP_DIR
        try:
            self_module.REPORTS_DIR = tmp_path / "test-reports"
            self_module.AUDIT_DIR = tmp_path / "audit-trail"
            self_module.DAILY_EXP_DIR = tmp_path / "daily-experiments"

            # GREEN fixture: 2 runs, 6 tests, 1 deduped failure
            record = self_module.build_daily_record("2099-01-01")
            assert record["summary"]["total_runs"] == 2, f"expected 2 runs, got {record['summary']['total_runs']}"
            assert record["summary"]["total_tests"] == 6, f"expected 6 tests, got {record['summary']['total_tests']}"
            assert record["summary"]["total_passed"] == 5, f"expected 5 passed, got {record['summary']['total_passed']}"
            assert record["summary"]["total_failed"] == 1, f"expected 1 failed, got {record['summary']['total_failed']}"
            assert len(record["failures_deduped"]) == 1, f"expected 1 deduped failure, got {len(record['failures_deduped'])}"
            print("GREEN fixture: PASS (2 runs, 6 tests, 5 pass, 1 fail, 1 deduped failure)")

            # RED fixture: empty day
            empty = self_module.build_daily_record("2099-01-02")
            assert empty["summary"]["total_runs"] == 0, "expected 0 runs on empty day"
            assert empty["summary"]["total_tests"] == 0, "expected 0 tests on empty day"
            assert empty["summary"]["pass_rate"] == 0.0, "expected 0.0 pass rate"
            print("RED fixture: PASS (0 runs, 0 tests, 0% pass rate)")

            print("=" * 60)
            print("SELF-TEST PASS")
            return 0
        finally:
            self_module.REPORTS_DIR = orig_reports
            self_module.AUDIT_DIR = orig_audit
            self_module.DAILY_EXP_DIR = orig_daily


if __name__ == "__main__":
    sys.exit(main())