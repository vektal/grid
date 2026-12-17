# vektal/grid

> **First you put your business on the map. Now see where you sit on the Grid.**

Deterministic, zero-dependency AEO/GEO site-readiness checker (**`check-the-map`**), live 7-engine AI citation CLI & agent skill (**`check-the-grid`**) and free **Buyer-Question Bullseye** prompt generator (**`buyer-question-bullseye`**) by [Vektal](https://vektal.systems).

Works identically across **Pi**, **Claude Code**, **Codex**, **Gemini**, **ChatGPT**, and **Grokbot**.

---

## Three tools, one repo

| Tool / Skill | What it does | Cost | Account needed? |
|---|---|---|---|
| **`check-the-map`** (`skills/check-the-map`) | 23 deterministic local checks (Crawl · Data/Entity · Answer Readiness), 60s mini-onboarding, optional in-memory Google Search Console export drop-in, 20 diverse buyer questions across 6 intent styles, portable `vektal-onboarding.v1.json` | **€0 (100% local)** | No |
| **`buyer-question-bullseye`** (`skills/buyer-question-bullseye`) | AI-native 50 / 100 / 200 buyer-question workflow: deterministic quota skeleton (`--skeleton`), host-AI authored questions, invariant validator (`--validate`) and a prioritized Page Action Plan across DE / AT / CH / EN | **€0 (100% local)** | No |
| **`check-the-grid`** (`skills/check-the-grid`) | Live multi-engine AI citation checks via [Vektal Grid API](https://docs.vektal.systems), terminal ASCII Grid, `--save-state` / `--diff`, dry-run `/v1/quote`, `Idempotency-Key` retries, 20→50/100/200 account import | **100 credits = €1** (`€0.01/credit`) | Browserless (`check-the-grid register`, 2s) |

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

Or run the interactive Vektal-branded mini-onboarding (with optional local GSC `.zip` / `Queries.csv` drop-in):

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

python3 -m vektal_grid.cli bullseye --validate buyer-bullseye-prompts.md
```

Install editable CLI commands (`vektal-grid`, `check-the-map`, `check-the-grid`, `check-the-bullseye`):

```bash
pip install -e .
```

---

## Install in Any Coding Harness or Agent Runtime

Works with **OpenClaw / Clawdbot**, **Claude Code**, **Pi**, **Hermes**, **Cursor**, **Windsurf**, **Cline / Roo Code**, **OpenCode**, **Antigravity**, **Codex**, **Gemini CLI**, **ChatGPT**, **Grokbot**, and any **MCP** client:

| Harness / Runtime | One-command install |
|---|---|
| **Universal (`skills.sh` / Agent Skills standard)** | `npx skills add vektal/grid` |
| **OpenClaw / Clawdbot** | `git clone https://github.com/vektal/grid.git ~/.openclaw/skills/vektal-grid` *(all three `SKILL.md` files carry `metadata.openclaw`)* |
| **Claude Code** | Install via `.claude-plugin/marketplace.json` / `.claude-plugin/plugin.json` |
| **Pi (`pi`) / Hermes / Antigravity** | `ln -s "$(pwd)/skills/check-the-map" ~/.pi/skills/check-the-map && ln -s "$(pwd)/skills/check-the-grid" ~/.pi/skills/check-the-grid && ln -s "$(pwd)/skills/buyer-question-bullseye" ~/.pi/skills/buyer-question-bullseye` |
| **Cursor / Windsurf / Cline / OpenCode** | Copy `.cursor/rules/vektal-grid.mdc` + `AGENTS.md` (or add `mcp.json` for hosted `https://api.vektal.systems/mcp`) |
| **Hosted MCP (any client)** | Point your MCP config at `https://api.vektal.systems/mcp` (see `mcp.json`) |

---

## Buyer-Question Bullseye (50 / 100 / 200 prompts, DE/AT/CH/EN)

`buyer-question-bullseye` is an AI-native workflow: the CLI owns the deterministic quota skeleton
(`--skeleton`) and the invariant validator (`--validate`); the host AI running the skill writes every
question in a real buyer's voice and turns the validated set into a prioritized **Page Action Plan**
(which pages to edit or create, mapped to exact `bq_xxx` questions). It uses the same three focus
presets the 2026-12-17 Peec AI teardown found effective:

| Focus | Non-branded / Branded | Informational / Commercial / Transactional |
|---|---|---|
| **Research** | 100% / 0% | 50% / 40% / 10% |
| **Compare options** | 80% / 20% | 25% / 50% / 25% |
| **Take action** | 80% / 20% | 25% / 25% / 50% |

Every prompt is tagged with its language (`de` / `en`), market (`AT` / `DE` / `CH` / `EN`),
focus, intent, commercial ring (`exact_offer`, `category_region`, `comparison`,
`problem_use_case`, `buying_guide`), branding and persona. Output is Markdown or
`vektal.bullseye.v1` JSON via `--json`. `--validate <file>` checks row count, metadata against the
quota skeleton, branded/non-branded brand presence, duplicate/robotic slot-fill tells, repeated
opening stems, comparison competitors and market tokens, returning `vektal.bullseye.validate.v1`
(exit 0 valid, 1 invalid).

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

`check-the-map` exports a portable **`vektal-onboarding.v1.json`** bundle containing your site profile, Map Check summary, optional in-memory GSC query terms (raw GSC file is never persisted or uploaded), and your **20 generated buyer questions**.

When you import that bundle into [console.vektal.systems](https://console.vektal.systems) and choose a tier (**50 / 100 / 200 questions**), Vektal keeps all **20** imported questions and generates only the delta (**+30** / **+80** / **+180**) so your full tier is tracked with zero duplicate work.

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
