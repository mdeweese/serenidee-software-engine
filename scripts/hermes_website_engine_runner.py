#!/usr/bin/env python3
"""
hermes_website_engine_runner.py
The Website Engine intake -> build trigger. Polls for intake_complete
trigger files and dispatches the next stage of the lane.

Born from: 2026-07-10 Lissa direction. The website engine had all the
artifacts (intake procedure, project registry, locked archetypes,
recipe HTML) but NO TRIGGER between "intake complete" and "build
dispatches." Same over-gating pattern as the prior decisions-service
defect. The fix is the doctrine: a rule without a rail is a wish —
build the rail for the seam that broke.

Scope of this script (intentionally minimal, per slice discipline):
  - Discovers trigger files in ~/.hermes/board/website-engine/triggers/
  - For each ready trigger: reads project-registry.yaml, determines
    template_policy, emits the next-stage artifact:
      choose_first -> writes a DECISION_CARD receipt to
                      ~/.hermes/board/website-engine/decision-cards/
                      (next stage is operator_notify -> email with 3
                      archetype options; that emit happens outside this
                      script's scope today)
      fixed        -> writes a BUILD_QUEUED receipt to
                      ~/.hermes/board/website-engine/build-queue/
                      (next stage is the actual build, which is the
                      next slice after this trigger proves itself)
  - Idempotency: keyed on source_msg_id. Re-runs on the same trigger
    do not double-dispatch. (Defense in depth against email-retry
    storms per "Fail loud, dedup, and the link law.")
  - Marks triggers: ready -> in_progress -> done (single pass each).
  - Logs to ~/.hermes/board/website-engine/runs.log (append-only).

Out of scope for this slice (intentional, for the next rail):
  - The actual website build (recipe selection, content fill, deploy).
  - operator_notify emit (the persistent /decisions/ service stands
    between this trigger and the email send).
  - The interactive style-board bug (verdict-2026-07-08.md notes it's
    broken; that's a separate rail).

Cron: runs every 5 minutes via [PATH] website
runner. Cron entry written by install step.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REGISTRY = Path("[PATH]")
TRIGGER_DIR = Path("[PATH]")
DECISION_CARD_DIR = Path("[PATH]")
BUILD_QUEUE_DIR = Path("[PATH]")
LOG_PATH = Path("[PATH]")
STATE_PATH = Path("[PATH]")


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log(msg: str) -> None:
    line = f"{_ts()} {msg}\n"
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a") as f:
        f.write(line)


def _read_registry_simple() -> dict:
    """Read the project registry as a flat dict of project_id -> row.

    Uses a tiny bespoke parser (no PyYAML dep) sufficient for the
    flat-keyed projects in the current registry file. Falls back to
    `{}` if any parse error — the runner is best-effort and never
    crashes the cron.

    Each row captures BOTH 2-space (`- id: x`) and 4-space (key: value)
    fields. The `id` of a row is also stored as `id` inside the row
    so consumers can use `row["id"]` without knowing the project key.
    """
    if not REGISTRY.exists():
        return {}
    text = REGISTRY.read_text()
    rows = {}
    current = None
    for raw in text.splitlines():
        if raw.startswith("  - id:"):
            current = raw.split(":", 1)[1].strip()
            rows[current] = {"id": current}
        elif current and raw.startswith("    ") and not raw.startswith("      "):
            # 4-space indent (not 6+) = a key on the current row
            stripped = raw[4:].rstrip()
            if ":" in stripped and not stripped.startswith("-"):
                k, _, v = stripped.partition(":")
                rows[current][k.strip()] = v.strip()
    return rows


def _read_state() -> dict:
    if not STATE_PATH.exists():
        return {"processed_msg_ids": []}
    try:
        return json.loads(STATE_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return {"processed_msg_ids": []}


def _write_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, ensure_ascii=False))


def _discover_triggers() -> list[Path]:
    if not TRIGGER_DIR.exists():
        return []
    return sorted(TRIGGER_DIR.glob("*.trigger"))


def _process_trigger(trigger_path: Path, registry: dict, state: dict) -> dict:
    """Process one trigger file. Returns a result dict for the run log."""
    try:
        trigger = json.loads(trigger_path.read_text())
    except (json.JSONDecodeError, OSError) as e:
        return {"path": str(trigger_path), "verdict": "FAIL",
                "error": f"unreadable_trigger: {e}"}

    msg_id = trigger.get("source_msg_id")
    project_id = trigger.get("project_id")
    status = trigger.get("status")

    if status != "ready":
        return {"path": str(trigger_path), "verdict": "SKIP",
                "reason": f"status={status} (not ready)"}

    if not msg_id or not project_id:
        return {"path": str(trigger_path), "verdict": "FAIL",
                "error": "missing source_msg_id or project_id"}

    if msg_id in state.get("processed_msg_ids", []):
        # Idempotency: re-seen msg_id is a no-op.
        return {"path": str(trigger_path), "verdict": "DEDUP",
                "msg_id": msg_id, "reason": "already processed"}

    project = registry.get(project_id)
    if not project:
        return {"path": str(trigger_path), "verdict": "FAIL",
                "error": f"project '{project_id}' not in registry"}

    policy = project.get("template_policy")
    intake_at = trigger.get("intake_at", _ts())

    if policy == "choose_first":
        # Emit a decision-card stub. Next slice wires this to operator_notify.
        DECISION_CARD_DIR.mkdir(parents=True, exist_ok=True)
        card_id = f"dc-{project_id}-{int(time.time())}"
        card_path = DECISION_CARD_DIR / f"{card_id}.json"
        card_path.write_text(json.dumps({
            "ts": _ts(),
            "card_id": card_id,
            "kind": "website_engine_archetype_pick",
            "project_id": project_id,
            "project_name": project.get("id"),
            "template_policy": "choose_first",
            "offer_count": int(project.get("offer_count", 3)),
            "candidates": ["A1", "A2", "A3", "A4", "A5"][:int(project.get("offer_count", 3))],
            "intake_at": intake_at,
            "source_msg_id": msg_id,
            "next_stage": "operator_notify (blocked on /decisions/ service)",
            "verdict": "READY_FOR_LISSA",
        }, indent=2, ensure_ascii=False))
        result = {"path": str(trigger_path), "verdict": "OK",
                  "card_id": card_id, "card_path": str(card_path),
                  "policy": "choose_first"}
    elif policy == "fixed":
        # Emit a build-queue stub. Next slice wires this to the build.
        BUILD_QUEUE_DIR.mkdir(parents=True, exist_ok=True)
        build_id = f"bq-{project_id}-{int(time.time())}"
        bq_path = BUILD_QUEUE_DIR / f"{build_id}.json"
        templates = project.get("templates", "A1")
        # Tiny parser fix: templates might be "[A1, A2]"
        if templates.startswith("["):
            templates_list = [t.strip() for t in templates.strip("[]").split(",")]
        else:
            templates_list = [templates]
        rotate = project.get("rotate", "false") == "true"
        bq_path.write_text(json.dumps({
            "ts": _ts(),
            "build_id": build_id,
            "kind": "website_engine_build_queued",
            "project_id": project_id,
            "templates": templates_list,
            "rotate": rotate,
            "intake_at": intake_at,
            "source_msg_id": msg_id,
            "next_stage": "build (slice N+1)",
            "verdict": "QUEUED",
        }, indent=2, ensure_ascii=False))
        result = {"path": str(trigger_path), "verdict": "OK",
                  "build_id": build_id, "build_path": str(bq_path),
                  "policy": "fixed"}
    else:
        return {"path": str(trigger_path), "verdict": "FAIL",
                "error": f"unknown template_policy '{policy}'"}

    # Mark processed (idempotency).
    state.setdefault("processed_msg_ids", []).append(msg_id)
    _write_state(state)

    # Mark trigger done.
    trigger["status"] = "done"
    trigger["processed_at"] = _ts()
    trigger_path.write_text(json.dumps(trigger, indent=2, ensure_ascii=False))

    return result


def run_once() -> dict:
    """Discover + process all ready triggers. Returns a run summary."""
    started = _ts()
    registry = _read_registry_simple()
    state = _read_state()
    triggers = _discover_triggers()
    results = []
    for t in triggers:
        results.append(_process_trigger(t, registry, state))
    summary = {
        "ts": started,
        "kind": "website_engine_runner_run",
        "triggers_found": len(triggers),
        "results": results,
    }
    _log(json.dumps(summary, ensure_ascii=False))
    return summary


def self_test() -> int:
    """Two-fixture self-test:
      golden: a synthetic ready trigger + matching registry row ->
              runner dispatches to the right card/build-queue dir.
      garbage: a stale 'done' trigger -> runner SKIPs it.
      idempotency: re-run the same golden trigger -> runner DEDUPs.
    """
    import tempfile
    import shutil as _sh

    with tempfile.TemporaryDirectory(prefix="hermes-wer-self-test-") as td:
        td = Path(td)
        # Create isolated sub-dirs (mirror real layout)
        t_trig = td / "triggers"
        t_cards = td / "decision-cards"
        t_bq = td / "build-queue"
        t_state = td / "state.json"
        t_log = td / "runs.log"
        t_trig.mkdir()
        t_state.write_text(json.dumps({"processed_msg_ids": []}))

        # Synthetic registry (one choose_first project + one fixed project)
        reg = {
            "test-cf": {"id": "test-cf", "template_policy": "choose_first",
                        "offer_count": "3"},
            "test-fixed": {"id": "test-fixed", "template_policy": "fixed",
                           "templates": "[A1, A2]", "rotate": "true"},
        }

        # Fixture 1: ready trigger for choose_first
        trig1 = t_trig / "test-cf-001.trigger"
        trig1.write_text(json.dumps({
            "project_id": "test-cf",
            "source_msg_id": "msg-test-cf-001",
            "intake_at": "2026-07-10T00:35:00Z",
            "status": "ready",
        }))

        # Monkey-patch the path constants for this run
        global TRIGGER_DIR, DECISION_CARD_DIR, BUILD_QUEUE_DIR, STATE_PATH, LOG_PATH
        save_paths = (TRIGGER_DIR, DECISION_CARD_DIR, BUILD_QUEUE_DIR, STATE_PATH, LOG_PATH)
        TRIGGER_DIR, DECISION_CARD_DIR = t_trig, t_cards
        BUILD_QUEUE_DIR, STATE_PATH, LOG_PATH = t_bq, t_state, t_log

        try:
            # Test 1: golden — ready choose_first trigger
            r = _process_trigger(trig1, reg, _read_state())
            t1 = (r["verdict"] == "OK"
                  and r["policy"] == "choose_first"
                  and Path(r["card_path"]).exists())

            # Test 2: garbage — a stale done trigger should SKIP (status flip)
            trig2 = t_trig / "test-cf-002-done.trigger"
            trig2.write_text(json.dumps({
                "project_id": "test-cf",
                "source_msg_id": "msg-test-cf-002",
                "intake_at": "2026-07-10T00:35:00Z",
                "status": "done",  # already processed
            }))
            r2 = _process_trigger(trig2, reg, _read_state())
            t2 = r2["verdict"] == "SKIP"

            # Test 3: idempotency (msg_id dedup) — re-process a fresh
            # "ready" trigger with an already-processed msg_id. The status
            # guard in test 2 already covers the trigger-file-flip path;
            # this test covers the state-file dedup path (e.g. an
            # operator re-issues the same email; same msg_id; new trigger
            # file written ready; runner sees the msg_id is processed).
            trig3 = t_trig / "test-cf-003-replay.trigger"
            trig3.write_text(json.dumps({
                "project_id": "test-cf",
                "source_msg_id": "msg-test-cf-001",  # same as trig1
                "intake_at": "2026-07-10T00:35:00Z",
                "status": "ready",  # fresh, but msg_id is already known
            }))
            r3 = _process_trigger(trig3, reg, _read_state())
            t3 = r3["verdict"] == "DEDUP"

            # Test 4: golden — ready fixed trigger
            trig4 = t_trig / "test-fixed-001.trigger"
            trig4.write_text(json.dumps({
                "project_id": "test-fixed",
                "source_msg_id": "msg-test-fixed-001",
                "intake_at": "2026-07-10T00:35:00Z",
                "status": "ready",
            }))
            r4 = _process_trigger(trig4, reg, _read_state())
            t4 = (r4["verdict"] == "OK"
                  and r4["policy"] == "fixed"
                  and Path(r4["build_path"]).exists())

            passed = sum([t1, t2, t3, t4])
            total = 4
            print(json.dumps({
                "test": "self_test",
                "passed": passed,
                "total": total,
                "fixtures": {
                    "ready_choose_first_dispatches_card": t1,
                    "stale_done_trigger_skipped": t2,
                    "idempotency_dedup_on_replay": t3,
                    "ready_fixed_dispatches_build_queue": t4,
                },
                "verdict": "PASS" if passed == total else "FAIL",
            }, indent=2, ensure_ascii=False))
            return 0 if passed == total else 1
        finally:
            (TRIGGER_DIR, DECISION_CARD_DIR, BUILD_QUEUE_DIR, STATE_PATH, LOG_PATH) = save_paths


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--self-test", action="store_true",
                   help="Run the two-fixture self-test (golden + garbage + idempotency)")
    p.add_argument("--once", action="store_true",
                   help="Process all ready triggers once and exit")
    args = p.parse_args()
    if args.self_test:
        sys.exit(self_test())
    if args.once:
        s = run_once()
        print(json.dumps(s, indent=2, ensure_ascii=False))
        sys.exit(0)
    # default: also run once (cron mode)
    s = run_once()
    print(json.dumps(s, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
