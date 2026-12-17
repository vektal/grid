# Stage 4 — Prioritized Page Action Plan (SpreadJam-style hand-off blocks)

This is Stage 4 of the single `grid` skill. A validated Buyer-Question Bullseye set is not the
deliverable on its own; unanswered buyer questions are turned into concrete, agent-executable
page briefs **without rebuilding what already exists**.

## When to run this stage

After Stage 2 (`--skeleton` → author every question → `--validate`) and, ideally, after Stage 1
(`vektal-grid map`) so you know which pages exist and what already passes the 23 checks.

## Ranking order

Rank candidate pages by commercial leverage, highest first (top 5–10 blocks in a full plan;
top 6 is a good concise hand-off):

1. `exact_offer` — the core offer / pricing page (exact scope and prices in raw HTML)
2. `comparison` — factual versus / alternatives pages (verified public facts only)
3. `category_region` — regional / market landing pages (`AT` / `DE` / `CH` / `EN`)
4. `problem_use_case` — specific problem-solving / workflow pages
5. `buying_guide` — buyer's guide / decision checklist pages

**Prefer `Edit existing` over `Create new`.** If a page already exists, name its exact URL and
what must be kept untouched. Create a new page only when no existing route can answer the
cluster without breaking its scope.

## Hand-off block contract (exact fields)

Every block uses these fields, in this order:

- **Action:** `Edit existing` or `Create new`
- **Target URL / slug:** exact existing URL (verified in the sitemap/site routes) or proposed
  slug
- **Already there / Missing:** what exists today and must not be rebuilt vs. the exact gap to
  add (the no-rebuild boundary)
- **Questions this page must answer:** literal `bq_xxx` IDs + the quoted buyer questions from
  the validated Bullseye table
- **Deliverable:** concrete page/section outline or ready-to-publish Markdown — answer-first,
  raw HTML facts/prices, zero invented claims
- **Verify next:** the `map → grid` loop — run the free local Map Check first (`map`), then
  when ready measure live AI answers across the seven engines with the validated prompt set
  ([`03-grid.md`](03-grid.md) / `https://api.vektal.systems/mcp`)

Optional per block: **Ring**, **Priority**, **Location / chrome placement** (which navigation
or footer group the page belongs to; never create an orphan page).

## Example block

```markdown
### 1. Edit existing — Pricing / offer page
- **Action:** Edit existing
- **Target URL / slug:** https://example.com/pricing/ (and /de/pricing/)
- **Already there / Missing:** the three price cards and checkout links already exist; missing
  the answer-first scope row (questions per read, 7 engines, 3 passes) and the FAQ that
  answers the exact-pricing questions.
- **Questions this page must answer:** `bq_001` "What does a fixed-price AI visibility read
  cost?" · `bq_006` "Is there a one-off price without a subscription?"
- **Deliverable:** add a 4-row scope table in raw HTML under the price cards, plus a 3-question
  FAQ that mirrors the visible answers; no new claims, no invented numbers.
- **Verify next:** `vektal-grid map <URL>` → confirm the fact table passes; then run `bq_001`
  and `bq_006` through the Grid quote and check citation in the next pass.
```

## Rules

- **Literal IDs.** Every block cites the exact `bq_xxx` IDs and quoted questions; never
  paraphrase a buyer question into marketing copy.
- **No invented numbers or claims.** A price, check count or scope line comes from the site's
  own facts/registry or is left out.
- **No promises of ranking.** Pages make the site *readable, verifiable, quotable*; they never
  promise that an AI will recommend, name or rank the shop.
- **No-rebuild boundary.** State what already exists and keep it; do not propose a rewrite when
  an edit closes the gap.
- **No orphan pages.** Every page recommendation states where it enters navigation/footer or
  which existing route it extends.
- **`map → grid` verify loop.** Every block ends with the free Map Check and the live Grid
  verification step; a plan without a verification path is not finished.
