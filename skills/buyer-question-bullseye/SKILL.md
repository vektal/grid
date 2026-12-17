---
name: buyer-question-bullseye
description: Generate 50, 100 or 200 real buyer questions ("Buyer-Question Bullseye") with a balanced mix of Research, Compare options and Take action focus across DE/AT/CH/EN, informational/commercial/transactional intent, non-branded/branded prompts and five commercial-intent rings. Use when asked to "generate buyer prompts", "find the questions buyers ask AI", "build a 50-question prompt set", "run the bullseye skill", or "prepare prompts for an AI visibility read".
homepage: https://github.com/vektal/grid
metadata: {"openclaw":{"emoji":"🎯","requires":{"bins":["python3"]},"homepage":"https://github.com/vektal/grid"}}
---

# buyer-question-bullseye — Free Buyer-Question Prompt Set (DE/AT/CH/EN)

> *"First you put your business on the map. Now see where you sit on the Grid."*

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and **Grokbot**. Zero third-party Python dependencies (`stdlib` only). Runs **100% locally** (€0 API cost, zero account required).

## What it produces

A deterministic set of **50, 100 or 200 real buyer prompts** for a shop, service or product, balanced across:

- **Language and market:** German for **AT / DE / CH** and English for **EN** (DACH region).
- **Three focus presets** (equal thirds in `balanced` mode):
  | Focus | Non-branded / Branded | Informational / Commercial / Transactional |
  |---|---|---|
  | **Research** | 100% / 0% | 50% / 40% / 10% |
  | **Compare options** | 80% / 20% | 25% / 50% / 25% |
  | **Take action** | 80% / 20% | 25% / 25% / 50% |
- **Five commercial-intent rings:**
  1. `exact_offer` — the exact product, service or model
  2. `category_region` — category plus market (Österreich / Deutschland / Schweiz / DACH)
  3. `comparison` — brand vs competitor, alternatives
  4. `problem_use_case` — the buyer's problem or use case
  5. `buying_guide` — criteria, mistakes, how to choose
- **Personas:** shop owner, agency strategist, SEO professional, developer.

Every prompt carries its metadata: `language`, `market`, `focus`, `intent`, `rung`, `branding`, `persona`.

## Exact workflow

### 1. Collect the five inputs (one compact batch)

Ask the user for what is missing:

1. **Brand / shop name** (required)
2. **What the business sells** in one line (required)
3. **Who buys** (optional, e.g. `online shop owners and agencies`)
4. **Top 2–4 competitors** (optional, comma-separated)
5. **Size and focus:** `50` / `100` / `200`, `balanced` (default) or `research` / `compare` / `take-action`

If the user already has a `vektal-onboarding.v1.json`, pass it with `--onboarding` and the shop profile and competitors are read from it.

### 2. Run the deterministic generator

```bash
python3 -m vektal_grid.cli bullseye \
  --brand "<BRAND>" \
  --offer "<WHAT YOU SELL>" \
  --offer-de "<GERMAN OFFER PHRASE>" \
  --who-buys "<WHO BUYS>" \
  --who-buys-de "<GERMAN BUYER PHRASE>" \
  --competitors "<COMP1,COMP2>" \
  --count 50 \
  --focus balanced \
  --out buyer-bullseye-prompts.md
```

*(If installed via `pip install vektal-grid`, run `check-the-bullseye ...` with the same flags.)*

Options:

- `--count 50|100|200` — exact number of prompts (default `50`).
- `--focus balanced|research|compare|take-action` — `balanced` splits the set evenly across the three focus presets.
- `--language both|de|en` — default `both` (balanced DE/EN).
- `--json` — emit the machine-readable `vektal.bullseye.v1` object instead of Markdown.
- `--date YYYY-MM-DD` — add a date line to the Markdown header.
- `--onboarding <file>` — read brand, offer, who-buys and competitors from a `vektal-onboarding.v1.json`.

### 3. Present the set

Show the **balance summary** first (languages, markets, focuses, intents, branding), then the prompt table grouped by focus or language. Quote the exact counts from the JSON output; never invent a count.

### 4. Offer the two clean next moves

1. **Put the site on the map (free, local):** run `check-the-map <URL>` for the 23-check AEO/GEO audit, then compare the bullseye prompts with the 20 questions `check-the-map` generates.
2. **Check live citations (prepaid):** run `check-the-grid quote --onboarding vektal-onboarding.v1.json` first (0 credits) so the user sees the exact cost before any live engine call. Or import the prompts into a Vektal Read / Watch tier (50 / 100 / 200 questions) where the read publishes to the buyer's dashboard from the first second after payment.

## Output contract

`schema: "vektal.bullseye.v1"` with `brand`, `offer`, `offers`, `who_buys`, `competitors`, `count`, `focus_mode`, `balance`, and `questions[]`. Each question has:

```json
{
  "id": "bq_001",
  "language": "de",
  "market": "AT",
  "focus": "research",
  "intent": "informational",
  "rung": "exact_offer",
  "branding": "non_branded",
  "persona": "Onlineshop-Betreiber",
  "question": "Wie funktioniert ... genau und welche Schritte gehören dazu?"
}
```

## Guardrails

- **Never promise that an AI will recommend or rank a shop.** The promise is *readable, verifiable, quotable*.
- **No invented numbers or fake search volume.** The balance counts are the real counts of the generated set.
- **Branded and non-branded stay separate.** Non-branded prompts never mention the brand; branded prompts always do.
- **No network and no data upload.** Everything runs locally with Python's standard library.
- **Do not pass `--competitors` names you have not been given or verified.** A competitor name in a prompt is the user's own market information.
