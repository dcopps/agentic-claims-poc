# Agentic Claims POC

## Not an engineer? Start here

This project is a working system for AI-assisted insurance claims handling, built to show that such a system can be governed, inspected and audited. Two documents tell its story without code: [the build, phase by phase](docs/prompts/README.md) and [the decisions and incidents register](docs/decision-register.md). The [interactive architecture diagram](https://dcopps.github.io/agentic-claims-poc/diagrams/Architecture_Diagram.html) shows the production target architecture, with a clickable claim journey through it. A third document, [how the system was tested](docs/test-evidence.md), traces the plan, the tests and the result for every phase. Everything below this section is written for engineers.

A working prototype demonstrating **multi-agent agentic AI for insurance claims processing** at a regulated specialty insurer: retrieval-augmented coverage validation, structured settlement estimation, output guardrails, a tamper-evident audit vault, human-in-the-loop escalation, and provider substitutability — all deployed live.

> **30-second pitch.** A claim is submitted and persisted before any model runs. An orchestrator drives four specialised agents — Doc-Parser (extract), Validator (RAG coverage decision, citing policy clauses), Adjuster (settlement within a market range), Guardrail (PII / bias / hallucinated-citation check) — and a deterministic escalation policy decides auto-settle vs. human review. **Every step is written to a SHA-256 hash-chained audit ledger**, so any past decision is fully reconstructable and the chain is one-click verifiable. The whole thing runs on commodity hosting today and maps cleanly onto an Azure topology for production.

## Headline flow

```mermaid
sequenceDiagram
    autonumber
    participant C as Claimant
    participant O as Orchestrator [Claude Sonnet]
    participant D as Doc-Parser [Claude Haiku]
    participant V as Validator [Claude Haiku]
    participant A as Adjuster [Claude Haiku]
    participant G as Guardrail [Claude Haiku]
    participant H as Human Handler
    participant AV as Audit Vault [Hash-Chained Ledger]

    C->>O: Submit claim
    O->>AV: Log pipeline_started (correlation_id)
    O->>D: Extract structured fields
    D->>AV: Log doc_extract
    O->>V: Verify coverage (RAG vs. policy index)
    V->>AV: Log coverage_check (+ cited chunks)
    O->>A: Estimate settlement (within market range)
    A->>AV: Log settlement_estimate
    O->>G: Check output (PII / bias / hallucination)
    G->>AV: Log output_check (fail-closed)
    O->>O: Apply escalation policy
    O->>H: Flag for review (evidence + citations)
    H->>AV: Log human_approval / human_rejection
    O->>AV: Finalise ledger entry
```

The diagram shows the prototype's default wiring. Since Phase 8.6 (15 September 2026) all four agents run on Anthropic by default: Mistral withdrew Mistral Large from its Free tier. The Mistral path is retained — the `v1_mistral` replay variant routes the Validator and Adjuster back to Mistral Large, and the production target is unchanged. The full interactive version (and three more diagrams, which show the target architecture) live in [`diagrams/`](diagrams/).

## What this demonstrates

- **A tiered model strategy** — Claude Sonnet (orchestration), Claude Haiku (fast extraction + output guardrails), Mistral Large (open-weight reasoning for the PII-sensitive coverage and settlement decisions, fine-tunable for the Adjuster). The deployed prototype currently runs single-vendor by default, with the Mistral path retained as a variant — see [`docs/design-decisions.md`](docs/design-decisions.md) §3.
- **RAG with citation lineage** — claim narratives are embedded and matched against an indexed policy corpus; every coverage decision cites the exact retrieved chunks, and the Validator rejects any citation to a chunk it never saw.
- **A tamper-evident audit vault** — every agent action and every pipeline/human decision is a row in a SHA-256 hash chain; a single mutation anywhere breaks the chain at a locatable point. One-click "Verify chain" in the UI.
- **Decoupled submit → event → pipeline** — a claim is persisted to a system of record before any agent fires; the pipeline is triggered separately (simulating an Azure Service Bus `ClaimReceived` event).
- **Replay and comparison** — re-run any claim under a configured variant (different prompt or model) under a fresh correlation_id; the prior run is never overwritten, and the two are reconstructed from the audit log and diffed side-by-side.
- **An explicit escalation policy** — OR-semantics over named hard rules (guardrail failed, watchlists, cross-jurisdictional) and threshold rules (settlement ceiling, confidence floors), loaded from `policy.yaml`. Every fired rule is recorded.
- **Provider substitutability (DORA Article 28)** — an LLM Gateway mediates every model call, and each agent's provider is a settings selector. When Mistral Large left Mistral's Free tier, the Validator and Adjuster were moved to Claude Haiku by configuration, not code; the `v1_mistral` replay variant still routes them to Mistral. Every agent's audit entry records the *actual* provider and model, so the substitution is provable from the log.
- **Human-in-the-loop** — escalated claims show the evidence (cited clauses, reasoning, guardrail flags); approve/reject writes an `agent='human'` audit entry and moves the claim to a terminal state.
- **An agent test bench** — invoke any single agent on arbitrary input, out-of-band, to inspect its prompt and response.

## Live demo

> **Live on Azure:** [delightful-beach-009db650f.5.azurestaticapps.net](https://delightful-beach-009db650f.5.azurestaticapps.net) (Static Web Apps frontend; Container Apps backend, health at [`/health`](https://ca-claimsai-dev-backend.victorioushill-60f56bb8.northeurope.azurecontainerapps.io/health)). It may be parked between demos: if it is, the backend answers only after `scripts/azure-start.sh` has run; otherwise the first request may take up to half a minute while a replica starts — see *Azure deployment* below.
> **Live on Render / Vercel / Neon:** [agentic-claims-poc.vercel.app](https://agentic-claims-poc.vercel.app) (Vercel frontend); the Render backend at `https://agentic-claims-poc-backend.onrender.com/health` returns `{"status":"ok","version":"<current>"}`, where the version matches `pyproject.toml`.
> A 3-minute walkthrough script is at [`docs/walkthrough.md`](docs/walkthrough.md); the recorded video is kept outside the repo (link shared for the interview).

Three pre-loaded scenarios (the "Load demo claim" buttons on the submission form):

| Scenario | Claim | Expected outcome |
|---|---|---|
| **Auto-approve** | $85,000 commercial water damage | `settled` — no rules fire |
| **Threshold escalation** | $850,000 fire loss | `awaiting_human` — settlement > $250,000 |
| **Guardrail escalation** | $1.4M storm with an unlisted endorsement | `awaiting_human` — `guardrail_failed` |

Each of these runs writes seven audit records. A claim the Validator rules **not covered** is different: the run stops there, the Adjuster and the Guardrail are not run, the claim goes to a person with the reason *The Validator ruled the loss not covered*, and the run has five records. No settlement is ever above the amount claimed: the range the Adjuster is offered stops at it, and a figure above it is held at it, with the Adjuster's own figure kept in the audit record.

> **Before a demo:** replay the recorded Guardrail runs against the live model — `RUN_LLM_E2E_TESTS=1 uv run pytest backend/tests/test_guardrail_replay.py` with `ANTHROPIC_API_KEY` set. It takes under a minute and a few cents, and it is the check that catches the Guardrail model changing its verdict under an unchanged model id (Phase 9.2.1). The auto-approve runs must pass and the guardrail run must still flag. Since Phase 9.2.2 (`0.9.1.2`, 30 October 2026) every replay is judged as the agent judges it — the model's citation claims count only when code verifies the quoted words — and all seven recorded runs are expected green; a red case means something new has moved and is worth reading before the demo.

> **Usage limits.** The site is public and every run costs model calls, so the system limits how many model-calling actions can be started: 5 by one caller in 10 minutes, 12 by one caller in a day, and 30 a day across everyone (a pipeline run, a strict re-run, a probe on the Agents test bench and an MCP `run_scenario` call each count as one). A refused action gets HTTP 429 with a sentence saying when to try again, and nothing is started. A stranger can therefore use up the day. To run a demonstration regardless, raise the day's ceiling on Azure with one command and put it back with a second (each starts a new revision, about a minute):
>
> ```bash
> az containerapp update -g rg-claimsai-dev -n ca-claimsai-dev-backend --set-env-vars RATE_LIMIT__DAILY_CEILING=100
> # … the demonstration …
> az containerapp update -g rg-claimsai-dev -n ca-claimsai-dev-backend --set-env-vars RATE_LIMIT__DAILY_CEILING=30
> ```
>
> Add `RATE_LIMIT__PER_CALLER_LIMIT=20 RATE_LIMIT__PER_CALLER_DAILY_LIMIT=50` to the first command for a long session from one address, and `RATE_LIMIT__PER_CALLER_LIMIT=5 RATE_LIMIT__PER_CALLER_DAILY_LIMIT=12` to the second. The day's count is kept while the ceiling is raised, so putting it back restores the real position. On Render the same variables are set in the dashboard. The settings and their defaults are in `backend/settings.yaml.template` under `rate_limit`; the next Bicep pass sets every value from `infra/bicep/main.bicepparam`.

The guardrail scenario reproduces **deterministically**: the seeded claim drives a demo fixture (a planted hallucinated endorsement) that the Guardrail's regex catches without relying on model non-determinism. The audit trail records `demo_fixture: true`, so the affordance is auditable, not hidden. (See [`docs/design-decisions.md`](docs/design-decisions.md).)

## Azure deployment

The prototype has two deployment targets from the same repository and the same migrations. Render + Vercel + Neon is the original; **Azure** (Phase 9) backs the production-architecture column with a running system. Nothing on Render, Vercel or Neon is changed by the Azure deployment. Azure has passed the three-scenario verification four times: on 1 October 2026 (headless), on 26 October 2026 (through the Azure frontend, with the auto-approve scenario ending `awaiting_human` as a recorded exception, since fixed), on 29 October 2026 and on 30 October 2026 (both through the Azure frontend, all three as designed, Phases 9.2.1 and 9.2.2). On 30 October the same three scenarios also ran as designed through the Vercel frontend and the verification script against Render. Render / Vercel / Neon remains canonical for demos until retiring it is decided ([`docs/BACKLOG.md`](docs/BACKLOG.md)). The Azure frontend is `https://delightful-beach-009db650f.5.azurestaticapps.net`. It is parked between demos, so the backend answers only after `scripts/azure-start.sh`.

| | Render / Vercel / Neon | Azure (Phase 9.1 + 9.2) |
|---|---|---|
| Frontend | Vercel | Azure Static Web Apps (Free), `navigationFallback` to `index.html`; the resource sits in East US 2 (the service is not offered in North Europe) and serves from a global edge |
| Backend | Render web service | Azure Container Apps (consumption, 1 vCPU / 2 GiB), image built in-registry with `az acr build` |
| Database | Neon Postgres 17 + pgvector 0.8, Frankfurt | Azure Database for PostgreSQL Flexible Server 17 + pgvector 0.8, North Europe |
| Secrets | Render dashboard env vars | Azure Key Vault, read by a user-assigned managed identity (RBAC: *Key Vault Secrets User*, *AcrPull*) |
| Telemetry | Render log viewer | Application Insights (workspace-based) via the Azure Monitor OpenTelemetry distro: requests, exceptions, Anthropic / Mistral and Postgres dependencies, logs. Off everywhere the connection string is unset |
| Deploy | Render / Vercel auto-deploy | GitHub Actions on a green CI run on `main`: backend by OIDC on a dedicated managed identity (no stored Azure credential), frontend by the Static Web App's token |
| Infrastructure | Auto-deploy, no IaC | Bicep (`infra/bicep/`), `what-if` before every deploy |
| Embedding model | Downloaded at first use | Baked into the image; Hugging Face access is switched off at runtime |

Everything below is detailed in [`infra/bicep/README.md`](infra/bicep/README.md).

```bash
# Prerequisites (once): az login, az bicep install, az extension add --name containerapp,
# provider registration, a budget alert on the subscription.

scripts/azure-deploy.sh deploy            # first time, pass 1: everything except the Container App
scripts/azure-deploy.sh build             # az acr build → <acr>.azurecr.io/claims-backend:<sha>
scripts/azure-deploy.sh deploy <image>    # first time, pass 2: the Container App
scripts/azure-deploy.sh what-if           # later changes: one pass, defaults to the live image; then deploy, then what-if again

# Bootstrap (DATABASE_URL from Key Vault, for one shell only — never in .env):
uv run alembic --config backend/alembic.ini upgrade head
uv run python -m backend.data.index_policy
uv run python -m backend.data.seed_claims --allow-truncate

# Deploy on push (once, after the Bicep pass): seven repository variables and one secret —
# see infra/bicep/README.md → "Deploy on push". From then on, a push to main deploys both tiers.

# Verify — through the UI at the Static Web App URL (all three scenarios; deep links survive a hard reload),
# or headless against the backend:
uv run python scripts/verify-demo-scenarios.py --backend https://<app>.northeurope.azurecontainerapps.io
scripts/azure-stop.sh      # Container App → 0 replicas, waits for the replica to drain, Postgres stopped
scripts/azure-start.sh     # the reverse, waits for /health

# Full teardown:
az group delete --name rg-claimsai-dev --yes && az keyvault purge --name <vault>
```

Running cost in the parked state is about €8 a month at list price (registry unit ≈ €4.5, Postgres storage ≈ €3.5; Static Web App Free and Application Insights within the free allowance cost nothing), less if the free-account Postgres allowance applies. One warm replica during a demo window costs about €0.10 an hour at list, inside the Container Apps monthly free grant. Azure restarts a stopped Postgres server after seven days, so a long pause needs `azure-stop.sh` re-run. Out of scope for Phase 9, and listed as gaps in the stack reference: VNet and private endpoints, API Management, Service Bus, Durable Functions, SQL Managed Instance with Ledger Tables, AI Search, Entra sign-in, Langfuse, Document Intelligence, the LoRA adapter, Azure DevOps Pipelines.

## Integrations (MCP)

Since Phase 10 (`0.10.0`) the backend serves a [Model Context Protocol](https://modelcontextprotocol.io) endpoint at `/mcp`, so an MCP client — Claude's custom connectors, Claude Code, or any other — can ask the system questions and receive answers taken from the audit trail. Nine tools: eight read-only (`list_claims`, `get_claim`, `get_run`, `explain_decision`, `get_audit_trail`, `verify_chain`, `compare_runs`, `get_agent_instructions`) and one action, `run_scenario`, limited to the three scripted scenarios; two prompts (*Audit this run*, *Why did this claim settle or escalate?*); one resource (the policy excerpt). `explain_decision` is the one to try: the Validator's verdict and the passages it saw, the Adjuster's figure and range, the Guardrail's findings including the model's citation claims that code refused and why, the rules that fired, and the chain check — every section tagged with the audit row it came from.

The five rules, locked in the [plan](docs/prompts/24-phase-10-mcp-server-and-integrations-page-plan.md): answers come from recorded data, never from re-deciding; read-only with the one named exception, and no tool for the human decision or the test bench; every call is recorded in `mcp_tool_calls` (migration 0003) with its tool, arguments, target, caller, outcome and latency — the "who asked what of the system" trail; the server runs inside the backend; and **access is explicit** — `/mcp` exists only when `MCP__SHARED_TOKEN` is set (Key Vault on Azure, the dashboard on Render), with no anonymous mode. The web interface's **Integrations** page lists the tools from the server's own definitions, shows how to connect, and streams the calls as they happen; the **Guide** page is the one-screen introduction for a first-time visitor.

```bash
# Backend: set the token (generate one with `openssl rand -hex 24`), apply migration 0003, start.
export MCP__SHARED_TOKEN=...
uv run alembic --config backend/alembic.ini upgrade head

# Claude (claude.ai, Desktop, Cowork): Customize › Connectors › Add custom connector →
#   URL https://<backend>/mcp, No sign-in, Request headers: authorization = "Bearer <token>".
#   Connectors reach the server from Anthropic's cloud, so the backend must be publicly reachable.
# Claude Code:
claude mcp add-json agentic-claims '{"type":"http","url":"https://<backend>/mcp","headers":{"Authorization":"Bearer <token>"}}'

# End-to-end check with the official client, against any running backend:
RUN_MCP_E2E_TESTS=1 MCP_E2E_URL=https://<backend>/mcp MCP_E2E_TOKEN=... uv run pytest backend/tests/test_mcp_e2e.py
```

The two-minute demo script is [`docs/demo-mcp.md`](docs/demo-mcp.md). In production the endpoint sits behind Azure API Management with Entra sign-in, as the production diagram shows; the shared token is the prototype's stand-in.

## One-command local setup

Prerequisites: **Python 3.11+ with [`uv`](https://docs.astral.sh/uv/)**, **Node 20+**, **PostgreSQL 17 with pgvector** (native, no Docker). Full prerequisite notes are below.

```bash
# 1. Install Postgres + pgvector (macOS / Homebrew)
brew install postgresql@17 pgvector && brew services start postgresql@17
echo 'export PATH="/opt/homebrew/opt/postgresql@17/bin:$PATH"' >> ~/.zshrc && exec zsh

# 2. Database + env
bash scripts/setup-dev-db.sh          # creates the dev DB, enables pgvector (idempotent)
cp .env.example .env                  # set DATABASE_URL (+ ANTHROPIC_API_KEY; MISTRAL_API_KEY for v1_mistral)

# 3. Migrate, seed, index
uv run alembic --config backend/alembic.ini upgrade head
uv run python -m backend.data.seed_claims --allow-truncate
uv run python -m backend.data.index_policy

# 4. Run (two terminals)
uv sync && uv run uvicorn backend.app.main:app --reload     # backend → :8000
cd frontend && npm install && npm run dev                   # frontend → :5173
```

Open `http://localhost:5173/`. The Vite dev server proxies `/health` and `/api/*` to the backend, so no frontend env vars are needed in dev.

<details>
<summary>Detailed prerequisites and database options</summary>

- **Postgres 17** is pinned because the Homebrew `pgvector` bottle ships builds for `postgresql@17`/`@18`. The stack accepts "Postgres 16+"; the local commands target 17.
- `setup-dev-db.sh` verifies your install (psql on PATH, server reachable, version ≥ 16, pgvector available), creates `agentic_claims_dev`, and enables the extension.
- **`DATABASE_URL`** supports either local Postgres (`postgresql://localhost/agentic_claims_dev`) or a **Neon dev branch** (paste the connection string; skip `setup-dev-db.sh`).
- `.env` is gitignored. `ANTHROPIC_API_KEY` is required for live agent runs; `MISTRAL_API_KEY` only for the `v1_mistral` variant (neither for the test suite, which mocks the LLM boundary).

### Local test database setup

The backend test suite uses **its own database**, separate from the dev DB. The
suite's fixtures TRUNCATE tables between tests, so it must never run against the
deployed Neon or Azure database (any `*.neon.tech` or `*.postgres.database.azure.com` host) — the fixtures refuse to, and
fail loudly if asked. Point the suite at a local test DB once:

```bash
# 1. Create the test database (reuses setup-dev-db.sh via DEV_DB_NAME)
DEV_DB_NAME=agentic_claims_test ./scripts/setup-dev-db.sh

# 2. Configure TEST_DATABASE_URL
cp .env.test.example .env.test
# edit .env.test → TEST_DATABASE_URL=postgresql://USER@localhost:5432/agentic_claims_test
```

The fixtures read `TEST_DATABASE_URL` (from `.env.test`) in preference to
`DATABASE_URL`. They fall back to `DATABASE_URL` only when it is itself non-Neon —
which is how CI works, with `DATABASE_URL` set to a localhost service container and
no `TEST_DATABASE_URL`. `.env.test` is gitignored.

### Test, lint, type-check

```bash
uv run pytest && uv run ruff check . && uv run mypy backend     # backend
cd frontend && npm test && npm run lint && npm run typecheck    # frontend
```
</details>

## Diagrams

<details>
<summary>1 — Headline agent flow</summary>

Source: [`diagrams/1-headline-agent-flow.mmd`](diagrams/1-headline-agent-flow.mmd). The orchestrator drives the four agents in sequence, each logging to the audit vault, with the escalation policy gating human review. Rendered inline above.
</details>

<details>
<summary>2 — RAG zoom (Validator mechanics)</summary>

Source: [`diagrams/2-rag-zoom.mmd`](diagrams/2-rag-zoom.mmd). Embed the narrative with `bge-small-en-v1.5`, cosine-search the top-K policy chunks via pgvector, build the augmented prompt, call the model, and cross-check every cited chunk_id against the retrieved set (the anti-hallucination guard at the RAG layer).
</details>

<details>
<summary>3 — Decoupling event flow</summary>

Source: [`diagrams/3-decoupling-event-flow.mmd`](diagrams/3-decoupling-event-flow.mmd). The claim is persisted to the system of record first; the pipeline is triggered by a separate event (a button click here, a Service Bus message in production).
</details>

<details>
<summary>4 — Production Azure topology</summary>

Source: [`diagrams/4-production-architecture.mmd`](diagrams/4-production-architecture.mmd). The full target deployment: Azure Container Apps, Durable Functions, Service Bus, SQL MI with Ledger Tables, AI Search, AI Foundry private endpoints, Key Vault, Entra ID.
</details>

The interactive architecture diagram is served by GitHub Pages at [https://dcopps.github.io/agentic-claims-poc/diagrams/Architecture_Diagram.html](https://dcopps.github.io/agentic-claims-poc/diagrams/Architecture_Diagram.html); the four Mermaid sources and their notes are in [`diagrams/README.md`](diagrams/README.md).

## Design decisions and trade-offs

The questions a reviewer will ask, answered up front (full treatment in [`docs/design-decisions.md`](docs/design-decisions.md)):

- **Why a hand-rolled hash chain, not SQL Server Ledger Tables?** The prototype runs on Postgres; the chain logic is portable and demonstrates the *property* (tamper-evidence) without the production engine. Production swaps in Ledger Tables + a daily digest to immutable Blob Storage.
- **Why an LLM Gateway?** A single mediated boundary makes provider substitution a configuration change (DORA Article 28), and is where prompt logging, cost attribution, and PII redaction live in production. The prototype's Gateway has been exercised across Anthropic and Mistral: the Validator and Adjuster ran on Mistral Large until Phase 8.6 and on Claude Haiku since, by a settings change.
- **Why Mistral *and* Claude?** Tiered cost/capability and provider diversity: Sonnet for orchestration, Haiku for cheap deterministic-ish extraction/guardrails, Mistral (open-weight, fine-tunable, tenant-hostable) for the PII-sensitive coverage and settlement decisions. *(15 September 2026: the deployed prototype defaults to Claude for all four agents after Mistral Large left Mistral's Free tier; the Mistral path is retained as the `v1_mistral` variant and remains the production target.)*
- **Why an in-process event bus, not a broker?** A single-process prototype simplification; production uses Service Bus + Durable Functions (which also unlocks the long human-review wait without holding app state).
- **Why a demo fixture for scenario 3?** Guardrail escalation must reproduce reliably for a demo, but a hallucination is non-deterministic. The fixture makes it deterministic *and* records `demo_fixture: true` in the audit — the audit log stays the trusted record.
- **The audit log is the trusted record.** Every additive interface extension since Phase 4 preserves the property that the audit log alone reconstructs and explains any past decision. Concretely, the additive audit-payload extensions are:
  - Adjuster `settlement_estimate`: a full `reasoning` field (untruncated, alongside `reasoning_excerpt`) — so reconstruction is verbatim.
  - Validator `coverage_check` (all four agents since Phase 8.6): `llm_call.provider` / `model` report the *actual* provider and model in use, not a hardcoded vendor — so a provider-substitution variant is provable from the log.
  - `pipeline_started` audit payload **and** SSE event: a `variant` field (default `"default"`).
  - `audit_log.agent` CHECK extended to include `'human'`; audit steps `human_approval` / `human_rejection`.
  - `claims.status` CHECK extended to include `'aborted'` (terminal state for a human-rejected claim).
  - Adjuster `settlement_estimate`: a top-level `demo_fixture: bool` (true means the deterministic demo fixture was used and no model was called).

  All are additive (existing keys unchanged). The locked list is in `CLAUDE.md` → "Locked interface extensions since Phase 4".

## Production architecture

The prototype runs on commodity hosting (Render + Vercel + Neon) for fast iteration, and since Phase 9.1 also on Azure (Container Apps, Flexible Server, Key Vault, Bicep — see *Azure deployment* above); the production target is the organisation's Azure tenant, with all data confined to the tenant and all model inference reached over private network paths. Full detail, including what the Azure prototype deployment still lacks against the target, in [`docs/architecture-stack-reference.md`](docs/architecture-stack-reference.md).

| Concern | Development (prototype) | Production (target) |
|---|---|---|
| Frontend / backend hosting | Vercel / Render | Azure Container Apps |
| API edge | Render router | Azure API Management + Entra ID |
| Orchestration | In-process Python async | Azure Durable Functions |
| Event backbone | UI button trigger | Azure Service Bus |
| Claims of record + audit | Neon Postgres + SHA-256 chain | Azure SQL MI + Ledger Tables (+ immutable Blob digest) |
| Vector index | pgvector | Azure AI Search (hybrid) |
| Embeddings | bge-small-en-v1.5 (local) | text-embedding-3-large (Foundry private endpoint) |
| LLMs | Anthropic public API by default; Mistral public API via the `v1_mistral` variant | Anthropic + Mistral models via Azure AI Foundry private endpoints |
| Adjuster fine-tune | None | Mistral Large + LoRA on redacted historical claims |
| Secrets / identity | Render env vars | Azure Key Vault + Entra ID managed identities |
| CI/CD + governance | GitHub Actions | Azure DevOps Pipelines + CCB change taxonomy |
| Region / network | Provider defaults, public internet | North Europe primary, private VNet + PrivateLink |

**The six transitions that matter:** LLM provider swap (Gateway config change, no agent edits); audit vault swap (Ledger Tables take over chain integrity); vector store swap (pgvector → AI Search; the embedding model move is the one-way door); workflow swap (async → Durable Functions); event swap (UI trigger → Service Bus); and the governance overlay (the standard/normal/emergency taxonomy + CCB). Detail in the stack reference.

## Reproducible build

Every prompt that built this prototype is archived in [`docs/prompts/`](docs/prompts/), numbered in build order, each paired with the approved plan and the post-execution report. Re-running the prompts in sequence against a fresh Claude Code session reproduces the repository. The outcome of every phase — what was built, test counts, issues — is in [`docs/build-log.md`](docs/build-log.md). Prompts capture intent; the build log captures outcome.

## Change governance and DORA

- [`docs/change-governance.md`](docs/change-governance.md) — the standard / normal / emergency change taxonomy applied to AI changes, with a worked example of each and the CCB workflow.
- [`docs/dora-third-party-register.md`](docs/dora-third-party-register.md) — every third-party provider, its substitution path, whether substitution has been exercised in the prototype, and the DORA Article 28 rationale.

## Documentation index

- [`docs/architecture-stack-reference.md`](docs/architecture-stack-reference.md) — full dev vs. production stack reference
- [`docs/design-decisions.md`](docs/design-decisions.md) — trade-offs in depth
- [`docs/change-governance.md`](docs/change-governance.md) · [`docs/dora-third-party-register.md`](docs/dora-third-party-register.md)
- [`docs/walkthrough.md`](docs/walkthrough.md) — the demo script
- [`docs/demo-mcp.md`](docs/demo-mcp.md) — the two-minute MCP demo: a question in Claude, the tool calls on the Integrations page
- [`docs/test-evidence.md`](docs/test-evidence.md) — how the system was tested: the suites today, plan → tests → result per phase, the replay corpus, CI
- [`docs/verification/phase-7/scenarios.md`](docs/verification/phase-7/scenarios.md) — live-scenario verification evidence
- [`infra/azure-devops-pipeline.yml`](infra/azure-devops-pipeline.yml) — the production CI/CD reference
- [`docs/prompts/`](docs/prompts/) · [`docs/build-log.md`](docs/build-log.md) · [`diagrams/`](diagrams/)
