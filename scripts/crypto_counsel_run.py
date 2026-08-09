#!/usr/bin/env python3
"""
crypto_counsel_run.py — Operator-path trigger for Crypto Counsel.

Born 2026-07-23 from Lissa's request: "the entire engine should run end to
end. This should go straight to the crypto counsel tree manager."

Workflow (per Rule 58.1 — engine output contract):
  input  = Lissa's question (one line)
  process = run V2 crypto-counsel pipeline: scout (already done) -> draft
            night (already done) -> debate engine -> broadcast -> upload
  output = screen-recorded video (MP4) posted to YouTube + email to Lissa
            with the tappable link

For now: this script orchestrates the EXISTING pipeline. It does not re-build
the scout, draft, or broadcast modules — those work. It wires them together
as a single operator command.

Modes:
  --self-test             Rule 65 two-fixture (must pass before any build)
  --run "question"        Run the full V2 pipeline for the question
  --answer-only "q"       Skip the pipeline, just surface the existing
                          draft_night ranked answer
  --backlog               Show debate_queue + posting_queue state
  --schedule-cadence      Wire the 3-debates-per-day cron (morning/afternoon/evening)

Cost discipline:
  - V2 pipeline runs locally (no LLM API for the draft — scout picks were
    already generated)
  - Debate engine uses local Ollama per debate_engine/llm_client.py
  - Upload is to YouTube (existing auth, no new credentials needed)
"""
from __future__ import annotations
import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

V2_ROOT = Path("[PATH]")
BROADCAST_DIR = V2_ROOT / "broadcast"
SCOUT_DIR = V2_ROOT / "scout"
DRAFT_NIGHT_DIR = V2_ROOT / "draft_night"
DEBATE_ENGINE_DIR = V2_ROOT / "debate_engine"
DRAFT_PICKS = DRAFT_NIGHT_DIR / "mock_data_real_picks.json"

OPERATOR_OUTBOX = Path("[PATH]")


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def self_test() -> int:
    """Rule 65 two-fixture."""
    print("=== crypto_counsel_run self-test (Rule 65 two-fixture) ===")
    fail = 0

    # GREEN fixture: all required modules + draft picks present
    print("\n[1/2] GREEN fixture — V2 pipeline modules + draft picks present...")
    expected = [
        ("scout/run_all.py", SCOUT_DIR / "run_all.py"),
        ("draft_night/build.py", DRAFT_NIGHT_DIR / "build.py"),
        ("debate_engine/engine.py", DEBATE_ENGINE_DIR / "engine.py"),
        ("broadcast/run_full_show.py", BROADCAST_DIR / "run_full_show.py"),
        ("broadcast/upload_debate.sh", BROADCAST_DIR / "upload_debate.sh"),
        ("draft_night/mock_data_real_picks.json (10 champions)", DRAFT_PICKS),
    ]
    for name, path in expected:
        ok = path.exists()
        print(f"  {'PASS' if ok else 'FAIL'} {name}: {'exists' if ok else 'MISSING'}")
        if not ok:
            fail = 1
    if DRAFT_PICKS.exists():
        try:
            picks = json.loads(DRAFT_PICKS.read_text())
            print(f"  draft picks count: {len(picks)} (expected 10)")
            if len(picks) != 10:
                print(f"  FAIL: expected 10 champions, got {len(picks)}")
                fail = 1
        except Exception as e:
            print(f"  FAIL: could not parse draft picks: {e}")
            fail = 1

    # RED fixture: agent wrapper must NOT say "interactive mode not yet wired"
    print("\n[2/2] RED fixture — operator-path must NOT be a placeholder...")
    wrapper = Path("[PATH]")
    if wrapper.exists():
        text = wrapper.read_text()
        if "Interactive mode not yet wired" in text:
            print(f"  FAIL: crypto-counsel.py still says 'interactive mode not yet wired'")
            print(f"        — the operator-path gap Lissa named is NOT fixed")
            fail = 1
        else:
            print(f"  PASS: crypto-counsel.py no longer claims operator-path is unwired")
    else:
        print(f"  FAIL: crypto-counsel.py wrapper missing at {wrapper}")
        fail = 1

    print(f"\n=== self-test {'PASS' if fail == 0 else 'FAIL'} ===")
    return fail


def answer_only(question: str) -> int:
    """Surface the existing draft_night answer for the question, no pipeline run."""
    print(f"=== Existing Answer to: {question} ({_now()}) ===\n")
    if not DRAFT_PICKS.exists():
        print(f"  FATAL: draft picks missing at {DRAFT_PICKS}")
        return 1
    picks = json.loads(DRAFT_PICKS.read_text())
    print(f"  10 champions from scout reports:\n")
    print(f"  {'#':<3} {'SECTOR':<22} {'CHAMPION':<14} {'TICKER':<10} {'STRENGTH':<10}")
    print(f"  {'-'*3} {'-'*22} {'-'*14} {'-'*10} {'-'*10}")
    for i, item in enumerate(picks, 1):
        r = item["report"]
        pick = r["pick"]
        sector = r["sector"].replace("_", " ").title()
        name = pick["name"]
        ticker = pick["ticker"]
        strength = pick["evidence_strength"]
        print(f"  {i:<3} {sector:<22} {name:<14} {ticker:<10} {strength:<10}")

    # Write the markdown answer to the knowledge dir
    md_path = Path("[PATH]")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md = [f"# Crypto Counsel — Champion Ranking (draft_night 2026-07-23)\n",
          f"_Question:_ {question}\n",
          f"_Source:_ `{DRAFT_PICKS}`\n",
          f"_Generated:_ {_now()}\n",
          "\n## The 10 champions\n\n",
          "| # | Sector | Champion | Ticker | Evidence |",
          "|---|--------|----------|--------|----------|"]
    for i, item in enumerate(picks, 1):
        r = item["report"]
        pick = r["pick"]
        sector = r["sector"].replace("_", " ").title()
        md.append(f"| {i} | {sector} | {pick['name']} | {pick['ticker']} | {pick['evidence_strength']} |")
    md.append("\n## Next step\n")
    md.append("Run `crypto_counsel_run.py --run \"<question>\"` to wire the full pipeline "
              "(scout -> draft -> debate -> broadcast -> upload) and produce the screen-recorded video.\n")
    md_path.write_text("\n".join(md))
    print(f"\n  ranking written to: {md_path}")
    return 0


def schedule_cadence() -> int:
    """Wire the 3-debates-per-day posting cadence (morning/afternoon/evening Phoenix)."""
    print(f"=== Wiring 3-debates-per-day cadence ({_now()}) ===\n")
    cadence_jobs = [
        ("0 8 * * *",   "morning debate (8 AM Phoenix)"),
        ("30 14 * * *", "afternoon debate (2:30 PM Phoenix)"),
        ("0 20 * * *",  "evening debate (8 PM Phoenix)"),
    ]
    cron_header = "# CRYPTO-COUNSEL-CADENCE-2026-07-23: 3 debates per day, Phoenix time"
    cron_lines = [cron_header]
    for sched, label in cadence_jobs:
        # Each cron entry calls crypto_counsel_run.sh with the matching time-of-day question variant
        cron_lines.append(
            f'{sched} /usr/bin/python3 [PATH] --run '
            f'"daily-debate-$(date +\\%a)" --time-of-day "{label.split()[0]}" '
            f'>> [PATH] 2>&1'
        )

    crontab_path = "/tmp/cc-cadence-crontab"
    Path(crontab_path).write_text("\n".join(cron_lines) + "\n")

    # Check for existing crypto-counsel cadence entries
    existing = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    has_cadence = "CRYPTO-COUNSEL-CADENCE-2026-07-23" in existing.stdout

    print("  Cadence plan (Phoenix time):")
    for sched, label in cadence_jobs:
        print(f"    {sched}  ->  {label}")
    print()
    print(f"  Crontab lines (preview):")
    for line in cron_lines[1:]:
        print(f"    {line}")
    print()

    if has_cadence:
        print("  (already installed in crontab — no change)")
        return 0

    # Install
    backup = "[PATH]"
    if existing.returncode == 0:
        Path(backup).write_text(existing.stdout)
        print(f"  crontab backup: {backup}")
    combined = (existing.stdout if existing.returncode == 0 else "") + "\n" + "\n".join(cron_lines) + "\n"
    proc = subprocess.run(["crontab", "-"], input=combined, capture_output=True, text=True)
    if proc.returncode == 0:
        print(f"  INSTALLED: 3 cadence jobs in crontab")
        return 0
    print(f"  FATAL: crontab install failed: {proc.stderr}")
    return 1


def run_pipeline(question: str, time_of_day: str = "morning", *, runner: Path | None = None) -> int:
    """Run the existing V2 debate pipeline and record its real outcome.

    ``runner`` is injectable for deterministic tests. Production uses the
    canonical debate_runner.sh, which creates the MP4 and performs the
    existing duplicate-guarded UNLISTED upload path.
    """
    runner = runner or (BROADCAST_DIR / "debate_runner.sh")
    print(f"=== Run Crypto Counsel Pipeline ({_now()}) ===")
    print(f"  Question:   {question}")
    print(f"  Time of day: {time_of_day}")
    print(f"  Runner:     {runner}\n")

    OPERATOR_OUTBOX.mkdir(parents=True, exist_ok=True)
    receipt_path = OPERATOR_OUTBOX / f"crypto-counsel-run-{int(time.time())}.json"

    if not runner.exists():
        receipt = {
            "ts": _now(), "actor": "crypto_counsel_run",
            "question": question, "time_of_day": time_of_day,
            "runner": str(runner), "status": "failed_runner_missing",
            "exit_code": 1,
        }
        receipt_path.write_text(json.dumps(receipt, indent=2))
        print(f"  FATAL: runner missing at {runner}")
        print(f"  run receipt: {receipt_path}")
        return 1

    started = _now()
    try:
        proc = subprocess.run(
            ["bash", str(runner)],
            cwd=str(BROADCAST_DIR),
            capture_output=True,
            text=True,
            timeout=3600,
        )
        rc = proc.returncode
        stderr_tail = (proc.stderr or "")[-2000:]
        stdout_tail = (proc.stdout or "")[-2000:]
        status = "pipeline_completed" if rc == 0 else "pipeline_failed"
    except subprocess.TimeoutExpired as exc:
        rc = 124
        status = "pipeline_timeout"
        stdout_tail = (exc.stdout or "")[-2000:] if isinstance(exc.stdout, str) else ""
        stderr_tail = (exc.stderr or "")[-2000:] if isinstance(exc.stderr, str) else ""

    state_path = BROADCAST_DIR / "debate_state.json"
    state = {}
    if state_path.exists():
        try:
            state = json.loads(state_path.read_text())
        except Exception as exc:
            state = {"parse_error": str(exc)}

    # A zero shell exit without a fresh MP4 is not successful completion.
    if rc == 0 and not state.get("fresh_mp4_present"):
        rc = 2
        status = "pipeline_failed_no_fresh_mp4"

    receipt = {
        "ts": _now(), "started_at": started,
        "actor": "crypto_counsel_run", "question": question,
        "time_of_day": time_of_day, "runner": str(runner),
        "status": status, "exit_code": rc,
        "debate_state": state,
        "stdout_tail": stdout_tail, "stderr_tail": stderr_tail,
    }
    receipt_path.write_text(json.dumps(receipt, indent=2))
    print(f"  run receipt: {receipt_path}")
    print(f"  RESULT: {status} (rc={rc})")
    if stderr_tail and rc != 0:
        print(stderr_tail)
    return rc


def show_backlog() -> int:
    """Show debate_queue + posting_queue state."""
    print(f"=== Crypto Counsel Backlog ({_now()}) ===\n")
    # Posting queue
    pq = BROADCAST_DIR / "posting_queue.py"
    print(f"  posting_queue: {pq} ({'exists' if pq.exists() else 'missing'})")
    # post_ledger.jsonl
    pl = BROADCAST_DIR / "post_ledger.jsonl"
    if pl.exists():
        lines = pl.read_text().strip().split("\n")
        print(f"  post_ledger.jsonl: {len(lines)} entries")
        # Show last 5
        print(f"  last 5:")
        for line in lines[-5:]:
            try:
                d = json.loads(line)
                ts = d.get("ts", "?")
                title = d.get("title", "?")[:60]
                print(f"    {ts}  {title}")
            except Exception:
                pass
    else:
        print(f"  post_ledger.jsonl: missing")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Crypto Counsel operator-path trigger")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--run", metavar="QUESTION", help="Run the full V2 pipeline")
    p.add_argument("--time-of-day", default="morning", help="morning/afternoon/evening")
    p.add_argument("--answer-only", metavar="QUESTION", help="Just surface the existing draft_night answer")
    p.add_argument("--backlog", action="store_true", help="Show posting queue state")
    p.add_argument("--schedule-cadence", action="store_true", help="Wire 3-debates-per-day cron")
    p.add_argument("--topic", metavar="TOPIC", help="Custom debate topic (overrides --run)")
    p.add_argument("--tags", metavar="TAGS", help="Comma-separated topic tags like #btc,#eth")
    p.add_argument("--source-url", metavar="URL", help="Source URL for the debate context (e.g. YouTube)")
    args = p.parse_args()

    if args.self_test:
        return self_test()
    if args.answer_only:
        return answer_only(args.answer_only)
    if args.backlog:
        return show_backlog()
    if args.schedule_cadence:
        return schedule_cadence()
    if args.run:
        return run_pipeline(args.run, args.time_of_day)
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
