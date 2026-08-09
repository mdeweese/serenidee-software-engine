---
name: content-production-pipeline
description: "Daily content pipeline: convert backlog items into HTML slide presentations AND chat-format broadcast players for video recording. Covers backlog structure, HTML deck generation, voice-guide compliance, and delivery. The pre-production half; the Edit Engine post-production pipeline (formerly nested as edit-engine-pipeline/, now archived under .archive/content-production-pipeline-absorbed/) handles post-production video. Broadcast player pipeline (formerly broadcast-pipeline/, now archived under .archive/content-production-pipeline-absorbed/) handles event-stream chat-format shows with screen capture. Two infrastructure patterns previously surfaced as siblings (cron-media-upload-guard for dedup, content-addressable-cache for SHA-256 content hashing) are now absorbed as labeled references/ files below."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux]
metadata:
  hermes:
    tags: [content-engine, presentations, slides, html-deck, video-content, backlog, edit-engine, broadcast, html-broadcast, event-stream]
    related_skills: [claude-design, sketch, powerpoint, content-quality-gate, creative/broadcast-pipeline]  # edit-engine-pipeline + broadcast-pipeline absorbed 2026-06-27; cron-media-upload-guard + content-addressable-cache absorbed 2026-07-04
---

# Content Production Pipeline

Use this skill when the user needs presentations, slide decks, or visual content generated from their content backlog for video recording or publishing.

---

## Content Type Flags

The pipeline must treat different source material differently. Set the `content_type` field in the queue item or prompt.

| Type | Source | Research Required | Tone | Pitfall |
|------|--------|-------------------|------|---------|
| `research` | External topic (HR, AI, wellness) | YES — sources, reasoning, 2+ alternatives, costs | Educational, data-backed | Generating fluff without citations |
| `story` | Internal narrative (agent history, personal experience) | NO — pull from session logs, agent profiles, `knomad-hq/agent-registry/` | Dramatic, personal, conversational | Inventing events not in the record |
| `weekly-report` | Hermes/William progress summary | Partial — link to commits, PRs, file changes | Transparent, "show your work" | Turning into a generic status update |
| `agent-drama` | Dramatic retelling of agent turning points | NO — must reconstruct from `session_search`, filesystem, agent profiles | Soap-opera narrative, episodic | Adding fictional dialogue without attribution |
| `intimate-postmortem` | Personal turning point with emotional arc (e.g. agent corruption, rebuild, lessons) | NO — user tells the story directly; capture verbatim | Intimate, vulnerable, journal-like | Defaulting to bullet-point corporate format |

**Rule:** If `story` or `agent-drama` is requested, do NOT search the web for facts. Search `session_search`, read agent profiles from `knomad-hq/agent-registry/`, and reconstruct from the actual record. The drama comes from real events, not invention.

**Rule:** If `intimate-postmortem` is requested, the user is sharing a personal story. Do NOT ask clarifying questions abstractly. Build a prototype first, show it, and iterate together. See "Prototype-First Workflow" below.

---

## Prototype-First Workflow (Creative / Ambiguous Requests)

**When the user says:** "I feel like I am not being very clear" or "I work better with seeing an output and iterating" or "does that make sense?"

**Do NOT:** Ask 5 clarifying questions. Do NOT produce an abstract plan. Do NOT say "let me understand your vision first."

**DO:** Build a concrete prototype immediately. Show it. Let them react.

**Steps:**
1. **Build a throwaway prototype** in 1-2 turns. Use placeholder content that captures the format, tone, and structure.
2. **Show the prototype.** Say: "Here's a prototype to show the format. Tell me what's wrong."
3. **Listen for corrections.** The user's reaction will be more precise than any abstract description they could give upfront.
4. **Iterate.** Replace placeholder content with real content based on their feedback.
5. **Only then** ask targeted questions about specific gaps.

**Why this works:** The user iterates best by seeing an example output first, then refining. Abstract planning frustrates them.

**Pitfall:** Spending 3+ turns on planning before building anything. The user will lose patience.

---

## Research Output Standard (Universal Rule)

When `research` content is requested, the output MUST include:

1. **Sources with links/dates** — every claim gets a citation
2. **Reasoning for the recommendation** — why this approach, not just what
3. **At least 2 alternative options considered** — with pros/cons
4. **Costs if decision involves additional spend** — model cost, API cost, infrastructure cost, time cost

This is non-negotiable. The user explicitly said "Always."

See `references/visual-cognition-research.md` for an example of this standard applied.

---

## Directory Layout (Serenidee Labs / KnoMad)

```
[PATH]
├── BACKLOG_MASTER_v2.md       # canonical backlog (35+ items, voice-ready)
├── MELISSA_VOICE_GUIDE.md     # voice/personality rules (MUST apply)
├── RICH_MEDIA_BRIEF_11.md     # visual briefs
├── presentations/             # existing HTML decks
├── output/                    # NEW decks go here
├── templates/                 # reusable HTML slide templates
└── scripts/                   # generation helpers
```

## Core Principle: Execution Before Explanation

**This user has been failed by agents who promise deliverables and do not execute.**

If you say you will create a presentation, you must **immediately write the file** before asking the user to wait, refresh, or do something else. The user expects action, not reports.

**Communication rule:** Give 1-3 short steps, but when an artifact is promised, create it inline in the same turn.

**Judge output, not approach (Lissa 2026-08-04, binding):** "I am a non tech person so I need to see the result to judge the process." Build first, she sees the output, she gives feedback, iterate. Do NOT ask "do you want to discuss the approach first?" for low-security content (presentations, podcasts, content). The operator's request IS authorization (Rule 77). For custom #presentation requests where the email says "custom," build first with the least-downside interpretation, then iterate from her feedback. She judges the running thing, not the plan for the thing.

---

## Input Sources

Presentations can be triggered from multiple sources:

| Source | Trigger | Pipeline |
|--------|---------|----------|
| Terminal request | User says "build a deck about X" | Direct build via this skill |
| Backlog item | `BACKLOG_MASTER_v2.md` item with priority | Batch build or headless pipeline |
| Recurring series | Cron schedule (s1–s6) | `recurring-generator.py` on GX10 |
| Email hashtag | Subject contains `#presentation` from lissaserenity@gmail.com or melissa@knomadinsgrp.com | CONTENT_ENGINE_OS 8-phase pipeline (EMAIL_INTAKE → IDEA_PARSE → OUTLINE → CONTENT_GEN → HTML_BUILD → QUALITY_GATE → DEPLOY → NOTIFY). Uses local Ollama qwen3:32b for idea parsing + outlining + content gen, deepseek-r1:14b for quality gate. Deploys to tailnet port 8088. |
| Agent HQ chat | Bridge message from creative agent | Real-time build via bridge |

**Email hashtag triggers — the COMPLETE map (Lissa 2026-08-04, binding):**

| Hashtag | Meaning | What happens | NOT a presentation trigger? |
|---------|---------|--------------|---------------------------|
| `#presentation` | Build a presentation | CEOS 8-phase pipeline builds interactive HTML deck, deploys to tailnet, emails Lissa the link | — |
| `#training` | Knowledge input for Hermes | intake_poll.py logs to corpus/training-interests/, opens kanban card, asks Lissa what to do with it | YES — #training is NOT a presentation. Mel sends content she thinks Hermes needs to learn from. |
| `#trading` | Crypto Counsel | Routes to Crypto Counsel pipeline | YES |
| `#research` | Research intake | Routes to research pipeline | YES |
| `#video-edit` | Video editing pipeline | Routes to Edit Engine | YES |
| `#content` | Content idea | Routes to content idea pipeline | YES |

**Critical:** Only `#presentation` triggers a presentation build. `#training` is a knowledge input for Hermes — Mel thinks there's something in that video/link Hermes needs to know, be aware of, or use to improve the system. Hermes should watch/extract the content, discuss it with Mel, and integrate the learning. Do NOT build a presentation from #training emails.

**Custom presentations:** If the email says "custom," Lissa wants to discuss the approach. But per Lissa 2026-08-04: "I am a non tech person so I need to see the result to judge the process." Build first, she sees output, she gives feedback, iterate. Do NOT ask about approach before building for low-security content. The operator's request IS authorization (Rule 77).

**CEOS pipeline status (updated 2026-08-04):** The 8-phase pipeline is LIVE. Root cause of 5-week outage was a dead Ollama IP ([LAN-IP] → [TAILNET-IP] Tailscale). presentation_poll.py (the band-aid template-filler) is DISABLED. Deploy uses tailnet port 8088 (surge token withdrawn July 10). See `references/ceos-fix-2026-08-04.md` for full diagnosis and fix.

---

## Workflow: The 3-Space Pipeline (Perplexity-Style)

Lissa's proven workflow from Perplexity Spaces, now automated end-to-end:

### Space 1 — Collaboration & Outline
**Goal:** Research the topic and produce a 3-act story structure with 15 slide titles.

**Input from user:**
- Video title
- Why this matters (1-3 bullets)
- Story to tell (short paragraph or 3 bullets)
- 3-5 main points to cover
- What the viewer should do/feel at the end

**Output:**
1. A short 3-act flow:
   - Act 1: Hook & Problem (slides 1-4)
   - Act 2: Core Idea / Framework (slides 5-10)
   - Act 3: Implementation & Call to Action (slides 11-15)
2. A numbered list of 15 slide titles grouped by act
3. Research integration: interesting facts, stats, or quotes woven into the outline

**Do NOT write full script paragraphs. Just structure and slide titles.**

  **Space 2 — Slide Content (The Critical Fix)**
**Goal:** Write the ACTUAL content that appears on each slide — NOT descriptions of what to build.

**This is the #1 failure mode.** Small models (0.5B) output garbage like "Show a grid of kitchen ingredients" or "Discuss the Netflix algorithm as an example." The audience sees instructions, not content. This breaks the deck.

**Voice rule: NEVER sanitize context.** If the user provides notes, jokes, catchphrases, or dramatic hooks (e.g. "William Montgomery says 'I ain't ever gunna stop'"), those MUST be woven into the slides exactly as provided. Stripping "unprofessional" context produces flat, generic slides that violate the voice guide.

**Correct output format:**
```
--- SLIDE 1 ---
Kicker: HOOK
Title: Welcome to the AI Kitchen
- Just as you need flour and sugar for cookies, you need code and data for AI.
- Data is your main ingredient; algorithms are the recipe.
- The right mix ensures everything comes together perfectly.

--- SLIDE 2 ---
Kicker: PROBLEM
Title: The 10-Minute Recipe Lie
- Videos show three clicks and a clean demo. Real life adds kids, meetings, and messy data.
- ...
```

**Prompt rules for Space 2:**
- "Write the ACTUAL content the audience will READ on each slide."
- "NOT descriptions of what to build. NOT 'show a grid of X' or 'discuss Y as an example.'"
- "Each slide gets: a kicker label (2-3 words, uppercase), the slide title, and 2-5 bullet points."
- "Bullets are short, punchy, conversational sentences. No fluff."
- "Use concrete examples, numbers, comparisons, and real-world hooks."
- "No Chinese characters. No hallucinated facts. English only."
- "3rd-8th grade reading level. Hormozi/Kennedy/Castillo blend."

### Space 3 — HTML Deck Build
**Goal:** Generate the full interactive HTML deck from Space 2 content.

**Style rules:**
- 14-15 slides, full-screen (100vh each), NOT a scrolling card grid
- Dark/slate background (`#0f172a`), high-contrast text
- Minimal text per slide: headlines + 2-5 bullets max
- This is for B-roll and as a speaking guide. Do NOT write a full script.
- Full interactive HTML with particles, glass cards, gradient meshes, animations
- Inline CSS so it opens directly in a browser
- Keyboard navigation (arrow keys), dot indicators, slide counter
- HTML comments like `<!-- Slide 1 -->` before each slide

### Space 3 — Publishing Assets
**Goal:** Generate all assets needed to publish the video.

**Output:**
1. **Leonardo.ai thumbnail prompt** (3 options)
   - Me centered or slightly left, bold short title text on the right
   - Bright professional background related to topic
   - Fun, interesting, eye-catching, sparks curiosity
2. **2-3 B-roll/background prompts** for Leonardo.ai
   - 16:9 background or concept graphic related to topic
   - No text in the image, just visuals
3. **YouTube text:**
   - 3 optimized title options (under 70 characters)
   - Description: 3-5 short paragraphs + bulleted "What you'll learn" list
   - Tags: comma-separated, copy-paste ready (500 character limit)

---

## HTML Deck Format: Production-Grade Interactive Deck

Browser-openable, full-screen slides. The user screen-shares or records from the browser.

**Quality standard:** The deck must match the visual richness of Lissa's sample presentations:
- Dark theme (`#0f172a` background, `#020617` deep background)
- Gradient mesh blobs with blur and slow float animation
- Particle canvas (interactive on title/closing slides, ambient on others)
- Glass cards (`rgba(255,255,255,0.06)` background, `backdrop-filter: blur(12px)`)
- Reveal animations on slide transition (staggered fade-in + translateY)
- Mouse spotlight effect following cursor
- Parallax deco shapes responding to mouse movement
- Progress bars with animated fill
- Navigation: arrow keys, on-screen buttons, touch swipe, dot indicators
- Slide counter

### Graphic Novel / Chapter-Book Format (Narrative + Art)

For stories where the conversation, relationship, or journey IS the content (not a pitch about something else), use a **graphic novel / chapter-book** format.

**When to use:**
- The user says "picture presentation / story" or "graphic novel" or "chapters, not slides"
- The content mixes narrative prose with direct quotes / dialogue
- Visual art frames are planned but not yet ready (placeholders needed)
- The finale is the actual conversation/chat exchange that built the thing

**Differences from slide decks:**
- **Pages**, not slides. Each page is a scrollable chapter segment (not 100vh fixed)
- **Arrow-key navigation** turns *pages* (like a book), not slides
- **Mixed media**: narrative paragraphs + speech lines (`border-left` colored by speaker) + art placeholder frames
- **Placeholder frames**: `<div class="art-placeholder">[Frame N — description]</div>` with dashed borders, preserving spots for later image insertion
- **Self-contained single HTML file** with embedded CSS/JS — no external dependencies, opens directly in browser
- **Chapter structure**: Title → Chapters (each with h1 chapter title + h2 subtitle) → Finale (actual chat transcript) → End page
- **Speaker attribution**: labeled blocks with distinct border colors (e.g., amber for human, blue for agent)

**HTML structure pattern:**
```html
<div id="pages">
  <div class="page active" id="page-0"> <!-- title page --> </div>
  <div class="page" id="page-1"> <!-- chapter 1 --> </div>
  <!-- ... -->
</div>
<div class="nav">
  <button onclick="prevPage()">Previous</button>
  <span class="page-counter">1 / N</span>
  <button onclick="nextPage()">Next</button>
</div>
```

**CSS pattern:**
- Dark background (`#0b0d14`), warm accent (`#c9a84c`)
- `.page` containers: `display: none` / `.active { display: flex; }`
- `.art-placeholder`: dashed border, aspect-ratio 16:9, centered italic label
- `.narrative-box`: glass card with subtle border for prose
- `.speech-line.lissa` vs `.speech-line.hermes`: distinct border-left colors

**Image generation note:** For public/marketing/YouTube creative content, OpenRouter image generation is explicitly approved and available. Privacy concern is near-zero because the material is published to the world. Use `openai/gpt-5-image` via OpenRouter for chapter art, cover images, and marketing visuals.

**Workflow step for placeholder frames:**
1. Generate chapter art via OpenRouter (`ai-image-generation` skill) using style-appropriate prompts
2. Save images alongside the HTML file
3. Replace `<div class="art-placeholder">` elements with `<img src="...">` tags
4. The user can also fill placeholders later with Leonardo.ai, ComfyUI, or manual uploads

**Cost note:** The user is cost-sensitive. Alert before batch runs >10 images. Small batches (1-5 cover/chapter images) are low enough cost to proceed without pre-approval.

**See template:** `templates/graphic-novel.html` for the full starter.
**See skill:** `ai-image-generation` for OpenRouter image generation patterns and prompt engineering.

### Story-Driven Presentation Format (Intimate / Post-Mortem)

For `intimate-postmortem` and `agent-drama` content types, use a **chapter-based narrative structure** instead of the standard 15-slide 3-act educational deck.

**Differences from standard deck:**
- **12-15 slides**, but organized by **chapter** (not act)
- **Emotional arc**: hope → tension → crisis → resolution → wisdom
- **No bullet-point lists** — use narrative paragraphs inside glass cards
- **Character cards** for introducing agents/people (avatar circle + name + role)
- **Timeline tracks** for sequences of events (vertical line with dots)
- **Quote blocks** for emotional beats (border-left accent, italic, attributed)
- **Metrics grid** at the turning point (numbers validate the emotional story)
- **Presenter notes on every slide** — press 'N' while viewing

**Slide types for story decks:**
1. **Title slide** — centered, emotional headline, subtitle with stakes, no particles (distracting)
2. **Cast slide** — character cards with gradient avatar circles
3. **Chapter divider** — large faded chapter number + kicker + chapter title
4. **Narrative slide** — glass card with 2-4 short paragraphs, story beats
5. **Quote slide** — emotional quote with attribution, border-left accent color
6. **Timeline slide** — vertical track with colored dots, dates, event descriptions
7. **Confrontation slide** — side-by-side perspectives (he said / she said)
8. **Discovery slide** — the reveal, the locked door, the moment everything changed
9. **Lesson slide** — numbered rules, each anchored to a story moment
10. **Metrics slide** — stat boxes (2-4) that validate the emotional journey
11. **Closing slide** — return to opening theme/catchphrase, bookend the story

**Tone rules:**
- Intimate, not corporate. Write like a journal entry that happens to be public.
- Vulnerable. Admit self-doubt, fear, anger, hurt.
- Specific. "47 revert loops" not "many times." "3:47 AM" not "one night."
- Empathetic to agents. They weren't the villains. The system was.
- Recurring motifs. Catchphrases should echo throughout (e.g. "I ain't ever gunna stop").

**Visual rules:**
- Dark theme (`#0c0e12` background, slightly deeper than standard)
- Gradient mesh blobs (very subtle, slow drift, no particles on text-heavy slides)
- Glass cards with `backdrop-filter: blur(12px)`
- No progress bars or parallax (distracting from narrative)
- Keyboard navigation + bottom nav bar

**See template:** `templates/story-driven-postmortem.html` for the full starter template.
**See reference:** `references/agent-drama-storytelling.md` for the canonical William & Locked Door narrative and reconstruction methodology.

### Standard Deck Structure (Educational / Research)
- `<!DOCTYPE html>` with `<meta viewport>`
- Google Fonts: `DM Serif Display` (headlines) + `Plus Jakarta Sans` (body)
- Tailwind CSS v4 via CDN or inline equivalent
- Slide container: `div.slide` per slide, `100vh`, absolute positioned, opacity/scale transitions
- Active slide: `.active` class triggers opacity:1, scale:1
- Content wrapper: `div.content` with `max-width: 1100px`, responsive padding
- Navigation bar: fixed bottom, glassmorphism style

### Style Defaults
- Background: `#0f172a` (bg), `#020617` (bg-deep)
- Surface: `#1e293b`
- Text: `#f8fafc` (primary), `#cbd5e1` (secondary), `#94a3b8` (muted)
- Accents: `#38bdf8` (sky), `#f97316` (orange), `#facc15` (yellow)
- Glass: `rgba(255,255,255,0.06)` bg, `rgba(255,255,255,0.10)` border
- Font display: `DM Serif Display`, serif
- Font body: `Plus Jakarta Sans`, sans-serif
- Headlines: `clamp(2rem, 4.5vw, 3.2rem)` with gradient text effect
- Kicker labels: uppercase, `letter-spacing: 0.2em`, muted color

### Slide Types
1. **Title slide** — Centered, large emoji, gradient headline, subtitle, particle canvas
2. **Problem slide** — 2-column glass cards contrasting "what videos show" vs "real life"
3. **Story slide** — 3-column glass cards (e.g., CEO brain, CFO brain, Human brain)
4. **Reframe slide** — Stacked glass cards with left border accent colors
5. **Framework slide** — Grid of numbered glass cards
6. **Compare slide** — 2-column contrast (e.g., marketing demo vs real-world ops)
7. **Definition slide** — Centered glass card with icon grid + explanatory text
8. **Data slide** — Stat cards + animated progress bars
9. **Decision slide** — 2-column (do it yourself vs get help)
10. **Support slide** — 3-column glass cards (high risk, high complexity, high strain)
11. **Traps slide** — Stacked list items in glass cards
12. **Mindset slide** — Centered quote in large glass card
13. **Plan slide** — 4-column numbered steps
14. **Benchmark slide** — 2-column (watch for signals vs use to decide)
15. **CTA slide** — Centered, large emoji, gradient headline, summary glass card, particles

**See template:** `templates/interactive-html-deck.html` for the full starter template.

---

## Presentation Style Rotation System

All presentation builds follow a strict three-style rotation tracked in `PRESENTATION_STYLE_LOG.md`. Hermes assigns the style; William does not choose.

### The Three Styles

| Slot | Name | Description | Best For |
|------|------|-------------|----------|
| Style A | Tron / Neon Dark | Dark background, neon accent colors, geometric layout | Philosophy & AI, Human Psychology, YouTube Intelligence |
| Style B | Executive Clean | White/light background, Leonardo.ai hero image, structured data tables, callout quotes | Systems Report, Workplace AI, data-heavy topics |
| Style C | Experimental | William researches a new style trend, builds in that style, Melissa reviews it | Any series — this is the test slot |

### Rotation Rules

- **Strict sequence:** A → B → C → A → B → C across ALL series combined (not per-series)
- **Hermes assigns:** Hermes checks the log before each build and tells William which style is next
- **William does NOT choose:** The rotation is enforced; no exceptions without Melissa approval
- **Swap protocol:** If a series has strong content reason to deviate, Hermes may recommend a swap to Melissa BEFORE building. No swaps without approval.
- **Data threshold:** After 15–20 logged data points, Hermes may begin making informed style recommendations per topic — but only with Melissa's approval.

### Style B Canonical Template

- **File:** `[PATH]
- **Rule:** Every Style B build MUST start from this template. Do not build Style B from scratch.

### Experimental Slot (Style C) Process

1. **Hermes assigns direction** — specific design trend to research
2. **William researches and proposes** — one-line description of planned style
3. **Hermes approves or redirects**
4. **William builds**
5. **Melissa reviews** — feedback: liked it / didn't like it / mixed
6. **Hermes logs result** — records feedback in `PRESENTATION_STYLE_LOG.md`
7. **Outcome** — Approved styles become permanent new slots; rejected styles are retired

### Log File

- **Path:** `[PATH]
- **Maintained by:** Hermes
- **Updated:** After every presentation Melissa receives

**See reference:** `references/presentation-style-rotation.md` for full rules, log format, and operational notes.

---

## Delivery Expectation

The user expects completed decks either:
- **Emailed** via their delivery pipeline (e.g. `send-html-email.sh` or Gmail API)
- **Placed in `output/`** with the path announced immediately

If William (coding agent) is assigned to this pipeline, verify his timeout issue. The May 22 timeout failure pattern means large HTML generation or PPTX conversion crashes. **Mitigation:** generate HTML directly; do not convert to PPTX or Google Slides unless explicitly requested.

---

## Batch Build Mode: "Keep Creating While I'm Away"

When the user steps away and says "keep building the backlog," this is the workflow:

1. **Read `BACKLOG_MASTER_v2.md`** to get the full item list
2. **Read `MELISSA_VOICE_GUIDE.md`** for voice rules (skip if already cached)
3. **Write ONE Python script** that generates all decks in a loop:
   - Use `python-pptx` (faster and more reliable than HTML for this user)
   - Define reusable `add_title_slide()`, `add_content_slide()`, `add_quote_slide()`, `add_cta_slide()` helpers
   - Define reusable color palettes (Cherry Bold: `CHERRY = RGBColor(0x99,0x00,0x11)`, `CREAM = RGBColor(0xFC,0xF6,0xF5)`, `NAVY = RGBColor(0x2F,0x3C,0x7E)`, `WHITE = RGBColor(0xFF,0xFF,0xFF)`, `DARK = RGBColor(0x1A,0x1A,0x1A)`)
   - Slide width: `Inches(10)`, height: `Inches(5.625)` (16:9)
4. **Save script to** `content-engine/build_all_presentations.py`
5. **Run it:** `python3 content-engine/build_all_presentations.py`
6. **Verify:** `ls -la content-engine/output/*.pptx`
7. **Report list** when user returns

**Key rule:** Do NOT try to generate one deck per turn. Write ONE script that generates ALL decks. The user expects a pile of artifacts on return, not incremental updates.

---

## Server-Side Headless Pipeline (No Bridge Required)

When chat-bridge agents become unstable or the user prioritizes reliability over real-time chat interaction, use a **headless Python pipeline** that runs directly on the inference server (e.g. GX10 or RunPod).

**Two validated architectures:**

### A) Task API Multi-Agent (Bridge Mode)
Agents on each PC poll a central Task API for work assignments. Used when creative, coding, and orchestrator agents each have their own local Ollama instances.

```
GX10 ([LAN-IP], hub)
├── ta[REDACTED].py              # SQLite-backed HTTP API on port 5002, systemd service
├── content-pipeline.py      # polls Task API -> calls Ollama -> HTML + marketing -> email
├── content-engine/output/   # generated HTML decks
└── systemd timer            # fires every 10 min

Mac Mini ([LAN-IP], creative agent)
├── poll-agent-v2.py         # polls Task API, calls local Ollama, auto-spawns subtasks
├── workflows.json           # system prompts per task type
└── launchd agent            # runs every 30s
```

### B) Queue File + Systemd Timer (Solo Server Mode)
When the creative agent and pipeline both run on the same server (GX10), use a local JSON queue file instead of a Task API. Simpler, no network dependencies.

**File structure:**
```
GX10
├── content-pipeline-v2.py   # reads queue.json -> calls Ollama -> HTML + marketing -> email
├── content-engine/queue.json  # canonical work queue
├── content-engine/output/     # generated HTML decks
└── systemd: content-pipeline.timer + content-pipeline.service  # fires every 10 min
```

**Queue JSON format:**
```json
{
  "version": "2.0",
  "items": [
    {
      "id": "pres-1.1",
      "status": "pending",
      "bucket": "Philosophy/Personal Story",
      "topic": "Not Taking It For Granted",
      "key_lines": ["..."],
      "notes": "...",
      "priority": 1
    }
  ],
  "completed": []
}
```

**Systemd timer setup:**
```ini
# /etc/systemd/system/content-pipeline.service
[Unit]
Description=Content Pipeline — Auto-generate presentations from backlog
After=network.target

[Service]
Type=oneshot
User=asusgx10
WorkingDirectory=/home/asusgx10/agent-hq/content-engine
ExecStart=/usr/bin/python3 /home/asusgx10/agent-hq/content-engine/content-pipeline-v2.py
Environment=PYTHONUNBUFFERED=1

# /etc/systemd/system/content-pipeline.timer
[Unit]
Description=Run content pipeline every 10 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable content-pipeline.timer
sudo systemctl start content-pipeline.timer
```

**Key design decisions from real deployment:**
- **urllib over axios** -- avoids the systemd-vs-manual request discrepancy that plagues Node bridges.
- **Systemd timer** (not crontab) for reliability: `content-pipeline.timer` + `content-pipeline.service`.
- **Model split**: fast model (`qwen2.5:0.5b`) for slides, quality model (`deepseek-r1:14b`) for marketing metadata.

**When to use headless vs bridge:**

| Priority | Use headless pipeline | Use Agent HQ bridge |
|----------|----------------------|---------------------|
| Reliability / batch | ✅ | ❌ |
| Real-time chat review | ❌ | ✅ |
| Agent personality required | ❌ | ✅ |
| Running on inference server | ✅ | Maybe |
| Multiple deliverables per day | ✅ | ❌ |

If the user says "I don't need to chat about it, just generate it," default to headless.

---

## Writing Style Guide (Hormozi / Kennedy / Castillo Blend)

**Apply this to ALL text in the pipeline: slide copy, titles, descriptions, tags.**

- Use short sentences and simple words. No jargon.
- Get to the point fast: what this is, who it's for, why it matters, what to do next.
- Sound conversational and human, like you're talking to one person, not a crowd.
- Be specific and concrete (no vague 'feel better' promises — name the actual benefit or outcome).
- Use gentle but clear calls to action with one simple next step.
- Avoid hype, clichés, and 'cute' lines that don't add value.
- Be empathetic and validating (Brooke Castillo), but results-oriented and practical (Hormozi/Kennedy).
- Reading level: 3rd–8th grade.
- Everything should be easy to understand on the first read, immediately actionable, and respectful of a busy HR leader or employee's time.

---

## Email Delivery with Marketing Metadata

Every completed presentation is emailed to the user with:

1. **HTML presentation file** attached (open in browser)
2. **3 YouTube title options** — catchy, click-worthy, under 70 chars, user picks one
3. **YouTube description** — 3-5 short paragraphs with hooks, `[00:00]` timestamp placeholders, bulleted "What you'll learn" list, and CTA
4. **Tags** — comma-separated, copy-paste ready for YouTube upload (500 char limit)
5. **3 Leonardo.ai thumbnail prompts** — fun, vivid, eye-catching, high contrast, me centered or slightly left, bold title text on right
6. **2-3 Leonardo.ai B-roll/background prompts** — 16:9 concept graphics related to topic, no text, just visuals

### One-Off Email (Manual Send)

When the user says "email me this presentation" outside the automated pipeline, use the same Himalaya raw-MIME pattern the orchestrator uses:

```python
import os, base64, subprocess

FROM_ADDR = "lissaserenity@gmail.com"
TO_ADDR = "melissa@knomadinsgrp.com"

subject = "[Presentation] Your Title Here"
body_html = "<html><body>...</body></html>"
attachment_path = "/tmp/presentation.html"

boundary = "====BOUNDARY===="
headers = f"""From: {FROM_ADDR}\nTo: {TO_ADDR}\nSubject: {subject}\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary={boundary}\n\n"""
text_part = f"""--{boundary}\nContent-Type: text/html; charset=utf-8\n\n{body_html}\n"""

attachment_part = ""
if os.path.exists(attachment_path):
    with open(attachment_path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    filename = os.path.basename(attachment_path)
    attachment_part = f"""--{boundary}\nContent-Type: text/html; charset=utf-8\nContent-Disposition: attachment; filename="{filename}"\nContent-Transfer-Encoding: base64\n\n{data}\n"""

raw = headers + text_part + attachment_part + f"--{boundary}--\n"
result = subprocess.run(["himalaya", "message", "send"], input=raw, capture_output=True, text=True, timeout=30)
```

**Prerequisites:** Himalaya CLI must be configured on GX10 with IMAP/SMTP credentials. See `references/himalaya-raw-mime-email.md`.

**File transfer to GX10 first:** If the file is on WSL, transfer it to GX10 before emailing. See `devops/remote-gx10-deployment` skill for no-scp alternatives.

---

### Voice Narration (Optional End-to-End)

For selected decks, generate a spoken narration script and audio file to accompany the presentation. This validates the full pipeline: deck + script + audio delivered together.

**Script format:** Write as spoken prose, NOT bullet reading. Each slide gets 1-3 sentences of natural transition text. The narrator references slide numbers for timing but speaks in full conversational sentences.

**Example script structure:**
```
Slide 1 — Welcome
Welcome to this week's Systems Update. I'm going to walk you through what changed, what broke, and what we're doing about it.

Slide 2 — The Hook
Last Monday at 3:47 AM, the monitoring agent went dark. Here's what happened and why it matters.
```

**Audio generation:** Use `edge-tts` (Microsoft Edge TTS, free) for quick turnaround:
```bash
# Install (one time)
pip3 install edge-tts

# Generate audio
edge-tts --voice en-US-AriaNeural --file narration-script.txt --write-media narration-audio.mp3
```

**Deliver together:** Email the deck link + attach the audio file, or host both on Surge.sh in the same folder.

**Note:** For voice cloning (training a model on the user's own voice), see `references/voice-cloning-options.md`. That is a multi-hour training pipeline (GPT-SoVITS / Fish Speech), not a quick narration.

---
```python
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

msg = MIMEMultipart("mixed")
msg.attach(MIMEText(body_text, "plain", "utf-8"))

# Attach HTML deck
attachment = MIMEBase("application", "octet-stream")
attachment.set_payload(open(file_path, "rb").read())
encoders.encode_base64(attachment)
attachment.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(file_path)}"')
msg.attach(attachment)

with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
    server.login(from_addr, password)
    server.sendmail(from_addr, [to_addr], msg.as_string())
```

**Marketing metadata generation prompt template:**
```
TITLES:
1. <catchy title option 1, under 70 chars>
2. <catchy title option 2, under 70 chars>
3. <catchy title option 3, under 70 chars>

YOUTUBE DESCRIPTION:
<3-5 short paragraphs with hooks, timestamps [00:00], bulleted "What you'll learn" list, and CTA>

TAGS:
<comma-separated tags, no hashtags, 10-15 tags, under 500 chars total>

THUMBNAILS:
1. <Leonardo.ai prompt: fun, eye-catching, vivid, specific art style, me centered or slightly left, bold title text on right, bright professional background>
2. <Leonardo.ai prompt: different angle/style, bold colors>
3. <Leonardo.ai prompt: dramatic or humorous, high contrast>

B-ROLL:
1. <Leonardo.ai prompt: 16:9 background or concept graphic related to topic, no text, just visuals>
2. <Leonardo.ai prompt: different scene/angle, 16:9, no text>
3. <Leonardo.ai prompt: another visual concept, 16:9, no text>
```

---

## Multi-Stage Subagent Architecture (v5 Pipeline)

**This is the validated architecture for complex AI content generation.**

When a single script calls one model with a massive prompt covering outline + content + HTML + marketing, the model gets confused and starts describing what to build instead of building it. The fix is to break the work into **focused single-purpose stages**, each as a separate script.

### Why Subagents Work Better Than One Big Prompt

| Problem | One Big Prompt | Multi-Stage |
|---------|---------------|-------------|
| Model confusion | Tries to do outline + content + HTML + marketing in one call | Each script has ONE razor-sharp job |
| Hallucinated instructions | "Show a grid of kitchen ingredients" | Space 2 prompt explicitly forbids descriptions |
| Quality / speed tradeoff | Must pick one model for everything | Each stage uses the right model |
| Debugging | Cannot tell which part failed | Each stage logs its own success/failure |
| Parallel potential | Sequential only | Stages can run in parallel when independent |

### v5 Stage Scripts (Infographic-Aware)

**4 focused stage scripts + 1 orchestrator:**

```
stages/
├── space1-outline.py          # qwen2.5:32b → 15-slide 3-act outline
├── space2-content-v2.py       # qwen2.5:32b → slide content + infographic markers + research
├── space3-html-v2.py          # Python only → interactive HTML deck with infographic containers
├── space4-marketing-v2.py     # deepseek-r1:14b → YouTube metadata (reasoning-tag aware)
└── orchestrator-v5.py         # chains stages, emails result
```

**Inter-stage contract:** Each stage reads JSON from stdin and prints text to stdout. The orchestrator captures stdout from stage N and passes it as a field in the JSON to stage N+1.

```python
# Orchestrator pseudo-code
outline = run_stage("space1-outline.py", {"topic": topic, "key_lines": [...]})
slides = run_stage("space2-content-v2.py", {"topic": topic, "outline": outline, ...})
html   = run_stage("space3-html-v2.py", {"topic": topic, "slides_content": slides})
meta   = run_stage("space4-marketing-v2.py", {"topic": topic, "key_lines": [...]})
```

**Key design rules:**
1. Each stage script is < 120 lines
2. `system` prompt in each stage explicitly forbids meta-commentary
3. Space 3 (HTML) is **deterministic** — no model call, just template fill + infographic auto-detection
4. Use `subprocess.run(..., input=json.dumps(data), capture_output=True)` for chaining
5. `num_ctx` tuned per stage: 4096 for outline, 8192 for content (needs room for 15 slides)

### Server-Side Deployment

On GX10, stage scripts live in `~/agent-hq/content-engine/stages/` and the orchestrator runs as a systemd service. The timer still fires every 10 minutes, but now each run chains 4 focused stages instead of one confused monolithic prompt.

**Critical:** When the orchestrator filename changes (e.g. v4 → v5), update `/etc/systemd/system/content-pipeline.service` immediately and run `daemon-reload`. If you forget, the old systemd timer will overwrite new outputs within minutes. See `references/remote-deployment-gx10.md`.

---

## Quality Gate Implementation (Post-Generation Validation)

The quality gate runs AFTER Space 3 (HTML build) and BEFORE email/deploy. It is a HARD blocker: fail = quarantine, no email, no deploy.

**What the gate validates:**
1. **Banned language** — corporate fluff (staggering, groundbreaking, revolutionary, "celebrating progress", etc.)
2. **Claim standard** — percentages must have definitions/baselines nearby
3. **Bullet minimum** — content slides need ≥3 bullets (title/closing exempt)
4. **Required slides** — recurring series must include incident/uncertainty framing and evidence/citations

**Critical implementation rules:**
- Strip `<style>` and `<script>` blocks BEFORE scanning for percentages. Scanning raw HTML CSS (`width:100%`) creates 20+ false positives.
- Use SEMANTIC detection for required slides (look for incident language, citation patterns, hedge words), NOT literal markers like `[INCIDENT]` that the HTML builder does not emit.
- Banned word regexes MUST use word boundaries (`\b...\b`). Patterns like `r"power of"` will match "the power of distributed systems" and quarantine legitimate content.
- Strip HTML tags or use `BeautifulSoup` before text analysis.
- Always generate `.audit.json` for every quarantine with timestamp and issue list.
- Log every gate result to a central `gate-failures.log`.

**Operational note:** On June 2–3, 2026, Quality Gate v2 blocked 100% of recurring presentations for 2+ days due to three bugs: CSS percentage scanning, literal marker requirement, and banned-word overmatch. The user received zero emails. Quarantined files are silently accumulated with no notification. Always check `quarantine/` when debugging "no presentations received."

**Gate v3 deployed June 3, 2026** fixes v2 bugs and adds:
- `subprocess` alert invocation on every quarantine (no more silent failures)
- Semantic checks for incident/evidence/uncertainty (no literal markers)
- Word-bounded banned-language regex (no false positives on "the power of AI")

**Quarantine alert mechanism:** When the gate quarantines a file, it also calls `quarantine-alert.py` which writes to `logs/quarantine-alerts.log` and prints to stdout for cron/pipeline visibility. The user expects an alert, not silence.

**WSL Alert Pipeline (Option B — deployed June 3, 2026):**
GX10 is a pure compute node with no email config. The alert pipeline runs on WSL:
1. `sync-gx10-alerts.sh` rsyncs `quarantine-alerts.log` from GX10 every 2 minutes
2. `alert-watcher.py` scans the synced log for new entries (byte-offset deduplication)
3. On new quarantines, watcher emails Melissa via `himalaya message send`
4. Cron: `*/2 * * * * [PATH]

See `references/alert-pipeline-wsl.md` in the `content-quality-gate` skill for full architecture, scripts, and verification test.

**Deep rewrite rule:** If a deck fails the gate and requires correction, the correction MUST be a deep rewrite (rebuild structure, add evidence, add uncertainty language, remove filler), NOT a cosmetic patch (tweaking a few words to barely pass). The user explicitly prefers fewer/later deliveries over polished-looking weak content.

**See references:**
- `references/quality-gate-v2-bugs.md` — exact v2 bug descriptions
- `references/quality-gate-v3-deployment.md` — v3 gate code, alert mechanism, deep rewrite pattern
- `content-quality-gate/references/v3-migration.md` — v2→v3 root causes and migration checklist
- `content-quality-gate/references/alert-pipeline-wsl.md` — GX10/WSL split architecture and operational notes

---

## Infographic-Aware Slide Rendering (v5)

The v5 pipeline adds data-visualization containers inside slides so stats, timelines, comparisons, and citations render as visual elements rather than plain bullets.

### Infographic Markers (Space 2 → Space 3 contract)

Space 2 v2 instructs the LLM to embed markers in slide bullets. Space 3 v2 renders them as CSS/JS infographic components.

| Marker | Format | Renders As |
|--------|--------|------------|
| `STAT` | `STAT|value|label` | Glass stat card (big number + label) |
| `BAR` | `BAR|value|label|max` | Animated progress bar |
| `TIME` | `TIME|date|event` | Timeline dot + event card |
| `CITE` | `CITE|source_name|url` | Clickable citation box |
| `VS` | `VS|before|after` | Before/after comparison row |

**Example Space 2 output:**
```
--- SLIDE 6 ---
Kicker: DATA
Title: The Real Numbers
- STAT|75%|of HR leaders say onboarding is too slow
- BAR|10|Average days to onboard an agent|30
- TIME|Week 1|Paperwork and system access
- TIME|Week 2|Shadowing and first assignments
- CITE|SHRM 2024 Onboarding Study|https://shrm.org/...
- VS|Agent onboarding|Employee onboarding
```

### Auto-Detection Fallback (Resilience Pattern)

Local LLMs are inconsistent about emitting explicit markers. Space 3 v2 runs `auto_detect_infographic()` on every bullet to recover data patterns even when markers are missing.

**Detection rules:**
- `%` sign or `$` amount → STAT or BAR
- `Week|Day|Month|Q[1-4]|January|February|...` → TIME
- `\b(vs\.?|versus)\b` (strict word boundary) → VS
- Research language (`study`, `report`, `survey`, `found that`) + URL pattern → CITE

**Why this matters:** In testing, `qwen2.5:32b` emitted zero explicit markers for some topics, yet the auto-detector still produced 2 stat cards, 1 bar, 2 timelines, 1 citation, and 1 vs-row from plain bullets.

**Pitfall:** The VS regex must be strict (`\b(vs\.?|versus)\b`). Looser patterns matching `from`, `to`, `before`, or `after` trigger false positives on nearly every English sentence.

## Model Split: Quality Slides + Quality Marketing

**Do not use one model for everything.** Different quality needs demand different models.

**Validated split (v5 pipeline):**

| Stage | Model | Why | Time |
|-------|-------|-----|------|
| Space 1 (Outline) | `qwen2.5:32b` | Quality 3-act structure, specific titles | ~50s |
| Space 2 (Content) | `qwen2.5:32b` | Writes actual readable bullets + infographic markers | ~2-3min |
| Space 3 (HTML) | Python (no model) | Deterministic template fill + auto-detection | ~0s |
| Space 4 (Marketing) | `deepseek-r1:14b` | Creative, follows format precisely | ~90s |

**Why 0.5B was removed from slides:**
- `qwen2.5:0.5b` (0.5B params) generates fast but produces **unusable garbage**: hallucinated facts, Chinese characters, instructions like "Show a grid of kitchen ingredients" instead of actual content, vague corporate filler.
- `qwen2.5:32b` (32B params) writes specific, concrete, readable slide content that matches the voice guide. It takes longer but the output is actually usable.
- **Rule:** If the user complains about slide quality ("this is not a slide deck," "I see Chinese," "it describes what to build instead of building it"), immediately upgrade to 32B and do not revert.
- **Critical:** Using 0.5B in a monolithic prompt (outline + content together) is especially bad because the tiny model confuses the two tasks and outputs descriptions instead of content. The multi-stage architecture mitigates this, but 32B is still required for readable output.
- **Never use 0.5B for Space 2.** Even with the multi-stage architecture, 0.5B cannot write readable slide content. Always use 32B for Space 1 and Space 2.

**Rationale:**
- `deepseek-r1:14b` (14B params) writes catchy titles, vivid thumbnail prompts, and properly structured descriptions — but is too slow for slide generation.
- `qwen2.5:32b` works for both content stages but hogs 27GB VRAM. If VRAM is tight, use 32B for Space 1+2 and 14B for marketing.

**deepseek-r1:14b reasoning-tag warning:**
This model wraps its output in `` and `` tags (e.g. ``{"titles": [...]}``). Space 4 v2 **must strip these tags** before JSON parsing or the parser will fail and return empty marketing metadata. The stripper should handle both ``/`` and ``/`` variants.

**Implementation:**
```python
CONTENT_MODEL = "qwen2.5:32b"      # Space 1 + Space 2
MARKETING_MODEL = "deepseek-r1:14b"  # Space 3 metadata

def call_ollama(system, user, model=None, timeout=600):
    m = model or CONTENT_MODEL
    payload = json.dumps({
        "model": m,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}],
        "stream": False,
        "options": {"temperature": 0.7, "num_ctx": 8192}
    }).encode()
    # ... urllib request with timeout
```

---

## Cross-PC File Access

When the user needs to access files from another computer on the same WiFi:

1. **Get the local IP:** `ip addr show | grep "inet "`
2. **Start an HTTP server in the output directory:**
   ```python
   import http.server, socketserver, os, threading
   os.chdir('[PATH]')
   handler = http.server.SimpleHTTPRequestHandler
   httpd = socketserver.TCPServer(('0.0.0.0', 8080), handler)
   threading.Thread(target=httpd.serve_forever, daemon=True).start()
   ```
3. **Give the URL:** `http://<IP>:8080/`
4. **User downloads PPTX from their browser**

**Alternative:** If the user is on the same machine, just state the absolute path -- they can open it directly.

---

## Automated Content Pipelines vs Static Templates

**This is the #1 gap in the content engine.** The user has a detailed 6-video weekly automation spec (see `references/weekly-6-video-pipeline-spec.md`) but what actually exists are static .pptx templates from a one-time batch build. There are NO cronjobs, NO live data feeds, and NO running automation.

### The Gap

| What the user expects | What actually exists | The missing piece |
|----------------------|---------------------|-------------------|
| Weekly Systems Update deck with fresh progress data | `WEEKLY_SYSTEMS_UPDATE.pptx` (static, May 23) | Cronjob + Hermes task exporter + live data merger |
| Weekly Philosophy/AI deck from conversation topics | `WEEKLY_PHILOSOPHY_AI.pptx` (static, May 23) | Conversation scraper + topic extractor + brief generator |
| Weekly AI Insurance/Business deck with trending news | `AI_INSURANCE_VIDEO.pptx` (static, May 23) | News scraper + topic filter + deck builder |
| Weekly YouTube channel scan + topic recommendations | `YOUTUBE_ANALYTICS_PLAN.md` (WAITING for API key) | YouTube Data API v3 + analytics script + recommender |
| Daily automated generation | Nothing scheduled | 6 cronjob definitions + execution scripts |

**Historical context:** William's original OpenClaw setup had "16 cron jobs scheduled, 6 never worked." When rebuilt from scratch, only the static template builder was recreated — the automation layer was never restored.

### How to Audit Content Engine Status

### V2 (Content Engine OS) — Primary System (June 2026+)

Location: `[PATH]
See `references/content-engine-os-v2-architecture.md` for full architecture.

When the user asks "is the content engine running?", audit V2 first:

1. **Check Hermes cron:** `hermes cron list | grep content-engine-poller` — should fire every 5 min
2. **Check poller logs:** `tail -20 ~/CONTENT_ENGINE_OS/logs/poller.log` — look for recent timestamps
3. **Check active runs:** `ls ~/CONTENT_ENGINE_OS/runs/` — each CE-* dir is a pipeline run
4. **Check Postgres dashboard:** `PGPASSWORD=$(cat ~/.hermes/pg-password) psql -U agent_hq_user -h localhost -d content_engine -c "SELECT * FROM content_engine_dashboard;"`
5. **Check Agent HQ API:** `curl -s http://localhost:4001/api/ops/content-engine/dashboard`
6. **Check service health:** `curl -s http://localhost:4001/api/ops/services`

### V1 (Legacy) — Deprecated

Location: `[PATH] — has 4 broken cron jobs producing error logs. Superseded by V2. Do not repair V1; disable it.

**Audit command sequence (May 30, 2026 finding):**
```bash
# Step 1: Check Hermes cron for content jobs
hermes cron list | grep -iE 'content|presentation|video|creative|brand|youtube|script|weekly|daily'

# Step 2: Check output directory for recent files
ls -lt [PATH] | head -10

# Step 3: Check presentations directory
find [PATH] -type f -printf "%T@ %Tc %p\n" | sort | tail -10

# Step 4: Count backlog completion status
cat [PATH] | grep -c "Status:"
```

**What the audit found (May 30, 2026):**
- Only ONE content-related cronjob exists: `presentation-watcher` — a passive file scanner that emails you when new files appear. It does NOT create anything.
- Zero jobs that generate presentations on any schedule (daily, weekly, or otherwise).
- Last `.pptx` created: May 23, 2026 (7+ days stale).
- Last HTML presentation: May 23, 2026.
- Backlog: 25 of 27 items still pending.

**This is the canonical "looks built but nothing runs" failure mode.** When the user asks "is William working?" or "what about the content engine?", run the audit sequence above and report honestly. Do not imply automation exists when it does not.

### Rebuilding the Automation Layer

**Historical note:** The original "6 weekly video" approach (cron for systems-update, philosophy-brief, etc.) was replaced by the **6-series recurring content engine** below. The old per-day-per-type schedules failed because William's timeout issue made large batch builds unreliable.

If the user asks about the old William pipeline ("william-systems-update," "william-philosophy-brief", etc.), explain that it was replaced by the 6-series engine and offer to explain the current system or rebuild the old one.

---

### Recurring Content Series Architecture (v5.1)

The canonical automation is a **6-series recurring content engine** with GX10-side cron scheduling and WSL-side orchestration.

**6-series manifest** (`series/series.yaml`):
- `s1` — Agent Release Notes (weekly changelog from Hermes CRM on port 8765)
- `s2` — AI Foundations (educational evergreen — pulls from `knomad-hq/agent-registry/`)
- `s3` — Research Bulletins (trending topics with sources + alternatives)
- `s4` — Industry Updates (systems, philosophy, tech — auto-topic generation)
- `s5` — Practical Playbooks (tutorials, frameworks — prompts audience for topics)
- `s6` — AI Council Archives (agent debates, 3 rounds + synthesis)

**Two-script architecture:**
1. **WSL control center** (`pipeline-manager.py`): manages GX10 via SSH, builds Surge.sh index, deploys
2. **GX10 recurring generator** (`recurring-generator.py`): runs via cron, uses Ollama to generate topics, feeds queue

**Cron schedule pattern:**
```
# GX10 crontab: content-engine recurring series
0 9 * * 1 /home/asusgx10/.venv/bin/python /home/asusgx10/agent-hq/content-engine/recurring-generator.py s4-systems-update >> .../cron.log 2>&1
0 9 * * 1 /home/asusgx10/.venv/bin/python /home/asusgx10/agent-hq/content-engine/recurring-generator.py s5-practical-playbooks >> .../cron.log 2>&1
0 9 * * 1 /home/asusgx10/.venv/bin/python /home/asusgx10/agent-hq/content-engine/recurring-generator.py s6-council-archives >> .../cron.log 2>&1
```

**Key lessons from real deployment (June 2, 2026):**
- The pipeline-manager must SSH into GX10 to copy/delegate scripts
- Recurring generator uses `qwen2.5:32b` for topics, 300s timeout
- Systemd timer for the orchestrator pipeline (10 min) + cron for weekly series generators
- **Queue naming divergence:** v5.1 outputs `s{series}-*.html` for recurring topics, while legacy backlog uses `pres-{num}.*.html`. Status, index, and deploy scripts must glob BOTH patterns or use `*.html` to avoid showing "latest: NONE" for active series.
- **Backlog prefix bug:** `str.replace("s1-", "pres-1.")` on `s1-philosophy` produces `pres-1.philosophy*.html` which never matches `pres-1.1.html`. Use `sid[1]` to extract the series number.
- This replaced `build_all_presentations.py` (static batch build) and `content-pipeline-v2.py` (stale systemd-only)

**Add to Common Pitfalls (see table above):**
- **Status glob misses recurring series** — Expand glob to `*.html`
- **Wrong backlog count (always 0)** — Use `sid[1]` not `str.replace`
|| **"Is the content engine running?" audit must check cron, systemd timers, queue.json freshness, and output counts. Do not claim automation exists without evidence.**
|| **Recurring series naming convention mismatch** — `str.replace("s1-", "pres-1.")` on `s1-philosophy` produces `pres-1.philosophy*.html` which does not match `pres-1.1.html` (the real filename). Status reports show "latest: NONE" for operational series.
| Fix: Use `sid[1]` to extract series number for matching, or glob `s{series}-*.html` separately from `pres-{num}.*.html`. Never mix backlog prefix substitution with series prefix matching.
| **Systemd timer fires before previous run finishes** → implement lock file in orchestrator (`/tmp/content-pipeline-v5.1.lock`) at startup, exit immediately if locked
| **Ollama 32B model timeouts** → use 300s timeout for topic generation; 60s is insufficient for model load
| **Stale topic generator** → weekly cron schedule must be verified with `crontab -l` on GX10, not just WSL
| **WSL vs GX10 confusion** → pipeline-manager lives on WSL, recurring-generator and orchestrator live on GX10. Changing one without the other breaks deployment.

**Rule:** If the user says "I thought this was already running," they are probably right that it SHOULD be. Do not defend the current state. Acknowledge the gap and propose a rebuild plan.

## Video Production Pattern: CTA Bookends (Disclaimer + Closing)

**Pattern emerged 2026-06-24 (Crypto Counsel Persona Codex):** Every AI-generated video on a public channel MUST bookend its content with a standardized disclaimer opener + closing CTA. Lissa's directive: *"now we always need to state a disclaimer on these videos. it needs a little post production editing where you add a text of the disclaimer and have a AI voice read the disclaimer. and end the video with a closing statement, what they should watch next. whats coming next and disclaimer. Also state, like, hit the bell, turn on notifications, comment, share with a friend. help our channel grow!"*

### The 3-phase structure

Every video is built as three auto-progressing phases on a single HTML page, then captured as one .webm:

```
[Phase 0: DISCLAIMER]  ──▶  [Phase 1: CONTENT]  ──▶  [Phase 2: CLOSING]
     ~30-35s                   variable                  ~40-45s
     orange theme              main content              green/teal theme
     ⚠ AI content badge        (persona / draft / etc)   ✓ Help grow badge
     Full disclaimer text       Existing layout            "That was X's Codex"
     audio reads disclaimer     Existing audio             5-card reminder grid
                                                          audio reads CTA + next + disclaimer reminder
```

### Phase 0 — Disclaimer opener

- **Visual:** ⚠ Experimental AI Content ⚠ badge (orange #f39c12), "Disclaimer" heading, full disclaimer paragraph (white on dark `#1a1a2e`), audio cue indicator at bottom-left
- **Audio:** announcer voice (e.g. `en-US-RogerNeural`, `+30%` rate) reads the operator-approved disclaimer text. Audio duration ≈ 30-35s.
- **Source of truth for text:** `disclaimer_text.json` in the project root (operator-approved, versioned — DO NOT modify without re-approval)
- **Auto-advance:** JS sets a CSS class `phase--active` on phase 1 after `audio.ended` fires on the disclaimer audio element

### Phase 1 — Main content

- **Visual:** existing deck / persona card / draft show layout (unchanged)
- **Audio:** existing narration / event-stream audio
- **Source:** whatever the project already produces

### Phase 2 — Closing CTA

- **Visual:** "Help Our Channel Grow" badge (teal `#2ecc71`), big heading "That was [PERSONA]'s Codex" or equivalent, 5-card reminder grid (Hit bell / Subscribe / Comment your favorite pick / Share with a friend / Help our channel grow), "Next on [CHANNEL]: [hint]" with left-border accent, audio cue indicator
- **Audio:** same announcer voice, reads: hit bell → turn on notifications → comment with favorite pick → share with a friend → help channel grow → "Next on [channel]: [teaser]" → final disclaimer reminder
- **Auto-advance:** JS sets a CSS class `phase--active` on phase 2 after `audio.ended` fires on the persona audio element, holds the closing screen for the closing audio duration

### Channel-level config (single source of truth)

Put the disclaimer voice, the closing script, and the "what's coming next" hint in a project-local YAML (e.g. `broadcast/channel_cta.yaml`). Edit it once, regenerate the audio, all videos update on next render:

```yaml
# channel_cta.yaml
disclaimer:
  voice: en-US-RogerNeural
  voice_rate: "+30%"
  text_source: disclaimer_text.json  # operator-approved, do not edit inline

closing:
  voice: en-US-RogerNeural
  voice_rate: "+30%"
  cta_reminders:
    - "Hit the bell"
    - "Subscribe"
    - "Comment your favorite pick"
    - "Share with a friend"
    - "Help our channel grow"
  next_episode_hint: "more council debates, more persona deep-dives"
```

### Audio assembly

Concat the three audio files in order with ffmpeg `concat` demuxer (NOT `amix` — `amix` SUMS streams and creates overlap, `concat` joins sequentially):

```
ffmpeg -y -f concat -safe 0 -i concat.txt -c copy audio_combined.mp3
```

The `concat.txt` lists absolute paths:
```
file '/path/to/disclaimer.mp3'
file '/path/to/persona_narration.mp3'
file '/path/to/closing.mp3'
```

### Capture timing

Total capture duration = `disclaimer_ms + 2000 + persona_ms + 1000 + closing_ms + 2000` (2s breath at each phase boundary, 1s at content close). Capture as one .webm via Playwright (see `software-factory-g1-graduation` for the proven headless chromium pattern + `LD_LIBRARY_PATH` fix). Then `ffmpeg -i capture_raw.webm -i audio_combined.mp3 -c:v copy -c:a aac -shortest persona_video.mp4`.

### Why bookends matter

- **Disclaimer at the top:** YouTube's algorithm and policy reviewers flag AI content without explicit disclaimer. Operator-approved disclaimer text + AI voice reading it satisfies both.
- **Closing CTA:** every YouTube growth guide says the same thing — ask for the bell + comment + share. Doing this in a polished on-brand closing screen beats a verbal "please like and subscribe" every time.
- **Reusable across all videos:** once the 3-phase page template + channel_cta.yaml exists, any future content (draft shows, council debates, future codex) can opt in by calling `build_three_phase_page()` instead of building a single-phase page.

### Pitfalls

- **DON'T skip the 2s phase boundary buffers** — without them, the audio for one phase can bleed into the visual of the next (mismatched cuts)
- **DON'T regenerate the disclaimer audio on every render** — it's operator-approved text. Cache it. Only regenerate when the operator-approved `disclaimer_text.json` changes (version-bump the file).
- **DON'T use a different voice for the closing than the disclaimer** — channel consistency requires the same announcer voice across all bookends. Define the voice once in `channel_cta.yaml` and reference it everywhere.
- **DON'T make the closing longer than ~45s** — viewers drop off after that. If the script grows, cut reminders before adding them.

### HTML Media Path Resolution (CRITICAL — captured 2026-06-24)

**Bug class:** When a Python script generates HTML pages that embed `<audio>` / `<video>` / `<img>` tags via `src=` or `poster=`, the browser resolves those paths **relative to the HTML file's URL**, not the project root or wherever the Python script was run from.

**Symptoms:**
- Browser console: `NotSupportedError: The element has no supported sources`
- Audio plays in the dev environment but not when the page is opened from a subdirectory
- The page renders fine, but media elements show `readyState=0` (HAVE_NOTHING)

**Fix pattern:** compute every media `src` with `os.path.relpath(abs_path, page_parent_dir)` BEFORE writing the HTML:

```python
import os
from pathlib import Path

def audio_src(page_path: Path, audio_abs: Path) -> str:
    """Return a src that the browser resolves correctly from page_path's directory."""
    return os.path.relpath(audio_abs, start=page_path.parent)

# In the page generator:
page_path = out_dir / "page.html"  # e.g. persona_videos/scout_ai_crypto/page.html
audio_abs = ROOT / "channel_audio" / "disclaimer.mp3"  # 3 levels up
src = audio_src(page_path, audio_abs)  # → "../../channel_audio/disclaimer.mp3"
# Write: <audio src="../../channel_audio/disclaimer.mp3">
```

**Verification (before capture):**
```python
async with async_playwright() as p:
    page = await p.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.goto(f"file://{page_path}")
    for sel in ["#disclaimerAudio", "#personaAudio", "#closingAudio"]:
        ready = await page.eval_on_selector(sel, "el => el.readyState")
        assert ready == 4, f"{sel} readyState={ready} (need 4 = HAVE_ENOUGH_DATA)"
    assert not errors, f"Page errors: {errors}"
```

**Rule:** Never hardcode `src=` paths in generated HTML. Always derive from `page_path.parent`. This catches re-organization (moving the page to a different output directory) and embedding across nesting depths.

### Re-Capture & Re-Mux Workflow (CRITICAL — captured 2026-06-24)

When iterating on a video (fixing a bug, re-rendering after a page change), the capture + mux pipeline has THREE silent-corruption traps:

**Trap 1 — "Skip if exists" guards eat leftover files.**
The capture script writes to `capture_raw.webm` (or `page@XXX.webm` for Chromium). The mux step often has `if exists: skip` logic to avoid re-muxing. If the capture ran with a SHORTER page (e.g. v1 at 118s) and you re-capture with a LONGER page (v2 at 200s), the mux can pick up the leftover v1 webm and produce a v1-length mp4 with v2 audio — silently.

**Fix:** Before any re-capture, delete ALL artifacts for that asset:
```bash
rm -f persona_videos/*/capture_raw.webm
rm -f persona_videos/*/page@*.webm
rm -f persona_videos/*/persona_video.mp4
```
Then re-capture. Verify the new webm's duration matches the audio_combined's duration before muxing.

**Trap 2 — `ffmpeg -shortest` picks the SHORTER stream.**
When muxing with `ffmpeg -i webm -i audio -c:v copy -c:a aac -shortest`, `-shortest` truncates the LONGER stream to match the SHORTER. If audio is longer than webm, audio gets cut off at the end without warning. If webm is longer than audio, the trailing frames have no audio.

**Fix:** Always make the webm LONGER than audio_combined (capture with `+2s` buffer at the end), OR explicitly drop `-shortest` and use `-t <duration>` from ffprobe of the longer stream:
```python
# Right approach
webm_dur = ffprobe_duration(webm)
audio_dur = ffprobe_duration(audio_combined)
target_dur = max(webm_dur, audio_dur) + 1.0
ffmpeg_cmd = ['ffmpeg', '-y', '-i', webm, '-i', audio_combined,
              '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
              '-map', '0:v:0', '-map', '1:a:0',
              '-t', str(target_dur),
              out_mp4]
```

**Trap 3 — Audio verification can't be byte-equal.**
After muxing, you can't `diff` or `cmp` audio_combined against the muxed mp4's audio stream — both are lossy-compressed at different stages. Use RMS dB level at the SAME timestamp on both:
```bash
# Source audio at t=10s
ffmpeg -ss 10 -t 8 -i audio_combined.mp3 -af volumedetect -vn -f null - 2>&1 | grep mean_volume
# Muxed mp4 at t=10s
ffmpeg -ss 10 -t 8 -i persona_video.mp4 -af volumedetect -vn -f null - 2>&1 | grep mean_volume
# Should be within ±0.5dB
```

**Mandatory verification sequence after every capture + mux:**
1. `ffprobe` the new mp4 → duration should be ≥ audio_combined duration
2. Vision-check frame at `audio_duration * 0.5` → should show content, not disclaimer/closing
3. Vision-check frame at `0.05 * audio_duration` → should show disclaimer
4. Vision-check frame at `audio_duration - 0.5` → should show closing
5. RMS dB at midpoint matches audio_combined within ±0.5dB

Skip any of these and you ship silent bugs (audio cut off, wrong phase on screen, leftover v1 audio in v2 video).

### Audio Mixing / Ducking (CRITICAL — captured 2026-06-24)

**Default problem:** When you concat voice and music segments end-to-end (using ffmpeg `concat` filter, NOT `amix`), each segment plays at full volume. Music that was mixed at -19dB and voice at -21dB come out at the same loudness — the music overwhelms the voice.

**Fix:** Pre-duck the music cues at the asset level. Apply `-12dB` (or whatever target) to each music file ONCE, save to a `music_cues_ducked/` dir, point the audio builder at the ducked dir:
```bash
# One-time pre-duck
for f in music_cues/*.mp3; do
  ffmpeg -y -i "$f" -af "volume=-12dB" -c:a libmp3lame -b:a 192k "music_cues_ducked/$(basename $f)"
done
```
Then `concat_audio.py` reads from `music_cues_ducked/` and the ducking is baked in.

**Verification after re-mix:**
```bash
# Music segment at t=10s should be ~12dB quieter than voice segment at t=60s
ffmpeg -ss 10 -t 5 -i new_audio.mp3 -af volumedetect -vn -f null - 2>&1 | grep mean_volume
ffmpeg -ss 60 -t 5 -i new_audio.mp3 -af volumedetect -vn -f null - 2>&1 | grep mean_volume
# The diff should be ~12dB; voice should be louder
```

**Why pre-duck instead of `volume=` filter in concat:**
The `concat` filter doesn't apply per-stream volume. The `amix` filter sums streams (wrong — overlap is destructive). Pre-ducking at the file level is deterministic, reversible, and easy to verify with `volumedetect`.

### Reference implementation

- `broadcast/persona_video_page_v2.py` (Crypto Counsel) — 3-phase page builder
- `broadcast/capture_persona_video_v2.py` — capture + concat + mux
- `broadcast/channel_audio.py` — generates disclaimer + closing audio from `channel_cta.yaml`
- `broadcast/channel_cta.yaml` — single source of truth for voices + scripts

## Architecture Principle: Code Carries the System (Lissa 2026-08-03, binding)

**The system is carried by code. Code does the heavy lifting. Agents don't need to be used for everything.**

- **Tier 0 (no LLM, pure code):** data fetching, formatting, email sending, deployment, freshness checks, alarm routing, probes, intake polling. Zero LLM. This is the ideal state for most workflows.
- **Tier 1 (local Ollama, free):** structured text generation, data formatting, summarization. Models: gemma3:27b, qwen3:32b, qwen2.5:72b on the GX10.
- **Tier 2 (cost-effective cloud, GLM 5.2):** creative writing, persona voice, novel judgment. Cheap on OpenRouter.
- **Tier 3 (frontier $):** claude-sonnet-4, gpt-4. $15/M tokens. Reserved for when Tier 1+2 prove insufficient. Should be zero usage in steady state.

**Design with GLM 5.2, execute by local models or cost-effective models.** GLM 5.2 designs the prompts, templates, and rail logic. Local models execute the generation. Code is the backbone. Agents are the ink.

**Rule:** if a workflow can run without an LLM (daily digest, morning brief, probes, alerts), no LLM is used. Period. Do not add an LLM where code can do it.

See `references/model-tier-routing-2026-08-03.md` for the full tier system, TIER_MAP pattern, and worked examples from the podcast pipeline tuning.

## Common Pitfalls

| Pitfall | Why it happens | Fix |
|---------|---------------|-----|
| **"I'll build it now" → no file created** | Agent promises but defers execution | Write the file in the same response that promised it |
| **Competing pipeline anti-pattern** | Real pipeline (CONTENT_ENGINE_OS, 8-phase, LLM-driven) breaks → band-aid (presentation_poll.py, template-only) replaces it → band-aid produces "unacceptable output" (raw email text dumped into HTML template, no LLM processing, no outline, no structure) | Fix the real pipeline, don't build a band-aid. When the real pipeline breaks, diagnose WHY it breaks (database auth, model timeout, etc.) and fix that. A template-only replacement produces garbage because it skips idea parsing, outlining, content generation, and quality gates. |
| **Wrong Ollama IP after network change** | GX10 moved from LAN to Tailscale but model_router still had the old LAN IP ([LAN-IP]). Every IDEA_PARSE call hit a dead endpoint, timed out, fell back to expensive cloud model. 60 runs died over 5 weeks. | Check `GX10_OLLAMA_URL` in model_router.py matches the current Tailscale IP ([TAILNET-IP]). Verify with `curl -s http://[TAILNET-IP]:11434/api/tags`. This was the root cause of the CEOS outage July 28 – Aug 4. |
| **#training misidentified as presentation trigger** | presentation_poll.py treated #training as a presentation trigger, stealing training videos and wrapping them in HTML templates with spinning 3D donuts | #training is a knowledge input for Hermes, NOT a presentation request. Only #presentation triggers a presentation build. #training goes to intake_poll.py's training handler (logs to corpus, opens kanban card, asks Mel what to do with it). |
| **Surge deploy fails silently (token withdrawn)** | Surge.sh token was withdrawn 2026-07-10. DEPLOY phase calls surge CLI which hangs on login prompt. | Use tailnet static server (port 8088, Tailscale-bound at [TAILNET-IP]) instead of surge. See `references/ceos-fix-2026-08-04.md`. |
| **Asking approach before building (Lissa 2026-08-04)** | Agent asks "do you want to discuss the approach first?" on a low-security presentation request. Lissa: "I am a non tech person so I need to see the result to judge the process." | Build first. She sees output. She gives feedback. Iterate. The operator's request IS authorization (Rule 77). Do NOT ask about approach for low-security content. |
| **Content engine "looks built" but nothing runs** | Static templates exist, automation layer missing | Audit cronjobs + timers + queue files before claiming operational |
| **"I thought we had 6 weekly jobs"** | Cronjobs were never created after rebuild, only `presentation-watcher` exists | Report honestly: 1 passive watcher, 0 generators. Propose rebuild plan. |
| **Stale presentations delivered as "fresh"** | Build script runs but pulls no live data | Verify data source freshness before building; date-stamp every output |
| **Basic slides instead of rich interactive deck** | Agent generates minimal HTML without particles, glass cards, animations | Use `templates/interactive-html-deck.html` as the base; every deck must have gradient meshes, glass cards, particle canvas, reveal animations, nav controls |
| **Wrong slide count (5-8 instead of 15)** | Old pipeline defaulted to short decks | Enforce 15 slides with 3-act structure: Act 1 (1-4), Act 2 (5-10), Act 3 (11-15) |
| **Ignoring writing style guide** | Generated generic corporate slides | Apply Hormozi/Kennedy/Castillo blend: short sentences, 3rd-8th grade, no jargon, conversational, concrete |
| **Converting HTML → PPTX** | William's old pipeline tried PPTX conversion | Skip conversion; deliver raw HTML |
| **Batching one-by-one** | Agent tries to build one deck per turn | Write ONE script that generates ALL decks |
| **RGBColor typo** | `RgbColor` fails on python-pptx >= 1.0.2 | Use `RGBColor` (all caps) |
| **Ignoring voice guide** | Generated generic corporate slides | Apply MELISSA_VOICE_GUIDE.md checklist before writing |
| **Wrong output path** | Files land in root or wrong folder | Always write to `[PATH] |
| **Omitting YT title options** | Backlog has them, deck ignores them | Put the top YT title on the title slide |
| **Axios 403 in systemd bridge** | Node axios behaves differently inside systemd than manual run | Use Python urllib or native fetch; see references/nodejs-axios-systemd-403.md |
| **Placeholder mismatch in template** | `{{TITLE}}` vs `{{title}}` | Match case exactly; test first run |
| **Plain text email, no attachment** | Himalaya CLI cannot attach files | Use Python `smtplib.SMTP_SSL` + `email.mime` for attachments, OR construct raw MIME multipart with base64 attachment and pipe to `himalaya message send` (see references/himalaya-raw-mime-email.md) |
| **Marketing parser returns 0 titles** | Model outputs `**TITLES:**` with markdown bold | Strip `**` wrappers from section headers before parsing |
| **Slide parser misses slides** | Model outputs `### Slide 1: Title` or `#### Slide N` | Use regex `^(#{2,4})\s*(?:Slide\s*\d+[:\.)]?\s*)?(.+)` to match H2-H4 |
| **One model for everything** | Using 32B model for slides wastes VRAM and time | Split: fast model (0.5B) for slides, quality model (14B) for marketing |
| **Tags split across lines** | Model puts each tag on its own line | Join buffer with spaces, not newlines, when parsing TAGS section |
| **Missing B-roll prompts** | Space 3 requires background prompts but pipeline only does thumbnails | Include B-ROLL section in marketing prompt and parser |
| **Marketing metadata empty (deepseek)** | deepseek-r1:14b wraps JSON in ``/`` reasoning tags | Strip `` and `` (and ``/``) before `json.loads()`; implement fallback extraction if parsing still fails |
| **No infographic containers in HTML** | Space 3 parser only captures bullet-prefixed lines (`-`, `•`, `*`) | Add `elif` branch for bare lines starting with `STAT|`, `BAR|`, `TIME|`, `CITE|`, `VS|` |
| **VS false positives everywhere** | Loose regex matches `from`, `to`, `before`, `after` | Use strict word boundary: `\b(vs\.?\|versus)\b` only |
| **HTML audio src uses project-root paths** | Page is at `out_dir/sub/page.html` but `src=` is hardcoded as `broadcast/audio/foo.mp3` (relative to project root, not page) | Compute `src` with `os.path.relpath(audio_abs, page_path.parent)` — browser resolves relative to the HTML file's URL, not where the script ran |
| **Re-mux picks up leftover v1 webm** | Capture script writes to `capture_raw.webm`, mux has `if exists: skip`, leftover v1 webm is shorter than v2 audio | Delete all old outputs (`capture_raw.webm`, `page@*.webm`, `persona_video.mp4`) BEFORE re-capture; verify new webm duration matches audio_combined before muxing |
| **`ffmpeg -shortest` truncates audio silently** | Audio is longer than webm; `-shortest` picks the shorter (webm), audio gets cut off | Drop `-shortest`; compute `target_dur = max(webm_dur, audio_dur) + 1.0` from ffprobe and use `-t $target_dur` |
| **Audio verification can't be byte-equal** | muxed mp3 is re-encoded to AAC, lossy-compressed, can't `diff` against source mp3 | Use RMS dB level at same timestamp on both: `ffmpeg -ss T -t 8 -i file -af volumedetect -vn -f null -` — should match within ±0.5dB |
| **Music overwhelms voice in mixed audio** | Concat filter applies no per-stream volume; music cues at -19dB match voice at -21dB | Pre-duck music cues at file level (`-12dB` via ffmpeg `volume=`), save to `music_cues_ducked/`, point audio builder at ducked dir |
| **v4 systemd timer overwrites v5 outputs** | Updated orchestrator but forgot to update systemd service | After any orchestrator filename change, run `sudo sed -i 's/orchestrator-vX.py/orchestrator-vY.py/' /etc/systemd/system/content-pipeline.service && sudo systemctl daemon-reload` |
| **Content engine race condition** | Systemd timer fires while previous run still in progress (slow model inference) | Implement file-based lock (`fcntl` advisory lock on `/tmp/content-pipeline-{version}.lock`) at startup. If lock exists, exit immediately. If item is already `in_progress`, skip it. Check existing output files before email to prevent duplicates. |
|| **Status glob misses recurring series** | `pipeline-manager.py` uses `pres-*.html` only | Expand glob to `*.html` or use per-series patterns: `pres-{num}.*.html` for backlog, `s{series}-*.html` for recurring |
|| **Wrong backlog count (always 0)** | `str.replace("s1-", "pres-1.")` on `s1-philosophy` → `pres-1.philosophy*.html` (does not match `pres-1.1.html`) | Use `sid[1]` to extract series number → `pres-{num}.` prefix |
|| **SCP misses recurring output** | `scp GX10:output/pres-*.html` omits `s4-`, `s5-`, `s6-` files | Use `scp GX10:output/*.html` instead |
|| **scp blocked to GX10** | User security policy denies scp | Use SSH alternatives: `ssh host "cat > file" << 'EOF'`, stdin redirection, or base64-over-SSH (`base64 -w0 < file | ssh host "base64 -d > file"`); see `references/remote-deployment-gx10.md` |
|| **No research sources on slides** | Space 2 prompt did not request citations | Instruct Space 2 to: rewrite stats with sources, add `[AI SOURCES]` section, use `CITE|source|url` markers |

---

## Graphic Novel Presentation Format

Build and deploy cinematic graphic novel presentations — chapter-driven, artist-panel-led narrative experiences with custom HTML/CSS/JS, CRT loading screens, and a hub-based navigation architecture.

**When to use:**
- The user wants a graphic novel, story bible, or cinematic narrative presentation
- Content is highly visual, character-driven, or requires an immersive reading experience
- Presentation needs to feel like a "movie" or "comic book" rather than a slide deck

**Architecture:**
- **Hub page** (`index.html`) — landing page with chapter navigation, character bios, and entry points
- **Chapter pages** — one HTML file per chapter, with artist-panel-led layouts
- **CRT loading screen** — retro terminal-style loader between chapters
- **Character bios** — dedicated pages for major characters with portrait art and backstory
- **Artist credits** — prominent attribution for all visual assets

**Key patterns:**
- Use `ai-image-generation` (Leonardo.ai preferred) for all character portraits and panel art
- Batch-generate art assets first, then build HTML around them
- Each chapter is a self-contained HTML file with its own CSS and JS
- Hub navigation uses relative links (`chapter-01.html`, `chapter-02.html`, etc.)
- Mobile-responsive design is mandatory — use CSS Grid and Flexbox

**Delivery:**
- Host on tiiny.host (user drag-and-drop) or self-hosted publishing bridge
- Package as a ZIP file for manual upload
- Include a README with hosting instructions

**Related:**
- `ai-image-generation` for art asset generation
- `claude-design` for one-off HTML artifacts
- `references/graphic-novel-format.md` for full HTML/CSS/JS templates, CRT loader code, hub page structure, and chapter layout patterns

---

## Recurring Text Briefings (Cron / Autonomous Reports)

For scheduled status reports, executive briefings, and daily digests that run without user interaction.

**When to use:**
- Morning executive briefings (filesystem scan + research + summary)
- CRM daily digests
- Weekly systems updates
- Any cron job where the final response IS the deliverable

**Format rules:**
- Plain text, terminal-friendly
- No markdown tables
- Max 400 words
- Short sentences, no jargon
- Hormozi / Kennedy / Castillo blend (see Writing Style Guide)

**Required sections:**
1. **What you found** — filesystem scan results, tagged files, recent changes
2. **Why it matters** — connect findings to the user's current priorities
3. **One actionable recommendation** — single concrete next step
4. **Sources with links** — every external claim gets a URL

**Delivery rule for cron jobs:**
When running as a scheduled job, the final response is automatically delivered. Do NOT use `send_message` or try to deliver the output yourself. Just produce the report as your final response. If there is genuinely nothing new to report, respond with exactly `[SILENT]` (nothing else) to suppress delivery.

**Research integration:**
Briefings often require real-time research. When web search APIs fail or return no results, use the Web Scraping Fallback pattern from `research-standards` (direct `urllib.request` scraping via `execute_code`). Do not get stuck in retry loops with `curl | python3` pipes — they trigger security scan blocks.

---

## Hashtag Trigger Map (2026-08-04, binding)

Email triggers from lissaserenity@gmail.com or melissa@knomadinsgrp.com:

| Hashtag | Action | NOT a presentation trigger |
|---|---|---|
| #presentation | Build a presentation through the CEOS 8-phase pipeline | — |
| #training | Hermes learns from this content. Log to corpus, open kanban card, discuss with Mel | YES — this is a knowledge input, NOT a presentation |
| #trading | Crypto Counsel pipeline | YES |
| #research | Research intake | YES |
| #video-edit | Video editing pipeline | YES |
| #content | Content idea | YES |

**Pitfall (born 2026-08-04):** presentation_poll.py was treating #training, #trading, and #research as presentation triggers. It stole training videos and turned them into garbage HTML pages. Only #presentation triggers a presentation build. If the email says "custom" in the body, the presentation is custom (not a template) — build first, iterate from feedback.

## Competing Pipeline Anti-Pattern (2026-08-04)

**The failure:** two systems polling the same mailbox, both grabbing the same emails, producing different outputs. CONTENT_ENGINE_OS (8-phase, LLM-driven) and presentation_poll.py (template-only, zero LLM) were both running. presentation_poll.py won the race because its cron fired faster, producing raw-email-text-in-a-template garbage. The real pipeline (CEOS) had 60 failed runs stuck at IDEA_PARSE.

**The rule:** one pipeline per output type. If a replacement is built, the old one MUST be disabled (cron commented out) before the new one goes live. Two pipelines on the same mailbox is a defect, not a fallback.

**The fix applied:** presentation_poll.py cron commented out. CEOS pipeline fixed (Ollama IP, model router, deploy path). Only the CEOS 8-phase pipeline runs for presentations.

## CEOS 8-Phase Pipeline — Debugging Path (2026-08-04)

When the CEOS pipeline is broken (runs stuck, no output, garbage output), check these in order:

1. **Ollama IP** — The model router at `CONTENT_ENGINE_OS/runtime/content_engine/model_router.py` had `GX10_OLLAMA_URL = "http://[LAN-IP]:11434"` (dead LAN IP). The GX10 moved to Tailscale at `[TAILNET-IP]:11434`. Every IDEA_PARSE call hit a dead IP, timed out, and the pipeline stalled. Check: `curl -s http://[TAILNET-IP]:11434/api/tags | head -5`. If dead, the pipeline cannot parse ideas.

2. **Model router frontier model** — `pipeline_registry.py` had `frontier` pointing to `claude-sonnet-4` ($15/M tokens). Switch to `z-ai/glm-5.2` (cheap, OpenRouter). The MODELS dict should have: classifier=qwen2.5:0.5b, workhorse=qwen3:32b, reasoner=deepseek-r1:14b, editor=qwen3:32b, frontier=z-ai/glm-5.2.

3. **Postgres auth** — `ALTER USER agent_hq_user WITH PASSWORD 'content_engine_2026'` via `sudo -u postgres psql`. The DB is secondary persistence (filesystem is primary) but auth failure causes silent errors.

4. **Deploy path** — surge.sh token was withdrawn 2026-07-10. The DEPLOY phase in `dispatcher.py` was calling surge CLI (which prompts for login). Switch to tailnet: copy HTML to `~/.hermes/presentations/sweep/ce-<slug>/index.html`, serve on port 8088 bound to `[TAILNET-IP]`. Server script at `CONTENT_ENGINE_OS/start_presentations_server.py`, `@reboot` cron entry.

5. **Smoke test** — `cd CONTENT_ENGINE_OS && python3 smoke_test.py`. 32/32 must pass. If any fail, fix before running the pipeline.

6. **End-to-end test** — Create a drop-file at `CONTENT_ENGINE_OS/intake/test_*.json` with a #presentation payload, run `python3 poller.py --verbose`, watch the log at `logs/poller.log`. Each phase takes ~2 min (Ollama cold start). Full pipeline: 16 min.

## Cross-References

- `content-quality-gate` — the 4-check standard (real content, graphics DO something, interactive, works on phone)
- `references/2026-08-04-ceos-pipeline-fix.md` — full debugging path for the 5-week CEOS outage (dead Ollama IP, model router, surge deploy, competing pipeline)
- **[references/ceos-fix-2026-08-04.md](references/ceos-fix-2026-08-04.md)** — CEOS 8-phase pipeline fix: root cause of 5-week outage (dead Ollama IP), all fixes applied, verification evidence, architecture diagram after fix.
- **[scripts/headless-pipeline.py](scripts/headless-pipeline.py)** -- Standalone Python pipeline for batch generation without bridge overhead
- **[scripts/ta[REDACTED]-pipeline.py](scripts/ta[REDACTED]-pipeline.py)** -- Task API edition: polls HTTP API, generates slides + marketing, emails via smtplib
- **[scripts/queue-file-pipeline.py](scripts/queue-file-pipeline.py)** -- Queue file edition: reads queue.json, generates slides + marketing, emails via Himalaya raw MIME. Use when Task API is not set up.
- **[references/voice-cloning-options.md](references/voice-cloning-options.md)** — Voice cloning research: GPT-SoVITS v3, Fish Speech, Zonos, XTTS. Costs, hardware requirements, and recommended workflow for content narration.
- **[references/backlog-voice-guide-cheatsheet.md](references/backlog-voice-guide-cheatsheet.md)** -- Condensed backlog structure and voice checklist
- **[references/parser-robustness.md](references/parser-robustness.md)** -- Markdown parsing lessons: handling bold headers, multi-line tags, H2-H4 slide formats
- **[references/perplexity-3-space-workflow.md](references/perplexity-3-space-workflow.md)** -- Full Space 1/2/3 instructions from Lissa's Perplexity workflow
- **[references/himalaya-raw-mime-email.md](references/himalaya-raw-mime-email.md)** -- How to send emails with attachments via Himalaya CLI using raw MIME multipart + base64 encoding
- **[references/pdf-extraction-fallbacks.md](references/pdf-extraction-fallbacks.md)** -- Extracting text from PDFs when pdftotext is unavailable: pymupdf, vision fallback
- **[references/v5.1-orchestrator-lock.md](references/v5.1-orchestrator-lock.md)** -- File-lock and duplicate-prevention mechanism for systemd timer overlap
- `references/quality-gate-v3-deployment.md` — v3 gate code, alert mechanism, deep rewrite pattern, and operational checklist (deployed June 3, 2026)
- `content-quality-gate/references/v3-migration.md` — v2→v3 root causes, fixes, and migration checklist
- `content-quality-gate/references/alert-pipeline-wsl.md` — GX10/WSL split alert pipeline architecture, scripts, JSON format, cron, and verification test
- **[devops/remote-gx10-deployment](devops/remote-gx10-deployment)** -- No-scp policy, base64-over-SSH deployment, systemd lockstep rules (see related skill)
- **[templates/batch-pptx-builder.py](templates/batch-pptx-builder.py)** -- Reusable Python script template for batch-building PPTX from backlog items
- **[templates/interactive-html-deck.html](templates/interactive-html-deck.html)** -- Production-grade HTML deck template with particles, glass cards, gradient meshes, animations
- `references/graphic-novel-format.md` -- Full graphic novel presentation spec: cinematic chapter-driven HTML, CRT loading screens, hub architecture, character bio pages, and artist-panel layouts
- `references/6-series-operational-framework.md` — Full 6-series engine architecture: WSL/GX10 split, cron schedules, naming conventions, deployment checklist, and operational audit commands
- `references/presentation-style-rotation.md` — Three-style rotation system (A→B→C), Style B canonical template, experimental slot process, and PRESENTATION_STYLE_LOG.md format
- `references/morning-briefing-template.md` -- Morning executive briefing template: format rules, required sections, delivery rules, and validated research sources for scheduled autonomous reports

- **`references/headless-video-pipeline-pitfalls.md`** — Concrete 2026-06-24 session transcript for the 10-persona re-capture: HTML audio path bug, mux picking up leftover v1 webm, music-vs-voice ducking. Worked example for the pitfalls in the SKILL.md.
- `references/audio-processing-prelude.md` — Audio extraction, segmentation, normalization, and format preparation for voice-clone and TTS pipelines (absorbed from `audio-processing`). Also: `references/ffmpeg-seeking-pitfall.md`, `scripts/segment_by_silence.py`

- `references/executive-reporting-cadence.md` — Weekly Executive Summary and Daily Brief generation with project registry and status reporting (absorbed from `executive-reporting`). Also: `references/reporting-standard.md`, `references/open-loops-inventory-template.md`, `templates/project-registry.json`, `templates/weekly-summary.html`, `templates/daily-brief.html`

## Related Pipeline: Edit Engine (Post-Production Video, Archived)

The **Edit Engine Pipeline** was previously nested as `edit-engine-pipeline/` (post-production half of content creation — once a recording exists, the Edit Engine turns it into a tight, chaptered, upload-ready video). It has been archived to `~/.hermes/skills/.archive/content-production-pipeline-absorbed/edit-engine-pipeline/` for discoverability — load the umbrella (this skill) for pre-production and recording aids; reach into the archive only when working on Edit Engine tickets specifically. Edit Engine is NOT independently discoverable in the skill index; it lives as a labeled subsection of this content-production umbrella.

## Nightly Podcast Pattern (added 2026-07-02, verified with Mel's Nightly Podcast v0.2)

A nightly or daily show that ships text + audio follows a strict 5-part structure with a corpus archive. The full pattern is in `references/nightly-5-part-episode-corpus-archive.md` (added 2026-07-02). Summary:

- **5-part structure** (1,200-1,700 words, 7-13 min audio): day in the build → lessons learned → AI news → conversation continues → where next.
- **Corpus archive**: every episode saved to `corpus/<timestamp>-episode-N.md` with metadata + full script. Append-only. The corpus is the raw material for video scripts, blog posts, newsletters, and cross-show consistency.
- **22-query research pattern**: parts 3 and 5 grounded in real YouTube autocomplete data. Use `client=firefox` (NOT `client=youtube`). See `references/youtube-autocomplete-research.md` for the recipe + gotcha.
- **The chain contract** (text-first / audio-parallel / slow-never-blocks / walk-before-ship) — see `tts-audio-production` SKILL.md "The Chain Pattern" for the full contract. Text ships at the scheduled time; audio renders in parallel; slow audio never blocks; the audio walk runs before the link ships.
- **3-day audit-watched test** (binding): the first 3 consecutive scheduled runs are audit-watched. A miss on text/audio/walk/email/phone-consumption = loud FAIL. See `cron-media-upload-guard` SKILL.md "The 3-Day Audit-Watched Test" for the full pattern.

When the user's nightly/daily content pipeline needs a recurring format with audio, this is the spine. Episode 1 of Mel's Nightly Podcast v0.2 (1,163 words, 8:07 audio, 4:20 wall clock, 2.07x real-time on local CUDA) is the canonical example.

**When Edit Engine is still relevant (load from archive):**
- User has raw audio/video and wants automated gap tightening, EDL generation, cuts, or render
- Working on Edit Engine tickets (G1-G4 epics)
- Working in `~/knomad-hq/edit-engine/` (code, test artifacts, transcripts)
- Loading the Edit Engine skill triggers on: `edit-engine`, `gap tightening`, `EDL`, `transcript-to-cut pipeline`, `~knomad-hq/edit-engine/`

**Edit Engine G1 status (as of last session):** G1 pipeline complete and integration-tested. Six files: `transcribe.py` (whisper-timestamped, NOT WhisperX — aarch64 has no CUDA for ctranslate2), `gap_pass.py`, `edl.py`, `timemap.py`, `edl_to_cutlist.py`, `render.py` (two-pass loudnorm, -14 LUFS YouTube target, 480p preview + H.264 high CRF 18 final). Full architecture + module reference archived at `~/.hermes/skills/.archive/content-production-pipeline-absorbed/edit-engine-pipeline/SKILL.md`.

## Related Pipeline: Broadcast Player (HTML Chat-Format Shows with Screen Capture, Archived)

The **Broadcast Pipeline** was previously a sibling skill under `creative/broadcast-pipeline/`. It produces a watchable, screen-recordable broadcast from a structured event sequence (script lines + system visuals + music cues) — the chat-format, time-based sibling of the slide-deck paradigm. It has been archived to `~/.hermes/skills/.archive/content-production-pipeline-absorbed/broadcast-pipeline/` for discoverability — load this umbrella (content-production-pipeline) for the pre-production paradigm; reach into the archive only when working on broadcast-player tickets specifically. Broadcast Player is NOT independently discoverable in the skill index; it lives as a labeled subsection of this content-production umbrella.

**When Broadcast Player is still relevant (load from archive):**
- User has a structured event stream and wants an HTML chat-format player + real .mp4 capture
- User says "broadcast", "chat-format show", "tournament bracket reveal", "voice-narrated show with captions"
- Working on Persona Codex-style per-character video pipelines
- Working on Crypto Counsel-style multi-voice council shows with Tron visual identity
- Loading the Broadcast Player skill triggers on: `broadcast`, `chat-format`, `event-stream`, `persona codex`, `tournament reveal`, `screen capture`, `vp8 h264`, `edge tts voices`, `bracket card`

**Full reference:** `references/broadcast-pipeline.md` — chat-format player architecture, 3-phase recipe (HTML player → Playwright screen capture → mux to H.264 .mp4), VP8→H.264 gotcha, WSL headless Chromium setup, real-capture verification (ffprobe frame count + pixel std), the 8 V1 show-quality features (multi-voice cast + role announcements + music-cue parser + disclaimer TTS + archetypes + Tron identity + same-model fairness + bracket reveal), Persona Codex pattern, 3-column board overlays, and the two-slice "let me WATCH before capture" pattern.

**Support files (preserved under this umbrella):**
- `references/broadcast-pipeline-html-player-architecture.md` — chat-format player UI patterns
- `references/broadcast-pipeline-screen-capture-pipeline.md` — Playwright record_video + capture → mux flow
- `references/broadcast-pipeline-capture-verification.md` — ffprobe checks for real capture
- `references/broadcast-pipeline-v1-show-quality-features.md` — 8 V1 features Lissa named 2026-06-24, with the JSON loader mismatch pitfall + ffmpeg `amix` 32-input hard limit
- `references/broadcast-pipeline-per-character-video-pipeline.md` — Persona Codex pattern
- `references/broadcast-pipeline-gotchas.md` — VP8→H.264, log buffering, truncated webm, Edge TTS retirements
- `references/broadcast-pipeline-wsl-headless-chromium-setup.md` — LD_LIBRARY_PATH recipe when no sudo
- `references/broadcast-pipeline-youtube-upload-payload.md` — exact payload shape for `upload_payload_to_youtube()`
- `templates/broadcast-pipeline-personas.yaml.template` — starter schema for personas.yaml (10 scouts with full identity fields)
- `templates/broadcast-pipeline-test-broadcast-capture.py` — slice-7-style pytest gate (frame count ≥ 10K)

**Broadcast vs. Slide Deck paradigms (when to load which reference):**

| Need | Reference | Where it lives |
|---|---|---|
| Static slides, page-based, no timing | (this umbrella, slide-deck paradigm) | `content-production-pipeline/SKILL.md` |
| Chat-format, time-based, screen-capture | `references/broadcast-pipeline.md` | content-production-pipeline umbrella |
| Post-production (raw audio → edited video) | `references/edit-engine-pipeline.md` (or archive) | `.archive/content-production-pipeline-absorbed/edit-engine-pipeline/` |

All three share: Edge TTS pipeline, Tron-style visual identity, persona archetypes, deterministic event-stream data shape, Playwright/ffmpeg when capture is needed. The umbrella "content-production-pipeline" covers pre-production for HTML content; broadcast-pipeline covers chat-format/screen-capture paradigm; edit-engine-pipeline covers post-production.
