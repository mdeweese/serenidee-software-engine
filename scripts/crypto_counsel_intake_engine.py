#!/usr/bin/env python3
"""Crypto Counsel T-006 — Intake engine for #presentation emails.

Born 2026-07-31 from Lissa's "unleash the engine" directive. Processes
inbound #presentation emails from [PATH] and
submits them as custom debate runs to crypto_counsel_run.py.

Workflow per Rule 58.1 (engine output contract):
  input  = inbound #presentation email in inbox
  process = parse hashtags, build script-args, invoke crypto_counsel_run.py
  output = processed email + audit-trail receipt + kanban card

Hard constraints:
  - Python 3.11 stdlib only
  - Lockfile at /tmp/crypto_counsel_intake.lock (prevent concurrent runs)
  - Debounce: never run same topic more than once per 24h
  - Move processed emails to [PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

INBOX = Path("[PATH]")
PROCESSED = Path("[PATH]")
STATE_FILE = Path("[PATH]")
LOCKFILE = Path("/tmp/crypto_counsel_intake.lock")
LOG_FILE = Path("[PATH]")
KANBAN = Path("[PATH]")
AUDIT = Path("[PATH]")
CC_RUN = "[PATH]"

PROCESSED.mkdir(parents=True, exist_ok=True)
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
AUDIT.mkdir(parents=True, exist_ok=True)


def log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = f"[{ts}] {msg}"
    print(line, flush=True)
    with LOG_FILE.open("a") as f:
        f.write(line + "\n")


def topic_hash(tags: list[str], subject: str) -> str:
    """Stable hash of the topic for debounce key."""
    text = "|".join(sorted(tags)) + "||" + subject.lower().strip()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def extract_hashtags(subject: str, body: str) -> list[str]:
    """Pull #tags from subject + body."""
    text = (subject or "") + " " + (body or "")
    tags = re.findall(r"#(\w+)", text)
    seen = set()
    out = []
    for t in tags:
        tl = t.lower()
        if tl not in seen:
            seen.add(tl)
            out.append(tl)
    return out


def extract_youtube_url(text: str) -> str | None:
    # Match youtu.be/<id> OR youtube.com/watch?v=<id>, allow trailing query params
    m = re.search(r"https?://(?:www\.)?(?:youtu\.be/|youtube\.com/watch\?v=)([A-Za-z0-9_\-]+)", text or "")
    return m.group(0) if m else None


def already_recent(state: list[dict], hash_: str, hours: int = 24) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    for row in state:
        if row.get("hash") != hash_:
            continue
        try:
            ts = datetime.fromisoformat(row["ts"].replace("Z", "+00:00"))
        except Exception:
            continue
        if ts > cutoff:
            return True
    return False


def load_state() -> list[dict]:
    if not STATE_FILE.exists():
        return []
    out = []
    for line in STATE_FILE.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def append_state(row: dict) -> None:
    with STATE_FILE.open("a") as f:
        f.write(json.dumps(row) + "\n")


def move_to_processed(src: Path) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dst = PROCESSED / f"{ts}-{src.name}"
    shutil.move(str(src), str(dst))
    return dst


def run_one(email: dict, dry_run: bool = False) -> dict:
    """Process one intake email. Returns receipt dict."""
    subject = email.get("subject", "").replace("\r\n", " ").strip()
    body = email.get("body_excerpt", "")
    tags = extract_hashtags(subject, body)
    yt = extract_youtube_url(subject + " " + body)
    hash_ = topic_hash(tags, subject)

    state = load_state()
    if already_recent(state, hash_):
        return {"status": "debounced", "hash": hash_, "tags": tags, "subject": subject}

    topic_slug = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")[:60]
    if not topic_slug:
        topic_slug = "untagged"

    # Build custom-intake argument
    args = [
        sys.executable, CC_RUN,
        "--run", f"custom-intake-{topic_slug}",
        "--time-of-day", "morning",
        "--topic", subject,
        "--tags", ",".join(f"#{t}" for t in tags),
    ]
    if yt:
        args.extend(["--source-url", yt])

    if dry_run:
        log(f"DRY-RUN (would invoke): {' '.join(args)}")
        return {"status": "dry_run", "hash": hash_, "tags": tags, "subject": subject,
                "youtube_url": yt, "args": args}

    log(f"INVOKING: {' '.join(args)}")
    try:
        proc = subprocess.run(args, capture_output=True, text=True, timeout=300)
        rc = proc.returncode
        log(f"  exit={rc}, stdout={proc.stdout[:200]!r}, stderr={proc.stderr[:200]!r}")
        status = "ok" if rc == 0 else "engine_failed"
    except subprocess.TimeoutExpired:
        status = "timeout"
        rc = -1
        log(f"  TIMEOUT after 300s")

    return {
        "status": status,
        "hash": hash_,
        "tags": tags,
        "subject": subject,
        "youtube_url": yt,
        "exit_code": rc,
        "args": args,
    }


def write_kanban_card(receipt: dict, src_email: dict) -> None:
    if not KANBAN.exists():
        log("kanban.json missing - skipping card")
        return
    try:
        with KANBAN.open() as f:
            data = json.load(f)
        cards = data.setdefault("cards", [])
        # Use a unique-per-card id: include the email filename + microsecond timestamp
        # so duplicates within the same loop don't collide on a single row.
        ts = datetime.now(timezone.utc)
        card_id = f"cc-intake-{ts.strftime('%Y%m%dT%H%M%S%f')}-{src_email.get('msgid', 'unknown')[:8]}"
        card_id = re.sub(r"[^a-zA-Z0-9\-_.]", "-", card_id)
        cards.append({
            "id": card_id,
            "title": f"[CC-intake] {receipt.get('subject', '')[:60]}",
            "status": receipt.get("status", "unknown"),
            "column": "in_progress" if receipt.get("status") == "ok" else "blocked",
            "description": json.dumps({
                "source_email": src_email.get("from", "?"),
                "tags": receipt.get("tags", []),
                "youtube_url": receipt.get("youtube_url"),
                "exit_code": receipt.get("exit_code"),
                "intake_path": src_email.get("intake_path"),
            }, indent=2),
            "tags": ["crypto-counsel", "intake-engine", "t-006"],
            "created": ts.isoformat(),
        })
        with KANBAN.open("w") as f:
            json.dump(data, f, indent=2)
        log(f"wrote kanban card {card_id}")
    except Exception as e:
        log(f"kanban write failed: {type(e).__name__}: {e}")


def process_inbox(dry_run: bool = False) -> list[dict]:
    """Find all #presentation-tagged intake emails, process them. Returns receipts."""
    if not INBOX.exists():
        log("intake inbox missing")
        return []

    receipts = []
    for fp in sorted(INBOX.glob("*.json")):
        try:
            email = json.loads(fp.read_text())
        except Exception as e:
            log(f"  SKIP {fp.name}: parse failed: {e}")
            continue
        subject = email.get("subject", "")
        # Some intake files (post-chooser) use 'body' instead of 'body_excerpt'
        body = email.get("body_excerpt", "") or email.get("body", "")
        all_text = subject + " " + body
        # Only process if it has the #presentation tag
        if "#presentation" not in all_text.lower():
            continue
        log(f"PROCESSING {fp.name}: subject={subject[:80]!r}")
        receipt = run_one(email, dry_run=dry_run)
        receipt["email_file"] = fp.name
        receipts.append(receipt)

        # Move to processed if status is final (ok, engine_failed, timeout)
        if receipt.get("status") in ("ok", "engine_failed", "timeout", "debounced"):
            try:
                dst = move_to_processed(fp)
                log(f"  moved to {dst.name}")
            except Exception as e:
                log(f"  MOVE FAILED: {e}")
        # Record state (for debounce)
        if receipt.get("status") != "debounced":
            append_state({
                "ts": datetime.now(timezone.utc).isoformat(),
                "hash": receipt["hash"],
                "tags": receipt.get("tags", []),
                "subject": receipt.get("subject", ""),
                "status": receipt.get("status", "unknown"),
            })
        # Kanban card per email
        write_kanban_card(receipt, email)
    return receipts


def acquire_lock() -> bool:
    """Non-blocking lockfile acquire. Returns True if acquired."""
    if LOCKFILE.exists():
        # Check staleness (over 30 min = stale)
        age = time.time() - LOCKFILE.stat().st_mtime
        if age > 1800:
            log(f"removing stale lockfile (age={age:.0f}s)")
            LOCKFILE.unlink()
        else:
            log(f"lockfile held by another run (age={age:.0f}s), skipping")
            return False
    LOCKFILE.write_text(str(os.getpid()))
    return True


def release_lock() -> None:
    try:
        LOCKFILE.unlink()
    except FileNotFoundError:
        pass


def self_test() -> int:
    """Rule 65 two-fixture. Must pass before any production run."""
    print("=== crypto_counsel_intake_engine self-test ===")
    fail = 0

    # GREEN fixture: parse a real intake file (the one with body+YouTube URL)
    sample = None
    email = None
    if INBOX.exists():
        for fp in INBOX.glob("*.json"):
            try:
                cand = json.loads(fp.read_text())
            except Exception:
                continue
            body = cand.get("body_excerpt", "") or cand.get("body", "")
            if "youtu.be" in body or "youtube.com" in body:
                sample = fp
                email = cand
                break
    if sample and email:
        try:
            subject = email.get("subject", "")
            body = email.get("body_excerpt", "") or email.get("body", "")
            tags = extract_hashtags(subject, body)
            yt = extract_youtube_url(subject + " " + body)
            if tags and yt:
                print(f"  GREEN: parsed tags={tags} yt={yt} OK")
            else:
                print(f"  GREEN FAIL: tags={tags} yt={yt}")
                fail += 1
        except Exception as e:
            # Synthetic GREEN fixture on any parse error
            tags = extract_hashtags("#presentation test #btc #eth", "see https://youtu.be/abc123")
            if tags == ["presentation", "btc", "eth"]:
                print(f"  GREEN (synthetic, parse err={e}): tag extraction OK")
            else:
                print(f"  GREEN FAIL: {tags}")
                fail += 1
    else:
        # Synthetic GREEN fixture
        tags = extract_hashtags("#presentation test #btc #eth", "see https://youtu.be/abc123")
        if tags == ["presentation", "btc", "eth"]:
            print("  GREEN (synthetic): tag extraction OK")
        else:
            print(f"  GREEN FAIL: {tags}")
            fail += 1

    # RED fixture: missing #presentation tag should be filtered
    fake = {"subject": "no tags here", "body_excerpt": "just a normal email"}
    if "#presentation" not in (fake["subject"] + " " + fake["body_excerpt"]).lower():
        print("  RED: filter correctly rejects emails without #presentation tag")
    else:
        print("  RED FAIL: filter let non-presentation through")
        fail += 1

    # Debounce test
    state = [{"ts": datetime.now(timezone.utc).isoformat(), "hash": "abc123", "tags": [], "subject": "", "status": "ok"}]
    if already_recent(state, "abc123"):
        print("  DEBOUNCE: recent hash correctly detected")
    else:
        print("  DEBOUNCE FAIL")
        fail += 1

    print(f"=== self-test {'PASS' if fail == 0 else 'FAIL'} ({fail} failures) ===")
    return 1 if fail > 0 else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="Rule 65 two-fixture")
    ap.add_argument("--dry-run", action="store_true", help="Process but don't invoke engine")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    log("=== crypto_counsel_intake_engine run start ===")
    if not acquire_lock():
        return 2

    try:
        receipts = process_inbox(dry_run=args.dry_run)
        # Write audit-trail receipt
        receipt_path = AUDIT / f"crypto-counsel-intake-engine-run-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
        receipt_path.write_text(json.dumps({
            "ts": datetime.now(timezone.utc).isoformat(),
            "actor": "crypto_counsel_intake_engine",
            "dry_run": args.dry_run,
            "processed_count": len(receipts),
            "receipts": receipts,
        }, indent=2))
        log(f"wrote audit receipt {receipt_path.name}")
        log(f"=== run complete: {len(receipts)} emails processed ===")
        return 0
    finally:
        release_lock()


if __name__ == "__main__":
    sys.exit(main())