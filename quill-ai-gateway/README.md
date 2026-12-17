# QUILL AI Gateway

A small, boring, private Flask service that lets the open-source [QUILL](https://github.com/Community-Access/quill)
desktop client offer free, hosted AI features **without ever embedding a
shared provider API key in the open-source client**.

**Read these first, in this order:**

1. [`quill-ai-gateway-spec.md`](../docs/Product%20Requirement%20Documents%20and%20Specifications/quill-ai-gateway-spec.md)
   — the current plan and the authority on every
   number, the deployment runbook (section 14), and the task list (section
   16). Where it and the PRD disagree about a value, this document wins.
2. [`../docs/planning/openai.md`](../docs/planning/openai.md) — the original
   product requirements document, and still the authority on *why* the
   architecture looks the way it does.

This README is the *how to run it*. If something here seems arbitrary, one of
those two almost certainly explains the reasoning.

## The one-sentence version

QUILL's desktop client holds a QUILL-issued token, never an OpenAI key;
this service is the only thing that ever holds the real key, it checks a
user's quota *before* every OpenAI call rather than after, and it never
charges anybody for a request that did not happen.

## Architecture at a glance

```
QUILL desktop client
      │  HTTPS, Bearer <gateway-token>
      ▼
This Flask app  ──────────────────────────►  OpenAI (GPT-6 Luna)
      │                                       no tools; web search only behind its flag
      ├── PostgreSQL   (users, devices, usage history, admin config)
      └── Redis        (rate-limit counters, config cache, pending sign-ins)
```

**Five features**, all of them working on a passage the user selected or a
question about a document they have open: summarize, rewrite, proofread,
explain, and questions-about-documents. Open-ended chat and describing
pictures both exist as ids in the schema and ship **switched off**, each with
a stored reason the refusal path actually shows — "this was never built" and
"temporarily paused" are completely different facts, and confusing them sends
somebody to support over a feature that does not exist.

**This service sends no email.** No SMTP, no mail provider, nothing that needs
one. Sign-in is the device-code flow, so there is no address to verify and no
password to reset; alerts go to a webhook. See `quill-ai-gateway-spec.md`
section 14.3.

- **`app/config.py`** — every environment variable this service reads, and
  nothing else. Read this to see exactly what a deployment must configure.
- **`app/models.py`** — the full data model (matches PRD §5 exactly).
- **`app/auth.py`** — OAuth 2.0 Device Authorization Grant (RFC 8628) sign-in,
  matching QUILL's existing `device_login.py`/`copilot_auth.py` client-side
  pattern, plus the bearer-token verification every route depends on.
- **`app/limits.py`** — the quota engine. **Every number a user can hit a
  limit on lives here**, and every one of those numbers is admin-tunable
  live from `gateway_config` (see below) — nothing is a hardcoded constant
  except the fail-safe defaults used only if the config table is empty.
- **`app/model_registry.py`** — which OpenAI models are turned on, and
  which one is the active default. An admin can add a model, disable one
  that's misbehaving, or switch the default, all without a deploy.
- **`app/prompts.py`** — the fixed, server-side-only system prompt per
  feature, **and how hard the model may think about it**. The client only
  ever supplies a user prompt or question, never a system prompt — that is
  what stops a modified client smuggling an unapproved use through an
  approved feature. Reasoning effort is in this file for the same reason and
  is the more expensive one to get wrong: reasoning tokens bill at the output
  rate and never appear in the answer, so a model left at its provider's
  default roughly **doubles the entire bill** invisibly.
- **`app/config_schema.py`** — what every tunable limit *means* in plain
  language, and what it may be set to. This is what stops `0.15` typed as
  `15` raising every user's cost ceiling a hundredfold behind a green success
  message, and what lets the console group and explain limits instead of
  listing raw database keys.
- **`app/costing.py`** — what the current settings actually cost, and what a
  proposed change would cost. Every figure derives from the Models page's
  price columns, which are what this gateway was *told* the provider charges,
  not what it charges.
- **`app/openai_client.py`** — the *only* place this codebase ever talks to
  OpenAI. If you are auditing "does the key ever leak", this is the one file
  to check. It is also where the outgoing request body is built, and that
  body is a fixed allowlist of four keys: `model`, `messages`,
  `max_completion_tokens`, `reasoning_effort`. No tools, no web search, no
  file search, no attachments. `tests/test_openai_request_shape.py` fails the
  build if anything else appears — web search alone bills at $10 per thousand
  calls, which on this traffic would be roughly sixteen times the entire rest
  of the bill. The one exception is the `web_search` feature (2026-10-15),
  which ships switched off: it goes through its own function, `search()`, with
  its own allowlist (`SEARCH_BODY_KEYS`, which adds `web_search_options` and
  nothing else), capped at ten searches per account per month. See *Web search*
  below.
- **`app/routes/`** — the four blueprints: `device` (auth), `chat` (the one
  inference endpoint), `client_config` (read-only config/quota for the
  client's status display), `admin` (everything an operator needs).
- **`app/cli.py`** — operational commands (`init-db`, `seed-config`,
  `check-config`, `cleanup-expired`, `reconcile-usage`). Run `check-config`
  after every deploy: it reports out-of-range limits, a budget cap that normal
  use can reach, a missing default model, and an unconfigured alert webhook,
  and exits non-zero so it can be a deploy step rather than something somebody
  remembers.

## Quick start (local development)

```bash
cd quill-ai-gateway
python -m venv .venv
.venv/Scripts/activate        # or: source .venv/bin/activate on macOS/Linux
pip install -r requirements-dev.txt

cp .env.example .env
# Edit .env: set a real OPENAI_API_KEY and a generated GATEWAY_SECRET_KEY.
# For local dev, DATABASE_URL can point at a local Postgres, or you can
# skip Postgres entirely for a quick look by using SQLite:
#   DATABASE_URL=sqlite:///dev.db
# Redis is required even locally -- run one with Docker if you don't have
# it installed: docker run -p 6379:6379 redis

flask --app run.py init-db
flask --app run.py seed-config
flask --app run.py run              # or: python run.py
```

Register your own device (so you can reach `/admin/*`):

1. `curl -X POST http://localhost:5000/v1/device/code` — note the `user_code`.
2. Visit `http://localhost:5000/connect?code=<user_code>` in a browser,
   click Confirm.
3. `curl -X POST http://localhost:5000/v1/device/token -d '{"device_code": "<device_code>"}' -H 'Content-Type: application/json'`
   — note the `device_id` in the response.
4. Add that `device_id` to `GATEWAY_ADMIN_ALLOWLIST` in `.env`, restart.

## The admin dashboard (no file editing, no `curl` required)

Once you have an admin device id in `GATEWAY_ADMIN_ALLOWLIST` (above),
open `http://localhost:5000/dashboard/` in a browser. Sign in by pasting
the same bearer token your device registered with (this is *not* a
second password — see `app/dashboard_auth.py`'s docstring). From there:

- **Overview** — this month's spend against the budget cap, a monthly
  request-volume trend, and account totals.
- **Models** — turn a model on or off, or change which one is the active
  default.
- **Limits** — every `gateway_config` row, editable, live (no restart).
- **Users** — view usage, set a user's status (active/reduced/review/
  blocked — reversible), or permanently remove a user. *Reduced quota* applies
  `reduced_monthly_request_cap` (25) a month instead of the normal allowance;
  *Under review* a smaller daily limit; *Paused* stops everything.

  **Lifting a new account's starter allowance.** A new account gets
  `new_account_request_cap` requests a month (15) for its first
  `new_account_hours` (48), then the normal `monthly_request_cap` (100). The
  client explains this in Usage and About, from the `starter_until` and
  `standard_monthly_request_cap` fields of `/v1/quota`. When somebody asks for
  more sooner, find them under **Users** by the support ID their message
  carries, and type a number into **Requests per month** on their page: a
  per-user override always beats the starter allowance (and the global
  default), takes effect on their next request, and clearing the field hands
  them back to the normal rules. The API equivalent is
  `PUT /admin/users/<id>/caps` with `{"monthly_request_cap": 100}`.
- **Feature flags** — pause one feature, or hit the global "Hosted AI"
  kill switch.
- **Audit log** — every admin action taken anywhere (API or dashboard),
  who did it, and when.
- **Safety checks** — the protections that are not rows in a table, and
  whether they are holding: the no-tools gate, the no-charge-for-nothing rule,
  sign-up throttling, the budget auto-pause, whether alerts actually reach a
  human, and when the scheduled jobs last ran.
- **Fixed by code** — everything that affects cost or safety and is
  deliberately *not* editable here, shown read-only with the reason and the
  file: reasoning effort per feature, all five prompt templates verbatim, and
  the outgoing-request allowlist. A protection an operator cannot see is one
  they will assume is missing.

The dashboard is plain, server-rendered HTML — no JavaScript, no build
step, fully keyboard- and screen-reader-operable. See
`docs/planning/openai.md`'s dashboard section for the full accessibility
rationale (it follows this project's dataviz skill: status colors are
never the only signal, every chart has a data-table twin, focus is always
visible).

## Running the tests

```bash
cd quill-ai-gateway
pip install -r requirements-dev.txt
pytest
```

The suite uses an in-memory SQLite database and `fakeredis` — no external
services required (see `tests/conftest.py`). **About 380 tests** cover the quota
engine, the large-document safeguards, the device-code auth flow, the model
registry, the admin API, the admin dashboard, and four things worth naming
because each one was a live bug:

- `test_openai_request_shape.py` — the outgoing body never grows a `tools` key.
- `test_refunds.py` — nobody is charged for a request that did not happen. The
  counters increment *before* the size check, the model lookup and the
  upstream call, so all four failure paths refund.
- `test_signup_protection.py` — registration throttling and the new-account
  ramp, including that the ramp can never give a new account a *larger*
  allowance than an established one.
- `test_config_guardrails.py` — `0.15` typed as `15` is refused with a
  sentence, and a change that more than doubles the bill needs explicit
  confirmation.
- `test_feature_catalogue.py` — every shipped feature is in `/v1/config`'s
  `features` catalogue, a switched-off one is not, and the keys older clients
  read are unchanged.
- `test_web_search.py` — web search is off until switched on (a missing flag
  row refuses), goes through its own call and allowlist, stops at ten a month,
  refunds a failed search, and charges its fee to the budget but not the
  person's cost ceiling.

One more, `test_migrations.py`, applies every file in `migrations/` to a
clean PostgreSQL database, and needs a real server for that part: set
`GATEWAY_TEST_POSTGRES_URL` to one it may create a scratch database on
(`docker run -e POSTGRES_PASSWORD=pg -p 5432:5432 postgres:16-alpine`, then
`postgresql://postgres:pg@localhost:5432/postgres`). Without it that test is
skipped; the `gateway-ci` workflow always sets it.

`test_accounting_and_onboarding.py` pins the fixes from the 2026-11-20 review:
reconciliation keeps a search fee off the person's total, a device code is
confirmed exactly once, the spend and monthly counters survive Redis losing
them, a device's slot goes back to the network that holds it, a malformed
provider reply is refunded, and *Reduced quota* reduces.

## What Redis holds, and what survives losing it

Redis is not a cache in front of nothing. Decided on 2026-11-20, when the
production compose file still ran it with no persistence and `allkeys-lru`:

| State | Keys | If Redis loses it |
|---|---|---|
| Monthly request counters | `ratelimit:<user>:month:*` | **Rebuilt** from `monthly_usage_summary` the first time it is missed |
| The month's global spend | `gwspend:<month>` | **Rebuilt** from `usage_events` on a miss, and refreshed by `reconcile-usage` nightly |
| Per-feature, per-network and Jev monthly counters, device slots | `ratelimit:<user>:<feature>:month:*`, `ratelimit:net:*`, `jev:*`, `reg:devices:*`, `reg:devicenet:*` | Lost: reset to zero. Bounded by the rebuilt monthly counter and the budget cap |
| Hourly and daily counters, registration throttles, budget-alert marks | `ratelimit:*:hour:*`, `ratelimit:*:day:*`, `reg:ip:*`, `gwalerted:*` | Lost; they cover an hour or a day |
| Sign-ins in progress, config cache | `devgrant:*`, `devusercode:*`, `devpoll:*`, `gwcfg:*`, `public:stats:*` | Lost; somebody re-types a code, the next read goes to PostgreSQL |

So production Redis (`docker-compose.prod.yml`) keeps an **append-only file on
a named volume** (`--appendonly yes --appendfsync everysec`, `redis-data:/data`)
and **never evicts** (`--maxmemory-policy noeviction`): a restart keeps every
counter, and full memory refuses writes -- failing requests closed -- instead of
quietly dropping a counter. Every key carries an expiry, so the set stays far
below the 128 MB ceiling. The rebuilds are the second line, for a volume that is
lost or a Redis that is replaced.

## Money limits are held exactly

The request caps are exact: each is one atomic Redis increment, taken before the
request is sent. The two **dollar** limits -- `monthly_cost_cap_usd` per person
and `global_monthly_budget_usd` for everyone -- work the same way
(`app/limits.py::reserve_cost`, 2026-11-28). A request's own cost is only known
once the provider has answered, so before sending it the gateway **reserves its
worst case**: the default model priced at `max_input_tokens` in and the output
ceiling out (plus the $0.03 web-search charge, on the global budget only), added
to a Redis total of money in flight with one atomic `INCRBYFLOAT`. If what is
recorded plus what is in flight now would pass the limit, the reservation is
handed straight back and the request is refused (HTTP 429 `monthly_cost` for the
person, 503 `global` for the budget), with its request counters refunded. The
reservation is released when the request is recorded, fails or is refused, by a
request teardown, so every exit gives it back.

Two requests can no longer both be admitted into the same last cent. Before
this, a limit was checked against what was already *recorded*, and two $0.01
answers passed $0.015 caps.

What this costs: a limit closes when less than one worst-case request of room
is left, rather than after it has been passed. At the shipped prices a worst
case is under $0.001, so the per-person ceiling closes less than a tenth of a
cent early. Reservations live in `gwresv:*` keys that expire 15 minutes after
the last one touched them, so a process that dies mid-request cannot hold money
for ever. They are not durable and do not need to be: the recorded figures are.

## Web search (off until you turn it on)

The `web_search` feature is built and ships **switched off**
(`app/prompts.py::OPT_IN_FEATURES`; migration 009 seeds its flag off). Each
search is charged by the provider on top of its tokens, so turning it on is a
budget decision:

1. Raise `global_monthly_budget_usd` on the Limits page first. At the shipped
   cap the search charge adds at most about $0.30 per active person a month.
2. Set `GATEWAY_OPENAI_SEARCH_MODEL` if the default (`gpt-5-search-api`,
   the model OpenAI names for search through Chat Completions since
   `gpt-4o-mini-search-preview` shut down on 2026-07-23) is not the search
   model you want. A search's tokens are costed at the default model's prices
   from the Models page, plus the per-search charge below. The search model's
   token prices are much higher ($1.25 in and $10 out per million, against
   gpt-6-luna's $0.10 and $0.50), so check that `WEB_SEARCH_CALL_COST_USD`
   still covers the difference before you switch search on.
3. Switch **Web search** on on the Features page.

While on, `/v1/config` reports `web_search: {"enabled": true, "monthly_cap":
10}` and lists **Search the web** in the catalogue, so QUILL and QUILL Lite
offer it with no release; `/v1/quota` reports each account's
`web_searches_used`. The monthly number is the server constant
`app/limits.py::WEB_SEARCH_MONTHLY_CAP` (10), movable per service as
`feature_cap.web_search` on the Limits page or per person with a feature-cap
override. The per-search charge is reckoned at `WEB_SEARCH_CALL_COST_USD`
($0.03): it reaches each usage event and the global budget, but not the
person's own monthly cost ceiling, which the search cap bounds instead.

## Jev for the Command Key (`POST /v1/decide`)

QUILL's Say or Type a Command asks Jev, TypeSafe's decision model, to pick one
of a window's commands when the matcher on the person's computer is not sure
(QUILL's `docs/design/command-key.md`, sections 7.6 to 7.9). This service holds
the TypeSafe key, so it never ships in an app.

- **Turning it on:** put `TYPESAFE_API_KEY=...` in `.env` beside
  `OPENAI_API_KEY`, then `docker compose -f docker-compose.prod.yml up -d web`.
  Without the key the route answers `disabled` and QUILL matches on the
  computer. To switch it off without removing the key, set
  `GATEWAY_JEV_ENABLED=0`, or add a `command_decide` row, off, on the Features
  page.
- **What a caller can send:** the app, the catalogue version, the ids of the
  commands it can run now and a small state (the words typed, at most 300
  characters). The descriptions and questions come from this service's own copy,
  `app/jev_catalogue/<version>.json`, regenerated in QUILL with
  `python -m quill.tools.build_jev_gateway_catalogue --write` whenever the
  catalogue version moves. An unknown version, app or id is refused, so the
  route cannot be used to ask anything else.
- **Caps** (`app/config.py`, from the environment): 20 a minute per device,
  60 a minute per address, 20,000 a day for everyone, and a monthly dollar
  ceiling, `GATEWAY_JEV_MONTHLY_USD_CEILING` (default $25), reckoned at
  $0.042 per million input tokens. Over any of them the answer is
  `limit_reached`, and QUILL stops asking until the next day.
- **Nothing typed is kept.** Redis holds daily counts only, under
  `jev:stats:<day>:*`: requests, answers, refusals by reason, input tokens
  and total latency.

## Deployment

Recommended: **the same server already running GLOW**, using the exact
same shape GLOW's `web/` service already proves out on that host --
Docker Compose + Caddy reverse proxy (see `/s/code/glow/web/` for the
precedent this mirrors: `docker-compose.yml`, `Caddyfile.example`,
`.env`-file secret injection).

```bash
cp .env.example .env
# Fill in OPENAI_API_KEY, GATEWAY_SECRET_KEY, GATEWAY_ADMIN_ALLOWLIST,
# and set POSTGRES_PASSWORD (used only by docker-compose.yml's postgres
# service; not read by the app itself, which uses DATABASE_URL).

docker compose up -d --build
docker compose exec web flask --app run.py init-db      # first deploy only
docker compose exec web flask --app run.py seed-config  # first deploy only; safe to re-run
```

Then append `Caddyfile.example`'s block to the Caddy instance already
terminating TLS for GLOW on this host, and `caddy reload`.

**Without Docker** (a plain Gunicorn process, if that's a better fit for
this host):

```bash
pip install -r requirements.txt
flask --app run.py init-db      # first deploy only
flask --app run.py seed-config  # first deploy only; safe to re-run later
gunicorn -w 2 -b 127.0.0.1:8001 'app:create_app()'
```

and point the reverse proxy at `127.0.0.1:8001` instead of a Docker
service name.

### A nicer admin login later: Keycloak

The dashboard's v1 login (README above: "paste your admin token") is
deliberately the simplest thing that works today. GLOW already runs a
Keycloak instance on this server for its own admin login
(`/s/code/glow/web/docker-compose.keycloak.yml`) — wiring the dashboard
into that same realm as an OIDC client is the natural upgrade once a
nicer login screen (SSO, no token-pasting) is worth the added
complexity. Not built yet; `app/dashboard_auth.py`'s docstring notes this
as the intended next step.

**Secrets:** set `OPENAI_API_KEY`, `GATEWAY_SECRET_KEY`, `DATABASE_URL`,
and `GATEWAY_ADMIN_ALLOWLIST` through whatever mechanism already injects
secrets for GLOW/`quillin-hub` on this host — an environment file kept
outside any git-tracked directory, or the platform's secret store if it's
a managed one. **Never** commit a filled-in `.env`. See PRD §6 for the
full secret-management plan, including the key-rotation runbook.

### Running scheduled jobs

Add to cron (adjust paths/venv activation for your setup):

```cron
# Daily: delete expired diagnostic records (PRD §4.4 retention).
0 3 * * * cd /path/to/quill-ai-gateway && .venv/bin/flask --app run.py cleanup-expired

# Nightly: reconcile monthly_usage_summary against the durable event log,
# in case a crash ever left the running aggregate slightly behind
# (app/limits.py::record_usage's docstring explains why this is a safety
# net, not a routine necessity). A person's total is rebuilt from each
# event's user_cost_usd, never the full cost, so a web-search fee stays on
# the global budget; resets an admin made this month are respected; and the
# cached global spend in Redis is restored if it was lost.
30 3 * * * cd /path/to/quill-ai-gateway && .venv/bin/flask --app run.py reconcile-usage
```

Partition maintenance for `usage_events` (production/Postgres only) is a
manual monthly task — see `migrations/README.md`.

## Operating the service day to day (the admin API)

Every route below requires `Authorization: Bearer <your-admin-device-token>`,
and your device must be in `GATEWAY_ADMIN_ALLOWLIST`.

| I want to... | Call |
|---|---|
| See every configured model | `GET /admin/models` |
| Turn a model off (e.g. it's misbehaving) | `PUT /admin/models/<model_id>/enabled` `{"enabled": false}` |
| Add a new model and make it the default | Insert a `gateway_models` row (see `migrations/002_seed_gateway_config.sql` for the shape), then `PUT /admin/models/<model_id>/default` |
| Change a limit (e.g. raise the monthly cap once traffic looks safe) | `GET /admin/config` to see current values, then `PUT /admin/config/<key>` `{"value": <number>}` |
| See how much one user has used | `GET /admin/users/<user_id>/usage` |
| Turn off a user's hosted-AI access (reversible) | `PUT /admin/users/<user_id>/status` `{"status": "blocked", "reason": "..."}` |
| Permanently remove a user | `DELETE /admin/users/<user_id>` |
| Revoke one of a user's devices | `PUT /admin/devices/<device_id>/status` `{"status": "revoked"}` |
| Pause one feature (e.g. images) while keeping others on | `PUT /admin/feature-flags/alt_text` `{"enabled": false, "reason": "..."}` |
| **Pause everything** (the emergency kill switch) | `PUT /admin/feature-flags/hosted_ai` `{"enabled": false, "reason": "..."}` |
| Check current spend against the budget cap | `GET /admin/spend` |
| **Find someone from the support ID they quoted** | `GET /admin/users?q=A1B2` |
| **Give someone their allowance back** | `POST /admin/users/<user_id>/usage/reset` `{"reason": "..."}` |
| **Give someone different limits** | `PUT /admin/users/<user_id>/caps` `{"monthly_request_cap": 250}` (null clears an override) |
| **Replace a device's token without signing it out** | `POST /admin/devices/<device_id>/rotate` |
| **Check the provider key actually works** | `POST /admin/test-key` |

Two of those deserve a note.

**Reset** clears the Redis request counters *and* the running cost total in one
transaction. Doing either alone produces a reset that appears to have silently
failed: counters alone leaves the per-user cost ceiling still refusing them,
cost alone leaves them still out of requests. It deliberately does **not** touch
the global spend counter — that money was really spent, and a per-person
courtesy must never quietly edit the number the budget cap protects everybody
with.

**Config writes are range-checked**, and a change that more than doubles the
modelled monthly bill is refused with `409 needs_confirmation` unless you send
`"confirm": true`. A script that really means it says so; a mistyped decimal
point does not.

Every one of these writes an `admin_actions` audit row — "who did what and
when" is always answerable later (`SELECT * FROM admin_actions ORDER BY
created_at DESC`).

## Adding a text tool (no client release)

`GET /v1/config` carries a `features` list -- the feature catalogue -- and
QUILL and QUILL Lite offer any entry they do not already have built in as one
more row of the AI Assistant pad. So a new text tool is a server change only:

1. In `app/prompts.py`: a template in `TEMPLATES` (with `{prompt}`, and a
   `{context}` slot if it reads document excerpts), its id in
   `SHIPPED_FEATURES`, its `REASONING_EFFORT`, a `FEATURE_LABELS` entry for the
   console, and a `CATALOGUE` entry with the `label`, the one-sentence `help`
   the client reads on F1, and the `input` kind (`selection`, `prompt` or
   `document`; see `INPUT_KINDS`).
2. A `feature_flags` row and a `feature_cap.<id>` config row, as migration 008
   did for the writing tools.

The client validates every field as remote input, skips an `input` kind it
does not know, and runs the tool only on the free service (an own key or a
ChatGPT plan has no template for it). Switching the flag off removes the entry
from the catalogue as well. `tests/test_feature_catalogue.py` fails if a
shipped feature has no catalogue entry. The full contract is in PRD §24.

## The "start small and learn" philosophy

This service ships with deliberately conservative initial-rollout limits
(100 requests/user/month, a $25/month global budget cap — see PRD §8.1 and
§13 for the full reasoning). **Every one of those numbers is a
`gateway_config` row, not a constant in code** — raising them as the
service proves itself safe in production is a `PUT /admin/config/<key>`
call, never a code change or a redeploy.

## Full API reference

See PRD §24 for the complete request/response contract (every endpoint,
every status code, every error shape) that this codebase implements.
