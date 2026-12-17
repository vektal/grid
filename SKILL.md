# vektal-grid — one question, five answer engines, one response

vektal-grid asks several answer engines the same question and returns, per engine, the
answer, the pages it cited, whether each request knob was honored, the engine's status and
what the call cost. It is built for agents and for the people who wire them: one HTTP
endpoint, one MCP tool, one CLI command, one response shape.

This file is the whole skill. It is canonical here and served at
`https://docs.vektal.systems/skill.md`. Source, issues and client install:
`https://github.com/vektal/grid`.

## What it is for

Use it when you need to know how the answer surfaces treat a question — not what a search
engine ranks, but what an assistant says, which sources it leans on, and where it is silent.
The measurement is the product: a failed engine is a row with a status, not a failed call.

## Authentication

Every request carries an API key:

```
Authorization: Bearer vgk_live_...
```

A key is the account. There is no project, no tenant, no second identifier. Get one
yourself: sign in at `https://console.vektal.systems/dev/start` with GitHub, Google or an
email link, and the console shows a fresh `vgk_live_...` key once together with 1,000 free
trial credits (once per verified address). An agent with no browser can register itself
instead: `GET https://api.vektal.systems/v1/agents/challenge` then
`POST https://api.vektal.systems/v1/agents/register`. Top up and manage keys at
`https://console.vektal.systems/console/keys`.

Only the key's sha256 is stored, so the plaintext is shown once and a lost key is rotated or
replaced, never recovered. `GET /v1/me` returns the key's balance.

No key, or a key that does not exist: `401 unauthorized`.

## The endpoint

```
POST https://api.vektal.systems/v1/answer
Content-Type: application/json
```

Request body:

| field | type | notes |
|---|---|---|
| `query` | string | the question, written the way a buyer would type it; each engine is asked this exact text |
| `engines` | string[] | which engines to ask, in your order. Sold: `openai`, `anthropic`, `gemini`, `perplexity`, `azure` |
| `search_country` | string | two-letter country the search is answered from, e.g. `AT` |
| `search_language` | string | two-letter search language, e.g. `de` |
| `answer_language` | string | two-letter answer language; v1 does not translate, so an engine answering in the question's language reports this knob as not honored |
| `freshness` | string, optional | `day` \| `week` \| `month` \| `year`; null means no window |
| `cache` | string | `off` (default), `1h`, `24h`. `off` stores nothing |
| `store_evidence` | boolean | default `true`: the evidence bundle travels inline in the response and is yours |

Response body (one cell per requested engine, in your order):

| field | meaning |
|---|---|
| `query_id`, `created_at` | this request's id and the time it was served |
| `engines_requested`, `engines_completed`, `engines_failed` | the counts; failed means `error` or `timeout` |
| `total_credits_billed` | what this request cost, in whole credits (1 credit = €0.001) |
| `cache_hit` | true when the whole answer set came from the TTL cache |
| `answers[]` | per engine: `engine`, `status`, `answer_text`, `citations[]`, `parameters_honored`, `data_residency_note`, `cost_usd_billed`, `cost_usd_actual`, `latency_ms`, `cache_hit` |
| `evidence` | the query, the request as served, the same cells and the time — the response defends itself without a second call |

`status` is one of `ok`, `degraded`, `timeout`, `error`. `degraded` means the provider
stopped at its output limit: the answer is partial and labeled. `timeout` and `error` carry
`answer_text: null`, because a hole is never rendered as content.

`parameters_honored` reports every knob for every engine. `honored: false` always carries a
`note` saying what the engine did instead. Silence is not the same answer as honored.

## Pricing

One credit is €0.001 (1,000 credits = €1). The grid bills flat per answer, no
subscription and no seat price:

| answer | credits | per 1,000 |
|---|---|---|
| cached answer (any engine) | 2 credits | €2 / 1,000 |
| live standard (Perplexity, Gemini, Copilot / Azure) | 10 credits | €10 / 1,000 |
| live frontier (OpenAI, Claude) | 25 credits | €25 / 1,000 |
| full five-engine live query bundle | 80 credits | €80 / 1,000 |

A full five-engine live query is an 80-credit request (10 + 10 + 10 + 25 + 25). The trial
grant is 1,000 free credits, issued once per verified account at signup. The response states
the exact bill; no price is a surprise after the call.

Only completed engines (`ok`, `degraded`) are billed. `error` and `timeout` cells are rows
with zero credits. The full table and Stripe top-up packs are at
`https://docs.vektal.systems/pricing/`.

## Errors

Every non-200 answer has one shape:

```json
{"error": {"code": "insufficient_credits", "message": "One sentence: what went wrong and what to do."}}
```

| status | code | when |
|---|---|---|
| 401 | `unauthorized` | no bearer key, or a key that does not exist |
| 402 | `insufficient_credits` | the balance cannot pay for this call |
| 422 | `invalid_request` | the body does not match the contract |
| 429 | `rate_limited` | more than 10 requests/min sustained, or a burst of 20, on this key |
| 502 | `engine_unavailable` | every requested engine failed |

Requesting a surface that is not sold is a 400 `engine_unavailable` with a sentence naming
why. Per-engine failures are not request failures: a 200 with `status: timeout` in one cell
is the normal shape of partial truth.

## MCP

The MCP server exposes six tools — `ask`, `run_read`, `get_read`, `get_balance`,
`get_topup_link` and `batch`. The hosted streamable-HTTP endpoint is
`https://api.vektal.systems/mcp` with the same bearer key and no install; the stdio server
runs from a clone of the public repository:

```
git clone https://github.com/vektal/grid.git
cd grid
python3 -m pip install -r grid/requirements.txt
export VEKTAL_API_KEY=vgk_live_...
python3 -m grid.mcp
```

The key comes from `VEKTAL_API_KEY`; a server without a key refuses the call instead of
sending an anonymous request. `python3 -m grid.mcp.canary` verifies the install on loopback
without spending credits. Install and client config snippets:
`https://docs.vektal.systems/mcp/` and `https://docs.vektal.systems/api/client-install/`.

## CLI

```
vektal ask "your question" --engine openai --json
vektal balance
```

Install it the same way from the public repository:

```
git clone https://github.com/vektal/grid.git
cd grid
python3 -m pip install -r grid/requirements.txt
export VEKTAL_API_KEY=vgk_live_...
```

The key comes from `VEKTAL_API_KEY`; the base URL from `--url`, then `VEKTAL_API_URL`, then
`https://api.vektal.systems`. `--json` prints the response exactly as the API sent it.
Exit codes: 0 an answer came back, 1 no answer, 2 authentication, 3 not enough credits.
Details: `https://docs.vektal.systems/cli/`.

## Where to read next

- `https://docs.vektal.systems/quickstart/` — agent, CLI and HTTP tracks, six steps each
- `https://docs.vektal.systems/guides/parameters-honored/` — why knobs are reported, not promised
- `https://docs.vektal.systems/retention/` — what is stored, and what never is
- `https://docs.vektal.systems/openapi/v1.json` — the frozen v1 specification
- `https://docs.vektal.systems/llms.txt` — the whole site as an index for agents
