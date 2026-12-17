---
name: check-the-map
description: Run a deterministic 23-check AEO/GEO site-readiness audit ("Map Check"), walk the user through a 60-second mini-onboarding with optional local Google Search Console export drop-in, generate 20 diverse buyer questions across 6 intent styles, and prepare a portable vektal-onboarding.v1.json handoff for Vektal's live 7-engine Grid API. Use when asked to "check my site for AI search", "audit AEO/GEO", "check the map", "check robots.txt for AI crawlers", "validate llms.txt", or "generate AI buyer questions".
homepage: https://github.com/vektal/grid
metadata: {"openclaw":{"emoji":"🗺️","requires":{"bins":["python3"]},"homepage":"https://github.com/vektal/grid"}}
---

# check-the-map — Deterministic AEO/GEO Site Readiness & Mini-Onboarding

> *"First you put your business on the map. Now see where you sit on the Grid."*

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and **Grokbot**. Zero third-party Python dependencies (`stdlib` only). Runs **100% locally** (€0 API cost, zero account required).

## When to run this skill

Run when a user wants to know whether AI answer engines (ChatGPT, Perplexity, Gemini, Claude, Google AI) can crawl, parse, verify, and quote their website — or wants to generate real buyer questions before checking live citations with `check-the-grid`.

## Exact 4-step workflow (follow in order)

### Step 1 — Mini-Onboarding (collect or confirm 5 core fields + GSC choice)
If the user only gave you a URL, ask **one compact batch** of questions in your harness (never one question per turn if you can batch them cleanly):
1. **Website URL** (required)
2. **One-line description** of what the business sells (optional — auto-derived from the homepage if skipped)
3. **Target market & language** (e.g. `en / US`, `de / AT`, `de / DE`) + **who buys** (optional — auto-derived if skipped)
4. **Top 2–3 competitors** (optional)
5. **Google Search Console export (optional, parsed 100% locally in memory — never stored or uploaded):**
   Ask explicitly:
   > *"Would you like to drop in a Google Search Console export (`.zip` or `Queries.csv`) so your 20 buyer questions are grounded in real search demand? Reply with: **(a)** a file path, **(b)** `guide me` for 3-step export instructions, or **(c)** `skip`."*

If the user replies **`guide me`**, print:
1. Open [search.google.com/search-console](https://search.google.com/search-console) → select your property.
2. Go to **Performance → Search results** (set date range to last 3 or 6 months).
3. Click **Export** (top right) → **Download CSV** (downloads a `.zip` containing `Queries.csv`) and drop the file path here.

### Step 2 — Run the deterministic 23-check Map audit + 20-question generator
Execute the zero-dependency CLI:

```bash
python3 -m vektal_grid.cli map <URL> \
  --name "<BRAND>" \
  --one-line "<ONE_LINE>" \
  --lang "<LANG>" \
  --region "<REGION>" \
  --who-buys "<AUDIENCE>" \
  --competitors "<COMP1,COMP2>" \
  --gsc-export "<PATH_OR_OMIT>" \
  --save-onboarding vektal-onboarding.v1.json
```

*(If installed via `pip install vektal-grid`, invoke `check-the-map <URL> ...` directly.)*

What this produces deterministically (byte-reproducible, zero LLM guessing):
- **23 checks across 3 families:**
  - **Crawl (9):** HTTPS, HTTP 200, canonical, `robots.txt` reachability, AI crawler matrix (`GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `PerplexityBot`, `Google-Extended`, `Applebot-Extended`), `sitemap.xml`, clean HTML-to-script ratio.
  - **Data & Entity (8):** JSON-LD presence, `Organization`/`LocalBusiness`/`Store`, `Product`/`Offer`/`Service`, `FAQPage`, `sameAs` entity links, `og:` metadata, `hreflang`, explicit pricing/contact/legal signals.
  - **Answer Readiness (6):** `llms.txt` presence & structure, `llms-full.txt` or Markdown twin, single clear `H1`, question-shaped `H2`/`H3` headings, direct-answer lead paragraphs, structured comparison/fact tables.
- **20 diverse buyer questions** across **6 buyer-intent styles**:
  1. Category discovery (4)
  2. Comparison & alternatives (4)
  3. Problem → solution (4)
  4. Pricing, value & ROI (3)
  5. Market / local / language-specific (3)
  6. Trust, proof & verification (2)
- **`vektal-onboarding.v1.json`**: Portable bundle containing the site profile, Map Check report, optional GSC query summary (aggregated terms only — raw export never persisted), and all 20 buyer questions.

### Step 3 — Present the findings clearly (no invented scores, no sales fluff)
Summarize:
1. Exact **passed / failed** counts (`X/23`) and the top 3 concrete technical fixes (exact URLs/headers/tags to fix).
2. The **20 generated buyer questions** grouped by intent style — ask if the user wants to edit or swap any before running them live.

### Step 4 — Offer the two clean next moves
1. **Run a live Grid check right here (`check-the-grid`):**
   Show a free dry-run cost estimate (`check-the-grid quote --onboarding vektal-onboarding.v1.json`, €0 cost). Explain clearly that **1,000 credits = €1** (`1 credit = €0.001`), self-serve signup at https://console.vektal.systems/dev/start includes **1,000 free trial credits**, browserless `check-the-grid register` also creates a key in 2 seconds with zero browser tabs, and live multi-engine queries run once the account is claimed or topped up.
2. **Import into a full Vektal Read / Watch account (50 / 100 / 200 questions):**
   Explain the **delta rule**: if they import `vektal-onboarding.v1.json` into `console.vektal.systems` and pick a **50-question tier**, Vektal keeps all **20** questions generated here and generates only the remaining **30** (or **+80** for 100, **+180** for 200) so **all 50 / 100 / 200 are tracked seamlessly** with zero duplicate work.

## Guardrails
- Never promise that fixing these checks guarantees an AI will recommend or rank a site. The guarantee is **readable, verifiable, quotable**.
- Never upload or persist raw GSC export files without explicit user action; parse in memory only.
- Never invent check results or counts — always quote the exact JSON output from `vektal_grid`.
