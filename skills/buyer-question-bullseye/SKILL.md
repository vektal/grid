---
name: buyer-question-bullseye
description: AI-native workflow to build a realistic 50, 100 or 200 buyer-question set ("Buyer-Question Bullseye") across DE/AT/CH/EN and turn it directly into a prioritized Page Action Plan (what pages to edit or create, mapped to exact buyer questions). The CLI emits only the deterministic quota skeleton and validates invariants; the host AI writes every question as a real human would type it. Use when asked to build buyer prompts, prepare a prompt set for a read, plan AEO/GEO pages from buyer questions, or maintain the free public vektal/grid skill.
homepage: https://github.com/vektal/grid
metadata: {"openclaw":{"emoji":"🎯","requires":{"bins":["python3"]},"homepage":"https://github.com/vektal/grid"}}
---

# buyer-question-bullseye — AI-Native Buyer-Question Set & Page Action Plan (DE/AT/CH/EN)

> *"First you put your business on the map. Now see where you sit on the Grid."*

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and **Grokbot**. Zero third-party Python dependencies (`stdlib` only). Runs **100% locally** (€0 API cost, zero account required).

## Core Principle: Script Owns the Math, Host AI Owns the Human Voice

**Do NOT generate final buyer questions from rigid string templates.** Real buyers do not type
slot-filled keywords into ChatGPT or Perplexity.

- **The CLI (`vektal_grid.cli bullseye`)** owns only the **quota skeleton** (exact 50 / 100 / 200
  slot counts across language, market, focus, intent, ring, branding, and persona) and the
  **invariant validator** (`--validate`).
- **The host AI running this skill** (Claude, ChatGPT, Cursor, OpenClaw, Pi, Antigravity) writes
  every question natively as a real human buyer would type it, and then maps those questions into
  concrete **Page Recommendations** (edit vs. create).

## Step 0 — Collect the five inputs

Ask for what is missing (one compact batch):

1. **Brand / shop name** (required)
2. **What the business sells** in one line (required; DE and EN phrase if they differ)
3. **Who buys** (optional, e.g. `online shop owners and agencies`)
4. **Top 2–4 competitors** (optional, comma-separated — never guess a market panel)
5. **Size and focus:** `50` / `100` / `200`, `balanced` (default) or `research` / `compare` / `take-action`

If the user has a `vektal-onboarding.v1.json`, pass it with `--onboarding` and the shop profile and competitors are read from it.

## Step 1 — Lock the Quota Matrix (50 / 100 / 200 Slots)

- **Sizes:** `50`, `100`, or `200` prompts.
- **Balanced DE/EN:** half German (`de-AT`, `de-DE`, `de-CH`) and half English (`EN`, DACH region).
- **Three focus presets**, equal thirds in `balanced` mode:

| Focus | Non-branded / Branded | Informational / Commercial / Transactional |
|---|---|---|
| **Research** | 100% / 0% | 50% / 40% / 10% |
| **Compare options** | 80% / 20% | 25% / 50% / 25% |
| **Take action** | 80% / 20% | 25% / 25% / 50% |

- **Five commercial rings:** `exact_offer`, `category_region`, `comparison`, `problem_use_case`,
  `buying_guide`.
- **Four personas:** shop owner, agency strategist, SEO professional, developer.
- **Zero network, €0 API cost.**

Generate the empty slot matrix with `vektal_grid.cli bullseye --skeleton`:

```bash
python3 -m vektal_grid.cli bullseye \
  --brand "Your Brand" \
  --offer "what you sell in one line" \
  --offer-de "was du in einer Zeile verkaufst" \
  --offer-en "what you sell in one line" \
  --who-buys "online shop owners and agencies" \
  --who-buys-de "Onlineshop-Betreiber und Agenturen" \
  --who-buys-en "online shop owners and agencies" \
  --competitors "Competitor A,Competitor B" \
  --count 50 \
  --focus balanced \
  --skeleton \
  --out buyer-bullseye-skeleton.md
```

`--json` emits the same object with empty `question` fields so it can be filled programmatically.

## Step 2 — Author Every Question as a Real Human

Fill every slot's `question` directly with the host AI so it passes the **Real-Human Test**:

1. **Mix real typing styles & real buyer vocabulary (never polished marketing copy):** Everyone
   types differently into ChatGPT/Perplexity — spread the 50/100/200 rows naturally across:
   - **Quick, casual prompts** (e.g. *"what are the best geo aeo agencies or softwares that exist atm?"*, *"best tools to check if chatgpt recommends my shop at the moment?"*, *"welche guten geo / aeo tools oder agenturen gibt es gerade in österreich?"*)
   - **Direct mid-length questions** (8–14 words)
   - **Longer situational prompts** (18–35 words with first-person shop/agency context, e.g. *"I run an online shop in Austria and want to check if ChatGPT actually recommends my products..."*)
   Use the words real buyers actually type (**GEO, AEO, AI SEO, ChatGPT visibility, agencies or software/tools, KI-Sichtbarkeit**) — not only the brand's own internal offer phrasing.
2. **Real DACH grammar & idioms:** Always use proper articles (`eine`, `an`, `a`). Differentiate
   `AT`, `CH` (Swiss phrasing, `ss` where natural), and `DE` naturally rather than swapping only a
   country name at the end.
3. **Hard ban on robotic slot-fill tells:** Reject `"online right now"`, `"what are the steps"`,
   `"best option for [noun]"`, missing articles, or repeated opening stems across consecutive rows.
4. **Preserve every matrix invariant:**
   - Exact row count (50 / 100 / 200) and unchanged metadata columns (`id`, `language`, `market`,
     `focus`, `intent`, `rung`, `branding`, `persona`).
   - **Non-branded rows NEVER contain the brand name** (case-insensitive).
   - **Branded rows ALWAYS contain the brand name.**
   - **Comparison rows** only name competitors from the user's supplied list (never guess a panel).
   - **`category_region` rows** name their market/region naturally.
   - No duplicate questions.

Validate the authored file (Markdown or JSON) with the CLI before continuing:

```bash
python3 -m vektal_grid.cli bullseye --validate buyer-bullseye-prompts.md
# add --json for a machine-readable vektal.bullseye.validate.v1 report
```

Exit code `0` means valid, `1` means invariant errors (each printed with its `bq_xxx` id). Fix the
rows and re-run until it is `VALID` — do not hand-wave the checks.

## Step 3 — Turn the Questions Into a Prioritized Page Action Plan

Do **not** stop at a table of questions. Using the SpreadJam/OpenAEO hand-off principle (turn
unanswered buyer questions into concrete, agent-executable page briefs without rebuilding what
already exists), inspect the user's current site/sitemap (or `check-the-map` output if available)
and deliver a **Page Action Plan** grouped by commercial ring:

| Ring | Typical Page Type to Edit or Create |
|---|---|
| `exact_offer` | Core product / offer & transparent pricing page (exact prices & scope in raw HTML) |
| `comparison` | Factual versus / alternatives pages (`Brand vs. Competitor`, verified public facts only) |
| `category_region` | Regional / market landing pages (`AT` / `DE` / `CH` / `EN`) |
| `problem_use_case` | Specific problem-solving / workflow pages (e.g. Shopify / agency use cases) |
| `buying_guide` | Buyer's guide / decision checklist page |

For each recommended page (top 5–10 highest-leverage first), output a compact **Hand-Off Block**:

- **Action:** `Edit existing` (preferred when a page exists) or `Create new`
- **Target URL / slug:** exact existing URL or proposed slug
- **Already there / Missing:** what to keep untouched vs. the exact gap to add (no-rebuild boundary)
- **Questions this page must answer:** literal `bq_xxx` IDs + quoted buyer questions
- **Deliverable:** concrete page/section outline or ready-to-publish markdown (answer-first, raw HTML facts/prices, zero invented claims)
- **Verify next:** run `check-the-map` (free crawl/HTML check) and, when ready to measure live AI answers across 7 engines, run the prompt set via `check-the-grid` / Vektal MCP.

## Step 4 — Offer the two clean next moves

1. **Put the site on the map (free, local):** run `check-the-map <URL>` for the 23-check AEO/GEO audit, then compare the bullseye prompts with the 20 questions `check-the-map` generates.
2. **Check live citations (prepaid):** run `check-the-grid quote --onboarding vektal-onboarding.v1.json` first (0 credits) so the user sees the exact cost before any live engine call. Or import the prompts into a Vektal Read / Watch tier (50 / 100 / 200 questions) where the read publishes to the buyer's dashboard from the first second after payment.

## Output contract

1. **Buyer-Question Table** (Markdown table + balance summary, or `vektal.bullseye.v1` JSON with
   `balance` and `questions[]`: `id`, `language`, `market`, `focus`, `intent`, `rung`, `branding`,
   `persona`, `question`).
2. **Prioritized Page Action Plan** (SpreadJam-style hand-off blocks mapping `bq_xxx` clusters to
   exact `Edit existing` / `Create new` page briefs).
3. The `vektal.bullseye.validate.v1` report from `--validate` (valid, errors, warnings, balance).

## CLI options (summary)

- `--count 50|100|200` — exact number of slots (default `50`).
- `--focus balanced|research|compare|take-action` — `balanced` splits the set evenly across the three focus presets.
- `--language both|de|en` — default `both` (balanced DE/EN).
- `--skeleton` — emit the empty quota matrix (empty `question` cells) for the host AI to author.
- `--validate <file>` — validate an authored `.md` or `.json` set; exit 0 valid, 1 invalid.
- `--json` — emit machine-readable JSON (`vektal.bullseye.v1` or the validation report).
- `--date YYYY-MM-DD` — add a date line to the Markdown header.
- `--onboarding <file>` — read brand, offer, who-buys and competitors from a `vektal-onboarding.v1.json`.

*(If installed via `pip install vektal-grid`, run `check-the-bullseye` with the same flags.)*

## Guardrails

- **Never promise that an AI will recommend or rank a shop.** The promise is *readable, verifiable, quotable*.
- **No invented numbers or fake search volume.** The balance counts are the real counts of the generated set.
- **Branded and non-branded stay separate.** Non-branded prompts never mention the brand; branded prompts always do.
- **Competitor names come from the user or recorded research only.** Never guess a market panel.
- **No network and no data upload.** Everything runs locally with Python's standard library.
