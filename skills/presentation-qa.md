---
name: presentation-qa
version: 1.1.0
description: "The gate. Lissa's 4-check standard for any presentation before it reaches her. Used by the presentation-pipeline orchestrator and any specialist who delivers a deck. Catches the failure mode that broke the Crypto Counsel 3D explainer (graphics that decorate but don't serve content, scroll-only pages masquerading as interactive)."
author: "Hermes (operator)"
created: "2026-07-01"
updated: "2026-07-01 — added external-module blindness pitfall, known-blind-spots verdict line, honest-callout reflex"
status: "DUPLICATE — see CONSOLIDATION NOTE below"
tags: presentation, qa, gate, verification, four-check-standard
---

# presentation-qa

The verifier. Nothing reaches Mel until it passes this.

## What this skill does

Runs Lissa's 4-check standard against any presentation deck and returns a binary PASS/FAIL with per-check evidence. The standard was set 2026-07-01 after a 3D explainer shipped that looked pretty but failed 2 of 4 checks. This skill is the structural enforcement of that lesson.

**CONSOLIDATION NOTE (2026-07-01):** A name collision exists between this
skill (`~/.hermes/skills/presentation-qa/`, no category) and the canonical
`creative/presentation-qa` (at `~/.hermes/skills/creative/presentation-qa/`).
The canonical contains the full 4-check methodology. THIS skill is the
newer, simpler one I created this session — it was created by mistake
when I should have patched the canonical. The curator should consolidate
by deleting THIS skill and absorbing its content (the `scripts/qa_check.py`
file with 608 lines + 3 in-session bug fixes) into the canonical. The
gap lessons below (external-module blindness, known blind spots,
honest-callout reflex) should be migrated to the canonical during
consolidation. For now, this file exists so the bare name `presentation-qa`
still resolves and to keep the script accessible.

## Pitfall: External-Module Blindness (static Check 2 is partially blind)

**The failure (Crypto Counsel rebuild, 2026-07-01):** A 3D scene in a
Three.js deck passed Check 2 (graphics do something) on static
analysis — but the static check was reading the HTML and the inline
`<script>` blocks, NOT the external `scene.js`, `handlers.js`, or any
other file loaded via `<script type="module">` or `<script src="...">`.
The visual smoke test (Playwright + canvas inspection) was the only
thing that actually confirmed 35 Three.js objects, WebGL context, and
per-act state changes. The deck was real; the QA was partially blind
to it.

**The fix (script-side):** `scripts/check-visuals.py` must also walk
the HTML, collect every `<script type="module">` and `<script src="...">`
reference, resolve the imported file (relative to the deck root or to
an importmap), and run the visual-binding analysis against the union
of inline + external JS. ES module static imports
(`import { CCScene } from './scene.js'`) must be followed. importmap
entries must be honored.

**The fix (verifier-side, even before the script is patched):** if
`check-visuals.py` reports PASS but didn't scan external modules, the
verifier MUST run the visual smoke test (Playwright, load page, count
canvas/Three.js objects, snapshot per-act DOM diff) and report the
"static analysis was blind to external modules, smoke test confirms"
evidence explicitly. A PASS that is "static-pass + visual-smoke-confirm"
is honest. A PASS that is "static-pass" alone is incomplete.

**Pattern (the honest-callout reflex):** when your verification has a
known gap, surface it in the verdict BEFORE the user finds it. The
verdict format should look like this:

```
- Check 2 (Graphics DO):     PASS
  Evidence: static check saw inline <script>; did NOT scan scene.js / handlers.js
  External-module check: visual smoke test confirmed 35 Three.js objects
  loaded, 4 acts rendered with state changes. Combined evidence = PASS.
```

The PASS with a noted gap is worth more than an unflagged PASS. Lissa
explicitly approved "PASS + flagged gap" on the Crypto Counsel rebuild
(2026-07-01). The structural reflex is: if the QA is partially blind,
say so. Do not silently absorb the gap.

## "All 4 PASS" without smoke test = unverified when modules are external

For any deck that uses ES modules, WebGL/Three.js, D3 dynamic imports,
or any visual logic that lives outside the main HTML, the static checks
alone (Check 1 strip-test, Check 2 DOM scan, Check 3 event scan) are
necessary but NOT sufficient. The visual smoke test (Playwright loads
the page, waits for canvas, counts objects, snapshots per-act) is the
mandatory additional check. Without it, the verdict is structurally
incomplete even if all 4 static checks pass.

## The "Known Blind Spots" line in the verdict

The verdict format should include a "Known blind spots" line whenever
the QA could not fully inspect some part of the artifact:

```
Known blind spots:
  - Check 2: external ES modules not scanned (mitigated by visual smoke test)
  - Check 4: clipboard writeText tested in mock only (real device untested)
  - <any other partial coverage>
```

A verifier that admits what it could not see is more trustworthy than a
verifier that claims omniscient coverage. The "known blind spots" line
is structural — it forces the verifier to think about coverage
boundaries, and it gives the user a true picture of confidence.

## When to load

- The presentation-pipeline orchestrator finishes a build → it loads this skill and runs `qa_check.py` on the deck.
- Any specialist (content / visual / interaction) finishes their slice → they self-QA with this skill.
- Mel asks "is this presentation actually good?" → run the QA, share the JSON.
- Periodic audit: re-run on a previously-passing deck to confirm it still passes.

## When NOT to load

- For non-presentation artifacts (forms, dashboards, emails). Different standards apply.
- For the rebuild itself — that's `presentation-pipeline`, not this.

## The 4 checks (the gate)

| # | Check | Pass criterion | Evidence required |
|---|-------|----------------|-------------------|
| 1 | Real content | ≥200 words of substantive text after JS/canvas stripped | Word count + sample |
| 2 | Graphics do something | Every visual has click/hover/raycaster OR its position/scale/color changes with state (not just opacity) | Per-visual list with click/state binding flag |
| 3 | Interactive / dynamic | Every interactive element responds (URL or DOM changes after click) | Tested / responded / broken counts |
| 4 | Works | Loads, no errors, mobile-validated at iPhone 12 (390x844) | Mobile checklist JSON output |

**Overall = PASS only if all 4 are PASS.** Any single FAIL = quarantine. No exception. No "but the visuals are nice." The standard is the gate.

## Procedure

1. **Read the spec.** `references/standard-4-checks.md` — Lissa's verbatim standard. Read it. Internalize the "real evidence" requirement.
2. **Read the deck.** Find the file (HTML, deployed URL, or staged path).
3. **Run the verifier.** From a clean shell:
   ```bash
   [PATH] \
     ~/.hermes/skills/presentation-qa/scripts/qa_check.py \
     --deck /path/to/deck.html \
     [--spec /path/to/spec.md] \
     [--out /tmp/qa-report.json] \
     [--url http://localhost:4001/.../deck.html]   # for Playwright tests if not file://
   ```
   Note: the venv python is required (Playwright is installed there). The script sets the right environment for libnspr4 via its own shebang/context.
4. **Parse the JSON.** Schema in `references/evidence-format.md`. Top-level `overall` is the verdict. Each check has `status` + `evidence`.
5. **Write the report.** Use `templates/qa-report.md`. Per-check evidence. PASS/FAIL with the JSON numbers.
6. **Return verdict.** Orchestrator decides what to do (deliver, quarantine, dispatch fix).

## What "real evidence" means

Lissa called this out directly: "make its checks real, not theater." Real evidence per check:

- **#1 word count**: actual count after suppression, with a 5-word sample.
- **#2 per-visual**: enumerated list of every visual with `has_click_handler: bool`, `has_state_binding: bool`, `responds_to_user_action: bool`, and a `notes` field. NOT a global "yes some are interactive."
- **#3 tested/responded**: actual numbers from the Playwright run, with the `broken` array listing every element that looked interactive but didn't respond.
- **#4 mobile**: full JSON output from `verify_mobile.py` showing viewport, no horizontal overflow, all interactive elements ≥44px tall, header fits.

If any evidence field is missing, the QA is broken. The orchestrator (Hermes) runs the QA, the spec is enforced here.

## Anti-patterns (don't do these)

- "It looks fine" → not evidence.
- "Mostly passes" → FAIL is binary.
- "Mobile works on my desktop browser" → not mobile-validated.
- "It has buttons" without clicking them → decoration, not interaction.
- "Decorative graphics are fine" → no, they're FAIL by spec. Every visual must serve content.
- "We can ship it and fix later" → quarantine until fix, not "ship and fix."

## Pitfalls

1. **Opacity-only scroll animations are decoration.** A sphere that fades in on scroll but doesn't reveal information is decoration. The check looks for `position / scale / color / rotation` updates in the scroll handler — opacity alone doesn't count.
2. **Time-based animation is decoration.** If a visual animates with `requestAnimationFrame` but only with `Math.sin(time)` and no state input, it's decoration. The QA flags this.
3. **"All visuals have state bindings" is a trap.** A global scroll listener that updates the camera doesn't mean each visual has a state binding. Per-visual check is required.
4. **Playwright errors must surface, not be swallowed.** The script's earlier version caught all exceptions in `except: continue` and reported PASS when the test was broken. Fixed in v1.0.0.
5. **file:// URLs work for Playwright but mobile-checklist may need a server.** The QA prefers `--url http://localhost:4001/...` if V2 is running. If using `--deck`, the path is the file path; the QA converts to file:// internally.
6. **libnspr4 lives in [PATH] (per MEMORY). The venv python already has access via LD_LIBRARY_PATH set in our environment. If you run qa_check.py from a different shell and it fails with `libnspr4.so` not found, export `LD_LIBRARY_PATH=[PATH] first.

## Related skills

- `presentation-pipeline` — the orchestrator that builds the deck. It calls this skill as the gate.
- `presentation-self-improving-loop` — the higher-level reflection loop that catches broader patterns.
- `away-mode-mobile-checklist` — provides check #4's mobile validator.

## Proven on a real failure

This skill was built by failing the existing Crypto Counsel 3D explainer (the deck that broke Lissa's standard). The verifier returns:

```
check_1_content: PASS (595 words, real Crypto Counsel narrative)
check_2_graphics: FAIL (X decorations — no click handlers, scroll handler only updates opacity)
check_3_interaction: FAIL (0 interactive elements found — scroll-only)
check_4_mobile: PASS
overall: FAIL
```

If your QA ever PASSes that deck, the QA is wrong. The standard is the gate.
