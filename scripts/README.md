# Key Scripts

Sanitized copies of the key Python scripts that run the system. These are representative examples -- the full system has 155+ scripts.

## Categories

### Content Production
- `presentation_engine.py` -- HTML deck builder from email triggers
- `hermes_website_engine_runner.py` -- Website engine runner
- `build_daily_test_report.py` -- Daily test report builder

### Crypto Counsel
- `crypto_counsel_run.py` -- Full debate pipeline runner
- `crypto_counsel_intake_engine.py` -- Persona-based coin selection

### Infrastructure
- `boot_checklist.py` -- Session boot checklist
- `email_archive.py` -- Sent email query system
- `podcast_watchdog.py` -- Podcast pipeline health monitor
- `litellm_watchdog.py` -- LLM gateway watchdog
- `model_center_status_probe.py` -- GX10 cluster status

## Script Class Tree

All scripts follow the Script Class Tree (see `architecture/` directory):
- Every run writes an append-only ledger entry
- Failures are named, never silent
- Secrets are runtime-injected only
- Generators never verify their own output
- First 3 runs are sandboxed
- Promotion requires a harness PASS receipt
