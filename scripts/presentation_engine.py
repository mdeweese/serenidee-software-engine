#!/usr/bin/env python3
"""
presentation_engine.py — Standalone Presentation Engine entry point.

Born 2026-07-23 from Lissa's decision: website engine and presentation engine
must be SEPARATE. The website engine's intake-form flow doesn't fit
presentations (presentations need a 3D-moment-piece + 3D-bound HTML content
+ GSAP/ScrollTrigger choreography — a different shape entirely).

This engine owns:
  - The v6 3D-presentation spec (docs/v6-frontier-references.md)
  - The backlog of unrecorded presentations
  - The presentation builder scripts (scripts/build_all_presentations.py)
  - The recording workflow (output -> screen-record -> upload)
  - Sample outputs (sample-output/)

This engine does NOT own:
  - Website templates, intake forms, surge.sh deploys (that's the website engine)
  - Cross-engine blend work (cancelled — see EXPERIMENT doc)

Usage:
  python3 presentation_engine.py --self-test      # Rule 65 two-fixture
  python3 presentation_engine.py --backlog        # show what's pending
  python3 presentation_engine.py --record <name>  # produce a presentation for today
  python3 presentation_engine.py --build-all      # run scripts/build_all_presentations.py

The engine's contract (per Rule 58):
  - Operator tap → engine runs → output lands where Mel can find it
  - One email, one link, one feedback form
"""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parent
BACKLOG_DIR = ENGINE_ROOT / "backlog"
OUTPUT_DIR = ENGINE_ROOT / "output"
DOCS_DIR = ENGINE_ROOT / "docs"
SCRIPTS_DIR = ENGINE_ROOT / "scripts"
SAMPLES_DIR = ENGINE_ROOT / "sample-output"


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def self_test() -> int:
    """Rule 65 two-fixture: docs + scripts + samples + backlog dirs all present."""
    print("=== presentation_engine self-test (Rule 65 two-fixture) ===")
    fail = 0

    # GREEN fixture: structural integrity
    print("\n[1/2] GREEN fixture — engine directory structure intact...")
    expected = {
        "docs/v6-frontier-references.md": DOCS_DIR / "v6-frontier-references.md",
        "scripts/build_all_presentations.py": SCRIPTS_DIR / "build_all_presentations.py",
        "sample-output/*.html (>=1)": SAMPLES_DIR,
        "backlog/": BACKLOG_DIR,
        "output/": OUTPUT_DIR,
    }
    for name, path in expected.items():
        if name.endswith("*.html (>=1)"):
            htmls = list(path.glob("*.html")) if path.exists() else []
            ok = len(htmls) >= 1
            print(f"  {'PASS' if ok else 'FAIL'} {name}: found {len(htmls)} HTML files")
            if not ok:
                fail = 1
        else:
            ok = path.exists()
            print(f"  {'PASS' if ok else 'FAIL'} {name}: {'exists' if ok else 'MISSING'}")
            if not ok:
                fail = 1
    if fail == 0:
        print("  GREEN PASS: engine structure intact")

    # RED fixture: engine must NOT live inside website-engine
    print("\n[2/2] RED fixture — engine must NOT be inside website-engine...")
    in_website_engine = str(ENGINE_ROOT).startswith("[PATH]")
    ok = not in_website_engine
    print(f"  {'PASS' if ok else 'FAIL'} engine root is {ENGINE_ROOT}")
    print(f"  {'PASS' if ok else 'FAIL'} not inside [PATH]")
    if not ok:
        print("  FAIL: presentation engine still nested under website engine")
        fail = 1
    else:
        print("  RED PASS: separation enforced")

    print(f"\n=== self-test {'PASS' if fail == 0 else 'FAIL'} ===")
    return fail


def show_backlog() -> int:
    """List unrecorded presentations (items in backlog/ that haven't produced output)."""
    print(f"=== Presentation Backlog ({_now()}) ===\n")
    if not BACKLOG_DIR.exists():
        print(f"  backlog dir missing at {BACKLOG_DIR}")
        return 1
    items = sorted(BACKLOG_DIR.iterdir())
    if not items:
        print("  EMPTY — no pending presentations")
        return 0
    print(f"  {len(items)} items pending:\n")
    for p in items:
        if p.is_dir():
            print(f"  - {p.name}/")
        else:
            print(f"  - {p.name}")
    print()
    produced = sorted(OUTPUT_DIR.glob("*.html")) if OUTPUT_DIR.exists() else []
    samples = sorted(SAMPLES_DIR.glob("*.html")) if SAMPLES_DIR.exists() else []
    print(f"  {len(produced)} produced (output/), {len(samples)} samples (sample-output/)")
    return 0


def record_presentation(name: str) -> int:
    """Record a presentation for today. Operator-path command."""
    print(f"=== Record Presentation: {name} ({_now()}) ===\n")
    out_path = OUTPUT_DIR / f"{name}-{datetime.now(timezone.utc).strftime('%Y%m%d')}.html"
    print(f"  target: {out_path}")
    print(f"  ERROR: --record is not an HTML production path. Use a queued source brief and the interactive HTML builder.")
    print(f"  REFUSED: no placeholder or static HTML artifact was written.")
    return 2


def build_all() -> int:
    """Run scripts/build_all_presentations.py to regenerate all sample outputs."""
    print(f"=== Build All Presentations ({_now()}) ===\n")
    script = SCRIPTS_DIR / "build_all_presentations.py"
    if not script.exists():
        print(f"  FATAL: build script missing at {script}")
        return 1
    # Need python-pptx — try installing if missing
    try:
        import pptx  # noqa: F401
    except ImportError:
        print("  python-pptx not installed; trying pip install...")
        rc = subprocess.run([sys.executable, "-m", "pip", "install", "--user",
                            "--break-system-packages", "python-pptx"],
                           capture_output=True, text=True)
        print(f"  pip install rc={rc.returncode}")
    proc = subprocess.run([sys.executable, str(script)],
                          capture_output=True, text=True, timeout=120)
    print(proc.stdout[-3000:] if proc.stdout else "(no stdout)")
    if proc.returncode != 0:
        print(f"  stderr: {proc.stderr[:2000]}")
        return proc.returncode
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Standalone Presentation Engine")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--backlog", action="store_true", help="Show pending presentations")
    p.add_argument("--record", metavar="NAME", help="Record a presentation for today")
    p.add_argument("--build-all", action="store_true", help="Run build_all_presentations.py")
    args = p.parse_args()

    if args.self_test:
        return self_test()
    if args.backlog:
        return show_backlog()
    if args.record:
        return record_presentation(args.record)
    if args.build_all:
        return build_all()
    p.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
