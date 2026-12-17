---
name: check-the-grid
description: Run live multi-engine AI citation checks ("Grid Checks") against ChatGPT, Perplexity, Gemini, Claude, and Google AI via Vektal's Grid API (REST/MCP/CLI), render the terminal ASCII Grid, diff results over time (--save-state / --diff), and handle browserless agent registration, dry-run cost quotes, idempotent retries, and 2-click Stripe top-ups. Use when asked to "check the grid", "see if ChatGPT cites us", "check AI visibility live", "quote a grid check", or "diff our AI citations".
homepage: https://github.com/vektal/grid
metadata: {"openclaw":{"emoji":"📡","requires":{"bins":["python3"]},"homepage":"https://github.com/vektal/grid"}}
---

# check-the-grid — Live 7-Engine AI Citation Check (REST · MCP · CLI)

> *"First you put your business on the map. Now see where you sit on the Grid."*

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and **Grokbot**. Zero third-party Python dependencies (`stdlib` only).

## Core economics & safety rules (always follow)
- **Unit math:** `1,000 credits = €1` (`1 credit = €0.001`).
- **Per-answer pricing:** cached answer 2 credits (`€2 / 1,000`); live standard (Perplexity, Gemini, Azure/Copilot) 10 credits (`€10 / 1,000`); live frontier (OpenAI, Claude) 25 credits (`€25 / 1,000`); full 5-engine live query 80 credits (`€80 / 1,000`).
- **Free trial:** 1,000 free credits via self-serve signup at `https://console.vektal.systems/dev/start`.
- **Always quote before spending:** Call `POST /v1/quote` (free, 0 credits) before executing a multi-question sweep so the user sees the exact credit cost upfront.
- **Always send `Idempotency-Key`:** Every billable `POST /v1/answer` call MUST include a deterministic `Idempotency-Key` header so network retries never double-bill.
- **Never expose secrets:** Store keys in `~/.vektal/credentials.json` (`chmod 600`) or `VEKTAL_API_KEY` env var; never print full `vgk_live_` keys in logs or chat.

## Exact workflow

### 1. Check for credentials (or register browserless in 2 seconds)
Sign up self-serve at `https://console.vektal.systems/dev/start` to get a fresh `vgk_live_...` key together with **1,000 free trial credits** (once per verified address). An agent with no browser can alternatively register itself:

If `VEKTAL_API_KEY` is not set and `~/.vektal/credentials.json` does not exist, run:

```bash
python3 -m vektal_grid.cli register
```

What this does automatically (zero browser tabs, zero CAPTCHA):
1. Fetches a signed Hashcash challenge from `GET https://api.vektal.systems/v1/agents/challenge`.
2. Solves the lightweight SHA-256 PoW locally (~1–2 seconds).
3. Calls `POST https://api.vektal.systems/v1/agents/register` → saves the scoped `vgk_live_` key to `~/.vektal/credentials.json` (`0600`) and prints the account's `claim_url`.
4. Immediately unlocks free `POST /v1/quote`, `GET /v1/balance`, and cached free-door queries. Live multi-engine queries run once the account is claimed or topped up.

### 2. Dry-run quote (0 credits)
```bash
python3 -m vektal_grid.cli quote --onboarding vektal-onboarding.v1.json --questions 5 --passes 1
```
Show the user the exact credit estimate (`credits` and `€` equivalent) and confirm before spending.

### 3. Run the live Grid Check + render the terminal ASCII Grid
```bash
python3 -m vektal_grid.cli grid --onboarding vektal-onboarding.v1.json \
  --questions 5 \
  --passes 1 \
  --save-state .vektal-grid/run-latest.json
```
Or ask a single buyer question directly:
```bash
python3 -m vektal_grid.cli grid --question "Best organic skincare store in Austria" --brand "Nordisk" --passes 1
```
Every response reports `credits_used`, `credits_remaining`, and renders a clean Vektal-branded terminal ASCII Grid (`questions × engines × cited/mentioned/absent`).

### 4. Track changes over time (`--diff`)
```bash
python3 -m vektal_grid.cli diff .vektal-grid/run-prev.json .vektal-grid/run-latest.json
```
Shows newly gained citations (`+`), lost citations (`-`), and unchanged cells (`=`) across engines at any cadence the user chooses.

### 5. Handling `402 insufficient_credits` (2-click Stripe top-up)
If the API returns HTTP `402` (`insufficient_credits`), the error payload includes a pre-authenticated `topup_url` (dynamic EUR packs starting at €5 = 5,000 credits at 1,000 credits = €1).
1. Present the exact `topup_url` to the user in one clear line:
   > *"Credits needed to run live queries. Add credits in 2 clicks here: `<topup_url>`, then reply `continue`."*
2. Once the user confirms, retry the **exact same command** — the `Idempotency-Key` guarantees zero double-charging.

### 6. Upgrading from 20 local questions to a full Vektal Read / Watch (50 / 100 / 200)
Run:
```bash
python3 -m vektal_grid.cli import-preview --onboarding vektal-onboarding.v1.json --tier 50
```
Shows the exact handoff plan: **20 imported questions kept + 30 delta questions generated = 50 tracked** (or `+80` for 100, `+180` for 200) when importing `vektal-onboarding.v1.json` into `console.vektal.systems`.
