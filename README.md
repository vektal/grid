# vektal/grid — one master skill (`grid`)

> **First you put your business on the map. Now see where you sit on the Grid.**

One deterministic, zero-dependency master agent skill (**`grid`**) and its unified Python
stdlib CLI by [Vektal](https://vektal.systems). The skill routes the full four-stage AI
visibility workflow, or any single stage on demand, through progressive-disclosure references.

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and
**Grokbot**.

---

## One skill, four stages

The repository has a single `SKILL.md` at the root (`name: grid`) with four reference files:

| Stage | Reference | What it does | Cost | Account needed? |
|---|---|---|---|---|
| **1 — Check the Map** | [`references/01-map.md`](references/01-map.md) | 23 deterministic local checks (Crawl · Data/Entity · Answer Readiness), 60s mini-onboarding, optional in-memory Google Search Console export drop-in, 20 diverse buyer questions, portable `vektal-onboarding.v1.json` | **€0 (100% local)** | No |
| **2 — Buyer-Question Bullseye** | [`references/02-bullseye.md`](references/02-bullseye.md) | AI-native 50 / 100 / 200 buyer-question workflow: deterministic quota skeleton (`--skeleton`), host-AI authored questions, invariant validator (`--validate`) across DE / AT / CH / EN | **€0 (100% local)** | No |
| **3 — Check the Grid** | [`references/03-grid.md`](references/03-grid.md) | Live 5-engine AI citation bundle across a 7-surface Read via hosted MCP (`https://api.vektal.systems/mcp`) or the Grid API, terminal ASCII Grid, `--save-state` / `--diff`, free `/v1/quote`, `Idempotency-Key` retries, 20→50/100/200 account import | Prepaid credits (quote shows exact cost) | Browserless signup, 2s |
| **4 — Page Action Plan** | [`references/04-page-plan.md`](references/04-page-plan.md) | Prioritized SpreadJam-style hand-off blocks: `Edit existing` / `Create new`, target URL, already there / missing, literal `bq_xxx` questions, deliverable, `map → grid` verify loop | **€0** | No |

Legacy console commands remain available after `pip install -e .`:
`vektal-grid` (subcommands `map`, `bullseye`, `quote`, `grid`, `diff`, `register`).

---

## Quickstart (zero dependencies, Python 3.10+)

```bash
git clone https://github.com/vektal/grid.git
cd grid
python3 -m vektal_grid.cli map https://vektal.systems \
  --one-line "AI visibility audit and 7-engine Grid API" \
  --region AT \
  --who-buys "online shops and SaaS teams" \
  --save-onboarding vektal-onboarding.v1.json
```

Or run the interactive Vektal-branded mini-onboarding (with optional local GSC `.zip` /
`Queries.csv` drop-in):

```bash
python3 -m vektal_grid.cli onboard https://your-site.com
```

Generate a 50-slot Buyer-Question Bullseye skeleton (local, €0), author every question as a
real buyer, then validate the invariants:

```bash
python3 -m vektal_grid.cli bullseye \
  --brand "Your Brand" \
  --offer "what you sell in one line" \
  --who-buys "online shop owners and agencies" \
  --competitors "Competitor A,Competitor B" \
  --count 50 \
  --skeleton \
  --out buyer-bullseye-skeleton.md

python3 -m vektal_grid.cli bullseye --brand "Your Brand" --validate buyer-bullseye-prompts.md
```

Install editable CLI commands:

```bash
pip install -e .
```

---

## Install in Any Coding Harness or Agent Runtime

Because there is one skill at the repository root, every harness installs the repo root once.

| Harness / Runtime | One-command install |
|---|---|
| **Universal (`skills.sh` / Agent Skills standard)** | `npx skills add vektal/grid` |
| **OpenClaw / Clawdbot** | `git clone https://github.com/vektal/grid.git ~/.openclaw/skills/vektal-grid` *(root `SKILL.md` carries `metadata.openclaw`)* |
| **Claude Code** | Install via `.claude-plugin/marketplace.json` / `.claude-plugin/plugin.json` |
| **Pi (`pi`) / Hermes / Antigravity** | `ln -s "$(pwd)" ~/.pi/skills/grid` |
| **Cursor / Windsurf / Cline / OpenCode** | Copy `.cursor/rules/vektal-grid.mdc` + `AGENTS.md` (or add `mcp.json` for hosted `https://api.vektal.systems/mcp`) |
| **Hosted MCP (any client)** | Point your MCP config at `https://api.vektal.systems/mcp` (see `mcp.json`) |

---

## Buyer-Question Bullseye (50 / 100 / 200 prompts, DE/AT/CH/EN)

`--skeleton` emits the exact locked quota matrix: `id`, `language`, `market`, `focus`,
`intent`, `rung`, `branding`, `persona` and a blank `question` cell. The host AI writes every
question in a real buyer's voice, then `--validate <file>` enforces the invariants. It uses the
same three focus presets the 2026-12-17 Peec AI teardown found effective:

| Focus | Non-branded / Branded | Informational / Commercial / Transactional |
|---|---|---|
| **Research** | 100% / 0% | 50% / 40% / 10% |
| **Compare options** | 80% / 20% | 25% / 50% / 25% |
| **Take action** | 80% / 20% | 25% / 25% / 50% |

Every prompt is tagged with its language (`de` / `en`), market (`AT` / `DE` / `CH` / `EN`),
focus, intent, commercial ring (`exact_offer`, `category_region`, `comparison`,
`problem_use_case`, `buying_guide`), branding and persona. Output is Markdown or
`vektal.bullseye.v1` JSON via `--json`.

`--validate <file>` parses a Markdown table or `vektal.bullseye.v1` JSON and fails non-zero if
the row count is not 50 / 100 / 200, the balance/metadata drifts from the focus preset/skeleton,
a non-branded question mentions the brand, a branded question omits it, a robotic slot-fill
tell (`"online right now"`, `"what are the steps"`, `"best option for "`) appears, or
consecutive rows repeat the same opening 4-word stem. It returns
`vektal.bullseye.validate.v1` (exit 0 valid, 1 invalid).

---

## Real output (dogfooded on `https://vektal.systems`, 2026-12-15)

```text
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
VEKTAL · CHECK THE MAP
https://vektal.systems  ·  22/23 checks passed  ·  schema vektal.map_report.v1
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

CRAWL (9/9)    · HTTPS, HTTP 200, canonical, robots.txt, GPTBot/ClaudeBot/PerplexityBot allowed, sitemap.xml, 61% readable HTML
DATA (8/8)     · 9 JSON-LD objects (Organization, Service, FAQPage, sameAs), OG/meta, lang/hreflang, pricing/legal signals
ANSWERS (5/6)  · /llms.txt (24 links), /llms-full.txt, 1 H1, 2 question headings, 34 concise paragraphs · FAIL: A06_FACT_TABLE (0 tables)
```

---

## Seamless 20 → 50 / 100 / 200 Account Handoff

`vektal-grid map` exports a portable **`vektal-onboarding.v1.json`** bundle containing your site
profile, Map Check summary, optional in-memory GSC query terms (raw GSC file is never persisted
or uploaded), and your **20 generated buyer questions**.

When you import that bundle into [console.vektal.systems](https://console.vektal.systems) and
choose a tier (**50 / 100 / 200 questions**), Vektal keeps all **20** imported questions and
generates only the delta (**+30** / **+80** / **+180**) so your full tier is tracked with zero
duplicate work.

```bash
python3 -m vektal_grid.cli import-preview --onboarding vektal-onboarding.v1.json --tier 50
```

---

## Run Tests

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).
