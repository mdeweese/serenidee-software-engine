---
name: presentation-pipeline
version: 1.0.0
description: The orchestrator for any presentation build. Defines the 3+1 delegation pattern (content → visual || interaction in parallel → QA verifier → Mel), the spec template, and how the QA gate prevents broken decks from reaching Mel. Use this when Lissa or any project requests a new presentation.
author: Hermes (operator)
created: 2026-07-01
tags: presentation, pipeline, orchestrator, 3-plus-1, delegation, spec-first
---

# presentation-pipeline

How every presentation is built. Same pattern, every time, no exceptions.

## Why this skill exists

On 2026-07-01, a 3D Crypto Counsel explainer shipped that "looked great" but had no click handlers, only opacity-fade animations, and was scroll-only. Lissa caught it: "graphics that don't do anything + scroll-only." The fix wasn't to write a better deck — it was to structurally prevent the failure. This skill is that structure.

Two parts load-bearing:
1. **Spec-first** — no build starts without Lissa-approved spec
2. **QA gate** — no deck reaches Mel without passing the 4-check standard (see `presentation-qa`)

## When to load

- Lissa asks for a new presentation (deck, explainer, moment piece, brand reveal, sales close).
- A project board card requests a presentation build.
- The intake-gate is the front door for "what is this?" — this skill is the back door for "how do we build it?"

## When NOT to load

- For non-presentation artifacts (forms, dashboards, emails, video). Wrong tool.
- For the QA itself — that's `presentation-qa`. This skill CALLS that skill as the gate.
- For self-rewrites of an existing presentation (use `presentation-self-improving-loop` instead).

## The 3+1 delegation pattern

Every presentation is built by exactly 4 specialist dispatches, in this order:

| Stage | Specialist | Parallel? | Output |
|-------|-----------|-----------|--------|
| 1 | **Content** (writes the narrative, act-by-act) | solo first | spec.md + content.md (word count ≥200 per act) |
| 2a | **Visual** (Three.js, scene, animations) | parallel with 2b | scene.ts/js + render verification |
| 2b | **Interaction** (handlers, mobile, accessibility) | parallel with 2a | handlers.ts/js + mobile checklist |
| 3 | **QA** (runs `presentation-qa` against the merged deck) | solo, after 2a+2b | qa-report.json — PASS = deliver, FAIL = quarantine |

**No merging without QA. No delivery without QA PASS.** This is the gate.

## Procedure (for the orchestrator: Hermes)

### Step 0 — Intake gate

If Lissa hasn't approved a spec yet, run the engine-intake-gate's Phase A (3+ substantive questions). For tiny tweaks, light touch (1-3 confirmations) is fine. The intake produces the spec.

### Step 1 — Pre-bundle context

Read once in the parent (Hermes), then dispatch a SINGLE .md reference to all 4 specialists containing:
- The full Lissa-approved spec
- Persona data (if applicable — see `~/.hermes/knowledge/personas.yaml` or the project's source-of-truth)
- The failed-deck example (if a rebuild — so they see what NOT to do)
- Path to the QA skill
- Their role-specific success criteria

This pre-bundle is the structural fix for subagent 1M-token re-reads (proven ~70% token savings from the 2026-07-01 content-pipeline subagent).

### Step 2 — Dispatch content specialist (solo)

Single subagent. Inputs: spec + persona data + pre-bundled reference. Output: `content.md` with word count per act. This blocks 2a/2b — no visuals or interactions can be designed before the content is real.

### Step 3 — Dispatch visual + interaction in parallel

Two subagents dispatched in the same call. Each gets the spec + content.md + their role-specific success criteria. They write to SEPARATE files (e.g. `scene.js` and `handlers.js`) so they don't conflict. The integration step merges them.

Visual specialist's success criteria (per QA check #2):
- Every Three.js mesh has a click handler, hover handler, raycaster, OR position/scale/color updates with state
- No opacity-only fades that don't reveal information
- Per-element evidence in the output

Interaction specialist's success criteria (per QA check #3):
- Every interactive element has a real handler that changes state (URL, DOM, scene)
- Mobile-verified at 390x844 (use `away-mode-mobile-checklist`)
- 44pt touch targets minimum

### Step 4 — Integration + QA

Hermes (parent) merges the 2 outputs into the final HTML. Then dispatches the QA subagent. The QA subagent:
- Loads the `presentation-qa` skill
- Runs `qa_check.py --deck <path> --out /tmp/qa-report.json`
- Returns PASS/FAIL with the JSON evidence

If PASS → deliver to Mel with both the deck link AND the qa-report.json (evidence is part of the deliverable).
If FAIL → quarantine. Don't deliver. Return to the appropriate specialist with the QA evidence. Re-build, re-QA.

### Step 5 — Delivery (card + email + watcher)

The card is NOT the delivery. The email is the delivery. A QA-passed
card that has been waiting for Lissa's sign-off is a structural defect,
not a state to "wait for someone to act on." The 2026-07-08 walk-through
caught a 7-day-stale Crypto Counsel 3D explainer card: QA passed
2026-07-01, email drafted, email never sent, the "READY FOR REVIEW"
status sat for a week because no one remembered to actually run the
email-send.

**Step 5 has three sub-steps. The card AND the email AND the watcher:**

**(a) Update the Agent HQ card.** Move to `in_progress`, status
"QA PASS · Deployed <time> PT · Live at <URL>".

**(b) Email Mel** with the deck link, the QA report, and a 1-paragraph
summary of what's interactive. Use the
`operations/email-sender-walk-pattern` skill (3 elements: tappable
link + audio + gate-count footer). The card alone is not the
deliverable — a non-tech founder cannot tap a kanban card from her
phone in Comet; the email IS the surface she reviews from.

**(c) Wire the auto-deliver-watcher.** A cron'd script (every 30 min)
that scans kanban.json for cards in active columns with
`status` matching `/QA (pass|passed)/i AND /READY FOR REVIEW/i`,
auto-sends the WALK email for any match, and marks the card with
`auto_delivered_at` to prevent duplicate sends. Worked example at
`~/.hermes/scripts/auto-deliver-watcher.py`. Without this watcher,
a QA-passed card can sit indefinitely if the human who was going
to send the email gets distracted, leaves, or forgets.

## Spec template

Lissa's spec structure (see `references/spec-template.md` for full):

```
TITLE: [name]
AUDIENCE: [who, what they care about, why now]
GOAL: [what Mel wants the audience to do/feel/know after]
ACTS:
  Act 1 "The Noise" — [narrative in 1-2 sentences]
    Content: [what's said, word count target]
    Visual: [what's seen, what serves the content]
    Interaction: [what the viewer does]
  Act 2 "..." — [...]
  Act 3 "..." — [...]
  Act 4 "..." — [...]
MOBILE: [iPhone 12 first, desktop second]
BRAND: [colors, fonts, voice — link to brand kit]
```

Every act has Content + Visual + Interaction. If any is missing, the spec is incomplete.

## Anti-patterns (don't do these)

- "Just write the deck" — no spec, no build.
- "We'll fix the visuals later" — fail the spec, don't ship.
- "Visual specialist writes handlers" — out of role; let interaction specialist own it.
- "Skip QA, the visual looks fine" — gate is structural, not optional.
- "Mel said it was OK" — past her, future her will see the QA. Use the gate.
- One specialist does everything — defeats the parallel + specialization.

## Pitfalls

1. **Don't dispatch visuals before content is real.** Empty visuals on placeholder text = wasted work.
2. **The visual and interaction specialists may conflict on file structure.** Pre-define the file split in the dispatch (visual writes `scene.js`, interaction writes `handlers.js`, parent merges).
3. **The QA subagent must use the venv python.** libnspr4 lives in `[PATH] (per MEMORY). The QA skill SKILL.md documents this.
4. **Mobile check is a hard requirement, not nice-to-have.** Lissa reviews every deck on her phone.
5. **The failed-deck example is the teaching tool.** When dispatching, include the failed deck's path so the specialists see what NOT to do. Reading the failure is part of the brief.
6. **The 4-check standard is the gate, not a suggestion.** No "we can fix that in QA" — the QA catches what's there, not what should be there.

## Related skills

- `presentation-qa` — the gate this pipeline calls
- `engine-intake-gate` — Phase A produces the spec this pipeline consumes
- `presentation-self-improving-loop` — higher-level reflection on what keeps going wrong
- `specialist-coordination` — the broader 3+1 / orchestrator + specialists pattern
- `away-mode-mobile-checklist` — check #4 of the QA standard

## First use case

Rebuild of the Crypto Counsel 3D explainer (2026-07-01), per the spec Lissa approved. The 3+1 pattern was applied to this build as the canonical first use. See `references/3-plus-1-delegation.md` for the worked example.
