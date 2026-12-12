# Agent setup paths after the records migration

Date: 2026-12-11

## Problem

The records migration ([report](20261211_ignore-claude-migration.md)) moved the notes to `records/` and the test
scripts to `scripts/aplite/`, but missed the project's `.claude/CLAUDE.md`. It still sent agents to
`ignore/claude/` (index.md, plan.md, design/architecture.md) and `ignore/claude/scripts/`, which no longer exist.
It also told agents to rebuild the venv only when the `ignore/.venv-aplite-container` folder was missing. After a
container reset the folder was still there but its Python links weren't, so `bin/python` didn't exist.

## Change (`.claude/CLAUDE.md`)

- Notes: `records/` (start at `history.md`, then `research/20261102_aplite-architecture.md`). Pending work is in
  `records/todo.md`.
- Setup: `sh scripts/aplite/setup-env.sh` when `ignore/.venv-aplite-container/bin/python` is missing.
- Tests: `python3 scripts/aplite/smoke.py`. `behavior.py` has to run with the venv Python plus
  `SKIP_REQUIREMENTS_UPDATE=1 PYTHONPATH=.`, because system Python 3.14 fails ModuleUpdate's version check. The
  full suite takes about 2 minutes (108s measured), not 50s.
- "More detail" points to the architecture research's "Testing (container)" section.

The agent's private memory notes (not in the repo) were updated to the same paths.
