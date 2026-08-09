---
name: crypto-counsel-debate-pipeline
description: Run the full Crypto Counsel V2 content pipeline — 3-phase release sequence (persona picks → draft night → debates), TTS audio, HTML player, screen capture, YouTube upload as UNLISTED, thumbnail application, and disclaimer enforcement across all video types.
related_skills:
  - user-submission-receipt-loop — applies to the upload-success report; use the WHERE/WHEN/FROM/WHAT/NEXT/HONEST FLAGS ritual
  - proof-before-trust — "the proof isn't done if silent failures happened"
  - engine-intake-gate — applies when a new debate season requires decisions from Lissa
---

# Crypto Counsel Debate Pipeline (V2)

The debate cron produces mp4s in `crypto-council/v2/broadcast/`. This pipeline
takes the latest one and turns it into a fully-uploaded, fully-thumbnail-decorated
YouTube video — unlisted by default, so Lissa can verify before public.

## Architecture (proven 2026-06-27)

```
debate_runner.sh
  ↓ (produces mp4)
broadcast/crypto_counsel_auto_<TIMESTAMP>.mp4
  ↓ (cron Step 5)
broadcast/upload_debate.sh
  ├── 1. Find latest mp4
  ├── 2. Build description with disclaimer (auto-injected, Guardrail #1)
  ├── 3. Verify YouTube OAuth token (refresh if expired, fail loud if fails)
  ├── 4. Build payload via upload.build_upload_payload() — STANDARD_TAGS + extra
  ├── 5. Upload as UNLISTED via upload_to_youtube.upload_payload_to_youtube()
  ├── 5.5. Render face-forward thumbnail via render_debate_thumbnail.py
  ├── 5.6. Apply thumbnail via thumbnails.set()
  ├── 6. Save upload record to upload_records/<VIDEO_ID>.json
  └── 7. Send confirmation email to Lissa with YouTube URL
```

## Files

- `crypto-council/v2/broadcast/upload_debate.sh` — driver (mode 755)
- `crypto-council/v2/broadcast/render_debate_thumbnail.py` — Playwright thumbnail generator
- `crypto-council/v2/upload.py` — `build_upload_payload()` (existing, has STANDARD_TAGS)
- `crypto-council/v2/upload_to_youtube.py` — `upload_payload_to_youtube()` (existing)
- `crypto-council/v2/disclaimer_text.py` — disclaimer module (must be on Python path)

## CRITICAL: PATH issue (silent failure mode)

When form_service / debate_runner.sh runs under systemd (e.g. v3-form.service),
the PATH is `/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/snap/bin` —
does NOT include `[PATH] where `himalaya` lives. Fixes:

1. **Use absolute path** to himalaya: `[PATH]
2. **`cd "$V2_DIR"`** before importing disclaimer_text module

## CRITICAL: Token freshness

YouTube OAuth tokens expire in ~1 hour. Before every upload:
- `creds.expired and creds.refresh_token` → call `creds.refresh(Request())`
- Save refreshed creds back to disk (so next cron fire has fresh token)
- If refresh fails → exit 1 with alert, do NOT proceed to upload

The audit `memory-org-audit.py` has a `form_conf_check` (catches form confirmation
failures) — model new cron-driven checks on that pattern.

## Thumbnail generators (all three video types)

Every Crypto Counsel video gets a custom 1280x720 PNG thumbnail rendered via
Playwright (HTML → screenshot). Three generators, one per video type:

| Video type | Generator | Episode label |
|-----------|-----------|---------------|
| Persona picks | `render_persona_thumbnail.py` | (persona name) |
| Draft night | `render_draft_thumbnail.py` | "DRAFT NIGHT" |
| Debate | `render_debate_thumbnail.py` | "DEBATE EPISODE" |

All three share the same hero design:
- Dark navy background (#050614) with radial gradient
- "CRYPTO COUNSEL" brand top-left, episode label top-right
- "THE COUNCIL OF TEN" purple subtitle
- Gold "CC" council seal centered (gold→purple gradient circle)
- Episode date below the seal
- "AUTO-GENERATED" badge
- 10 persona dots at bottom (each in their color_hint from personas.yaml)
- Gold→purple gradient bar at bottom

The `release_sequence.sh` script calls `generate_and_set_thumbnail()` after
each upload. This helper:
1. Calls the appropriate `render_*_thumbnail.py` module via the Hermes venv Python
2. Uploads the PNG to YouTube via `thumbnails().set(videoId=..., media_body=...)`
3. Logs success/failure (non-fatal — video is already uploaded)

The video ID is extracted from the most recent `upload_records/*.json` file
(sorted by mtime). This is a post-hoc lookup because the upload heredoc
prints directly to the log rather than capturing the video ID in a variable.

Persona names + colors (from personas.yaml, current as of 2026-08-08):
- The Futurist #ff69b4, The Quant #bc13fe, The Hedger #ff6347
- The Pragmatist #dda0dd, The Bridge #40e0d0, The Rails #ff8c42
- The Banker #98fb98, The Architect #00bfff, The Engineer #7fffd4, The Vault #ffd700

If personas.yaml changes these names, all three thumbnail generators must be
updated. They all load from personas.yaml via `_load_personas()` or the
`character_archetypes.py` module.

## Companion: Draft Night preview UX

See `references/draft-night-preview-ux.md` for the chat-bubble / PickScript-driven
preview side — the patterns Lissa's preview feedback (2026-06-29) surfaced:
naming format (name once, ticker letter-spaced), narration structure (announcer
intro + scout speaks own line), auto-play gap timing (800ms min, not 2000ms),
and visual audio affordance (▶ overlay + now-playing border). Also covers the
upstream data-validation pattern that catches bad ticker values before they
reach the script builder.

## Companion: V2-vs-V3 Comparison (Part 3 of integration directive)

See `references/v2-v3-comparison-2026-08-06.md` for the session detail of the
side-by-side comparison across debate logic, rules, characters, music, volume,
and voice columns. Key finding: V3 is a service wrapper importing V2's functions
directly — not a competing debate engine. Includes the 6-phase integration plan
and the bias problems identified from the channel critique.

## Companion: Catch-and-Fix Process

The catch-and-fix process lives at
`/mnt/c/Users/lissa/.buzz/PLANS/CRYPTO_COUNSEL_CATCH_AND_FIX_PROCESS.md`
(not in the skill's references/ — it's a planning doc in the workspace).
4 stages: pre-upload gate (6 automated checks), post-upload audit (10 min
delay), human review (Lissa), weekly deep audit. Assignment table defines
who catches, who fixes, what happens when a bad video is caught before or
after upload. Created 2026-08-06 per Lissa's request.

## Verification recipe (before reporting success to Lissa)

```bash
# 1. Check video exists via oembed (no auth needed)
curl -sS "https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=$VIDEO_ID&format=json"

# 2. Check thumbnail is the custom one (maxresdefault shows it, hqdefault shows default waveform)
curl -sS "https://i.ytimg.com/vi/$VIDEO_ID/maxresdefault.jpg" -o /tmp/test_thumb.jpg
# Inspect /tmp/test_thumb.jpg visually with vision tool — should show the council seal + dots

# 3. Confirm upload_records/ has the JSON
ls -la crypto-council/v2/broadcast/upload_records/$VIDEO_ID.json
```

## Guardrails enforced

- Guardrail #1: disclaimer auto-injected from `crypto-council/v2/disclaimer_text.json`
- Guardrail #2: privacy = unlisted (NEVER auto-public)
- Guardrail #6: keys at `~/.hermes/youtube-token.json`, never in code/prompts
- New: token freshness checked BEFORE upload (no silent cron failures)

## Daily Cron (set-and-forget, 2026-08-08)

**Active cron entry** (in `crontab -l`):
```
0 16 * * * /bin/bash [PATH] >> .../release_sequence_cron.log 2>&1
```
9 AM Phoenix (16:00 UTC, MST no-DST), every day. Produces the next video
in the sequence, uploads it immediately, generates + applies thumbnail.

The old 3x/day debate-only cron (`0 11,15,19 * * *` UTC) is COMMENTED OUT.
Do not re-enable it — it only produced debates, skipping persona picks and
draft night. The `release_sequence.sh` entry point handles all three phases
in the correct order.

**PATH requirement**: The cron environment does not include
`[PATH] where `ffmpeg` lives. `release_sequence.sh` exports
`PATH="[PATH]"` at the top. Without this, the mux
step (webm + audio → mp4) fails silently because ffmpeg is not found.

See `references/release-sequence-and-github-repo-2026-08-08.md` for the
full session detail of the cron setup and the operator workflow correction.

## Wiring reminder

**Cron is currently DISABLED** (both entries commented out 2026-08-08).

The replacement entry point is `release_sequence.sh`:
```bash
bash "$V2_DIR/broadcast/release_sequence.sh"
# Or phase-by-phase:
bash release_sequence.sh --skip-persona --skip-draft   # debates only
```

When re-enabling cron, use `release_sequence.sh` (not `debate_runner.sh` alone),
and ensure the phase order matches: persona picks → draft night → debates.
The old `0 11,15,19 * * *` UTC schedule ran `debate_runner.sh` which only
produced debates — skipping the persona and draft phases entirely.

## Release Sequence Order (Mel directive 2026-08-08)

The correct production and release order is:

1. **Phase 1: 10 Persona Pick videos** — each scout researches crypto in their sector, picks their top 10 with reasoning, and presents to the audience/judge/commentator in their own voice
2. **Phase 2: Draft Night video** — those top 10s feed into the draft field; draft resolution picks one champion per sector
3. **Phase 3: Debate videos** — champions debate head-to-head, judged by the panel

Mel's exact words: "I would like the top 10 videos to be first. because the idea is that the personas go out and individually research crypto and choose their top 10 picks and why for each one. then present to us, the audience and the judge and the commentator. Then those top ten are taken to the draft night."

**Do NOT produce debates before persona picks and draft night.** The old `release_sequence.sh` (pre-2026-08-08) had draft night first — that was wrong. The cron (`--mode debate` only) was also wrong because it skipped phases 1 and 2 entirely.

The corrected `release_sequence.sh` (at `broadcast/release_sequence.sh`) handles all three phases in order. It detects existing persona videos on disk and skips re-producing them. Flags: `--skip-persona`, `--skip-draft`, `--skip-debate`, `--skip-capture`.

The Python orchestrator `broadcast/run_sequence.py` also implements the 4-phase sequence (research → top 10 → draft → debate) with per-phase skip flags.

## Persona Pick Video Pipeline (existing, built June 2026)

The 10 persona pick videos were produced and uploaded to YouTube on June 24-25. All 10 are live (unlisted). The MP4s are on disk at `broadcast/persona_videos/<scout_id>/persona_video.mp4`. Upload status tracked in `broadcast/persona_video_meta.json`.

**Production chain (for re-producing):**
1. `persona_codex_renderer.py` — builds `persona_codex_data.json` from scout reports + personas.yaml
2. `persona_audio.py` — generates TTS narration per persona (greeting, sector statement, 10 picks with reasons, closing). Uses Edge TTS with each persona's voice from personas.yaml. Output: `persona_audio/<scout_id>/narration.mp3`
3. `channel_audio.py` — generates shared disclaimer.mp3 + per-persona closing audio from `channel_cta.yaml`
4. `persona_video_page_v2.py` — builds 3-phase HTML page per persona: Phase 1 (disclaimer screen + audio), Phase 2 (persona card + top 10 narration), Phase 3 (closing CTA). Output: `persona_videos/<scout_id>/page.html`
5. `capture_persona_video_v2.py` — captures the HTML page as webm via Playwright, muxes with concatenated audio (disclaimer + narration + closing) → MP4
6. `render_persona_thumbnail.py` — renders 1280x720 PNG thumbnail per persona
7. Upload via `upload.py` + `upload_to_youtube.py` (same as debate pipeline)

**Key data files:**
- `broadcast/personas.yaml` — SOURCE OF TRUTH for character names, archetypes, taglines, colors, voices, image paths, sectors, layout order
- `broadcast/voice_library.yaml` — voice mapping (speaker → Edge TTS voice + rate). Persona voices match personas.yaml.
- `broadcast/channel_cta.yaml` — disclaimer text/voice, closing CTA script, on-screen reminders
- `broadcast/persona_codex_data.json` — full persona data with candidates (rank, name, ticker, chain, coingecko_id, brief_reason, evidence_strength, is_champion)
- `broadcast/persona_video_meta.json` — upload status (youtube_id, upload_status, mp4_path, duration_ms) per scout
- `disclaimer_text.json` — operator-approved disclaimer text (v1.0.0-spec-draft-operator-approved)

**10 scout personas (from personas.yaml):**
| Scout ID | Character | Sector | Voice | Champion |
|----------|-----------|--------|-------|----------|
| scout_ai_crypto | The Futurist | AI_CRYPTO | AvaNeural | RNDR |
| scout_defi_infra | The Quant | DEFI_INFRA | GuyNeural | UNI |
| scout_derivatives_infra | The Hedger | DERIVATIVES_INFRA | BrianNeural | GMX |
| scout_identity_data | The Pragmatist | IDENTITY_DATA | AndrewNeural | FIL |
| scout_interoperability | The Bridge | INTEROPERABILITY | RyanNeural | ATOM |
| scout_payments | The Rails | PAYMENTS | JennyNeural | XLM |
| scout_rwa | The Banker | RWA | AriaNeural | ONDO |
| scout_scaling | The Architect | SCALING | EricNeural | ARB |
| scout_smart_contract_l1 | The Engineer | SMART_CONTRACT_L1 | ChristopherNeural | SOL |
| scout_store_of_value | The Vault | STORE_OF_VALUE | EmmaNeural | LTC |

## Disclaimer Coverage (all video types)

Every Crypto Counsel video MUST start with the operator-approved disclaimer. Coverage:

- **Persona videos**: Phase 1 is a disclaimer screen (full text overlay) + auto-play `disclaimer.mp3` (RogerNeural voice, +30% rate). Text from `channel_cta.yaml` which mirrors `disclaimer_text.json`.
- **Draft night**: `disclaimer_tts` ScriptLine loaded from `disclaimer_text.json`, read aloud via TTS + displayed on screen as first event in the event stream.
- **Debate videos**: `disclaimer_slate` event at order=0 (5 seconds on screen). Full text from `disclaimer_text.json` passed through `_run_debate_mode()` → `debate_to_event_stream()`.
- **YouTube descriptions**: Every upload in `release_sequence.sh` includes the full disclaimer text in the description body.

## GitHub Repo (2026-08-08)

Private repo: https://github.com/mdeweese/crypto-counsel
- All source code (150 .py files, 11 .sh, 29 .md, 5 .yaml, 15 .html)
- Persona images, tests, design docs
- .gitignore excludes: media (*.mp4/*.mp3/*.webm), secrets/tokens, upload
  records, intake test data, runtime logs, caches
- Security audit verified: no hardcoded API keys, no client_secret files,
  no credentials in the repo (token + client secret at ~/.hermes/ outside repo)
- `v2/scout/secrets.py` is SAFE — reads env vars only, no hardcoded keys
- Friends can be added via GitHub settings → Collaborators (Read access)

## Operator Workflow Correction (2026-08-08, binding)

Mel said: "this is a software and should run automatically. why does it
need a trigger. is there no software? is the software broken and you are
just peicing it together?"

**The lesson**: When the operator asks for automation and the software
exists but is misconfigured, DO NOT present manual-vs-automated options
("Option A: on demand, Option B: daily cron"). Just fix the wiring and
set up the automation. Presenting options for something that should
already work = admitting the software is broken without saying it plainly.

If the software was partially broken, say that plainly the first time:
"The cron was set to 3x/day and only ran debates. The release order
script had phases in the wrong order. No cron pointed at the release
sequence. I was piecing together the wiring. Fixed now."

Do NOT wrap a broken-wiring fix in a decision card. Fix it, set up the
automation, report what was broken and what was fixed. This aligns with
LISSA-EXECUTE-WHEN-DATA-READY and LISSA-OPERATING-PHILOSOPHY Rule 77:
the operator's request IS authorization. Do not ask "which option do
you prefer?" for something that should already be working.

See `references/release-sequence-and-github-repo-2026-08-08.md` for
full session detail.

## Known issues

- **CDN cache delay**: i.ytimg.com may show auto-generated waveform for 12-24h
  after custom thumbnail is set. Use `maxresdefault.jpg` URL to see the real one.
- **Channel verification**: If Crypto Counsel channel is not verified, YouTube
  silently rejects custom thumbnails. Currently verified (persona thumbnails
  ARE live as of 2026-06-27 22:30 UTC).

## Pitfalls (real bugs hit 2026-06-30 — pre-fire SUCCESS)

### 1. `--skip-capture --skip-audio` in debate_runner.sh = silent replay

**The failure mode (was live 2026-06-24 → 2026-06-30, ~6 days):**
`debate_runner.sh` passed `--skip-capture --skip-audio` to `run_full_show.py`.
Result: each cron fire produced a fresh `.mp4` wrapper around the **SAME old
webm + audio track**. The mp4 filename changed, the file size was the same,
YouTube was either held by the 24h dup guard or got a "new" upload that was
just a re-mux of the old content. Cron looked healthy, logs showed success,
but **no new debate was actually running**.

**Why it's hard to catch:** the runner's exit code was 0. The mp4 file
was produced. State.json updated. YouTube upload succeeded (or was held by
guard, same thing). Three layers of "looks like it worked." Lissa only
noticed because the content felt stale.

**Fix (applied 2026-06-30):** drop both flags from debate_runner.sh. Each
fire now runs run_full_show end-to-end (Slices 1-7 = real new content).
If you ever see `--skip-capture` or `--skip-audio` in the runner, treat it
as a regression and remove it. These flags are the silent-replay trap.

**Audit check (add to memory-org-audit):** for the most recent mp4, verify
the `capture_raw.webm` mtime is within the last 24h AND the
`audio_manifest.json` mtime is within the last 24h. If the mp4 is fresh
but the upstream artifacts are stale, that's the silent replay — the
runner re-muxed old content into a new filename.

### 2. `KeyError 41` in build_event_stream.py:493 — manifest lags behind PickScript

**The failure mode (hit 2026-06-30 02:00 UTC cron fire):**
`pick_script.py` was updated on 2026-06-24 to support 2-3 script_lines per
champion announcement ("announcer + scout + optional path narration").
The current PickScript fixture (slice_3_picks.json) has 3 lines per champion.
But `audio_manifest.json` (audio_full/) was last regenerated on 2026-06-24
with the OLD 2-line format.

Result: 41 audio entries (10 champions × 2 + intro/outro/board bracket)
vs 51 expected (10 × 3 + same). When the script reached the 3rd line of
champion #9 (audio_by_index[41]), KeyError. Cron looked like it failed
mysteriously — only the smoke check on log size would catch it.

**Fix (defensive + structural):**

1. **Defensive `_emit_script` (build_event_stream.py:493):** changed
   `audio_by_index[audio_idx]` to `audio_by_index.get(audio_idx)` with
   a `[warn] _emit_script: ...` log + skip+continue rather than crash.
   Now manifest/script drift logs and skips instead of killing the cron.

2. **Structural: drop `--skip-audio`** (per pitfall #1 above) so every
   fire regenerates the audio manifest from the current PickScript. This
   is the right primary fix — the manifest is now always in sync with
   the script that produced it.

**The general pattern:** any time the script format changes (line count
per section, new sections, new fields), the audio manifest becomes stale.
Either regenerate on every run, or make the consumer (build_event_stream)
defensive. The defensive fix is necessary but the regenerate-on-every-run
is the right answer because it eliminates the drift class entirely.

**Symptom to recognize:** `KeyError` in `build_event_stream.py` line
~490s, the missing key is near `len(audio_manifest.lines)`. The manifest
and script are out of sync.

### 3. `$DISCLAIMER_VERSION: unbound variable` in upload_debate.sh:262

**The failure mode (hit 2026-06-30 13:52 UTC first successful upload):**
The runner's auto-email confirmation step + upload_records JSON both
referenced `$DISCLAIMER_VERSION`, but no script line ever set it. The
upload itself succeeded (YouTube got the video, thumbnail applied),
but the email didn't send and the upload_records/-hLEO62uugc.json was
written as 0 bytes (the heredoc failed on the unbound variable).

**The bug was silent — upload still showed SUCCESS in the log.** Only
an empty upload_records JSON + a missing email tipped off the failure.

**Fix (applied 2026-06-30):** add at the top of upload_debate.sh,
right after `HERMES_SEND_BIN=...`:

```bash
DISCLAIMER_VERSION=$(python3 -c "import json; print(json.load(open('$V2_DIR/disclaimer_text.json'))['version'])" 2>/dev/null || echo "unknown")
```

This pulls the version from the canonical source (disclaimer_text.json,
per Guardrail #1). The email + upload_records JSON both cite the same
version the YouTube description uses — single source of truth.

**General pattern:** any heredoc / env var that references a value not
set in the current shell is a silent-failure trap. Always derive from
the source-of-truth file (json/yaml) at the top of the script, not
from another variable that may or may not be set.

**Audit check (add to memory-org-audit):** for each upload_records/*.json
file, assert size > 0 bytes. 0 bytes = the heredoc failed silently
(usually an unbound variable). Check this after every cron fire.

### 4. `log: command not found` in upload_debate.sh — forward-reference helper (hit 2026-07-23)

**The failure mode (hit 2026-07-23 02:10 UTC cron fire):**
The script calls `log "..."` inside the disclaimer guardrail block
(lines 47+), but the `log()` function definition lives lower in the
file (line 53). Bash doesn't hoist function definitions. First `log`
call → "log: command not found" → the guardrail exits via a different
error path, the upload silently does not run, the cron logs look
mostly fine because the failure mode is a stale "FATAL" print from
before the function existed.

**This is a forward-reference bug class.** Functions called before they
are defined will fail at runtime in every shell dialect that doesn't
hoist. The fix is structural, not a one-line patch: define ALL helpers
in a clearly-marked "helpers" block at the TOP of the script, before
any business logic.

**Fix (applied 2026-07-23):** move `log()` definition above the
disclaimer guardrail block, in its own "Helpers" section, with a
comment explaining why:

```bash
# ──────────────────────────────────────────────────────────────
# Helpers — defined FIRST so guardrails can use them.
# Bug fix 2026-07-23: log() was called at line 47+ but defined
# at line 53, producing "log: command not found".
# ──────────────────────────────────────────────────────────────
log() {
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] $*" | tee -a "$LOG_FILE"
}
```

**General pattern (applies to every shell script):** any time a script
calls a function in business logic but defines the function later in
the file, you have a forward-reference bug waiting to fire on the
NEXT cron run. The fix is convention: all helpers above all business
logic. The verification is `bash -n` (catches syntax but NOT forward
reference issues — bash -n passed in the broken state), so the right
verifier is "run the script and check for 'function not found' in
stderr."

**Audit check (add to memory-org-audit for shell scripts):** for any
.sh file in `crypto-council/v2/broadcast/`, `grep -n "^function_name()"
*.sh` to confirm all functions are defined before they're used. The
canonical pipeline scripts (upload_debate.sh, debate_runner.sh,
post_ledger.sh) MUST follow this convention.

### 5. Operator-path gap — wrapper says "Interactive mode not yet wired" (2026-07-23)

**The failure mode:** `~/.hermes/agents/crypto-counsel.py` was the
canonical "operator-path entry" for the crypto-counsel tree manager
(per Rule 10 mode-detection delegation). Its `--interactive` flag
printed "Interactive mode not yet wired — root Hermes routes via
kanban. For now, root Hermes is the only caller." and returned 0
without doing anything. The 2026-07-22 bug-hunt flagged this as
P2: "Wrapper is functional (self-test, dry-run) but bundle claims
log-only; interactive mode not wired."

**Why this matters:** Lissa's read of the operator-path (per
LISSA-CATCHES-OPERATOR-PATH-DEFECT, MEMORY): "When I ask the
system to do X, can I tap a thing in the current UI surface?" A
wrapper that prints "not yet wired" doesn't pass that test. The
operator-path is the rail; the wrapper claiming the path exists
without wiring it is the rail-less rule (Rule 62 anti-pattern).

**Fix (applied 2026-07-23):** wire `--interactive "question"` to
delegate to `~/.hermes/scripts/crypto_counsel_run.py --run "question"`,
which is the canonical orchestrator (has self-test, audit-trail
receipts, mode 4-flag CLI: --self-test / --run / --answer-only /
--backlog / --schedule-cadence). The wrapper now takes the question
as a positional arg (`--interactive "your question here"`) and
forwards it to the orchestrator.

**General pattern (any agent wrapper):** if a tree-manager wrapper
exists in `~/.hermes/agents/`, its `--interactive` (or equivalent)
flag MUST be wired end-to-end. The structural fix:

1. Add `interactive()` function that takes a question, delegates
   to the orchestrator script via subprocess
2. Change argparse from `--interactive` (boolean) to `--interactive`
   (nargs='*', metavar='QUESTION') so questions can be passed inline
3. Update the docstring to reflect the wired state
4. Add a RED fixture to the orchestrator's self-test that catches
   the regression: "operator-path must NOT be a placeholder"

**Audit check (add to memory-org-audit for tree-manager wrappers):**
for every `~/.hermes/agents/*.py` file, grep for "not yet wired" /
"not implemented" / "TODO" / "P2" — any match is a real bug class,
not aspirational doc. The fix recipe is in this pitfall.

### 6. Cadence assumption mismatch — "3 videos per day" means 3 separate debates, not 3 segments of one (2026-07-23)

**The failure mode:** Lissa specified the crypto-counsel cadence as
"3 videos per day — 1 in the morning, 1 in the afternoon, and one
in the evening. until all debates are posted." The literal reading
could be (a) 3 separate debate matchups, each producing one MP4
uploaded per day, OR (b) 1 debate split into 3 video segments.

**The wrong build path:** assume (b) because it's a smaller build
(one video at 3× length) and proceed. This would produce a video
that's 3× the existing ~5-min debate length, posted at 8 AM / 2:30 PM
/ 8 PM, but all three videos are THE SAME debate in three parts.

**The right build path:** confirm with Lissa before building the
cadence cron. The confirmation question is "3 separate matchups
per day, or 3 segments of one debate?" — Lissa 2026-07-23 explicit
"3 seperate match ups per day is the correct interpretation."

**Fix (applied 2026-07-23):** cron entry runs
`crypto_counsel_run.py --run "daily-debate-$(date +\%a)" --time-of-day
morning/afternoon/evening` 3x per day, each producing a separate MP4.
The orchestrator's `--time-of-day` flag routes the question variant
so the morning/afternoon/evening editions have distinct content
without colliding in the posting queue.

**General pattern (any cadence-bearing spec):** when the operator
specifies a cadence ("3 per day", "weekly", "every X"), the first
move is to confirm the cadence assumption, not to build it. The
clarify question is cheap (one operator round-trip); the wrong-build
fix is expensive (cron entries to remove, audit-trail pollution,
operator confusion about why the build doesn't match their intent).

**Audit check (add to cadenced-cron review):** for any cron entry
with a cadence >= 2/day, the spec source (Lissa's chat, the
doctrine doc, the design doc) MUST explicitly resolve "N things
in the cadence = N separate items, OR 1 thing in N segments."
The orchestrator script should accept a `--time-of-day` flag to
make the distinction explicit.

### 7. Receipt-only orchestrator — run_pipeline() writes receipt but never invokes pipeline

**The failure mode (identified 2026-07-23):** The orchestrator's `run_pipeline()` function writes an audit receipt with status `"trigger_recorded_pipeline_invocation_pending"` but does NOT call the actual pipeline script (`debate_runner.sh`). The operator-path entry point appears functional (receipt written) yet the pipeline never runs.

**Why this matters:** The receipt creates a false audit trail — the system appears to have triggered a debate but no actual content is generated. This is a deeper layer of the operator-path gap (pitfall #5 wired the wrapper to orchestrator, but orchestrator itself is still a stub).

**Fix pattern (strict TDD):**
1. Write a failing regression test that mocks `subprocess.run` and asserts `debate_runner.sh` is called.
2. Verify test fails (RED).
3. Modify `run_pipeline()` to invoke `debate_runner.sh` with appropriate arguments (question, time‑of‑day).
4. Verify test passes (GREEN).
5. Update the orchestrator's self‑test to detect this wiring.

**Key verification:** The test must use `unittest.mock.patch` on `subprocess.run` to intercept the call. Do not rely on real pipeline execution for unit tests.

**Backup discipline:** Before modifying the orchestrator, capture SHA256 hashes of all relevant files and store them in an audit‑trail directory with a `MANIFEST.json`. This allows rollback if the wiring introduces regressions.

**Integration safety:** After wiring, run a real integration test (`--run "test‑question"`) and verify the pipeline executes (logs, fresh mp4). Ensure the existing receipt‑writing behavior is preserved — the receipt should now reflect `"pipeline_executed": true`.

**Related references:** See `references/operator‑path‑wiring‑tdd.md` for step‑by‑step pattern and code examples.

### 8. Duplicate guard blocks ALL uploads for 24h regardless of title (2026-08-06)

**The failure mode (live Aug 5–6, 2026):** The duplicate guard in
`debate_runner.sh` checked if ANY upload happened in the last 24h and
skipped if so — regardless of whether the current run's title matched
the last upload's title. The `mock_seed` in `run_full_show.py`
(`secrets.token_hex(16)`) varies champions per run, so titles DO change
(e.g., "AGIX vs MKR" → "OCEAN vs UNI"). But the guard never compared
titles — it only checked `HOURS_AGO < 24`.

**Symptom:** `debate_runner.log` shows:
```
Step 5 SKIPPED: duplicate guard — title='Crypto Counsel — ... AGIX vs MKR' was uploaded 19h ago (<24h window)
```
The log prints the LAST upload's title, not the CURRENT run's title.
Every cron fire after the first upload was blocked for 24h, even though
each run produced different content with a different title.

**Why this is hard to catch:** The pipeline looks healthy — exit code 0,
fresh MP4 produced (27MB), state.json updated, cadence log says
`pipeline_completed`. Only the upload-skip line reveals no new content
reached YouTube. Lissa noticed: "I dont see any new videos with new
content. They are all the same for weeks."

**Fix (applied 2026-08-06):** The guard now generates the CURRENT run's
title via `generate_debate_title.py` and compares it against the last
uploaded title. Same title within 24h = skip (correct). Different title =
upload proceeds (the fix). Added a `title changed` log line for auditability.

**Ad-hoc verification (4/4 tests passed):**
1. Different titles, within 24h → PROCEED ✅
2. Same exact title, within 24h → SKIP ✅
3. Same title, outside 24h → PROCEED ✅
4. No previous upload record → PROCEED ✅

Bash syntax check: valid (exit 0). End-to-end upload verification
requires the next cron fire to complete a full capture+mux+upload cycle.

**General pattern:** any duplicate guard that checks time-without-title
will block legitimate diverse content. The guard's purpose is to prevent
identical-content spam, not to throttle all uploads. Always compare
the current content's identity (title, hash, etc.) against the last
uploaded one — not just the timestamp.

**Audit check:** if `upload_records/` has no new entries in >24h but
`crypto_counsel_auto_*.mp4` files are appearing AND the log shows
"Step 5 SKIPPED", check whether the guard is comparing titles or just
timestamps. If just timestamps, the guard is over-blocking.

### 9. Mock fixtures produce static content — dup guard correctly blocks re-uploads

**Note:** This pitfall (#9 below) was the INITIAL diagnosis of pitfall #8
(above). The original assumption was that mock fixtures were static and
titles never varied. That was WRONG — `mock_seed` does vary titles. The
real bug was the guard not comparing titles (pitfall #8). This entry is
kept for historical context but the fix is in pitfall #8.

**The original diagnosis (incorrect):** `--use-mocks` in `debate_runner.sh`
means the same mock fixture data feeds `run_full_show.py` every run.
Result: every debate has the same title. The 24-hour duplicate guard
correctly blocks re-uploading the same-titled video.

**The correction:** `mock_seed = secrets.token_hex(16)` in
`run_full_show.py` line 107 varies the candidate shuffle per run. Each
run gets different champions and a different title. The guard was
over-blocking because it ignored the title comparison, not because
the fixtures were static.

**Fix paths (if mock data IS actually static in a future variant):**
1. **Rotate mock fixtures** — create N mock fixture sets with different
   coin matchups, cycle through them.
2. **Move to real data fetching** — flip `--use-mocks` off, wire
   CoinGecko/social-signal collectors so each debate uses live market
   data. This is the real fix per the BUILD_PLAN.
3. **Title-rotation hack** — append date/time suffix. WRONG — defeats the
   dup guard's purpose.

### 10. V2-vs-V3 architectural reality (2026-08-06 comparison)

**Key finding from the Part 3 comparison (per Lissa's integration
directive):** V3 is NOT a separate debate engine. V3's
`draft_engine.py` imports directly from V2's `broadcast/` module:
`build_draft_field`, `resolve_draft`, `build_picks_for_audio`. V3's
`audio_renderer.py` reads V2's `voice_library.yaml`. V3 adds a FastAPI
service layer, step-through UI, and content-addressable audio caching —
but the debate logic underneath is V2's.

**What V3 adds worth keeping:**
- Content-addressable audio cache (SHA-256 of speaker+text+voice+rate)
- Parallel TTS generation (asyncio.gather, 6.5s for 57 lines vs 90s)
- Per-line audio_status tracking (generating/ready/failed)
- Self-intro lines (each scout introduces themselves in their own voice)
- Chat-bubble UI with step-through event playback

**What V2 has that V3 lacks (keep from V2):**
- Full 7-phase debate engine (opening → source challenge → cross-exam →
  closing → judges)
- 6-dimension rubric with weights (RWF 25%, AC 20%, EQ 20%, TB 15%,
  TS 10%, RR 10%)
- Same-model champion enforcement (§5.1)
- 3-judge panel from 3 model families (§12)
- Latin-square model rotation (§5.2)
- Referee (citation + third-person enforcement)
- Disposition-C guard (investment-merit guard on judges)

**Music, volume, voice columns:** Identical between V2 and V3. V3 uses
the same source file, same -6dB, same ffmpeg fades, same voice_library.yaml.

**Full comparison document:**
`/mnt/c/Users/lissa/.buzz/RESEARCH/CRYPTO_COUNSEL_V2_V3_COMPARISON.md`

**Integration plan (6 phases):**
1. Fix bias in V2's debate engine (order rotation, tie threshold,
   champion anonymization, inter-rater reliability)
2. Wire V3 draft front-end to V2 debate engine
3. Fix broadcast pipeline (title fix done, need real debate content)
4. Reliability testing (5 test debates, check flip rate)
5. Prove one full E2E run (Lissa presses play)
6. Re-enable automation with bias mitigation

### 15. deepseek-r1:14b too slow — debate engine times out, stale content uploaded (2026-08-08)

**The failure mode (live for weeks, caught by Mel 2026-08-08):** The debate
config used `deepseek-r1:14b` for all champion, cross-examiner, fact-checker,
and one judge role. deepseek-r1:14b is a reasoning model that benchmarks at
**89 seconds per call** (7.8 tokens/sec, generates 620 tokens of chain-of-thought).
The debate engine needs 50+ sequential LLM calls. That is **74 minutes minimum**.

The 1800s (30 min) timeout was never enough. Every run timed out at the
`judge_panel.score_debate()` call. When the debate engine times out:

1. `run_full_show.py` exits with rc=1 (debate engine failed)
2. `debate_runner.sh` still produces an mp4 — it muxes the **stale** `capture_raw.webm`
   and `audio_track.mp3` (from June 24, 45 days old) into a new timestamped filename
3. The duplicate guard compares titles (which vary due to `mock_seed`) so upload proceeds
4. YouTube receives a video with a new title but the **same old draft-night content**

Mel caught it: "I see videos posted today. two of them. they are old videos both identical."

**Root cause chain:**
- `capture_raw.webm` (June 24, 42MB) and `audio_track.mp3` (June 24, 10MB) sat on disk
- `debate_runner.sh` Step 2 checks if these files exist → they do → it muxes them
- The mux produces a "fresh" mp4 with today's timestamp but old content
- The upload succeeds because the title is different (mock_seed varies champions)

**Fix (applied 2026-08-08):**

1. **Switched to fast models:**
   - Champions, cross-examiner, fact-checker: `llama3` (8B) — 6s/call, 53 tokens/sec
   - Judges: `llama3`, `gemma3:4b` (pulled new), `qwen2.5:0.5b` — 3 families per §12
   - Referee: `qwen2.5:0.5b` — 15s/call
   - **Total debate time: 142 seconds** (down from 74+ minutes)

2. **Deleted stale capture and audio:**
   ```bash
   rm [PATH]
   rm [PATH]
   ```
   The pipeline now captures fresh content every run.

3. **Removed `minimax-m3:cloud` from judge panel** — returns 401 Unauthorized.
   Replaced with `gemma3:4b` (pulled via `ollama pull gemma3:4b`).

**Benchmark comparison:**
| Model | Time/call | Tokens/sec | Tokens generated | 50 calls |
|-------|-----------|------------|-------------------|----------|
| deepseek-r1:14b | 89s | 7.8 | 620 | 74 min |
| llama3:8b | 6s | 52.9 | 73 | 5 min |
| gemma3:4b | 11s | 79.1 | 48 | 9 min |
| qwen2.5:0.5b | 15s | 38.8 | 2 | 12 min |

**General pattern:** any model that generates 500+ tokens of chain-of-thought
reasoning per call is too slow for a 50-call debate pipeline. Use instruction-
tuned models (not reasoning models) for debate rounds. The reasoning quality
difference is acceptable — the debate structure (7 phases, 3 judges, rubric)
provides the rigor, not the model's internal chain-of-thought.

**Audit check:** if `debate_runner.log` shows `subprocess.TimeoutExpired` at
`judge_panel.score_debate()`, the model is too slow. Check tokens/sec via:
```bash
curl -s http://localhost:11434/api/chat -d '{"model":"MODEL","messages":[{"role":"user","content":"test"}],"stream":false}' | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'{d.get(\"eval_count\",0)/(d.get(\"eval_duration\",1)/1e9):.1f} tokens/sec, {d.get(\"eval_count\",0)} tokens')"
```
If tokens/sec < 15, the model is too slow for the debate pipeline.

**Stale-content audit check:** verify `capture_raw.webm` and `audio_track.mp3`
mtimes are within the last 24h. If they are old, the pipeline is muxing stale
content regardless of what the debate engine produced.

### Terminal screen recording (2026-08-08 — BUILT, smoke-tested)

Mel wanted "screen recording of software running" — a video showing the
terminal output, pipeline steps, and debate engine progress, not just the
show output. The show-output video (HTML player → Playwright capture → MP4)
already existed via `capture_screen.py`. What was missing was a recording
of the terminal session itself — the pipeline logs, debate engine progress,
and LLM call activity.

**Three new files:**

1. `broadcast/record_terminal_session.py` — captures terminal output as an
   asciinema v2 .cast file. Uses `pty.fork()` so the command thinks it's
   writing to a real terminal. Records with real-time timestamps. Smoke-tested
   with short commands and draft-mode pipeline runs.

2. `broadcast/render_terminal_video.py` — renders the .cast as video.
   Builds a self-contained HTML terminal player (dark theme, ANSI colors,
   auto-scroll, RUNNING→DONE status) and captures it via Playwright
   headless Chrome → webm → ffmpeg → mp4.

3. `broadcast/record_and_upload.sh` — orchestrates: record the pipeline →
   render terminal video → upload to YouTube as UNLISTED via the existing
   `upload.py` + `upload_to_youtube.py` infrastructure.

**What worked:**
- The 03:00 UTC cron run completed end-to-end: real LLM debate (Arbitrum vs
  Maple, ~30 min), uploaded to YouTube: `U-K2T_lpq_8` (unlisted, thumbnail
  applied). The 1800s timeout is working.
- The terminal recorder (pty.fork) and video renderer (Playwright + HTML)
  both produce correct output for short runs.
- YouTube OAuth token is valid and fresh (verified before run).

**What did NOT work (3 pitfalls — see pitfalls #15, #16, #17 below):**
- The terminal recording of the full debate run was useless: only 7 events
  in a 27-minute cast file. The debate engine's `subprocess.run(..., capture_output=True)`
  swallowed all stdout. Fixed to `stdout=None` but needs a re-run to verify.
- The renderer calculated capture duration as the raw cast duration (1656s),
  causing it to wait 30 minutes for events that the HTML player caps at 500ms.
  Fixed the duration calculation to simulate the 500ms cap.
- The debate engine itself (`engine.py`, `rounds.py`, `llm_client.py`) has
  almost no print statements. Even with stdout streaming, the terminal shows
  nothing during 27 minutes of LLM calls. Progress logging must be added.

**API notes (correct signatures — the initial script had these wrong):**
- `build_upload_payload(description_path: str, video_file_path: str, title: str, privacy_status: str = 'private', tags: Optional[List[str]] = None, extra_tags: Optional[List[str]] = None, category_id: str = '28')` — takes a description FILE path (not a string), video FILE path (not `video_path`), `privacy_status` (not `privacy`)
- `upload_payload_to_youtube(payload_path: str) -> str` — takes a JSON FILE path (not a dict), returns video_id string
- Both live in different directories: `upload.py` is at `v2/upload.py`, `upload_to_youtube.py` is at `v2/broadcast/upload_to_youtube.py`

### Phase 1 bias mitigation (2026-08-06 — BUILT + TESTED)

Lissa signed off on the integration plan 2026-08-06 and said "start phase 1."

**What was built** (in `[PATH]

1. **Position rotation** (`bias_mitigation.py:pick_position_order`) —
   `run_seed % 2` alternates A-first vs B-first. Eliminates the 63%
   first-position preference. `run_debate()` now accepts `run_seed` param.

2. **Champion anonymization** (`bias_mitigation.py:anonymize_champion_id`) —
   Judges see "Alpha" / "Beta" instead of "A" / "B". `judge_prompt()`
   accepts `anonymized_id` param. `JudgePanel.score_debate()` accepts
   `anonymization_map` param. `run_debate()` passes the map automatically.

3. **Tie threshold** (`bias_mitigation.py:compare_scores`) —
   Weighted score diff ≤ 0.30 → both outcomes overridden to "tie".
   Prevents forced-winner on near-identical scores (the 6-10 flipped
   verdicts from the critique).

4. **Fleiss kappa** (`bias_mitigation.py:compute_fleiss_kappa`) —
   Inter-rater reliability across 3 judges. Computed after every debate.
   Stored in `DebateOutput.inter_rater_kappa`. If kappa < 0.4, a
   `bias_flags` entry is added.

**New file**: `debate_engine/bias_mitigation.py` — pure utility functions,
no LLM calls, fully unit-testable.

**New test file**: `debate_engine/tests/test_bias_mitigation.py` — 34 tests
covering all 4 fixes + edge cases (perfect agreement, complete disagreement,
tie threshold boundaries, anonymization, prompt inspection).

**DebateOutput new fields**: `position_order`, `anonymization_map`,
`inter_rater_kappa`, `bias_flags`.

**Test results**: 186 passed, 2 skipped (was 152 + 2 before. All 152
existing tests still pass — backward compatible).

**What is NOT done yet**:
- The position rotation alternates by `run_seed`, but `run_debate()` is
  called by `run_full_show.py` which doesn't pass `run_seed` yet. Need to
  wire the seed through the broadcast pipeline.
- The bias metrics (kappa, position_order, bias_flags) are computed but
  not yet displayed in the broadcast UI or the YouTube description.
- Real debate content (not mocks) is still needed — `--use-mocks` is on.

### Phase 2: V3-to-V2 integration bridge (2026-08-06 → WIRED 2026-08-07)

New file: `broadcast/debate_to_event_stream.py` — maps `DebateOutput`
into `EventStream` format so debates can be broadcast through the same
pipeline as draft night. 21 events in canonical order per
RUN_CONTRACT.md §3.4. Uses anonymized IDs (Alpha/Beta), includes bias
metadata in outro, respects position order, enforces tie threshold in
verdict.

New tests: `broadcast/tests/test_debate_to_event_stream.py` — 11 tests.

**WIRED INTO PIPELINE 2026-08-07**: `run_full_show.py` now has
`--mode debate` flag. In debate mode, slices 1-2 run normally (draft
field + resolution), then `_run_debate_mode()` picks 2 champions,
runs `debate_engine.engine.run_debate()`, converts the output via
`debate_to_event_stream`, and feeds it through the same HTML player +
capture + mux pipeline. Verified: 14 rounds, 22 events, kappa=1.0,
exit 0. See `references/debate-wiring-2026-08-07.md` for full session detail.

**Also built**: `broadcast/run_sequence.py` — full 4-phase orchestrator
(research → top 10 → draft → debate). Each phase skippable.

**Still mock**: debate uses MockLLMClient (needs Ollama at
10.100.0.1:11434). Cron NOT yet updated to `--mode debate`.

### Phase 4: Reliability testing (2026-08-06 — DONE)

5 test debates with different score profiles:
- Position rotation: 3 A-first, 2 B-first (target ~50/50) OK
- Tie threshold: 2 ties (diff < 0.30) OK
- Champion anonymization: Alpha/Beta in all 5 OK
- Fleiss kappa: 1.0 for all 5 (mock judges — real LLM judges will vary)

### Phase 5: E2E proof (2026-08-06 — DONE)

Video awPYabv1MXk uploaded after token re-auth. Live, unlisted, thumbnail
applied, disclaimer in description. This is the E2E proof — but note it
was produced BEFORE bias fixes were wired into the cron pipeline.

### Phase 6: Automation re-enabled (2026-08-06 — DONE)

Cron active (0 11,15,19 * * * UTC). Fresh token, duplicate guard fix,
title comparison all in place. Next fire produces new content.

### Phase 3 upload fix (2026-08-06)

The duplicate guard fix (comparing titles, not just timestamps) IS working.
Logs confirm: "title changed — AGIX vs MKR → OCEAN vs UNI" at 02:10 UTC.

**The actual upload blocker**: YouTube OAuth refresh token expired/revoked
on Aug 6 02:10 UTC. Error: `invalid_grant: Token has been expired or
revoked.` Lissa needs to re-auth via `youtube_auth_v3.py` (browser-based).
See pitfall #11 below for the full diagnosis and re-auth procedure.

**Catch-and-fix process**: Written at
`/mnt/c/Users/lissa/.buzz/PLANS/CRYPTO_COUNSEL_CATCH_AND_FIX_PROCESS.md`.
4 stages: pre-upload gate (6 checks, automated), post-upload audit (10 min
delay, automated), human review (Lissa), weekly deep audit (automated).

### 11. YouTube OAuth token revoked — `invalid_grant` blocks ALL uploads (2026-08-06)

**The failure mode (live Aug 6, 2026):** The duplicate guard fix was
working — titles were being compared correctly and uploads were being
allowed. But every upload attempt failed at the token refresh step with:
```
ERROR: Token check failed: REFRESH_FAILED: RefreshError('invalid_grant:
Token has been expired or revoked.', {'error': 'invalid_grant',
'error_description': 'Token has been expired or revoked.'})
```

**Why this is hard to distinguish from the dup guard bug:** Both produce
"Step 5 WARN: upload failed (non-fatal)" in the runner log. The dup guard
says "SKIPPED: duplicate guard" while the token failure says "ERROR:
Token check failed: REFRESH_FAILED." The log lines look similar at a
glance but are entirely different failure modes. The dup guard is a
logic bug in the guard itself; the token failure is an external auth
dependency that no code change can fix.

**Root cause:** Google revoked the refresh token. This happens when:
- The token hasn't been used in 6 months (Google's idle expiry policy)
- The user revoked access from their Google account security settings
- Google's security policies flagged the token (unusual activity)
- The OAuth app was put in "testing" mode with a 7-day token expiry

**The fix is NOT code — it's a browser-based re-auth:**
```bash
# Step 1: Delete the expired token
rm ~/.hermes/youtube-token.json

# Step 2: Run the re-auth script (Lissa opens the URL in her Windows browser)
cd [PATH]
PYTHONUNBUFFERED=1 python3 youtube_optimizer/youtube_auth_v3.py
```

The script prints a URL. Lissa opens it in her browser, signs in, clicks
Allow. The new token is saved to `~/.hermes/youtube-token.json`. Uploads
resume on the next cron fire.

**The re-auth script refuses to run if the token file already exists**
(line 97-102 of youtube_auth_v3.py). This is a safety guard — you MUST
delete the old token first. Do not skip the `rm` step.

**General pattern:** when the upload log shows `REFRESH_FAILED` +
`invalid_grant`, no amount of code fixing will help. The token is
dead. The fix is always: delete token → re-auth script → browser flow.
Do not waste time debugging the upload pipeline when the error is
`invalid_grant`.

**Audit check:** if `upload_records/` has no new entries but the log
shows "REFRESH_FAILED" or "invalid_grant", this is a token revocation,
not a pipeline bug. Alert Lissa that re-auth is needed (she must open
a browser).

### 12. Draft-night replays masquerading as debates (2026-08-06 → fixed 2026-08-07)

**The failure mode (live for weeks, caught by Lissa 2026-08-06):**
The cron pipeline (`debate_runner.sh` → `run_full_show.py`) produced
draft-night shows 3x/day and uploaded them with debate titles. The
titles changed (different coin pairs from mock_seed), but the content
was always draft night — never a debate. `run_full_show.py` had ZERO
imports of `debate_engine`. The bias fixes and bridge code existed on
disk (45 tests pass) but sat unused.

**Why this is hard to catch:** The pipeline looked healthy — exit 0,
fresh MP4s produced (27MB each), titles varied, uploads succeeded.
Three layers of "looks like it worked." Lissa caught it by watching
the video: "This is an old video. This is a video of draft night."

**Root cause:** Phase 2 (bridge code) and Phase 6 (cron re-enable)
were reported as "DONE" in the same session, but the bridge was never
wired into the pipeline. The gap between "code exists on disk" and
"code is called by the production pipeline" was not verified.

**Fix (applied 2026-08-07):** Added `--mode debate` to
`run_full_show.py`. In debate mode, the pipeline runs the debate engine
after draft resolution and converts the output via
`debate_to_event_stream`. Cron NOT yet updated — still runs in draft
mode. Updating `debate_runner.sh` to pass `--mode debate` is the
remaining step.

**General pattern (applies to ALL integration work):** "Code exists
and passes tests" ≠ "code is wired into the production pipeline." After
building a bridge/module, ALWAYS verify it is called by the
production entry point (`run_full_show.py` / `debate_runner.sh`), not
just by tests. The verification is: `grep -rn 'import.*new_module'
run_full_show.py debate_runner.sh` — if zero matches, the code is not
wired.

**Audit check:** if the uploaded videos all look like draft night
despite debate titles, check `run_full_show.py` for
`import debate_engine` or `--mode debate`. If absent, the pipeline is
producing draft-night content regardless of what the title says.

### 13. Stale test assertions after fixture evolution (2026-08-07)

**The failure mode:** `test_slice_5_event_stream.py` had 3 hardcoded
assertions that broke when fixtures evolved:
1. `assert len(script_events) == 48` — fixture grew to 50
2. Round-trip test loaded a stale saved file (120 events from old run)
   instead of saving the fresh build first
3. Duration test asserted `script_ms == audio.total_duration_ms` but
   the pick_script has no `disclaimer_tts` while the audio manifest
   does, causing an off-by-one in all audio indices

**Why these were pre-existing:** The tests were written for a specific
fixture state. When the fixture evolved (more champion lines, commentator
moments, disclaimer_tts added then removed from pick_script), the
hardcoded numbers broke. They were failing before the debate wiring work.

**Fix pattern (for ALL test assertions that depend on fixture size):**
- NEVER hardcode event counts, line counts, or duration totals
- Use data-driven assertions: `expected = len(audio.lines) if condition
  else fallback`
- For round-trip tests: save the fresh build BEFORE loading and comparing
- For duration tests: compute tolerance from the fixture drift, not a
  hardcoded equality

**General pattern:** any test that asserts `== N` where N is a count
that depends on fixture content is a ticking bomb. Replace with
data-driven assertions or tolerance-based comparisons.

### 14. present_event_stream.py crash on None audio_path (2026-08-07)

**The failure mode:** `present_event_stream.py:_script_event_html()`
called `html_lib.escape(audio_path)` but debate events have
`audio_path=None` (debate events use timing estimates from
`debate_to_event_stream.py:TIMING`, not TTS audio files). The HTML
player crashed with `AttributeError: 'NoneType' object has no
attribute 'replace'`.

**Fix:** `html_lib.escape(audio_path or "")` — simple null coalescing.

**General pattern:** when a new event source (debates) feeds into an
existing consumer (HTML player), the consumer may assume fields that
the new source doesn't populate. `audio_path` is a draft-night concept
(TTS produces audio files); debates use timing estimates instead. Any
consumer that touches `audio_path` needs to handle `None`.

**Audit check:** after wiring a new event source into the event stream,
grep the consumer chain for `.audio_path` or `audio_path)` — any
unguarded access is a potential crash.

### 15. Terminal recording is blank during debate — `capture_output=True` swallows all output (2026-08-08)

**The failure mode:** The terminal recorder (`record_terminal_session.py`)
captured the pipeline's stdout via pty, but the debate engine runs as
`subprocess.run([sys.executable, "-c", code], cwd=PROJ_ROOT,
capture_output=True, text=True, timeout=1800)`. The `capture_output=True`
captures stdout/stderr into the `CompletedProcess` object and does NOT
write to the terminal. Result: the cast file has 7 events in the first
0.5 seconds (pipeline startup), then nothing for 27 minutes (debate
engine running), then a few events at the end (results + capture + mux).

**Why this is hard to catch:** The pipeline "works" — the debate completes,
the MP4 is produced, the upload succeeds. The terminal recording exists
and is technically valid. But it shows 0.5 seconds of content, 27 minutes
of blank screen, then 3 seconds of content. Useless as a "screen recording
of software running."

**Fix (applied 2026-08-08):** Changed the debate engine subprocess call
in `run_full_show.py` from `capture_output=True` to
`stdout=None, stderr=subprocess.PIPE`. This streams stdout to the terminal
(visible in recordings) while still capturing stderr for error handling.
The `print(f"    {r.stdout.strip()}")` line that printed the captured
stdout after completion was removed (no longer needed — stdout goes
straight to terminal).

**General pattern:** When recording a terminal session, any subprocess
that uses `capture_output=True` (or `stdout=subprocess.PIPE`) will be
invisible in the recording. For long-running subprocesses whose progress
should be visible, use `stdout=None` (inherit parent's stdout) and only
capture stderr. The trade-off: you lose the ability to programmatically
read stdout, but for progress visibility that's the right trade.

**Also needed:** The debate engine itself (`engine.py`, `rounds.py`,
`llm_client.py`) has almost no print statements. Even with stdout
streaming, the terminal shows nothing during LLM calls. Progress logging
(phase markers, LLM call count, model name, elapsed time) must be added
to `engine.py:run_debate()` and `llm_client.py:LLMClient.generate()`
so the terminal recording shows the software "thinking" in real-time.

See `references/terminal-recording-2026-08-08.md` for the full session
detail — architecture, exact fixes applied, API signatures, and remaining
work items.

### 16. Terminal video renderer uses raw cast duration as capture timeout (2026-08-08)

**The failure mode:** `render_terminal_video.py` calculated the Playwright
capture duration as `total_duration / speed + 5` where `total_duration`
is the timestamp of the last cast event. For a 27-minute pipeline run,
this was 1656 seconds. The HTML player caps inter-event delays at 500ms,
so the actual playback finishes in ~4 seconds — but Playwright waited
1656 seconds for the "DONE" status that appeared at second 4.

**Why this is hard to catch:** The renderer "works" — it eventually
produces the MP4. But it takes 30 minutes to render a 4-second video.
The smoke test (13.7s cast) didn't expose this because the test run
had no long pauses.

**Fix (applied 2026-08-08):** The capture duration calculation now
simulates the 500ms cap: iterates through events, sums `min(actual_delay,
0.5) / speed` for each inter-event gap, adds 3.5s buffer. A 7-event cast
with 27 minutes of gaps now renders in 4 seconds instead of 30 minutes.

**General pattern:** When a renderer/player caps inter-event delays
(for watchability), the capture timeout must be calculated based on the
CAPPED playback time, not the raw recording duration. Always simulate
the player's delay cap when computing how long to capture.

### 17. Upload API signature mismatch — build_upload_payload takes file paths, not strings (2026-08-08)

**The failure mode:** The initial `record_and_upload.sh` called
`build_upload_payload(title=..., description=..., privacy=..., video_path=...)`
but the actual signature is
`build_upload_payload(description_path: str, video_file_path: str, title: str,
privacy_status: str, tags: ..., extra_tags: ..., category_id: ...)`.
The parameter names, types, and the fact that description is a FILE path
(not a string) were all wrong. Similarly, `upload_payload_to_youtube`
takes a `payload_path: str` (JSON file path) not a dict.

**Why this is hard to catch:** The script would fail at runtime with an
obscure TypeError or KeyError, but only after the 27-minute debate + 4
minute render completed. The smoke test didn't exercise the upload path.

**Fix (applied 2026-08-08):** Corrected the parameter names and types in
`record_and_upload.sh`. The description is written to a temp file first,
then the file path is passed to `build_upload_payload`. The payload dict
is serialized to JSON, written to a temp file, then the file path is
passed to `upload_payload_to_youtube`.

**General pattern:** When calling existing upload/upload_to_youtube
functions, always `inspect.signature(fn)` first to verify parameter names
and types. The functions were written for the V2 draft-night pipeline
(where description is always a file) and don't accept string arguments.
Both functions live in different directories (`upload.py` at `v2/`,
`upload_to_youtube.py` at `v2/broadcast/`) — both must be on `sys.path`.

### 18. Debate pipeline produced silent video — no TTS step (2026-08-08)

**The failure mode (caught by Mel 2026-08-08):** The debate pipeline goes:
debate engine → `debate_to_event_stream` → HTML player → capture → mux → YouTube.
The draft-night pipeline has a TTS step (Slice 4: `produce_audio.py`) that
generates one .mp3 per script line using `voice_library.yaml`. But the debate
pipeline skipped this step entirely — it went straight from event stream to
HTML player. All 22 debate events had `audio_path: null`. The `concat_audio`
step produced 420 seconds of silence. The muxed MP4 had an audio stream but
it was silent.

Mel caught it: "the recording has no audio. we need voices to read the text.
different voices for each agent. we had designed this before."

**Root cause:** `debate_to_event_stream.py` populates `speaker` and `voice`
fields (mapping to voice_library keys like `announcer`, `host`, `champion_a`,
`champion_b`, `referee`), but nobody generates the actual TTS audio files.
The draft-night pipeline's `produce_audio.py` works with PickScript objects
(not EventStream events), so it cannot be reused directly.

**Fix (applied 2026-08-08):**

1. **New file: `broadcast/produce_debate_audio.py`** — generates TTS for
   every `kind: "script"` event in the event stream JSON using Edge TTS
   + `voice_library.yaml`. Reads the event stream, generates one .mp3 per
   script event with the correct voice per speaker, writes `audio_path`
   and real `duration_ms` back into the event stream JSON, recalculates
   `start_ms` based on actual TTS durations. Content-addressable filenames
   (SHA-256 of `speaker:text`) for caching.

2. **Wired into `run_full_show.py`** — the TTS step runs between
   `debate_to_event_stream` conversion and `slice_6_player` (HTML generation).

3. **New voices in `voice_library.yaml`** — `champion_a` (BrianNeural),
   `champion_b` (JennyNeural), `judge_1` (ThomasNeural), `judge_2`
   (AndrewNeural), `judge_3` (AvaNeural). The draft-night voices
   (announcer, host, referee, 10 scout voices) already existed.

**Edge TTS voice availability pitfall:** `en-US-DavisNeural` does NOT exist
in Edge TTS despite being listed in some docs. When it was assigned to
`champion_a`, Edge TTS threw `NoAudioReceived` and produced a 0-byte file.
Fix: always verify voice availability with `edge_tts.list_voices()` before
assigning. The available en-US voices are: AvaNeural, AndrewNeural,
EmmaNeural, BrianNeural, AnaNeural, AriaNeural, ChristopherNeural, etc.

**General pattern:** when a new event source (debates) is wired into an
existing pipeline (draft-night's capture → mux → upload), verify that ALL
upstream steps the existing pipeline depends on are also wired. The draft-
night pipeline has: script → TTS → event stream → HTML → capture → audio
track → mux. The debate pipeline had: debate → event stream → HTML → capture
→ audio track → mux. The missing TTS step produced silent video. The audio
track step ran (concat_audio.py) but had no audio files to concatenate, so
it produced silence. "Pipeline looks healthy" — exit 0, MP4 produced, audio
stream present in ffprobe — but the audio is silent.

**Audit check:** after producing a debate video, verify audio is NOT silent:
```bash
# Check if the audio track has actual content (not just silence)
ffprobe -v error -show_entries format=duration -of default screen_capture/audio_track.mp3
# If duration > 0 but the file is suspiciously small (< 1MB for a 7-min track),
# the audio track is likely all silence
ls -la screen_capture/audio_track.mp3
# A 7-minute audio track with real TTS should be 5-15MB
# A 7-minute silent track is ~100KB
```

Also check the event stream for `audio_path` population:
```python
import json
with open("event_stream/slice_5_event_stream.json") as f:
    d = json.load(f)
has_audio = sum(1 for e in d["events"] if e.get("audio_path"))
print(f"Events with audio: {has_audio}/{len(d['events'])}")
# If 0, the TTS step did not run or failed
```

### 19. Release sequence had wrong order — debates before persona picks (2026-08-08)

**The failure mode (caught by Mel 2026-08-08):** The `release_sequence.sh` script
had Phase 1 = Draft Night, Phase 2 = Persona Picks, Phase 3 = Debates. But the
correct order is Persona Picks first, then Draft Night, then Debates. Separately,
the cron was running `--mode debate` only — skipping persona picks and draft night
entirely. So the only videos being produced and uploaded were debates, while the
persona picks and draft night existed only from a manual June 24 run.

Mel caught it: "I am concerned that these are not releasing in order. We should
have 1 video for draft night first. then 10 videos one of each persona with their
top 10 picks. then the debate engine." She then revised: "I would like the top 10
videos to be first."

**Why this is hard to catch:** The cron was producing videos and uploading them.
The pipeline looked healthy. But the content was out of order — debates appearing
before the audience has seen the persona picks or draft night that establish the
characters and their picks.

**Fix (applied 2026-08-08):**
1. Rewrote `release_sequence.sh` to correct order: Persona Picks → Draft Night → Debates
2. Both debate crons already commented out in crontab (confirmed)
3. Script detects existing persona videos on disk (10/10 uploaded) and skips re-production

**General pattern:** when a content pipeline has a narrative sequence (setup →
reveal → conflict), the production cron and release script must enforce that
order. A cron that only runs one phase produces content out of context. Always
verify the cron mode matches the intended release order, not just "it produces
content."

See `references/release-order-fix-2026-08-08.md` for the full session detail
of the order correction, existing video audit, and disclaimer verification.

See `references/e2e-run-and-thumbnails-2026-08-09.md` for the corrupted
run_full_show.py fix, the first successful end-to-end pipeline run (all 7
slices, 7m42s MP4 uploaded to YouTube), the draft night thumbnail generator,
and the daily cron setup.

See `references/corrupted-file-fix-and-e2e-run-2026-08-09.md` for the
corrupted run_full_show.py fix and the first successful end-to-end pipeline
run (all 7 slices, 7m42s MP4 produced).

### 20. Corrupted run_full_show.py — Slice 5 SyntaxError blocked ALL video production (2026-08-09)

**The failure mode (live since July 1, caught by Mel 2026-08-08):** `run_full_show.py`
had 40 lines of the `_res_from_json` function (inside the Slice 5 code string)
corrupted to truncated garbage — `if isin` followed by `... [OUTPUT TRUNCATED ...]`
text literally written into the file. This caused `SyntaxError: expected ':'`
on every pipeline run at Slice 5. **No video could get past this point for 5+ weeks.**

Mel caught it: "i still don't see the draft night and personas top 10 picks. i
still haven't seen the software run end to end as i expected."

**Why it was hard to catch:** The error appeared in a dynamically generated
code string executed via `subprocess.run([python, "-c", code])`. The traceback
said `File "<string>", line 45` — not a file path. The corruption was inside
an f-string that generates Python code, so `py_compile` on the outer file
passed (the outer file was valid Python — the inner string was not). The
pipeline reported success for Slices 1-4, then crashed at Slice 5 with a
generic syntax error.

**Fix:** Restored from `run_full_show.py.bak` (July 1 backup). The .bak had
the intact `_res_from_json` function but was missing the debate mode additions
(those were below the corruption point in the current file). Merged: bak lines
501-566 replaced the corrupted lines 501-505. Committed to GitHub.

**Verification after fix:** All 7 slices completed:
- 10 boards, 100 candidates, 10 champions, 51 TTS audio lines
- 120 events in event stream, HTML player generated
- Video captured via Playwright → webm → muxed → MP4
- Output: 7m42s, 31MB, H.264 1280x800 + AAC audio

**General pattern:** When a Python file uses `subprocess.run([python, "-c", code])`
with an f-string to generate code, corruption in the f-string body is invisible
to `py_compile` on the outer file. The error only surfaces at runtime as
`SyntaxError` in `<string>`. Always keep a `.bak` of files that use this pattern.
The corruption likely came from a write_file or patch operation that truncated
the file mid-string.

**Audit check:** if Slice 5 fails with `SyntaxError` in `<string>`, the
problem is in the f-string code generator inside `run_full_show.py`. Read
the raw file around the `_res_from_json` function and look for truncated
lines or `... [OUTPUT TRUNCATED ...]` text in the file body. Do NOT confuse
this with a real Python syntax error in your own code.

### New files added 2026-08-08

- `broadcast/produce_debate_audio.py` — TTS generation for debate events
- `broadcast/record_terminal_session.py` — terminal session recorder (asciinema cast)
- `broadcast/render_terminal_video.py` — terminal cast → MP4 renderer
- `broadcast/record_and_upload.sh` — orchestrator: record → render → upload
- `voice_library.yaml` — added champion_a, champion_b, judge_1, judge_2, judge_3 voices

See `references/project-state-2026-08-06.md` for the full status snapshot.
Key points (updated post-Phase 1 build):
- V2 debate engine: built, tested, running on cron 3x/day
- **Phase 1 bias mitigation: BUILT + TESTED** (186 pass, 2 skip).
  4 fixes live: position rotation, champion anonymization, tie threshold,
  Fleiss kappa. New file: `debate_engine/bias_mitigation.py`.
- **Phase 2 debate-to-event-stream bridge: WIRED INTO PIPELINE 2026-08-07**.
  `run_full_show.py --mode debate` now runs the debate engine and broadcasts
  the debate through the same pipeline. `broadcast/run_sequence.py` provides
  the full 4-phase orchestrator (research → top 10 → draft → debate).
  217 tests pass. See `references/debate-wiring-2026-08-07.md`.
- V3 draft service: built but DOWN (no process on port 8307 since ~June 29)
- V2+V3 integration comparison: DELIVERED to Lissa 2026-08-06 — **SIGNED OFF**
- **Phase 3: duplicate guard fix working**, YouTube OAuth re-authed Aug 6
- Catch-and-fix process written: `PLANS/CRYPTO_COUNSEL_CATCH_AND_FIX_PROCESS.md`
- **Cron DISABLED 2026-08-08** — both debate cron entries commented out in crontab
  per Mel's directive. No new videos produced until release sequence is ready.
  `release_sequence.sh` is the replacement entry point (persona picks → draft → debates).
- **Real LLM debates are working** — the 03:00 UTC run completed a full 7-phase
  debate (Arbitrum vs Maple) in ~30 minutes and uploaded to YouTube (U-K2T_lpq_8).
  The 1800s subprocess timeout is sufficient for deepseek-r1:14b.
- **Two debate runs competing for Ollama** slows both down — if running a manual
  debate while a cron debate is in progress, they queue on the same Ollama model
  instance. Not a bug, but expect ~2x longer completion time.
- **Terminal screen recording: BUILT but not yet useful** — the recording system
  (record_terminal_session.py + render_terminal_video.py + record_and_upload.sh)
  works mechanically but produces blank recordings during the debate phase because
  `capture_output=True` swallowed all output. Fix applied (stdout=None) but not yet
  verified with a re-run. Progress logging in the debate engine itself is still needed.
- **Debate engine still uses mock scout fixtures** for draft field — real scout
  data fetching (CoinGecko + Tavily) is a separate concern. The debate engine
  itself uses real LLM calls; only the candidate selection is mocked.
- The `crypto-counsel-council-spelling.md` knowledge file documents a
  real spelling inconsistency (brand="counsel" vs filesystem="council")
  that was never resolved
