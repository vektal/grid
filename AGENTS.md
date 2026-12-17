# AGENTS.md — vektal/grid

This repository provides **one** deterministic, zero-dependency master agent skill — `grid` —
plus its unified Python stdlib CLI (`vektal-grid`, with subcommands `map`, `bullseye`, `quote`,
`grid`, `diff`, `register`).

**Single skill layout:**

- `SKILL.md` — the one router (`name: grid`) for the full 4-stage workflow, or any single stage.
- `references/01-map.md` — Stage 1: free, 100% local 23-check AEO/GEO site-readiness audit +
  60-second mini-onboarding + optional in-memory Google Search Console export drop-in + 20
  diverse buyer questions across 6 intent styles + portable `vektal-onboarding.v1.json`.
- `references/02-bullseye.md` — Stage 2: AI-native 50 / 100 / 200 buyer-question workflow:
  deterministic quota skeleton (`--skeleton`), host-AI authored questions, invariant validator
  (`--validate`) across DE / AT / CH / EN (zero network, zero account).
- `references/03-grid.md` — Stage 3: live 5-engine AI citation bundle across a 7-surface Read via Vektal Grid API
  (`https://api.vektal.systems`) or hosted MCP (`https://api.vektal.systems/mcp`), zero-browser
  Hashcash PoW registration, free `/v1/quote` dry-run, `Idempotency-Key` retries, terminal ASCII
  Grid, `--save-state` / `--diff`, and 20→50/100/200 account import handoff.
- `references/04-page-plan.md` — Stage 4: prioritized Page Action Plan with SpreadJam-style
  hand-off blocks (`Edit existing` / `Create new`, target URL, already there / missing, literal
  `bq_xxx` questions, deliverable, `map → grid` verify loop).

Do not add nested `skills/*/SKILL.md` folders; that breaks single-skill discovery. Add or edit
the root `SKILL.md` and its `references/*.md` instead.

## Rules for any coding agent using this repo

- Never promise an AI will rank or recommend a site; the promise is *readable, verifiable,
  quotable*.
- Never persist or upload raw Google Search Console exports without explicit user consent
  (`vektal_grid/gsc.py` parses in memory only).
- Always run `python3 -m vektal_grid.cli quote` (0 credits) before executing multi-question live
  Grid calls.
- Never print `VEKTAL_API_KEY` or `~/.vektal/credentials.json` values into chat or logs.
- The CLI owns the quota math and invariant checks; the host AI owns the human voice of every
  buyer question. Never ship template slot-fill questions as authored prompts.
- Run `python3 -m unittest discover -s tests -v` after any change.
