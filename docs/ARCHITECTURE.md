# Architecture Overview

## System Design

The Serenidee Labs Software Engine is a code-driven autonomous system. The core principle: **code carries the system, not LLM calls**. LLMs are used selectively at the cheapest tier that produces acceptable quality.

## Components

```
                    +-------------------+
                    |   Hermes Agent    |
                    |  (Nous Research)  |
                    +-------------------+
                            |
           +----------------+----------------+
           |                |                |
    +------+----+   +-------+-----+   +-----+------+
    |  Scripts  |   |   Skills    |   |   Cron     |
    |  (155+)   |   |   (75+)     |   |  (30+)     |
    +-----------+   +-------------+   +------------+
           |                |                |
           +----------------+----------------+
                            |
                    +-------------------+
                    |    Buzz (Nostr)    |
                    |  Team Platform     |
                    +-------------------+
                            |
                    +-------------------+
                    |   GX10 Cluster    |
                    |   4x ARM64 GPU    |
                    |   Ollama (local)  |
                    +-------------------+
```

## 4-Tier LLM Strategy

| Tier | What | Cost | Usage |
|------|------|------|-------|
| Tier 0 | No LLM. Pure code. | $0 | Most workflows. Deterministic logic, file operations, data transforms. |
| Tier 1 | Local Ollama on GX10 | $0 | Structured text generation, summarization, data formatting. 30-60s cold start. |
| Tier 2 | GLM 5.2 on OpenRouter | ~$0.15/M tokens | Creative writing, persona voice, novel judgment. The "designer + executor" model. |
| Tier 3 | Frontier cloud (Claude, GPT-4) | $15/M tokens | RESERVED. Not used. All replaced with Tier 1+2 as of 2026-08-03. |

## Content Production Pipeline

```
Email/Trigger -> Intake -> Research -> Script Generation -> TTS -> ffmpeg -> Deploy -> Email Delivery
                              |                     |         |         |
                         Tier 1/2 LLM         Coqui XTTS    MP4/MP3   surge.sh
```

## Health Monitoring

- 30+ deterministic probes run nightly (no LLM, pure code)
- Guardian monitor checks every 15 minutes
- Critical alerts sent via Buzz + email
- Self-improving: failures create skills, skills prevent repeats

## Security Architecture

- **BUILD tier** (safe to share): CRM schemas, API designs, content, scripts, research -> WSL, GitHub, Surge.sh
- **DATA tier** (sacred): Client records, PHI, legal docs -> GX10 only, no copies
- All secrets injected at runtime, never committed
- Self-hosted Forgejo on Tailscale for private repos
- Cloudflare Tunnel for public ingress
