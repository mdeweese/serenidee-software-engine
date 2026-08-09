# Agentic Workflows

17 named, classified, and documented workflows. Each workflow specifies:
- What it does (plain English)
- Whether it uses an LLM (and which model/tier)
- Where the code lives
- What cron schedule it runs on
- Whether it is working (GREEN/RED/STALE)
- What needs fine-tuning

See `agentic-workflows-registry.yaml` for the full registry.

## Workflow Categories

### Content Production
1. Nightly Podcast (Tier 1+2)
2. Presentation Pipeline (Tier 0+2)
3. Daily Digest (Tier 0+1)
4. Morning Brief (Tier 0+1)
5. Website Engine (Tier 0+2)

### Research and Trading
6. Crypto Counsel Debate Engine (Tier 1+2)
7. Crypto Counsel Scout (Tier 1)
8. YouTube Content Research (Tier 1+2)

### Infrastructure
9. System Health Audit (Tier 0)
10. Training Pipeline (Tier 0)
11. Alert Pipeline (Tier 0)
12. Auto-Deliver Watcher (Tier 0)
13. Agent HQ Loop (Tier 0)
14. Intake Poll (Tier 0)
15. Email Sender (Tier 0)
16. Guardian Health Monitor (Tier 0)
17. Kanban Orchestrator (Tier 0)

## Status Key

- **GREEN**: Working, tested, producing output
- **AMBER**: Partially working, bugs being fixed
- **RED**: Broken, needs repair
- **STALE**: Not running, needs revival
