# Stage 2 — AI-Native Buyer-Question Bullseye (CLI `--skeleton` / `--validate`)

The free, AI-native buyer-question planning workflow that ships in the public `vektal/grid`
repository.

## Core Principle: Script Owns the Math, Host AI Owns the Human Voice

**Do NOT generate final buyer questions from rigid string templates.** Real buyers do not type
slot-filled keywords into ChatGPT or Perplexity.

- **The CLI (`vektal_grid.cli bullseye`)** owns only the **quota skeleton** (exact 50 / 100 / 200
  slot counts across language, market, focus, intent, ring, branding, and persona) and the
  **invariant validator** (`--validate`).
- **The host AI running this skill** (Claude, ChatGPT, Cursor, OpenClaw, Pi, Antigravity) writes
  every question natively as a real human buyer would type it, and then maps those questions into
  concrete **Page Recommendations** (edit vs. create) — see [`04-page-plan.md`](04-page-plan.md).

## Step 1 — Lock the Quota Matrix (50 / 100 / 200 Slots)

- **Sizes:** `50`, `100`, or `200` prompts.
- **Balanced DE/EN:** half German (`de-AT`, `de-DE`, `de-CH`) and half English (`EN`, DACH region).
- **Three focus presets**, equal thirds in `balanced` mode:

| Focus | Non-branded / Branded | Informational / Commercial / Transactional |
|---|---|---|
| Research | 100% / 0% | 50% / 40% / 10% |
| Compare options | 80% / 20% | 25% / 50% / 25% |
| Take action | 80% / 20% | 25% / 25% / 50% |

- **Five commercial rings:** `exact_offer`, `category_region`, `comparison`, `problem_use_case`,
  `buying_guide`.
- **Four personas:** shop owner, agency strategist, SEO professional, developer.
- **Zero network, €0 API cost.**

Generate the empty slot matrix (or inspect existing balance) with `vektal_grid.cli bullseye`:

```bash
python3 -m vektal_grid.cli bullseye \
  --brand "Vektal" \
  --offer "AI visibility read" \
  --offer-de "KI-Sichtbarkeitsanalyse" \
  --offer-en "AI visibility read" \
  --who-buys "online shop owners and agencies" \
  --who-buys-de "Onlineshop-Betreiber und Agenturen" \
  --who-buys-en "online shop owners and agencies" \
  --competitors "Peec AI,Otterly,Profound,Promptwatch" \
  --count 50 \
  --focus balanced \
  --skeleton \
  --out bullseye-skeleton.md
```

`--skeleton` emits the exact locked quota matrix — `id`, `language`, `market`, `focus`,
`intent`, `rung`, `branding`, `persona` — with a blank `question` slot for every row. `--json`
emits the same object with empty `question` fields.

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

Validate invariants after authoring:

```bash
python3 -m vektal_grid.cli bullseye --brand "Vektal" --validate bullseye-prompts.md
```

`--validate <path>` parses a Markdown table or a `vektal.bullseye.v1` JSON file and fails
non-zero when:

- row count is not 50 / 100 / 200, or balance counts drift from the focus preset / quota skeleton,
- any `non_branded` question mentions the brand (case-insensitive),
- any `branded` question omits the brand,
- robotic slot-fill tells appear (`"online right now"`, `"what are the steps"`,
  `"best option for "`), or
- consecutive rows repeat the same opening 4-word stem.

It also refuses placeholders, duplicate rows, out-of-sequence IDs, comparison rows that name no
supplied competitor, and unknown competitors. Output is `vektal.bullseye.validate.v1`
(`VALID` / `INVALID`, errors, warnings, computed balance); exit code `0` valid, `1` invalid.

## Step 3 — Turn the Questions Into a Prioritized Page Action Plan

Do **not** stop at a table of questions. Using the SpreadJam/OpenAEO hand-off principle (turn
unanswered buyer questions into concrete, agent-executable page briefs without rebuilding what
already exists), inspect the user's current site/sitemap (or the Stage 1 Map Check output if
available) and deliver a **Page Action Plan** grouped by commercial ring:

| Ring | Typical Page Type to Edit or Create |
|---|---|
| `exact_offer` | Core product / offer & transparent pricing page (exact prices & scope in raw HTML) |
| `comparison` | Factual versus / alternatives pages (`Brand vs. Competitor`, verified public facts only) |
| `category_region` | Regional / market landing pages (`AT` / `DE` / `CH` / `EN`) |
| `problem_use_case` | Specific problem-solving / workflow pages (e.g. Shopify / agency use cases) |
| `buying_guide` | Buyer's guide / decision checklist page |

For each recommended page (top 5–10 highest-leverage first), output a compact **Hand-Off Block**
using the exact fields in [`04-page-plan.md`](04-page-plan.md):

- **Action:** `Edit existing` (preferred when a page exists) or `Create new`
- **Target URL / slug:** exact existing URL or proposed slug
- **Already there / Missing:** what to keep untouched vs. the exact gap to add (no-rebuild boundary)
- **Questions this page must answer:** literal `bq_xxx` IDs + quoted buyer questions
- **Deliverable:** concrete page/section outline or ready-to-publish markdown (answer-first, raw HTML facts/prices, zero invented claims)
- **Verify next:** run Stage 1 `vektal-grid map` (free crawl/HTML check) and, when ready to measure live AI answers across 7 engines, run the validated prompt set through [`03-grid.md`](03-grid.md) / Vektal MCP.

## Output contract

1. **Buyer-Question Table** (Markdown table + balance summary, or `vektal.bullseye.v1` JSON with
   `balance` and `questions[]`: `id`, `language`, `market`, `focus`, `intent`, `rung`, `branding`,
   `persona`, `question`).
2. **Prioritized Page Action Plan** (SpreadJam-style hand-off blocks mapping `bq_xxx` clusters to
   exact `Edit existing` / `Create new` page briefs).

## Rules

- **Never promise an AI will recommend or rank a shop.** The promise is *readable, verifiable,
  quotable*.
- **No invented numbers or search volume.** Balance counts are the real counts of the generated
  set; quote them from the validated output.
- **Competitor names come from the user or from recorded research only.** Do not guess a market
  panel.
- **The public skill and CLI are the source of truth.** This repo keeps the dogfooded prompt set
  and the internal workflow; it does not fork the generator.
