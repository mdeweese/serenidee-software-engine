# Skills Catalog

Hermes Agent uses "skills" as procedural memory -- reusable approaches for recurring task types. Each skill is a markdown file with frontmatter, instructions, and optional reference files.

## Skill Categories

| Category | Count | Examples |
|----------|-------|---------|
| Operations | 40+ | Agent HQ, health probes, email pipelines, incident system |
| Content | 15+ | Presentation pipeline, podcast, image generation, songwriting |
| DevOps | 10+ | GitHub workflows, deployments, cluster onboarding |
| Software Development | 15+ | TDD, debugging, code review, FastAPI, planning |
| Research | 5+ | ArXiv search, research standards, blog monitoring |
| Media | 10+ | YouTube, Spotify, TTS, audio production, GIF search |
| MLOps | 10+ | Model serving, evaluation, HuggingFace, local LLMs |

## How Skills Work

1. Hermes encounters a task
2. It scans available skills (by name and description)
3. If a skill matches, it loads the full content and follows instructions
4. If no skill matches, it solves the task and may create a new skill
5. Skills self-improve: if a skill has issues, it gets patched immediately
6. Skills are versioned and track their provenance

## Sample Skills Included

- `content-production-pipeline.md` -- Backlog to HTML slides + broadcast players
- `presentation-pipeline.md` -- Orchestrator for presentation builds
- `presentation-qa.md` -- 4-check quality gate
- `crypto-counsel-debate-pipeline.md` -- 3-phase debate engine

## Skills as Procedural Memory

Skills are not just documentation -- they encode hard-won knowledge:
- Exact commands that work (not guesses)
- Pitfalls discovered through failure
- User preferences and conventions
- Proven workflows with verification steps

When a skill is wrong or incomplete, it gets patched immediately. Skills that are not maintained become liabilities.
