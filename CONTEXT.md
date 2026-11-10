# Black Bar — Task Routing

Read this when entering the workspace. Product law: [`CONSTITUTION.md`](CONSTITUTION.md).
Operating rules: [`AGENTS.md`](AGENTS.md).

## Task routing

| Task | Go to | Also load |
|------|-------|-----------|
| Detection / NER / OCR | `src/redactor/` | `tests/`, `docs/DETECTION.md` |
| Review UI | `frontend/src/` | `AGENTS.md` safe vs ask-first zones |
| Public walkthrough | `site/` | Ask first. Live: https://blackbar.pages.dev/walkthrough/ |
| CLI / serve | `src/redactor/cli.py` | `docs/LOCALHOST.md` |
| Quality research loop | `program.md` | `mydocs/autoresearch/eval.py` (do not edit). Skill: `karpathy-autoresearch`. Agent: `blackbar-autoresearch` |

## Shared resources

| Resource | Location |
|----------|----------|
| Product brief | `planning/13_CONSOLIDATED_PROJECT_BRIEF.md` |
| README | `README.md` |
| Skeleton / provenance | [`docs/PROVENANCE.md`](docs/PROVENANCE.md) — original engine vs OSS deps; legal: `NOTICE` |
