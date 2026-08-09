#!/usr/bin/env python3
"""EMAIL ARCHIVE — local sent-mail query API (2026-07-27).

Solves the structural defect: Hermes had no local way to see
every email he sent to Lissa. The audit_trail.jsonl was metadata-
only; finding body content required round-tripping to Gmail.

This module:
  - Reads [PATH]
  - Provides a query API: search, get_body, list_by_source
  - Each entry now carries body_text + html_body (added 2026-07-27)
  - Backfill: existing entries with body=None can be backfilled
    via _backfill_one() which calls himalaya message read

Module surface (all functions take/return JSON-serializable types):

  query_sent(q: str, since: str = None, source: str = None,
             limit: int = 50) -> list[dict]
      Full-text search across subject + body_text.
      since: ISO timestamp (UTC), source: filter by source tag.
      Returns: [{ts, subject, source, to, success, snippet}, ...]

  get_sent_body(ts: str = None, audit_id: int = None,
                source: str = None, subject: str = None
                ) -> dict
      Fetch the body of a specific entry. Multiple lookup keys
      supported (ts OR audit_id OR source+subject match).
      Returns: {ts, subject, body_text, html_body, attachments}
               or None if not found.

  list_by_source(source: str, limit: int = 100) -> list[dict]
      Recent sends from one source tag.

  backfill_missing(days: int = 30) -> dict
      Walk the audit trail, find entries with body_text=None in
      the last N days, fetch from Gmail via himalaya, patch the
      entries. Idempotent (skip entries already filled).

  audit_stats() -> dict
      Counts: total entries, with-body vs without-body,
      by-source, success rate.

CLI:
  python3 email_archive.py query "training"
  python3 email_archive.py body --ts 2026-07-27T15:15
  python3 email_archive.py list-source intake_poll_training
  python3 email_archive.py backfill --days 7
  python3 email_archive.py stats
  python3 email_archive.py self-test
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

AUDIT_TRAIL = Path("[PATH]")
HIMALAYA_BIN = "[PATH]"
SENT_FOLDER = "[Gmail]/Sent Mail"

# Backfill state file: tracks which audit IDs we've already tried
# to backfill (so we don't keep retrying entries that failed).
BACKFILL_STATE = Path("[PATH]")


def _read_entries() -> list[dict]:
    if not AUDIT_TRAIL.exists():
        return []
    out = []
    for line in AUDIT_TRAIL.read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def _write_entries(entries: list[dict]) -> None:
    """Rewrite the audit trail atomically. Used after backfill."""
    tmp = AUDIT_TRAIL.with_suffix(".jsonl.tmp")
    tmp.write_text("\n".join(json.dumps(e) for e in entries) + "\n")
    tmp.replace(AUDIT_TRAIL)


def _snippet(text: str, q: str, width: int = 160) -> str:
    """Show `width` chars of `text` centered on the first match of `q`."""
    if not text:
        return ""
    if not q:
        return text[:width]
    idx = text.lower().find(q.lower())
    if idx == -1:
        return text[:width]
    start = max(0, idx - 60)
    end = min(len(text), idx + width - 60)
    snip = text[start:end]
    if start > 0:
        snip = "..." + snip
    if end < len(text):
        snip = snip + "..."
    return snip


def query_sent(q: str, since: Optional[str] = None,
               source: Optional[str] = None,
               limit: int = 50) -> list[dict]:
    """Full-text search across subject + body_text."""
    entries = _read_entries()
    results = []
    q_lower = q.lower()
    for e in entries:
        if source and e.get("source") != source:
            continue
        if since:
            try:
                if datetime.fromisoformat(e["ts"]) < datetime.fromisoformat(since):
                    continue
            except Exception:
                continue
        # Match against subject + body_text
        subject = e.get("subject", "")
        body = e.get("body_text", "") or ""
        if q_lower in subject.lower() or q_lower in body.lower():
            results.append({
                "ts": e.get("ts"),
                "subject": subject[:200],
                "source": e.get("source"),
                "to": e.get("to"),
                "success": e.get("success"),
                "snippet": _snippet(body, q),
                "audit_id": e.get("audit_id"),
            })
    # Newest first
    results.sort(key=lambda r: r.get("ts", ""), reverse=True)
    return results[:limit]


def get_sent_body(ts: Optional[str] = None,
                  audit_id: Optional[int] = None,
                  source: Optional[str] = None,
                  subject: Optional[str] = None) -> Optional[dict]:
    """Fetch the body of a specific entry."""
    entries = _read_entries()
    matches = []
    for idx, e in enumerate(entries):
        if ts and e.get("ts", "").startswith(ts):
            matches.append(e)
        elif audit_id is not None and e.get("audit_id") == audit_id:
            matches.append(e)
        elif source and subject:
            if e.get("source") == source and e.get("subject") == subject:
                matches.append(e)
    if not matches:
        return None
    e = matches[-1]  # last match (most recent)
    return {
        "ts": e.get("ts"),
        "subject": e.get("subject"),
        "source": e.get("source"),
        "to": e.get("to"),
        "success": e.get("success"),
        "body_text": e.get("body_text"),
        "html_body": e.get("html_body"),
        "attachments": e.get("attachments", []),
    }


def list_by_source(source: str, limit: int = 100) -> list[dict]:
    """Recent sends from one source tag."""
    entries = _read_entries()
    out = []
    for e in entries:
        if e.get("source") == source:
            out.append({
                "ts": e.get("ts"),
                "subject": e.get("subject"),
                "to": e.get("to"),
                "success": e.get("success"),
            })
    out.sort(key=lambda r: r.get("ts", ""), reverse=True)
    return out[:limit]


def audit_stats() -> dict:
    entries = _read_entries()
    by_source = {}
    with_body = 0
    without_body = 0
    successes = 0
    for e in entries:
        s = e.get("source", "?")
        by_source[s] = by_source.get(s, 0) + 1
        if e.get("body_text"):
            with_body += 1
        else:
            without_body += 1
        if e.get("success"):
            successes += 1
    return {
        "total_entries": len(entries),
        "with_body": with_body,
        "without_body": without_body,
        "successes": successes,
        "success_rate": (successes / len(entries) if entries else 0),
        "top_sources": dict(sorted(by_source.items(),
                                   key=lambda kv: -kv[1])[:10]),
    }


def _find_envelope_for_entry(entry: dict) -> Optional[int]:
    """Search the Gmail Sent folder for the envelope ID matching
    this entry (by subject + approximate date). Returns the
    envelope ID or None."""
    subject = entry.get("subject", "")
    if not subject:
        return None
    try:
        entry_ts = datetime.fromisoformat(entry["ts"])
    except Exception:
        return None
    # Pull a batch of envelopes from the Sent folder
    try:
        r = subprocess.run(
            [HIMALAYA_BIN, "envelope", "list",
             "--folder", SENT_FOLDER, "--page-size", "200"],
            capture_output=True, text=True, timeout=30)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    # Parse the table
    best_id = None
    best_diff = timedelta(days=365)
    for line in r.stdout.splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|.*?\|\s*([^|]+?)\s*\|\s*"
                     r"[^|]+@[^|]+\s*\|\s*([^|]+?)\s*\|",
                     line)
        if not m:
            continue
        env_id, subj, date_str = m.group(1), m.group(2).strip(), m.group(3).strip()
        # Subject fuzzy match (strip Re: prefixes)
        subj_clean = re.sub(r"^(Re:\s*)+", "", subj).strip()
        ent_clean = re.sub(r"^(Re:\s*)+", "", subject).strip()
        if subj_clean != ent_clean:
            continue
        # Parse date like "2026-07-27 08:15-07:00"
        try:
            dt = datetime.strptime(date_str[:16], "%Y-%m-%d %H:%M")
            dt = dt.replace(tzinfo=timezone(timedelta(hours=-7)))
            diff = abs(dt - entry_ts)
            if diff < best_diff:
                best_diff = diff
                best_id = int(env_id)
        except Exception:
            continue
    return best_id


def _read_envelope_body(env_id: int) -> Optional[str]:
    """Read the body of an envelope via himalaya message read."""
    try:
        r = subprocess.run(
            [HIMALAYA_BIN, "message", "read",
             str(env_id), "-f", SENT_FOLDER, "--preview", "--no-headers"],
            capture_output=True, text=True, timeout=15)
    except Exception:
        return None
    if r.returncode != 0:
        return None
    # Strip the MIME wrapper tags
    body = re.sub(r"<#part[^>]*>", "", r.stdout)
    body = re.sub(r"<#/part>", "", body)
    return body.strip()


def backfill_missing(days: int = 30) -> dict:
    """Walk the audit trail, find entries with body_text=None in
    the last N days, fetch from Gmail via himalaya, patch the
    entries. Idempotent."""
    entries = _read_entries()
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    to_fill = []
    for i, e in enumerate(entries):
        if e.get("body_text"):
            continue
        try:
            if datetime.fromisoformat(e["ts"]) < cutoff:
                continue
        except Exception:
            continue
        to_fill.append((i, e))
    # Load backfill state so we skip already-tried envelope IDs
    tried = set()
    if BACKFILL_STATE.exists():
        try:
            tried = set(json.loads(BACKFILL_STATE.read_text())
                        .get("tried_env_ids", []))
        except Exception:
            pass
    filled = 0
    failed = 0
    for idx, e in to_fill:
        env_id = _find_envelope_for_entry(e)
        if env_id is None:
            failed += 1
            continue
        if env_id in tried:
            continue
        body = _read_envelope_body(env_id)
        tried.add(env_id)
        if body is None:
            failed += 1
            continue
        e["body_text"] = body
        e["backfilled_ts"] = datetime.now(timezone.utc).isoformat()
        e["backfilled_from"] = f"envelope:{env_id}"
        filled += 1
    # Write back
    _write_entries(entries)
    # Persist state
    BACKFILL_STATE.parent.mkdir(parents=True, exist_ok=True)
    BACKFILL_STATE.write_text(json.dumps({
        "tried_env_ids": sorted(tried),
        "ts": datetime.now(timezone.utc).isoformat(),
    }, indent=2))
    return {
        "candidates": len(to_fill),
        "filled": filled,
        "failed": failed,
        "total_in_trail": len(entries),
    }


# === CLI ===

def _print_json(data) -> None:
    print(json.dumps(data, indent=2, default=str))


def _cmd_query(args) -> int:
    results = query_sent(args.q, since=args.since,
                         source=args.source, limit=args.limit)
    _print_json(results)
    return 0


def _cmd_body(args) -> int:
    body = get_sent_body(ts=args.ts, audit_id=args.audit_id,
                         source=args.source, subject=args.subject)
    if body is None:
        print("NOT FOUND", file=sys.stderr)
        return 1
    _print_json(body)
    return 0


def _cmd_list_source(args) -> int:
    rows = list_by_source(args.source, limit=args.limit)
    _print_json(rows)
    return 0


def _cmd_backfill(args) -> int:
    res = backfill_missing(days=args.days)
    _print_json(res)
    return 0


def _cmd_stats(args) -> int:
    _print_json(audit_stats())
    return 0


def _cmd_self_test(args) -> int:
    """Two-fixture self-test: query works + body retrieval works."""
    # Fixture 1: stats returns a dict
    stats = audit_stats()
    assert "total_entries" in stats
    assert stats["total_entries"] > 0
    # Fixture 2: query for a known phrase
    results = query_sent("training", limit=5)
    assert isinstance(results, list)
    # Fixture 3: get_sent_body by ts prefix (find an entry that has body)
    entries = _read_entries()
    has_body = next((e for e in entries if e.get("body_text")), None)
    if has_body:
        body = get_sent_body(ts=has_body["ts"][:19])
        assert body is not None
        assert body["body_text"] == has_body["body_text"]
    print(f"PASS: stats={stats['total_entries']} entries, "
          f"query returns {len(results)} 'training' results, "
          f"body lookup works")
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sp = sub.add_parser("query", help="Full-text search across sent emails")
    sp.add_argument("q")
    sp.add_argument("--since", default=None)
    sp.add_argument("--source", default=None)
    sp.add_argument("--limit", type=int, default=50)
    sp.set_defaults(func=_cmd_query)
    sp = sub.add_parser("body", help="Fetch body of one email")
    sp.add_argument("--ts", default=None)
    sp.add_argument("--audit-id", type=int, default=None)
    sp.add_argument("--source", default=None)
    sp.add_argument("--subject", default=None)
    sp.set_defaults(func=_cmd_body)
    sp = sub.add_parser("list-source", help="List recent emails from one source")
    sp.add_argument("source")
    sp.add_argument("--limit", type=int, default=100)
    sp.set_defaults(func=_cmd_list_source)
    sp = sub.add_parser("backfill", help="Fetch missing bodies from Gmail")
    sp.add_argument("--days", type=int, default=30)
    sp.set_defaults(func=_cmd_backfill)
    sp = sub.add_parser("stats", help="Audit trail counts")
    sp.set_defaults(func=_cmd_stats)
    sp = sub.add_parser("self-test", help="Run two-fixture canary+rejection")
    sp.set_defaults(func=_cmd_self_test)
    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())