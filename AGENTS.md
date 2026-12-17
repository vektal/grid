# AGENTS.md — vektal/grid

This repository provides three deterministic, zero-dependency agent skills and a unified Python stdlib CLI (`vektal-grid`, `check-the-map`, `check-the-grid`, `check-the-bullseye`):

1. **`skills/check-the-map/SKILL.md`** — Free, 100% local 23-check AEO/GEO site-readiness audit + 60-second mini-onboarding + optional in-memory Google Search Console export drop-in + 20 diverse buyer questions across 6 intent styles + portable `vektal-onboarding.v1.json`.
2. **`skills/buyer-question-bullseye/SKILL.md`** — Free deterministic 50 / 100 / 200 buyer prompts with Research / Compare options / Take action focus, informational/commercial/transactional intent, non-branded/branded mix and five commercial-intent rings across DE / AT / CH / EN (zero network, zero account).
3. **`skills/check-the-grid/SKILL.md`** — Live 7-engine AI citation checks via Vektal Grid API (`https://api.vektal.systems` / MCP `https://api.vektal.systems/mcp`), zero-browser Hashcash PoW registration, free `/v1/quote` dry-run, `Idempotency-Key` retries, terminal ASCII Grid, `--save-state` / `--diff`, and 20→50/100/200 account import handoff.

## Rules for any coding agent using this repo
- Never promise an AI will rank or recommend a site; the promise is *readable, verifiable, quotable*.
- Never persist or upload raw Google Search Console exports without explicit user consent (`vektal_grid/gsc.py` parses in memory only).
- Always run `python3 -m vektal_grid.cli quote` (0 credits) before executing multi-question live Grid calls.
- Never print `VEKTAL_API_KEY` or `~/.vektal/credentials.json` values into chat or logs.
