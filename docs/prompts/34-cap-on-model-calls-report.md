> *Plain-language summary of this phase: see [the build story](README.md#entry-34), entry 34.*

# Prompt 34 — Report: a cap on model calls

**Prompt:** `34-cap-on-model-calls.md`. **Plan:** `34-cap-on-model-calls-plan.md` (approved 18 November 2026: D1–D11 as recommended, the daily ceiling 30; O1 yes; O2 yes, a per-caller share of the day of 12; O3 no; each step that writes to a deployed system on Dermot's go-ahead at the time; register R-29). **Version:** `0.10.3 → 0.10.4`, live on Azure and on Render. **Built:** 18 November 2026 (`9d4a21b`). **Deployed:** 11 December 2026. **Verified:** 12 December 2026, by Dermot on the Azure frontend, all nine steps. **Completed at:** 2026-12-12T14:49Z. **Status:** complete.

## What was built

**The limiter (`backend/app/limits/`, new).** `caller.py`: a `Caller` whose address is kept out of `repr`; `caller_from_request(forwarded_for, peer, trusted_hops)` reads `X-Forwarded-For` counted in from the right and falls back to the socket's peer when the header is shorter than the setting; `normalise_address` strips a port, folds IPv4-mapped IPv6, cuts IPv6 to its first 64 bits and gives `unknown` for anything that is not an address; `Caller.key(salt)` is an HMAC-SHA256 of the address under the day's salt, or the label as it stands for a caller with no address (`mcp:<token label>`). `repository.py`: `UsageRepository.increment_if_below` is one `INSERT … ON CONFLICT DO UPDATE … WHERE count < limit RETURNING count`, so two requests arriving together cannot both take the last place; `decrement`, `ensure_salt`, `delete_before`. `limiter.py`: `UsageLimiter.reserve(caller, route)` charges three counters in one transaction, most general first — everyone's total for the UTC day, the caller's total for the day, the caller's total for the current fixed window — and rolls the whole charge back on a refusal; a `Reservation` is confirmed or, left unconfirmed, gives the action back; `LimitReached` (429) and `LimitUnavailable` (503, fail closed when the count cannot be read or written); a limit of 0 refuses everything; the day's salt is created once across replicas and every start-up removes earlier days' salts and counters; one JSON log line per decision on `backend.app.limits` with the route, the outcome, the counts and the number of forwarding-header entries, never an address or a key. `messages.py`: the three sentences and the two codes.

**Where it is checked.** The reservation is the first statement of `run_pipeline`, `replay_pipeline`, the four `agents_test` probes and the MCP `run_scenario` body (before the scenario's claim is prepared, so a refused call submits nothing). `api/limits.py` holds the dependencies, which reserve nothing themselves because FastAPI resolves dependencies before it reports a 422, and the refusal handler that sets `Retry-After`. `main.py` installs the limiter in `create_app` and runs the clean-up in the lifespan.

**Settings.** `rate_limit` in `settings.py` and the template: `enabled` true, `per_caller_limit` 5, `per_caller_period_s` 600, `per_caller_daily_limit` 12, `daily_ceiling` 30, `trusted_proxy_hops` 0. **Migration `0004_usage_limits`:** `usage_counters(scope, key, window_start, count)` and `usage_salts(day, salt)`; additive.

**Frontend.** `ApiError.fromBackend` and `isLimitRefusal` in the API client; `pages/runStartError.ts`; a limit refusal is shown as the backend's own sentence in `LimitNotice` (amber, `role=alert`) on the run page with *Back to the Claims list*, and in the same notice on the Agents test bench; every other refusal reads as before; the Guide's *Try it* card ends with a sentence saying the limits exist (O1). No limit sentence is written in the frontend.

**Infrastructure and documents.** Six `rateLimit*` parameters in `main.bicep`, `main.bicepparam` and `modules/containerapps.bicep`, becoming the Container App's `RATE_LIMIT__*` values; the README's *Usage limits* note with the owner's two commands; `infra/bicep/README.md`; `docs/demo-mcp.md`.

## Tests

Backend **675 passed, 0 failed, 18 skipped** (+123 over Prompt 32's 552): new `test_limits_caller`, `test_limits_repository`, `test_limits_limiter`, `test_api_limits`, `test_mcp_limits`, `test_settings_rate_limit`, `test_migration_0004`. Frontend **267 passed** in 32 files (+11 over 256; `api/client.test.ts` and `test/limitFixtures.ts` new). ruff, mypy, `tsc`, ESLint, `vite build` clean; Prettier clean on every touched file; Bicep compiles. The suite runs with the limits off (`conftest.py` sets `RATE_LIMIT__ENABLED=false` at import; the `limited_settings` fixture switches them on). The plan predicted no count. **Run again on 11 December before anything was deployed: the same figures**, and CI was green on `9d4a21b` (run `48841940819`).

**Mutation proofs (applied, observed, reverted, 18 November).** The caller scope exempted from the `WHERE count < limit` condition: 12 fail in 4 files. The global counter skipped: 29 fail in 3 files. The reservation taken after the scenario claim is prepared: 4 fail in `test_mcp_limits.py`. The run page ignoring `limitReached`: 1 fails.

## Deployment, 11 December 2026

Each step that wrote to a deployed system waited for Dermot's go-ahead at the time.

| Step | What was done | Result |
|---|---|---|
| Before | Read-only: `main` at `9d4a21b` with one commit unpushed; the held branch intact and local only; both suites green; Azure reachable | Container App on revision `--0000035`, `0.10.3`, no replicas (35.8 s to wake one); Postgres `Ready`; newest run still 15 November's |
| Unplanned | The Postgres firewall rule `DeployerClient` updated to this machine's address | The migration's first read-only check had timed out: the machine's address had changed since November. Stopped, reported, changed on Dermot's word |
| 1 | Migration `0004_usage_limits` on the Azure database, then on Neon; the address in the process environment only; the resolved host printed first; a read-only `alembic current` required to say `0003` before each upgrade | Both `0003 → 0004`; both tables empty; existing rows untouched (Azure 33 claims, 225 audit rows; Neon 23 and 153). The Neon address came from the local `.env` and was proved to be Render's database by matching its newest run with the one Render's API reports |
| 2 | `9d4a21b` pushed | CI and both deploy workflows green; `/health` `0.10.4` on Azure (revision `--0000036`, image `claims-backend:9d4a21b`) and on Render |
| 3 | The hop count on Azure: two requests for a claim id that names no claim, one plain, one with a made-up left-hand `X-Forwarded-For` entry (`203.0.113.7`) | The limiter logged `forwarded_entries` 1, then 2: the ingress appends one entry. **One hop.** Each request answered 404 and its action was given back |
| 4 | `rateLimitTrustedProxyHops = '1'`; what-if; the Bicep pass | Deployment `claimsai-dev-9d4a21b-20261211T181418Z`; revision `--0000037` healthy; the six `RATE_LIMIT__*` values in the environment; the Static Web App still serving |

**The what-if** read `6 to modify, 15 no change, 5 unsupported, 1 to ignore`, with the six environment variables as the one real change. Two entries, on Application Insights (`+ Flow_Type`, `+ Request_Source`) and the Static Web App (`- branch`, `- provider`, `- repositoryUrl` and three more), were shown to Dermot before the pass and agreed to be noise: the two modules are unchanged since the pass of 2 November, which left both resources as they were. They are now listed in `infra/bicep/README.md` under *Reading the what-if*.

**Render** runs `0.10.4` on the code's defaults with `RATE_LIMIT__TRUSTED_PROXY_HOPS` left at 0 and not measured (Dermot, 11 December): the deployment is being retired, one shared per-caller count there is the safe direction, and the daily ceiling holds regardless. Nothing was set in the Render dashboard. The measuring requests were sent to Render too and answered 404; their log lines were never read.

## Deployed verification on the Azure frontend, 12 December 2026

All nine steps of plan §10 passed.

| | Step | Result | Whose evidence |
|---|---|---|---|
| 1 | `/health` and the day's counts | `0.10.4`; the day began at zero | The record |
| 2 | Five Doc-Parser probes, then a sixth | Five answered; the sixth refused with the caller's sentence in the notice. Log: five `allowed`, counts 1/1/1 to 5/5/5, 14:17:17 to 14:17:26 UTC; the sixth `refused_caller` at 14:17:27 | Dermot, and the log |
| 3 | *Process* at once on Northwood `CLM-2026-79151390` | The same sentence on the run page with the link back; no run. Log: `pipeline.run` `refused_caller` at 14:18:39 | Dermot, and the log |
| 4 | The read pages while refused | All loaded | Dermot |
| 5 | The daily ceiling set to 1 by the owner's command | Revision `--0000038`; a direct request answered 429 with `Retry-After: 34724` at 14:21:16 UTC, 34,723 seconds before midnight UTC, and the daily sentence; *Process* on the same claim showed the daily sentence with the link back; no run. Log: `refused_daily` at 14:21:16 and 14:24:19 | The record, and Dermot |
| 6 | `run_scenario` through the Claude Desktop connector ("run the harborline scenario") | `limit_reached`; nothing started; the read tools still answered. `mcp_tool_calls` and the Integrations feed: call 19, `run_scenario`, `outcome: error`, `error_class: ToolError`, 70 ms; call 20, `list_claims`, `ok`. Log: `mcp.run_scenario` `refused_daily` at 14:26:31. No claim created (33 claims before and after) | Dermot, and the record |
| 7 | The ceiling restored to 30 by the second command | Revision `--0000039`; the environment reads 30; a direct request answered 404, not 429 | The record |
| 8 | *Run again* on Harborline Logistics Ltd, `CLM-2026-07387FCA` | Run `eb917c4d-6d34-471e-b11d-93d52c01996f` settled at $82,500; Validator covered (92%), Adjuster 85%, Guardrail passed | Dermot, and the record |
| 9 | The read-back | Below | The record |

**Step 9, read from Azure (read-only, the resolved host `psql-claimsai-dev-ojemo.postgres.database.azure.com` printed before connecting).** Run `eb917c4d` has its seven audit rows, 226 to 232: `pipeline_started` (14:31:52 UTC), `doc_extract`, `coverage_check`, `settlement_estimate` ($82,500, confidence 0.85, a model call, not the fixture), `output_check` (passed, no flags, nothing counted or refused), `escalation_decision` (no rule fired), `pipeline_settled` (14:32:02). The chain verifies: `ok` over **232** rows. The day's counters: everyone's total **6**, the caller's total for the day **6**, the caller's windows 5 (14:10), 0 (14:20) and 1 (14:30). Six is the five probes and the one run; the five refused attempts (the sixth probe, two presses of *Process*, the connector's call, one direct request) and the three direct requests that were given back are not in it. `usage_counters` holds the day's rows only and `usage_salts` one row, the day's, of 32 bytes; every caller key is a 64-character hash; no address is stored. The Container App's environment shows the six values, the ceiling at 30 and the hops at 1. The database holds 33 claims, 34 runs, 232 audit rows and 20 recorded tool calls.

**Dermot's word alone:** what the pages showed in steps 2 to 6 and 8 (the notice, the sentences, the link back, the pages loading), and the words `limit_reached` in the connector, because the tool-call record keeps an error's class and not its message.

**Azure is left running:** `minReplicas` 0, Postgres `Ready`. Nothing on Render, Vercel or Neon was changed beyond the migration and the deployment the push itself caused.

## Findings and deviations from the plan

- **An unplanned write to Azure:** the firewall rule, above (register R-29).
- **Render was not measured** and its value was not set; the plan's shorter check on Render was not run (register R-29).
- **The hop count was measured with requests from the developer's machine**, not "one ordinary request from Dermot's browser" as the plan wrote. The plan's second request, with a made-up entry, was sent as written.
- **The measurement was called read-only and is not quite:** the measuring requests made the limiter create the day's salt and counter rows on each database, which rose to 1 and returned to 0. No claim, run or audit row was written. Said to Dermot at the time.
- **Dermot's browser and the developer's machine are one caller:** they reach Azure from the same address. A direct request during step 7 was counted as that caller's sixth of the day and given back. An earlier statement in the session, that the direct request of step 5 came from an address with none of its allowance used, was wrong and was corrected; the conclusion stood, because the log names that refusal `refused_daily`.
- **No wait was needed before step 8.** The per-caller window is a fixed ten-minute block on the clock, so the five probes of 14:17 stopped counting at 14:20.
- **Two display points found in the verification, not built** (backlog): on the Agents page the previous result stays visible under the limit notice; on a limit refusal the run page still shows a run id, *View audit log* and four *Waiting* cards for a run that never started.
- **Mistakes in the session, each caught before it changed anything:** the backend suite first run as `pytest backend`, which overrides the configured test path and collected a source file as tests (run again as CI runs it: green); the firewall command first written with two flags transposed (the CLI rejected it); the two what-if entries first reported as not written down, when the Phase 9.2 build-log entry records them. One deployment command was refused by the session's permission check and run only after Dermot had seen the what-if.
- **`create_app` is 52 lines** (51 before), over the limit; noted at the build.
- **The local `.env` still points at the Neon database.** Every local command in this work named its database on its own command line.

## Interface-stability events

Acknowledged in plan §6 and recorded under *Locked interface extensions* in `CLAUDE.md`: the six model-calling HTTP entry points answer 429 with a sentence and `Retry-After` when a limit is met and 503 in the same shape when the count cannot be read; MCP `run_scenario` gains `limit_reached` and `limit_unavailable`; two new tables; six settings; one log line per decision. Additive: every 200 body, SSE event, audit payload and existing status code is unchanged, and no route that calls no model is limited. No new dependency.

## Suggestions (not in scope)

- The two display points above, with the Agents page when it is scheduled.
- Record an error's code (`limit_reached`, `claim_closed`) in `mcp_tool_calls` beside its class, so the record can say which refusal it was.
- `docs/test-evidence.md` still records the Phase 10 counts; a refresh at the next documentation prompt.
- When Render is retired, remove the README's sentence that the same variables are set in its dashboard.
