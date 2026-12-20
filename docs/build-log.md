# Build Log

> *Plain-language versions of this record: [the build story](prompts/README.md) (phase by phase) and [the decision register](decision-register.md) (incidents and decisions).*

A chronological record of every phase, task, or significant fix applied to this repository.

Each entry follows the format below. Entries are appended in build order — newest at the bottom.

---

## Entry format

Every entry contains:

- **Date** — ISO date, e.g. `2026-05-08`
- **Phase / Prompt** — the phase number and a link to the prompt file in `docs/prompts/` (where applicable)
- **Plan (approved)** — link to the saved plan file in `docs/prompts/`. The plan is saved verbatim before approval; the approval timestamp and message are appended at the bottom of the same file.
- **Plan iterations** — count of rejected revisions, if any, with links to each rejected plan file (preserved as numbered siblings, each carrying a `## Rejection` footer).
- **Report** — link to the report file in `docs/prompts/`. Authored by Claude Code after execution, capturing files changed, test counts, deviations from the plan, guard clauses added, and outstanding items.
- **Prompt summary** — one or two sentences describing what was asked.
- **What changed** — files created, modified, or deleted, with a one-line note on each.
- **Tests** — count and pass rate (e.g. `42 passing, 0 failing`); any new test categories introduced.
- **Issues discovered** — anything unexpected, including pre-existing issues surfaced by this work; notes on follow-up needed.
- **Next** — the phase that comes next.

The four-artefact set per phase (prompt + approved plan + report + build-log entry) gives a complete audit trail. Together they record intent, design (with full revision history including any rejected plan iterations), and outcome.

---

## Entries

### 2026-05-07 — Pre-build setup (manual)

**Phase:** Pre-Phase-0. Establishing the documentation foundation, the prompts archive, and the build-log convention before any code is written. This work was performed by the architect directly via filesystem tooling, not via a Claude Code prompt — there is no corresponding prompt, plan, or report file in `docs/prompts/`.

**Prompt summary:** Not applicable — manual setup work to align the kickoff package with the global standards at `~/.claude/CLAUDE.md`, and to author Prompt 01 so Claude Code can begin Phase 0 cleanly.

**What changed:**

- `CLAUDE.md` — restructured to match the global standards pattern. References `~/.claude/CLAUDE.md` at the top. Adds Project Overview, Tech Stack (uv-based), Project Structure (target post-Phase-0), Build Approach, Current Status, Standing Instructions (plan-first, build-log update, defensive programming, function size, settings hierarchy, externalised prompts, system/user separation, commit protocol, security, interface stability, dependency discipline, anonymisation), Architectural Decisions (Locked), Repository Name, what's public vs not.
- `BUILD-PLAN.md` — rewritten to incorporate global standards. Plan-first workflow noted at the top. Package manager locked to uv. Each phase includes settings architecture work where relevant, externalised prompts pattern, APILogger pattern. Each phase's "Definition of done" includes appending a build-log entry and saving the prompt to `docs/prompts/`. Prompt file numbering aligned so Phase 0 maps to `01-`, Phase 1 to `02-`, and so on.
- `docs/build-log.md` — created (this file).
- `docs/prompts/` — directory created.
- `docs/prompts/README.md` — created. Documents the four-artefact pattern (prompt + plan + report + build-log entry), the plan-save-then-approve workflow, the rejected-plan archiving rule, and the report-after-execution rule.
- `docs/prompts/01-phase-0-repository-scaffold.md` — authored. The first prompt for Claude Code; instructs it to produce and save a plan, await an explicit approval or rejection, archive any rejected versions with timestamped footers, and only proceed to execution once the canonical plan carries an `## Approval` footer.
- `README.md` — added a "Reproducible build" section linking to `docs/prompts/` and `docs/build-log.md`.

**Tests:** None — documentation changes only.

**Issues discovered:** None.

**Next:** Claude Code begins Phase 0 by reading and executing `docs/prompts/01-phase-0-repository-scaffold.md`.

---

### 2026-05-08 — Phase 0: Repository scaffold

**Phase / Prompt:** Phase 0 — [`docs/prompts/01-phase-0-repository-scaffold.md`](prompts/01-phase-0-repository-scaffold.md)

**Plan (approved):** [`docs/prompts/01-phase-0-repository-scaffold-plan.md`](prompts/01-phase-0-repository-scaffold-plan.md) (approved 2026-05-08T11:50:06Z)

**Plan iterations:** 0 rejected. The architect approved the canonical plan with answers to three flagged choices and three amendments to the "What I need from you" section; those decisions were folded into the plan body before the approval footer was appended, so no rejection cycle was needed.

**Report:** [`docs/prompts/01-phase-0-repository-scaffold-report.md`](prompts/01-phase-0-repository-scaffold-report.md)

**Prompt summary:** Stand up the runnable skeleton — uv-managed FastAPI backend with `/health`, React + Vite + TS + Tailwind frontend, initial Pydantic `Settings` model with YAML overlay, native local Postgres + pgvector via a setup script (no Docker), GitHub Actions CI for both stacks, Render Blueprint for deployment, standard tooling configs. Initialise git, make the Phase 0 commit, push to a freshly-created GitHub repo via `gh`.

**What changed:**

- `pyproject.toml` — top-level uv project, Python 3.11+, deps (`fastapi`, `uvicorn`, `pydantic`, `pydantic-settings`, `pyyaml`) and dev deps (`pytest`, `httpx`, `ruff`, `mypy`, `types-pyyaml`); ruff + mypy + pytest config inline.
- `uv.lock` — generated by `uv sync`.
- `.gitignore` — excludes `BUILD-PLAN.md`, `HANDOFF.md`, `.env*`, Python caches, `node_modules`, build outputs, DB dumps, OS junk.
- `.editorconfig` — UTF-8/LF, 2-space default, 4-space Python.
- `render.yaml` — Render Blueprint declaring the Web Service (free tier, runtime python, `uv sync` build, uvicorn start, `/health` healthcheck, autodeploy on `main`). Postgres deferred to Phase 1.
- `backend/__init__.py`, `backend/app/__init__.py`, `backend/app/api/__init__.py`, `backend/tests/__init__.py`, `backend/data/.gitkeep` — package skeleton.
- `backend/settings.py` — Pydantic `BaseSettings` model + defensive YAML overlay loader (sanitise → validate → abort → execute).
- `backend/settings.yaml.template` — overlay template with the Phase 0 keys.
- `backend/app/main.py` — FastAPI factory `create_app()` with CORS middleware; module-level `app` for uvicorn.
- `backend/app/api/health.py` — `/health` endpoint, version sourced from `importlib.metadata.version("agentic-claims-poc")`.
- `backend/tests/conftest.py` — TestClient fixture.
- `backend/tests/test_health.py` — health endpoint contract test.
- `backend/tests/test_settings.py` — settings defaults + five YAML-loader guard triggering tests (missing file, empty file, malformed YAML, non-mapping YAML, directory-not-file).
- `frontend/` — Vite + React 19 + TS scaffold, Tailwind v4 via `@tailwindcss/vite`, Vitest + React Testing Library + jsdom, ESLint flat config (Vite default), Prettier.
- `frontend/package.json` — renamed to `agentic-claims-poc-frontend`; scripts `dev`, `build`, `preview`, `lint`, `typecheck`, `test`, `format`.
- `frontend/vite.config.ts` — Vite + Tailwind plugins, dev proxy for `/health` and `/api`, Vitest jsdom config inline.
- `frontend/src/main.tsx`, `frontend/src/App.tsx` — page renders project title and a backend health indicator that fetches `/health` on mount.
- `frontend/src/App.test.tsx` — two tests: heading renders; "backend: ok" appears when fetch resolves 200.
- `frontend/src/index.css` — single `@import "tailwindcss";` line.
- `frontend/src/setupTests.ts` — jest-dom matcher extension for Vitest.
- `frontend/.prettierrc`, `frontend/.env.example` — formatter config and env-var template.
- `frontend/index.html` — title set, default favicon link removed (no public/ directory in scaffold).
- `scripts/setup-dev-db.sh` — bash script with sanitise/validate/abort/execute pattern; checks psql on PATH, server reachable, Postgres major >= 16, pgvector availability; creates `agentic_claims_dev` database; enables `vector` extension. Idempotent. Made executable.
- `infra/.gitkeep` — placeholder so the directory ships now; `azure-devops-pipeline.yml` arrives in Phase 7.
- `.github/workflows/ci.yml` — two jobs (`backend`: ruff + mypy + pytest via uv; `frontend`: eslint + tsc + vitest via npm); triggers on PR and pushes to `main`.
- `README.md` — added a Local development section (Postgres 17 install, dev DB script, backend run, frontend run, test/lint/typecheck commands).
- `CLAUDE.md` — Current Status block updated to "Phase 0 complete; Phase 1 next".
- `docs/prompts/01-phase-0-repository-scaffold-plan.md` — saved before approval; approval footer appended after the architect approved with the three answers and three amendments. Body updated to record the answers, the amendments, and the postgresql@16 → postgresql@17 switch (see Issues below).
- `docs/prompts/01-phase-0-repository-scaffold-report.md` — added retrospectively after the architect introduced the report-file convention. Captures the same Phase 0 outcomes Claude Code reported in chat, in the canonical four-artefact location.

**Tests:** 9 passing, 0 failing.

- Backend (pytest): 7 — `test_health` (1), `test_settings` (6: defaults + 5 YAML-loader guards).
- Frontend (vitest): 2 — heading renders; backend status reads "ok" on 200.
- All ruff, mypy, eslint, tsc checks clean.

**Issues discovered:**

- **Homebrew pgvector bottle does not include `postgresql@16`.** The architect's amendment A specified `brew install postgresql@16 && brew install pgvector`. The brew install commands all reported success (exit 0), but the `pgvector` formula's pre-built bottle ships extension files only for `postgresql@17` and `postgresql@18` — there is no extension dir under `/opt/homebrew/share/postgresql@16/`, so `CREATE EXTENSION vector` against `@16` would fail. Per the amendment ("if at any point brew, postgresql@16, or pgvector fails to install or start cleanly, stop and report"), execution paused and the architect chose to switch to `postgresql@17`. CLAUDE.md and BUILD-PLAN.md retain "Postgres 16+" wording (still accurate); the README's Local development section pins to 17 explicitly with a note about the bottle limitation. The `setup-dev-db.sh` script enforces only the 16+ floor, so future moves to 18 won't require a script change.
- **uv 0.9.11 default Python is 3.14.** `uv init` set `requires-python = ">=3.14"` because the latest installed Python on the dev machine is 3.14. Overridden to `>=3.11` per the project's stack target. CI installs 3.11 explicitly.
- **Vite scaffold ships React 19 + TypeScript 6 + Vite 8 + Vitest 4.** All cutting-edge, all green against the tooling we configured. No version pins beyond the major bumps Vite chose; flagging in case a future upstream change breaks the build.
- **Frontend lockfile platform-gap on first CI run.** The lockfile generated locally on darwin-arm64 was missing top-level entries for `@emnapi/core` and `@emnapi/runtime` (transitive deps of `@tailwindcss/oxide`'s wasm-shim path that Linux x64 needs). `npm ci` rejected the lockfile on the GitHub Actions runner with EUSAGE on the first push. Fix: removed `node_modules` and `package-lock.json`, re-ran `npm install` cleanly, committed the regenerated lockfile (commit `3ef8b31`). CI then green on both jobs. No source-code change required.

**Next:** Phase 1 — Data layer and settings infrastructure.

---

### 2026-05-08 — Phase 1: Data layer and settings infrastructure

**Phase / Prompt:** Phase 1 — [`docs/prompts/02-phase-1-data-layer.md`](prompts/02-phase-1-data-layer.md)

**Plan (approved):** [`docs/prompts/02-phase-1-data-layer-plan.md`](prompts/02-phase-1-data-layer-plan.md) (approved 2026-05-08T15:39:42Z)

**Plan iterations:** 0 rejected. The architect approved the canonical plan as proposed across all seven headline decisions (Alembic with raw SQL; chain formula and canonicalisation as documented; full schema with status enum and `scenario_tag` up front; five settings sub-models with Decimal monetary and dimension pinned to 384; CI changes including the optional `pip-audit` and `npm audit`; new dependencies as flagged; docs fix-up Render Postgres → Neon).

**Report:** [`docs/prompts/02-phase-1-data-layer-report.md`](prompts/02-phase-1-data-layer-report.md)

**Prompt summary:** Land the persistent foundation — versioned database schema (claims, audit_log, policy_chunks), settings architecture extended with five named sub-models, cryptographically chained audit vault written defensively, a 2–3 page generic commercial-property policy excerpt indexed via `bge-small-en-v1.5`, and a synthetic claim generator covering the three locked demo scenarios. Plus the documentation fix-ups (Render Postgres → Neon) and a Postgres+pgvector service container in CI so the new tests run against a real database.

**What changed:**

- `pyproject.toml` — added `psycopg[binary]>=3.2`, `pgvector>=0.3`, `alembic>=1.13`, `sqlalchemy>=2.0`, `sentence-transformers>=3.0`; dev `pip-audit>=2.7`. Mypy override stanza for the third-party libraries that ship without `py.typed` markers (`pgvector`, `sentence_transformers`, `transformers`).
- `uv.lock` — regenerated by `uv add`.
- `.env.example` — repo-root template documenting `DATABASE_URL` (required), `ANTHROPIC_API_KEY` and `MISTRAL_API_KEY` (Phase 2 placeholders).
- `backend/alembic.ini` — Alembic config; `script_location = backend/db/migrations`; URL is read at runtime from `Settings`, not baked into the file.
- `backend/db/__init__.py`, `backend/db/connection.py` — single source of truth for opening psycopg connections; registers `pgvector.psycopg` adapter at module import; applies session `statement_timeout` from settings (literal-interpolated as Postgres `SET` doesn't accept parameters).
- `backend/db/migrations/env.py` — Alembic environment; reads `DATABASE_URL` from `Settings`; rewrites the URL to `postgresql+psycopg://` so SQLAlchemy picks the psycopg-3 driver (we don't install psycopg2). `target_metadata=None` because there is no ORM.
- `backend/db/migrations/script.py.mako` — Alembic template.
- `backend/db/migrations/__init__.py`, `backend/db/migrations/versions/__init__.py` — package markers so mypy treats the tree as importable.
- `backend/db/migrations/versions/0001_initial_schema.py` — initial migration: `CREATE EXTENSION IF NOT EXISTS vector`; `claims` (with `scenario_tag` and full status enum); `audit_log` with `CHAR(64)` hash columns and `agent` CHECK; `policy_chunks` with `VECTOR(384)`, HNSW + cosine ops index, UNIQUE on (`source_path`, `chunk_index`); BTREE indexes on `status`, `scenario_tag`, `correlation_id`, `claim_id`, `created_at`, `source_path`.
- `backend/settings.py` — five new sub-models: `DatabaseSettings` (URL, pool sizing, `statement_timeout_ms`, `echo_sql`; scheme validator), `LLMSettings` with nested `AnthropicSettings` and `MistralProviderSettings`, `EmbeddingSettings` (model name, dimension pinned to 384, normalisation, batch size), `LangfuseSettings` (disabled by default; "enabled requires both keys" model validator), `EscalationSettings` (Decimal `auto_approve_ceiling`, validator/adjuster confidence floors, `hard_rules` Literal list, `policy_path`). `Settings` gains a `_apply_overlays` before-validator that merges YAML, then named env aliases (`DATABASE_URL`, `ANTHROPIC_API_KEY`, `MISTRAL_API_KEY`) on top so the named form trumps the nested form. `database` field uses a `default_factory` (`_resolve_database_settings`) so the type system stays honest while the runtime requirement (`DATABASE_URL` must be present) is preserved by the factory.
- `backend/settings.yaml.template` — extended with `database`, `llm` (with `anthropic` and `mistral` sub-blocks), `embedding`, `langfuse`, `escalation` blocks. Secret fields are commented as "loaded from env — do not put values here".
- `backend/app/audit/__init__.py` — public surface: `AuditEvent`, `AuditWriter`, `AuditRow`, `verify_chain`, `ChainVerification`, `AuditBreak`.
- `backend/app/audit/event.py` — `AuditEvent` Pydantic model: `correlation_id`, `claim_id`, `agent` Literal, `step` (non-empty after strip), `payload`, `created_at` (validator rejects naive datetimes; normalises to UTC).
- `backend/app/audit/canonical.py` — `canonicalise(event)` with `sort_keys=True`, `separators=(",",":")`, Pydantic dump in `mode="python"` so the JSON encoder's `default` callback (`_encode_or_reject`) sees raw types: encodes UUIDs / datetimes / dates, refuses `Decimal`, `set`, `bytes`, naive datetimes with diagnostic messages.
- `backend/app/audit/chain.py` — `compute_row_hash(canonical: bytes) -> str`, `compute_chain_hash(row_hash, prev_chain_hash) -> str`. Named constants `GENESIS_CHAIN_HASH = "0" * 64` and `HASH_HEX_LENGTH = 64`. Defensive guards: type, length, hex, lowercase.
- `backend/app/audit/writer.py` — `AuditWriter.append`: sanitise (canonicalise upfront) → validate (advisory lock + claim FK lookup) → abort (`ValueError` with payload excerpt) → execute (single `INSERT ... RETURNING`). Lock keyed to `0x4144_4954`. Translates `psycopg.errors.ForeignKeyViolation` to `ValueError` for callers.
- `backend/app/audit/verify.py` — `verify_chain(conn) -> ChainVerification`. Walks `audit_log` in `audit_id` order, recomputes both hashes per row, returns the first break with kind `row_hash_mismatch` or `chain_hash_mismatch`.
- `backend/app/escalation/__init__.py` — directory placeholder for Phase 4's `policy.yaml`.
- `backend/app/prompts/__init__.py`, `backend/app/prompts/system/.gitkeep`, `backend/app/prompts/user/.gitkeep` — externalised prompt directory ready for Phase 2.
- `backend/data/__init__.py` — package marker.
- `backend/data/sample_policy.txt` — generic commercial-property excerpt (no insurer or client names): General Conditions, Definitions, Named Perils Covered, Exclusions (with explicit "flood endorsement is NOT attached" pointer), Sub-Limits, Business Interruption, Duties After Loss.
- `backend/data/seed_claims.py` — `generate_claims()` (reproducible, RNG seed `20260508`) producing nine claims: three scripted scenarios tagged `auto_approve` ($85k water damage), `threshold_escalation` ($850k fire), `guardrail_escalation` ($1.4M storm-complex with reference to an "unlisted endorsement"), plus six untagged background claims spanning sprinkler leakage, vandalism, theft, smoke, hail, windstorm. `insert_claims(conn, claims, *, truncate_first)` aborts on a non-empty table unless `truncate_first=True`. CLI flag `--allow-truncate`.
- `backend/data/index_policy.py` — `chunk_markdown_sections(text, source_path, tokenizer, *, target_min, target_max)` produces `PolicyChunk` records, never crossing a section boundary, packed near the 200–300 token range using the embedding model's tokenizer. End-to-end pipeline loads the model, embeds with cosine-normalised vectors at `batch_size=32`, deletes prior rows for the same `source_path` and bulk-inserts in one transaction. Asserts the model's output dimension matches `EmbeddingSettings.dimension`.
- `backend/tests/conftest.py` — added `db_settings` (session-scoped `Settings()`), `migrated_db` (session-scoped: runs `alembic upgrade head`), `clean_db` (function-scoped: yields a connection with all three Phase 1 tables truncated and identities restarted).
- `backend/tests/test_settings_phase1.py` — 11 tests: named alias, scheme validator, pool/timeout defaults, locked LLM model identifiers, embedding dimension lock, embedding defaults, Langfuse default-disabled, Langfuse enabled-without-keys guard, escalation defaults, escalation float-range guards, top-level `extra='forbid'` rejection.
- `backend/tests/test_audit_canonical.py` — 7 tests: deterministic across orderings, no whitespace, naive-datetime rejection, Decimal/set/bytes rejection, empty-step rejection.
- `backend/tests/test_audit_chain.py` — 8 tests: genesis constant, SHA-256 round-trip, type/empty/length/hex/case guards on the inputs, golden chain output.
- `backend/tests/test_audit_writer.py` — 7 tests: genesis prev for first append, three-event chain linkage, missing-claim diagnostic, empty-step / naive-datetime guard triggers, JSONB round-trip, two-thread concurrency under the advisory lock (10 events, no fork).
- `backend/tests/test_audit_verify.py` — 4 tests: empty table OK, clean three-row chain OK, payload tamper detected, chain-hash tamper detected.
- `backend/tests/test_seed_claims.py` — 8 tests: count, scenario coverage, jurisdictions, reproducibility, claim-number uniqueness, positive amounts, refuse-non-empty, truncate-overwrites.
- `backend/tests/test_index_policy.py` — 8 tests + 1 conditional: file presence, all expected sections covered, positive token counts, practical token cap, sequential indexes, empty-text guard, no-headings guard, inverted target-range guard. Conditional `RUN_EMBEDDING_TESTS=1` end-to-end indexing test.
- `backend/tests/test_schema.py` — 5 tests: column sets per table, audit_log indexes, policy_chunks indexes (HNSW + source_path), FK from audit_log to claims, vector extension enabled.
- `.github/workflows/ci.yml` — backend job gains `services.postgres: pgvector/pgvector:pg16` (health check, port 5432), `DATABASE_URL` env, an `alembic upgrade head` step before pytest, and an advisory `pip-audit --strict` step. Frontend job gains an advisory `npm audit --audit-level=high` step.
- `docs/architecture-stack-reference.md` — three table rows and two prose locations updated from Render-Postgres wording to Neon (`eu-central-1` Frankfurt, Postgres 17, pgvector 0.8.0). Production-side wording (Azure SQL Managed Instance) unchanged.
- `CLAUDE.md` — Tech Stack > Data, Hosting & CI line, Architectural Decisions (Database, Hosting) updated for Neon. Current Status updated to Phase 1 complete.
- `README.md` — Local development section gains "Configure environment variables", "Run database migrations", and "Seed and index" steps, with Neon-from-local override documented.
- `docs/prompts/02-phase-1-data-layer-plan.md` — saved before approval; approval footer appended at 2026-05-08T15:39:42Z.
- `docs/prompts/02-phase-1-data-layer-report.md` — written after execution.

**Tests:** 67 passing, 1 skipped (the optional `RUN_EMBEDDING_TESTS=1` end-to-end indexing test), 0 failing.

- Backend (pytest): 65 passing, 1 skipped — settings (11), audit canonical (7), audit chain (8), audit writer (7), audit verify (4), seed_claims (8), index_policy (8 + 1 conditional), schema (5), plus the Phase 0 health (1) and the original Phase 0 settings (6).
- Frontend (vitest): 2 passing — unchanged from Phase 0.
- All ruff, mypy, eslint, tsc checks clean.

**Issues discovered:**

- **`postgres SET` does not accept parameterised values.** Initial `cur.execute("SET statement_timeout = %s", (...))` produced `psycopg.errors.SyntaxError: syntax error at or near "$1"`. Fixed in `backend/db/connection.py` by validating the integer at the boundary and interpolating it as a literal (`f"SET statement_timeout = {timeout_ms}"`). Type-safe because the value is constrained `ge=0` by Pydantic and re-cast to `int` before formatting.
- **SQLAlchemy defaulted to psycopg2.** Alembic's URL went through SQLAlchemy, which loaded the `psycopg2` DBAPI by default. We don't install psycopg2 (we use psycopg-3). Fixed by rewriting the URL scheme to `postgresql+psycopg://` in `backend/db/migrations/env.py`. Documented inline.
- **Pydantic `mode="json"` silently transforms `Decimal`, `set`, `bytes`.** Original canonicaliser used `model_dump(mode="json")` and a `default=` callback to refuse ambiguous types — but `mode="json"` had already converted them, so the callback never fired. Fixed by switching to `mode="python"` and moving JSON-safe encoding (UUID, datetime, date) into the same `default` callback so the rejection cases for Decimal / set / bytes get to see the raw types first.
- **mypy did not understand the model_validator-based env injection.** `Settings()` calls failed type-checking with `Missing named argument "database"`. Fixed by giving `database` a `default_factory=_resolve_database_settings` that reads `DATABASE_URL` from env (or `.env`) at construction time. The runtime requirement is preserved (a missing URL raises in the factory); the type system is now honest.
- **Frontend tests touched only by the toolchain refresh.** No frontend code changes in this phase; the `npm audit --audit-level=high` advisory step is the only frontend CI delta.
- **Anonymisation review.** `grep -i 'aspen\|axa\|chubb\|swiss re\|munich re' .` against the working tree returned no matches; sample policy and seed narratives use generic claimant names.

**Next:** Phase 2 — LLM Gateway and Validator agent.

---

### 2026-05-11 — Phase 2: LLM Gateway and Validator agent

**Phase / Prompt:** Phase 2 — [`docs/prompts/03-phase-2-llm-gateway-and-validator.md`](prompts/03-phase-2-llm-gateway-and-validator.md)

**Plan (approved):** [`docs/prompts/03-phase-2-llm-gateway-and-validator-plan.md`](prompts/03-phase-2-llm-gateway-and-validator-plan.md) (approved 2026-05-11T11:18:07Z)

**Plan iterations:** 0 rejected.

**Report:** [`docs/prompts/03-phase-2-llm-gateway-and-validator-report.md`](prompts/03-phase-2-llm-gateway-and-validator-report.md)

**Prompt summary:** Build the LLM Gateway abstraction (`LLMProvider` ABC plus `AnthropicProvider` and `MistralProvider`), the `APILogger` that emits one structured JSON record per LLM call, the `PromptLoader` that reads externalised prompts from `backend/app/prompts/system/` and `backend/app/prompts/user/`, and the Validator agent that embeds a claim narrative, retrieves the top-3 policy chunks via pgvector cosine distance, calls Mistral Large with strict system/user separation, parses the JSON verdict (with an anti-hallucination cross-check on cited chunk IDs), and writes a complete audit-log entry. Plus the two preamble fix-ups (pyproject version bump and tightened Render build command).

**What changed:**

- `pyproject.toml` — version bumped `0.0.1 → 0.2.0`; added `anthropic>=0.40` and `mistralai>=1.5` runtime deps; mypy override block extended to ignore the bundle-less `mistralai.*` package.
- `uv.lock` — regenerated by `uv add`. Resolved versions: `anthropic 0.100.0`, `mistralai 2.4.5`.
- `render.yaml` — `buildCommand` tightened from `uv sync` to `uv sync --no-dev` so the production container drops pytest / ruff / mypy / pip-audit. CI is unaffected (it still uses `uv sync` to install the dev group).
- `backend/settings.py` — added `LoggingSettings` (api_log_enabled, api_log_excerpt_chars, api_log_path), `RetrievalSettings` (policy_source_path, top_k), and four new fields on `LLMSettings` (validator_max_tokens, validator_temperature, request_timeout_s, pricing). Bounds tight enough that a typo at config time is rejected with a clear ValidationError message.
- `backend/settings.yaml.template` — extended with matching `logging` and `retrieval` blocks plus the new `llm` fields; pricing example commented out.
- `backend/app/prompts/__init__.py` — re-exports the loader public surface.
- `backend/app/prompts/loader.py` — new `PromptLoader` class with strict placeholder substitution (missing placeholders raise `PromptFormatError`), path-traversal guard, 64KB size cap, and module-level content cache.
- `backend/app/prompts/system/validator.md` — first externalised system prompt: defines the coverage-validator persona, the strict JSON output schema, and the anti-hallucination citation rule.
- `backend/app/prompts/user/validator_template.md` — first externalised user template with `{claim_narrative}` and `{retrieved_chunks}` placeholders.
- `backend/app/prompts/system/.gitkeep`, `backend/app/prompts/user/.gitkeep` — removed; real files now exist.
- `backend/app/logging/__init__.py` — re-exports `APICallRecord`, `APILogger`, `compute_cost_usd`.
- `backend/app/logging/api_logger.py` — new module. `APICallRecord` Pydantic model with the locked JSON shape (correlation_id, agent, step, provider, model, prompt/response excerpts, tokens, cost, latency, started/completed timestamps, optional error). `APILogger` class with enabled-flag gating, configurable excerpt budget, optional redactor, default stdlib-logger sink, and optional sidecar file sink. `compute_cost_usd` computes USD cost from the Settings pricing table; returns null when no rate is configured.
- `backend/app/llm/__init__.py` — re-exports `LLMProvider`, `ProviderResponse`, `LLMProviderError`, `AnthropicProvider`, `MistralProvider`, `get_provider`.
- `backend/app/llm/provider.py` — `LLMProvider` ABC. `complete(...)` is keyword-only with separate `system` and `user` string args plus required `correlation_id`, `agent`, `step` metadata for the APILogger record. `ProviderResponse` frozen dataclass with text, model, token counts, latency, and `raw` SDK dump. `LLMProviderError` is the single funnel error.
- `backend/app/llm/anthropic_provider.py` — wraps `anthropic.Anthropic`. Passes `system` as a top-level parameter; `user` content goes in `messages=[{role:user,...}]`. Coerces `response.content[0].text`, `response.usage.input_tokens`/`output_tokens`. Translates `anthropic.APIError` → `LLMProviderError`. Refuses empty / non-text first content block. Empty API key refused at construction.
- `backend/app/llm/mistral_provider.py` — wraps `mistralai.client.Mistral`. Places the system message as the first list entry (Mistrals SDK convention); user message second. Requests native JSON mode via `response_format={"type":"json_object"}` when `response_format="json"`. Translates `mistralai.client.errors.SDKError` → `LLMProviderError`. Refuses empty choices / empty / non-string content. Empty API key refused at construction.
- `backend/app/llm/factory.py` — `get_provider(settings, vendor)` keyed cache (module-level dict, not lru_cache, because Settings is unhashable). Constructs a fresh `APILogger` per Settings instance; passes the settings pricing table through to the provider. `clear_provider_cache()` exposed for tests.
- `backend/app/agents/__init__.py` — re-exports the Validator types.
- `backend/app/agents/validator_models.py` — `RetrievedChunk` (chunk_id, section, content, similarity 0..1), `CitedChunk` (chunk_id, section), `ValidatorVerdict` (covered, confidence 0..1, reasoning, policy_basis, cited_chunks 1..3), `ValidatorResult` (claim_id, correlation_id, verdict, retrieved_chunks, model, latency_ms).
- `backend/app/agents/validator.py` — `Validator` class with collaborator injection (provider, prompt_loader, embedder, connection_factory, settings). `evaluate(claim_id, correlation_id)` orchestrates: open connection → load narrative → embed → retrieve top-K via cosine distance (with `%s::vector` cast on the parameter to satisfy pgvector) → format chunks for prompt → call provider with JSON mode → parse verdict → cross-check cited chunk IDs against retrieved set → write audit log entry → return `ValidatorResult`. Audit log written on every exit path including provider failures. Embedding model loaded lazily via module-level `lru_cache(maxsize=1)`; tests pass a stub embedder so the SentenceTransformer cold-load is paid only by the gated e2e test.
- `backend/tests/conftest.py` — extended with `prompt_loader` (cache-clearing), `stub_embedder` (deterministic 384-dim hash-based), `mock_provider` (capturing `LLMProvider` stub), `null_api_logger` (discarding sink), plus the `MockProvider` and `MockProviderCall` dataclasses.
- `backend/tests/test_settings_phase2.py` — 13 tests covering the new sub-models and field bounds.
- `backend/tests/test_prompt_loader.py` — 11 tests covering the happy path against the real prompt files plus every guard in `_load` and `_read_prompt_file` against per-test tmp_path trees.
- `backend/tests/test_api_logger.py` — 13 tests covering canonical-JSON emission, disabled no-op, error-path record shape, redactor application, excerpt truncation, file sink, pricing calculation including missing-rate-returns-None and negative-rate-rejection, zero-budget guard.
- `backend/tests/test_llm_provider_anthropic.py` — 5 tests via `monkeypatch.setattr` on the SDK client: empty-key refusal, request shape (system top-level + user in messages list), `anthropic.APIError` → `LLMProviderError`, empty-system-prompt rejection, empty-content-block rejection.
- `backend/tests/test_llm_provider_mistral.py` — 5 tests: empty-key refusal, request shape (system first message, JSON-mode flag, timeout_ms conversion), `SDKError` → `LLMProviderError`, empty-content rejection, no-choices rejection.
- `backend/tests/test_validator.py` — 9 unit tests using the real `clean_db` fixture (so SQL + audit chain are real) and the mocked provider/embedder: happy path with assertions on prompt shape and audit payload, claim-not-found, empty-narrative, no-chunks-indexed, embedder-wrong-dimension, non-JSON response, schema-failing JSON, cited-chunk-not-in-retrieved-set (anti-hallucination), provider-raises (audit row written before exception propagates). Plus 1 gated `test_validator_real_call` (skipped unless `RUN_LLM_E2E_TESTS=1` and `MISTRAL_API_KEY` are set).
- `backend/tests/test_validator_prompts.py` — 3 golden-shape tests for the externalised prompts.
- `CLAUDE.md` — Current Status updated to "Phase 2 complete; Phase 3 next".
- `docs/prompts/03-phase-2-llm-gateway-and-validator-plan.md` — saved before approval; approval footer appended at 2026-05-11T11:18:07Z.
- `docs/prompts/03-phase-2-llm-gateway-and-validator-report.md` — written after execution.

**Tests:** 124 passing, 2 skipped (the Phase-1 `RUN_EMBEDDING_TESTS=1` indexing test and the Phase-2 `RUN_LLM_E2E_TESTS=1` Validator real-call test), 0 failing.

- Backend (pytest): 122 passing, 2 skipped. Phase 2 adds **59 new tests + 1 new conditional skip**: settings (13), prompt_loader (11), api_logger (13), anthropic_provider (5), mistral_provider (5), validator unit + integration (9), validator prompts (3); the conditional skip is the gated Mistral e2e.
- Gated e2e test was executed once locally against the live Mistral API (7.35s including the round trip); the call returned a typed `ValidatorVerdict` with `covered=true`, confidence > 0.0, and a citation that survived the anti-hallucination cross-check.
- Frontend (vitest): 2 passing — unchanged.
- All `uv run ruff check .`, `uv run mypy backend` clean (53 source files).

**Issues discovered:**

- **pgvector `<=>` operator requires a `vector`-typed parameter.** Initial validator query `WHERE embedding <=> %s` failed with `operator does not exist: vector <=> double precision[]` because psycopg binds the parameter as `double precision[]`, not `vector`. Fixed by casting at the SQL level: `embedding <=> %s::vector` in both the `SELECT` similarity expression and the `ORDER BY` clause. Documented inline.
- **Mistral SDK 2.x lives at `mistralai.client.Mistral`, not `mistralai.Mistral`.** The plan referenced `mistralai>=1.5`; the resolved version is 2.4.5 and the top-level `mistralai` package re-exports nothing. The provider imports from `mistralai.client` and from `mistralai.client.errors`. Documented in the provider module header.
- **Anthropic 0.100.0 `APIError` requires a real `httpx.Request`.** Tests that raise `anthropic.APIError(message=..., request=SimpleNamespace(...))` fail mypy with `Argument "request" has incompatible type "SimpleNamespace"; expected "Request"`. Fixed the test by constructing a real `httpx.Request` instance.
- **Mistral SDK 2.x `SDKError` constructor takes `raw_response: httpx.Response`, not `status_code/body/headers`.** Updated the test accordingly.
- **Lint required import-block organisation.** Two ruff `I001` errors auto-fixed.
- **mypy refused `lru_cache`-decorated `SentenceTransformer` return.** The third-party library does not ship `py.typed`. Resolved by typing `_load_embedding_model` as returning `Any` with a docstring note; callers still receive the real instance.

**Next:** Phase 3 — Remaining agents (Doc-Parser, Adjuster, Guardrail).

---

### 2026-05-11 — Phase 3: Remaining agents (Doc-Parser, Adjuster, Guardrail)

**Phase / Prompt:** Phase 3 — [`docs/prompts/04-phase-3-remaining-agents.md`](prompts/04-phase-3-remaining-agents.md)

**Plan (approved):** [`docs/prompts/04-phase-3-remaining-agents-plan.md`](prompts/04-phase-3-remaining-agents-plan.md) (approved 2026-05-11T13:34:43Z)

**Plan iterations:** 0 rejected.

**Report:** [`docs/prompts/04-phase-3-remaining-agents-report.md`](prompts/04-phase-3-remaining-agents-report.md)

**Prompt summary:** Build the three remaining agents on top of the Phase 2 plumbing — Doc-Parser (Claude Haiku, structured field extraction from FNOL narratives), Adjuster (Mistral Large, market-data lookup + within-range LLM pick + range-enforcement guard), Guardrail (Claude Haiku, deterministic regex floor for PII / hallucinated-citation / bias plus an LLM-side semantic check, fail-closed combine). Each agent is independent (no shared base class), each uses externalised prompts via `PromptLoader`, each writes a full audit-log entry. Plus the preamble fix-up (`pyproject.toml` version `0.2.0 → 0.3.0`).

**What changed:**

- `pyproject.toml` — version bumped `0.2.0 → 0.3.0`.
- `backend/settings.py` — `LLMSettings` extended with six per-call defaults (`doc_parser_max_tokens`/`temperature`, `adjuster_max_tokens`/`temperature`, `guardrail_max_tokens`/`temperature`). New `AdjusterSettings` sub-model with `market_data_path`, threaded into `Settings`.
- `backend/settings.yaml.template` — matching `llm.*` block extensions and a new `adjuster:` block.
- `backend/data/market_data.yaml` — new static lookup table (six claim_types × three severities = 18 cells). Severity-bands and ranges sized so the locked demo amounts ($85k water_damage, $850k fire, $1.4M storm_complex) land comfortably inside their cells. Schema version field for future-proofing.
- `backend/data/market_data.py` — new loader module. `MarketRange` Pydantic model, `MarketDataTable.lookup(claim_type, reported_amount) -> MarketRange` combining sanitise/validate/abort/execute with severity derivation. Module-level path-keyed cache; `clear_market_data_cache()` for tests.
- `backend/app/agents/_shared.py` — new module exposing `extract_json_block`, `excerpt`, `clamp_unit`, `new_correlation_id`. Replaces the per-agent copies the Validator carried; the four agents now import the same helpers.
- `backend/app/agents/validator.py` — refactored to import from `_shared.py`. No interface change; the local helpers were removed and replaced with aliased imports so call sites stay identical. The `_extract_json_block` wrapper delegates to the shared helper with the Validator's agent label.
- `backend/app/agents/doc_parser_models.py` — `DocParserOutput` (loss_date, jurisdiction, claim_type, claimed_amount, claimant_identifier, narrative_summary) and `DocParserResult` (wraps output + claim_id, correlation_id, model, latency_ms). Field bounds enforce schema at the Pydantic boundary.
- `backend/app/agents/doc_parser.py` — `DocParser` class with constructor injection. `evaluate(claim_id, correlation_id)` orchestrates: load narrative from DB → call Haiku via Gateway → parse strict JSON → audit. Fail-fast on malformed JSON / bad date / non-positive amount / oversized summary; the audit log captures the failure path.
- `backend/app/prompts/system/doc_parser.md` and `backend/app/prompts/user/doc_parser_template.md` — externalised prompts. System prompt locks the persona, the JSON schema, the controlled-vocabulary list for `claim_type`, and the no-prose-no-fencing rule. User template has a single `{claim_narrative}` placeholder.
- `backend/app/agents/adjuster_models.py` — `AdjusterOutput` (recommended_settlement, confidence, reasoning) and `AdjusterResult` (wraps output + market_range + run metadata). `AdjusterResult` carries a `model_validator(mode="after")` that re-asserts the within-range invariant, so direct construction (e.g. from an audit-log replay) cannot break the contract.
- `backend/app/agents/adjuster.py` — `Adjuster` class. `evaluate(claim_id, correlation_id, parsed_claim, validator_verdict)` orchestrates: lookup `(claim_type, severity)` in `MarketDataTable` → call Mistral via Gateway with JSON-mode → parse and **re-validate** the value is in `[floor, ceiling]` (out-of-bounds raises `ValueError`, never silently clamps) → audit. The reasoning prompt is constrained not to cite policy.
- `backend/app/prompts/system/adjuster.md` and `backend/app/prompts/user/adjuster_template.md` — externalised prompts. System prompt names the role, the within-range constraint in strong language ("MUST be between floor and ceiling inclusive"), the no-policy-citation rule, and the reasoning style.
- `backend/app/agents/guardrail_models.py` — `GuardrailFlagKind` Literal (`pii | bias | hallucinated_citation`), `GuardrailFlagSource` Literal (`rule | llm`), `GuardrailFlag` (kind, detail, source), `GuardrailOutput` (passed, flags, summary), `GuardrailResult` wrapper. `GuardrailOutput` carries a `model_validator` enforcing fail-closed (`flags non-empty ⇒ passed=False` and `not flags ⇒ passed=True`).
- `backend/app/agents/guardrail_rules.py` — `GuardrailRuleEngine` deterministic detector. PII patterns (SSN, email, US phone, credit-card-like — four explicit regexes). Citation-candidate regex with chunk-content allow-set check (substring containment). Protected-characteristic terms matched with word-boundary regex (catches the `age`-inside-`damage` foot-gun).
- `backend/app/agents/guardrail.py` — `Guardrail` class. `evaluate(claim_id, correlation_id, adjuster_result, retrieved_chunks)` orchestrates: run rule engine → call Haiku via Gateway with the rule findings inlined into the prompt (so the LLM does not duplicate them) → parse LLM flags → combine and decide fail-closed → audit.
- `backend/app/prompts/system/guardrail.md` and `backend/app/prompts/user/guardrail_template.md` — externalised prompts. System prompt enumerates the three check kinds, locks the JSON schema (no `passed` field — the agent computes it), instructs the LLM not to duplicate the rule-engine findings.
- `backend/app/agents/__init__.py` — extended exports cover `DocParser`, `DocParserOutput`, `DocParserResult`, `Adjuster`, `AdjusterOutput`, `AdjusterResult`, `Guardrail`, `GuardrailRuleEngine`, `GuardrailOutput`, `GuardrailResult`, `GuardrailFlag`, `GuardrailFlagKind`, `GuardrailFlagSource`.
- `backend/tests/test_market_data.py` — 14 tests: real YAML load, lookup for each demo amount, severity boundaries inclusive on upper, case-insensitive claim_type input, unknown claim_type, non-positive amount, empty claim_type, missing file, malformed YAML, unsupported schema version, missing severity, ceiling-below-floor, `MarketRange` negative bounds, `MarketRange.contains` inclusive on both ends.
- `backend/tests/test_doc_parser.py` — 11 tests (10 unit + 1 gated): happy path, claim-not-found, empty narrative, non-JSON response with audit, schema-failing JSON (negative amount), bad ISO date, oversized summary, provider-raises with audit, audit narrative truncation, plus 1 gated real-call test.
- `backend/tests/test_doc_parser_prompts.py` — 2 golden-shape tests.
- `backend/tests/test_adjuster.py` — 10 tests (9 unit + 1 gated): happy path (in-range), out-of-range above ceiling, out-of-range below floor, `AdjusterResult` direct construction re-validation, unknown claim_type lookup, non-JSON response, schema-failing JSON, provider-raises with audit, fire/severe range threading, plus 1 gated real-call test.
- `backend/tests/test_adjuster_prompts.py` — 2 golden-shape tests.
- `backend/tests/test_guardrail.py` — 16 collected (parameterised PII test expands to four cases; 12 base test functions): clean reasoning passes, PII patterns (SSN/email/phone/credit_card_like — four parameterised cases), hallucinated citation fires, legitimate citation does not flag, protected-characteristic term flags, LLM flags merge with rule flags, non-JSON response raises, missing `flags` key, `flags` not a list, empty retrieved chunks (rule engine), fail-closed model validator, provider-raises with audit, plus 1 gated real-call test.
- `backend/tests/test_guardrail_prompts.py` — 2 golden-shape tests.
- `CLAUDE.md` — Current Status updated to "Phase 3 complete; Phase 4 next".
- `docs/prompts/04-phase-3-remaining-agents-plan.md` — saved before approval; approval footer appended at 2026-05-11T13:34:43Z.
- `docs/prompts/04-phase-3-remaining-agents-report.md` — written after execution.

**Tests:** 178 passing, 5 skipped (the Phase-1 `RUN_EMBEDDING_TESTS=1` indexing test, plus four `RUN_LLM_E2E_TESTS=1` gated tests — Phase 2's Validator real-call plus the three new Phase 3 real-call tests for Doc-Parser, Adjuster, Guardrail), 0 failing.

- Backend (pytest): 178 passing, 5 skipped. Phase 3 adds **56 passing new tests + 3 new conditional skips**: market_data (14), doc_parser unit (10), doc_parser prompts (2), adjuster unit (9), adjuster prompts (2), guardrail unit+rules (15 effective, with one parameterised PII test expanding to 4 cases), guardrail prompts (2).
- Frontend (vitest): 2 passing — unchanged.
- All `uv run ruff check .`, `uv run mypy backend` clean (69 source files).

**Issues discovered:**

- **Bias substring match fired on the substring "age" inside "damage".** The first cut of `GuardrailRuleEngine._bias_flags` used plain substring containment against `{"race", "ethnicity", ..., "age"}`. The first test run failed `test_clean_reasoning_passes` because the test's "damage scope supports the value" reasoning contains "age" as a substring of "damage". Fixed by switching the protected-characteristic list from a `frozenset[str]` to a tuple of `(name, compiled_word_boundary_regex)` pairs, matched via `pattern.search(text)`. Word boundaries also cover the equivalent "manager" / "stage" / "image" false-positives without listing them. Documented inline.
- **mypy `unused-ignore` on the market-data loader.** The first cut of `_parse_claim_type_entry` had `# type: ignore[index]` comments after `bands[severity] = _SeverityBand(...)` and `ranges[severity] = {...}` lines. mypy didn't need them (the loop variable's narrowed Literal type satisfies the dict indexer). Removed both comments; static checks clean.
- **Ruff `I001` import-block formatting on every new module.** Auto-fixed by `uv run ruff check --fix .`.
- **Ruff `SIM110` on `_citation_is_in_allow_set`.** Replaced the `for / return True / return False` loop with `return any(name in entry for entry in allow_set)`.
- **Anonymisation review.** `grep -i 'aspen\|axa\|chubb\|swiss re\|munich re' .` against the working tree returned no matches; new fixtures and prompts use generic claimant names.

**Next:** Phase 4 — Pipeline orchestrator.

---

## Phase 4 — Pipeline Orchestrator

**Date:** 2026-06-14

**Phase / Prompt:** Phase 4 — [`docs/prompts/05-phase-4-pipeline-orchestrator.md`](prompts/05-phase-4-pipeline-orchestrator.md)
**Plan (approved):** [`docs/prompts/05-phase-4-pipeline-orchestrator-plan.md`](prompts/05-phase-4-pipeline-orchestrator-plan.md) — approved 2026-06-14T14:00:04Z
**Plan iterations:** 0 rejected revisions (approved first pass, with one amendment applied at the gate: `" and "` dropped from `cross_jurisdictional_markers`).
**Report:** [`docs/prompts/05-phase-4-pipeline-orchestrator-report.md`](prompts/05-phase-4-pipeline-orchestrator-report.md)

**Prompt summary.** Wire the four Phase 2/3 agents into a single end-to-end pipeline under one correlation_id; add a typed escalation policy engine driven by `policy.yaml` (OR semantics, hard + threshold rules); expose a synchronous trigger endpoint and an SSE progress-stream endpoint; verify the three locked demo scenarios; bump the version to 0.4.0.

**What changed:**

- `backend/app/escalation/policy.yaml` — new. The single authoritative rule set: version, watchlists, `cross_jurisdictional_markers` (`/`, `multi-jurisdiction`, `cross-border` — `" and "` deliberately excluded), four hard rules, three threshold rules.
- `backend/app/escalation/models.py` — new. `PipelineState`, `FiredRule`, `EscalationDecision`, `RuleType`. Placed in the escalation package so the orchestrator depends on it one-directionally (no circular import).
- `backend/app/escalation/policy.py` — new. `EscalationPolicy.load_from_yaml` (all I/O + schema validation at load; Literal-typed `PolicyDocument` rejects unknown rule names / fields / comparators) and `evaluate(state) -> EscalationDecision` (pure, OR semantics, fail-closed on any per-rule error). Exact `Decimal` comparisons throughout.
- `backend/app/escalation/__init__.py` — exports the engine and the shared types.
- `backend/app/orchestrator/models.py` — new. `PipelineResult`, `PipelineStatus`, `FailingAgent`, the six-member `PipelineEvent` union, `EventEmitter`. Re-exports the escalation types for one import surface.
- `backend/app/orchestrator/event_bus.py` — new. `PipelineEventBus`: one `asyncio.Queue` per correlation_id, buffered late-subscriber delivery, terminal-driven teardown after a grace period, thread-safe `publish_threadsafe`.
- `backend/app/orchestrator/pipeline.py` — new. `PipelineOrchestrator` wiring Doc-Parser → Validator → Adjuster → Guardrail → Escalation → Outcome. `run(claim_id, *, correlation_id=None, emit=None)` reads as named helper calls; the abort matrix (doc-parser/validator/adjuster throw → `aborted`; guardrail throw → `awaiting_human` fail-closed) is locked. Agent collaborators typed as Protocols. Writes three pipeline-level audit entries under `agent="orchestrator"`.
- `backend/app/orchestrator/__init__.py` — new. Public surface exports.
- `backend/app/api/pipeline.py` — new. `POST /api/pipeline/run/{claim_id}` (synchronous, optional `correlation_id`, blocking orchestrator offloaded via `run_in_threadpool`, thread→loop emit bridge) and `GET /api/pipeline/stream/{correlation_id}` (SSE via `EventSourceResponse`). Pre-flight unknown-claim → 404; malformed UUID → 422; pipeline outcomes (settled/awaiting_human/aborted) → 200.
- `backend/app/api/__init__.py` — mounts the pipeline router under `/api`.
- `backend/app/main.py` — added a `lifespan` that loads the policy (fail-fast) and builds the event bus at startup; the orchestrator is built lazily on first request (avoids the embedder cold-load on every startup). `create_app` stashes settings on `app.state`.
- `backend/settings.py` — new `PipelineSettings` (`event_grace_period_s`, `event_queue_maxsize`) with named-constant defaults; threaded into `Settings` as `pipeline`. `EscalationSettings` docstring notes its numeric fields are superseded by `policy.yaml`.
- `backend/settings.yaml.template` — new `pipeline:` block; escalation comment updated.
- `pyproject.toml` — version `0.3.0 → 0.4.0`; added `sse-starlette>=2.1`; added `[tool.ruff.lint.flake8-bugbear] extend-immutable-calls = ["fastapi.Depends"]` so B008 does not flag the FastAPI DI pattern.
- `uv.lock` — regenerated (`sse-starlette` 3.4.4 added).
- `backend/tests/test_escalation_policy.py` — new, 20 tests.
- `backend/tests/test_pipeline_event_bus.py` — new, 8 tests.
- `backend/tests/test_pipeline_orchestrator.py` — new, 10 tests.
- `backend/tests/test_api_pipeline.py` — new, 6 tests.
- `backend/tests/test_pipeline_scenarios.py` — new, 3 integration + 1 gated.
- `CLAUDE.md` — Current Status updated to "Phase 4 complete; Phase 5 next".

**Tests:** 225 backend passing, 6 skipped (the Phase-1 embedding test + five `RUN_LLM_E2E_TESTS=1` gated tests, now including the Phase 4 pipeline real-call). Frontend 2 passing. Repository total **227 passing, 6 skipped, 0 failing**. Phase 4 adds **47 passing new tests + 1 gated**:

| Area | Tests |
|---|---|
| Escalation policy engine | 20 |
| Pipeline event bus | 8 |
| Pipeline orchestrator | 10 |
| Pipeline API | 6 |
| Integration scenarios | 3 (+1 gated) |

`uv run ruff check .` clean; `uv run mypy backend` clean (81 source files).

**Issues discovered:**

- **`cross_jurisdictional` has no native data signal.** Each claim carries a single `jurisdiction` string. Resolved by configured substring markers in `policy.yaml`; the architect dropped `" and "` at the approval gate (it false-positives on "Trinidad and Tobago" etc.). A regression test pins this.
- **Two sources of truth for the thresholds.** `EscalationSettings` (Phase 1) already held the numbers; `policy.yaml` is now authoritative and the settings fields are documented as superseded with identical values.
- **Eager orchestrator construction would cold-load the embedder on every startup.** Resolved by lazy first-request construction; the lifespan loads only the cheap policy + event bus.
- **B008 on FastAPI `Depends` defaults.** Resolved via ruff `extend-immutable-calls` rather than per-line `# noqa`.
- **Circular import risk** (orchestrator ↔ escalation). Resolved by placing the shared types in `escalation/models.py` and re-exporting from the orchestrator.
- **Anonymisation review.** `grep -i` for client/competitor names against the new files returned no matches.

**Next:** Phase 5 — Decoupling and replay.

---

## Phase 5 — Decoupling and Replay

**Date:** 2026-06-14

**Phase / Prompt:** Phase 5 — [`docs/prompts/06-phase-5-decoupling-and-replay.md`](prompts/06-phase-5-decoupling-and-replay.md)
**Plan (approved):** [`docs/prompts/06-phase-5-decoupling-and-replay-plan.md`](prompts/06-phase-5-decoupling-and-replay-plan.md) — approved 2026-06-14T16:14:04Z
**Plan iterations:** 0 rejected revisions (approved first pass, with two amendments applied at the gate: D1 → option (a) full Adjuster reasoning in audit; D6 → Validator audit reports the actual provider/model).
**Report:** [`docs/prompts/06-phase-5-decoupling-and-replay-report.md`](prompts/06-phase-5-decoupling-and-replay-report.md)

**Prompt summary.** Decouple submission from processing (`POST /api/claims` before any agent fires); write the claim-status lifecycle as the pipeline runs; add a configured replay variant; reconstruct any past run from the audit_log; expose runs/comparison APIs; build a functional (unpolished) frontend; bump the version to 0.5.0.

**What changed:**

- `backend/app/agents/adjuster.py` — audit payload gains full `reasoning` alongside `reasoning_excerpt` (amendment 1: the audit log is fully sufficient to reconstruct any past decision).
- `backend/app/agents/validator.py` — audit `llm_call.provider` now reports `self._provider.vendor` (amendment 2: a provider-swap variant is recorded truthfully, supporting the DORA Article 28 substitutability story); added an additive `user_template_name` constructor param.
- `backend/app/prompts/user/validator_strict.md` — new strict user template for `v2_strict_validator`.
- `backend/app/claims/{models,repository,__init__}.py` — new. `ClaimStatus`/`ClaimType`/`ScenarioTag`, `ClaimSubmission`, `ClaimRecord`; `ClaimsRepository` (insert/get/list/update_status), connection-scoped.
- `backend/app/runs/{models,repository,__init__}.py` — new. `RunSummary`/`RunComparison`/`DiffSummary`; `RunsRepository` reconstructs `PipelineResult` purely from the audit_log (`get_run`, `list_runs_for_claim`, `is_run_active`, `compare`, `compute_diff`).
- `backend/app/orchestrator/variants.yaml` + `variant_registry.py` + `variant_factory.py` — new. The variant registry (Literal-validated), `VariantSpec`, pure `resolve_validator_config`, and `build_variant_orchestrator`.
- `backend/app/orchestrator/pipeline.py` — `run(...)` gains `variant` (recorded in `pipeline_started` audit + SSE); injected `status_writer` (default DB writer); status writes at each agent completion and finalisation, non-fatal on failure.
- `backend/app/orchestrator/models.py` — `PipelineStartedEvent` gains additive `variant` field (default `"default"`).
- `backend/app/api/claims.py` + `runs.py` — new routers. `backend/app/api/pipeline.py` — `replay` endpoint, `run` gains `?variant=` and the active-run guard, orchestrator construction routed through an overridable factory.
- `backend/app/api/__init__.py`, `backend/app/main.py` — mount the new routers; lifespan loads the variant registry.
- `backend/settings.py` + `settings.yaml.template` — `PipelineSettings.variants_path`.
- `pyproject.toml` — version `0.4.0 → 0.5.0`.
- `frontend/src/` — new `api/{types,client}.ts`, `copy/tooltips.ts`, `fixtures/demoClaims.ts`, `hooks/{useClaims,useRunStream}.ts`, `components/{Tooltip,ClaimForm,ClaimList,ProgressStrip,CompareView}.tsx`, and a rewritten `App.tsx` (view toggle). No new frontend dependency (plain fetch + EventSource).
- `CLAUDE.md` — Current Status updated to "Phase 5 complete; Phase 6 next".

**Tests:** 277 backend passing, 6 skipped; 13 frontend passing. Repository total **290 passing, 6 skipped, 0 failing**. Phase 5 adds **52 backend + 11 frontend** new tests:

| Area | Tests |
|---|---|
| ClaimsRepository + submission | 13 |
| VariantRegistry + factory | 11 |
| RunsRepository reconstruction | 11 |
| Claims/runs/replay API | 12 |
| Orchestrator status + variant (added) | 4 |
| Integration (submit→run→replay→compare) | 1 |
| Frontend (Vitest) | 13 total (+11) |

`uv run ruff check .` clean; `uv run mypy backend` clean (95 source files); frontend `tsc -b --noEmit` and `eslint .` clean.

**Issues discovered:**

- **The prompt's frontend-dependency claim was wrong.** TanStack Query is not installed; Phase 5 uses plain `fetch` + hooks (no new dep), with TanStack Query deferred to Phase 6.
- **Stub agents don't write agent-step audit entries**, which runs reconstruction reads — so the runs and integration tests use *real* agents with mock providers.
- **ESLint's `react-hooks/set-state-in-effect`** flagged synchronous `setState` in the data hooks; resolved by moving every `setState` into the subscription / promise callbacks.
- **Omitted `narrative` from `ClaimRecord`** caught immediately by `extra="forbid"` at the first repository test.
- **Anonymisation review.** `grep -i` for client/competitor names across the new backend and frontend files returned no matches.

**Next:** Phase 6 — Frontend polish.

---

## Phase 6 — Frontend Polish (+ supporting backend endpoints)

**Date:** 2026-06-14

**Phase / Prompt:** Phase 6 — [`docs/prompts/07-phase-6-frontend-polish.md`](prompts/07-phase-6-frontend-polish.md)
**Plan (approved):** [`docs/prompts/07-phase-6-frontend-polish-plan.md`](prompts/07-phase-6-frontend-polish-plan.md) — approved 2026-06-14T21:16:53Z
**Plan iterations:** 0 rejected revisions (approved as written, with two report-only notes: make the chain-verify UI copy explicit it verifies the whole ledger; call out that the human panel assembles evidence from `/api/audit?correlation_id=`).
**Report:** [`docs/prompts/07-phase-6-frontend-polish-report.md`](prompts/07-phase-6-frontend-polish-report.md)

**Prompt summary.** Polish the functional Phase 5 UI into a routed React SPA with a design system, live pipeline visualisation, an audit viewer with chain verification, a human-review panel, and an agent test bench — plus the backend endpoints and the schema migration those surfaces require; bump to 0.6.0.

**What changed:**

- `backend/db/migrations/versions/0002_audit_human_agent.py` — new. Extends `audit_log` agent CHECK with `'human'` and `claims` status CHECK with `'aborted'` (forward-only; downgrade hazard documented).
- `backend/app/audit/event.py` — `AgentName` Literal gains `'human'`. `backend/app/claims/models.py` — `ClaimStatus` gains `'aborted'`.
- `backend/app/prompts/loader.py` — additive `raw(kind, name)` (unformatted prompt source).
- `backend/app/agents/_shared.py` — `ProbeMetadata` + `probe_metadata`.
- `backend/app/agents/{doc_parser,validator,adjuster,guardrail}.py` — additive non-audit `probe` methods (`parse`/`assess`/`estimate`/`check`); `evaluate` unchanged.
- `backend/app/api/audit.py`, `human.py`, `agents_test.py` — new routers (audit list + whole-ledger verify; human decision; 4 agent-test endpoints + prompt-source endpoint). `api/__init__.py` mounts them.
- `pyproject.toml` — version `0.5.0 → 0.6.0`.
- Backend tests: `test_migration_0002.py` (4), `test_prompt_loader.py` (+5), `test_agent_probe.py` (4), `test_audit_api.py` (5), `test_human_decision_api.py` (7), `test_agents_test_api.py` (10, 1 gated).
- `frontend/package.json` — added `@tanstack/react-query`, `react-router-dom`. `main.tsx` — QueryClient + BrowserRouter. `App.tsx` — router shell, six routes.
- `frontend/src/styles/tokens.ts` + `components/ui.tsx` (design system); `pages/` (Claims, ClaimDetail, RunDetail, Compare, Audit, Agents); `components/` (AgentCard, HumanReviewPanel, AgentTestPanel); `hooks/queries.ts` + rewired `useRunStream.ts`; `api/{client,types}.ts` extended; `test/utils.tsx`.
- Removed superseded Phase 5 components (ClaimList, ProgressStrip, CompareView) and their tests.
- `CLAUDE.md` — Current Status updated to "Phase 6 complete; Phase 7 next".

**Tests:** 311 backend passing, 7 skipped; 22 frontend passing. Repository total **333 passing, 7 skipped, 0 failing**. Phase 6 adds **34 backend** + **~18 frontend** new tests (Migration 4, PromptLoader.raw 5, Agent probe 4, Audit API 5, Human decision 7, Agent test API 9+1 gated; frontend 22 total). `ruff` clean; `mypy backend` clean (104 files); frontend `tsc` + `eslint` clean.

**Issues discovered:**

- **`aborted` was not a valid claim status.** The prompt assumed human-rejection → `aborted` would work, but the `claims.status` CHECK had only the seven lifecycle values. Migration 0002 also extends `claims.status` with `aborted`; `ClaimStatus` gains it.
- **Chain verification is whole-ledger, not per-run** — the verify endpoint runs the full-ledger verifier; the UI copy says so (approval note 1).
- **The agent test bench needed a no-audit path** — resolved by additive `probe` methods (existing agent tests stay green).
- **Anonymisation review.** No client/competitor names in the new files.

**Next:** Phase 7 — Demo polish and documentation.

---

## Phase 7 — Demo Polish and Documentation

**Date:** 2026-06-15

**Phase / Prompt:** Phase 7 — [`docs/prompts/08-phase-7-demo-polish-and-documentation.md`](prompts/08-phase-7-demo-polish-and-documentation.md)
**Plan (approved):** [`docs/prompts/08-phase-7-demo-polish-and-documentation-plan.md`](prompts/08-phase-7-demo-polish-and-documentation-plan.md) — approved 2026-06-15T10:30:53Z
**Plan iterations:** 0 rejected revisions (approved as written; architect performs a one-time manual grep of the real client name before push, with the candidate-list test as the standing guard).
**Report:** [`docs/prompts/08-phase-7-demo-polish-and-documentation-report.md`](prompts/08-phase-7-demo-polish-and-documentation-report.md)

**Prompt summary.** Expand the README to its final demo-ready form; ship the change-governance, DORA register, design-decisions, walkthrough, verification docs and the Azure pipeline reference; close the scenario-3 live-reproducibility gap with a deterministic Adjuster demo fixture; land the audit-payload addendum in CLAUDE.md; run a final anonymisation pass; bump to 0.7.0.

**What changed:**

- `backend/data/demo_fixtures/guardrail_adjuster.json` — new. Deterministic Adjuster output with a planted "Endorsement Coastal Surge Rider" the policy lacks.
- `backend/app/agents/adjuster.py` — one fixture branch in `evaluate` keyed on the claim's `scenario_tag` (`_load_demo_fixture` / `_read_scenario_tag` / `_load_fixture_output`, fail-closed), additive `demo_fixture: bool` in the audit payload with a truthful `llm_call` block.
- `backend/data/seed_claims.py` — comment noting the `guardrail_escalation` tag drives the fixture (no schema change).
- `backend/tests/test_demo_fixture.py` — new (5): fixture schema; loader fail-closed guards (missing/non-JSON/schema); end-to-end deterministic guardrail escalation asserting the Adjuster LLM is never called and the audit records `demo_fixture: true`.
- `backend/tests/test_anonymisation.py` — new (10): parameterised grep over shipping artefacts for candidate client-name patterns; expected zero matches.
- `CLAUDE.md` — "Locked interface extensions since Phase 4" subsection; Current Status → "Phase 7 complete; clone-and-run verification next".
- `README.md` — expanded to the locked nine-section structure (elevator pitch, headline diagram inline, what-this-demonstrates, one-command setup, live demo + three scenarios, four diagrams in `<details>`, design decisions, production architecture + dev→prod table, reproducible build, governance/DORA links).
- `docs/change-governance.md`, `docs/dora-third-party-register.md`, `docs/design-decisions.md`, `docs/walkthrough.md`, `docs/verification/phase-7/scenarios.md` — new.
- `infra/azure-devops-pipeline.yml` — new (was an empty `.gitkeep`): build → test → security scan → CAB gate → migration → staging deploy → smoke → production deploy → post-deploy verification, each stage naming the production equivalent.
- `scripts/verify-demo-scenarios.py` — new: stdlib runner that submits + runs the three scenarios against a deployed backend and asserts outcomes.
- `pyproject.toml` — version `0.6.0 → 0.7.0`.

**Tests:** 326 backend passing, 7 skipped; 22 frontend passing. Repository total **348 passing, 7 skipped, 0 failing**. Phase 7 adds **15 backend** tests. **Scenario-3 fixture test:** `test_guardrail_escalation_reproduces_deterministically` — asserts `awaiting_human` + `guardrail_failed`, the Adjuster LLM is never called (`MockProvider.calls == []`), and the audit `demo_fixture: true`. `ruff` clean; `mypy backend` clean (106 files); frontend tsc/eslint/vitest unchanged and green.

**Anonymisation pass:** the parameterised test greps the shipping artefacts (backend + frontend code, README, CLAUDE.md, user-facing `docs/`, `infra/`, `scripts/`, `diagrams/`) for candidate regulated/specialty-insurer identifiers — **zero matches**. The build meta-record (`docs/prompts/`, `docs/build-log.md`) is excluded because it legitimately documents the grep methodology; `backend/app/prompts/` (deliverables) is scanned. The architect performs a one-time manual grep of the real client name before push.

**Verification pass:** scenarios 1 and 2 reproduce live via the real agents; scenario 3 is now deterministic via the demo fixture and verified end-to-end in test. The architect runs `scripts/verify-demo-scenarios.py` against the deployed backend and fills `docs/verification/phase-7/scenarios.md`.

**Issues discovered:**

- **`infra/azure-devops-pipeline.yml` did not exist** (the prompt called it a stub; `infra/` held only `.gitkeep`) — created fresh.
- **The citation regex requires the endorsement name to start with a letter**, so "Endorsement 7" would not match; the fixture uses "Endorsement Coastal Surge Rider" for a deterministic regex catch.
- **`AdjusterOutput` is `extra="forbid"`**, so the fixture's `_comment` key is stripped (JSON-comment convention) before validation by `_load_fixture_output`.

**Next:** Clone-and-run verification.

---

## Phase 8 — Demo Polish Fixes from Rehearsal Discoveries

**Date:** 2026-06-15

**Phase / Prompt:** Phase 8 — [`docs/prompts/09-phase-8-demo-polish-fixes.md`](prompts/09-phase-8-demo-polish-fixes.md)
**Plan (approved):** [`docs/prompts/09-phase-8-demo-polish-fixes-plan.md`](prompts/09-phase-8-demo-polish-fixes-plan.md) — approved 2026-06-15T13:45:28Z
**Plan iterations:** 0 rejected revisions (approved as written; the architect asked that the D3, D6, and D1 reasoning be carried into the report).
**Report:** [`docs/prompts/09-phase-8-demo-polish-fixes-report.md`](prompts/09-phase-8-demo-polish-fixes-report.md)

**Prompt summary.** A focused six-fix pack from the Phase-7 demo rehearsal: (1) restore live pipeline visualisation (the run page must mount and start watching *before* the 27s run completes); (2) handle the in-flight "no run data yet" 404 gracefully; (3) give each AgentCard a "running" state with an expected duration, a description, and an animated progress bar; (4) embed dollar figures in the three demo narratives so Doc-Parser extracts `claimed_amount`; (5) tune the Guardrail prompt so the Adjuster's market vocabulary is not mistaken for a hallucinated policy citation; (6) surface POST failures via an `ErrorBanner`; (7, bonus) enumerate the audit-payload addendum in the README. Bump to 0.8.0.

**What changed:**

- `frontend/src/pages/ClaimsPage.tsx` — **Fix #1 + #6.** `trigger` is now synchronous: it mints a correlation id, `navigate`s to the run page *immediately*, then fires the run/replay POST fire-and-forget. The POST's `.catch` records the failure under a `['runError', cid]` query-cache key. Dropped the per-claim `busy` state (navigate-immediately unmounts the page, so a `setState` on the unmounted component would only warn). Process always enabled; Re-process gated on `REPLAYABLE`.
- `frontend/src/pages/RunDetailPage.tsx` — **Fix #2 + #6.** Tolerates the in-flight 404 (`run.data` absent) by deriving status from the SSE stream; an `awaiting-hint` shows until the first event. Reads the `['runError', cid]` cache key reactively (`useQuery({ enabled: false })`) and renders an `ErrorBanner` for both a failed POST and a `pipeline_aborted` SSE event.
- `frontend/src/components/AgentCard.tsx` — **Fix #3.** New "running" block: per-agent expected duration (`AGENT_EXPECTED_MS`), a description from `agent-descriptions`, and a `role="progressbar"` driven by a `useProgress` hook (a `setInterval` percentage, not a CSS transition — jsdom can observe the JS value, vitest fake timers can advance it).
- `frontend/src/components/ui.tsx` — **Fix #6.** New `ErrorBanner` (`role="alert"`).
- `frontend/src/copy/agent-descriptions.ts` — new. Per-agent "what's happening" copy.
- `backend/data/seed_claims.py` — **Fix #4.** The three demo narratives now state their figures in the text ($85,000 / $850,000 / $1,400,000) so Doc-Parser extracts `claimed_amount` instead of aborting on `0.00`. `reported_amount` Decimals unchanged.
- `backend/app/prompts/system/guardrail.md` — **Fix #5.** Added a paragraph teaching the Guardrail that market-data vocabulary ("market band", "within range", "lookup table") is settlement framing, not a policy citation, and must not be flagged; only absent policy clauses/endorsements/sub-limits count.
- `README.md` — **Fix #7.** The "audit log is the trusted record" design-decision bullet now enumerates the six additive audit-payload extensions, with a note that all are additive and the locked list lives in CLAUDE.md.
- `pyproject.toml` — version `0.7.0 → 0.8.0`.

**Tests:** 330 backend passing, 7 skipped; 30 frontend passing. Phase 8 adds **4 backend** tests (`test_demo_narrative_contains_dollar_figure` ×3 in `test_seed_claims.py`; `test_market_vocabulary_is_not_flagged` in `test_guardrail.py`) and **8 frontend** tests (new `ClaimsPage.test.tsx` ×2, new `RunDetailPage.test.tsx` ×3, `AgentCard` running-state ×3). `ruff` clean; `mypy backend` clean (106 files); frontend tsc/eslint clean.

**Design decisions worth recording (per approval):**

- **D3 — JS-driven progress, not CSS.** A CSS-interpolated width is invisible to jsdom; the `setInterval` percentage is both observable in jsdom and advanceable with vitest fake timers, so "the bar advances over time" is a real assertion rather than a visual hope.
- **D6 — two independent error signals.** A failed *start* (POST rejects) is recorded in the query cache under `['runError', cid]`; a failed *run* (pipeline aborts mid-flight) arrives as a `pipeline_aborted` SSE event. `EventSource.onerror` is deliberately **not** used as an error signal because it also fires on a normal stream close, which would surface spurious banners on every completed run.
- **D1 — drop the `busy` state.** Navigating immediately unmounts `ClaimsPage`, so the old "grey the button while awaiting" state had no component left to live on; keeping it would only produce a setState-on-unmounted warning.

**Issues discovered:** none beyond the rehearsal findings the pack was scoped to fix. Root cause of #1: Phase 6 had collapsed the Phase-5 "open the stream, then trigger" ordering into `await runPipeline(...)` then `navigate(...)`, serialising the whole 27s run before the watching page mounted; the event bus's late-subscriber buffering makes the navigate-first ordering safe.

**Next:** Clone-and-run verification.

---

## Phase 8.2 — Doc-Parser Refactor (Claim Record as Source of Truth)

**Date:** 2026-06-15

**Phase / Prompt:** Phase 8.2 — [`docs/prompts/10-phase-8.2-doc-parser-refactor.md`](prompts/10-phase-8.2-doc-parser-refactor.md)
**Plan (approved):** [`docs/prompts/10-phase-8.2-doc-parser-refactor-plan.md`](prompts/10-phase-8.2-doc-parser-refactor-plan.md) — approved 2026-06-15T17:50:28Z
**Plan iterations:** 0 rejected revisions (approved as written; Q2 resolved to the fixed `"unknown"` sentinel).
**Report:** [`docs/prompts/10-phase-8.2-doc-parser-refactor-report.md`](prompts/10-phase-8.2-doc-parser-refactor-report.md)

**Prompt summary.** A focused architectural refactor of a single agent, prompted by a demo-rehearsal discovery. Haiku reliably *defaults* the structured fields (`loss_date`, `jurisdiction`, `claimant_identifier`, `claimed_amount`) to placeholders that trip Pydantic and abort the pipeline; Phase 8.1's prompt-engineering route didn't move the model. The architectural answer: source the structured fields from the `claims` row (the system-of-record) and call Haiku only for `narrative_summary`. `DocParserOutput`'s shape is unchanged; the audit payload gains one additive top-level field, `"fields_source": "claim_record"`. Bump to 0.8.2.

**What changed:**

- `backend/app/agents/doc_parser.py` — the core refactor. Injects `ClaimsRepository`; `_load_narrative` → `_load_claim_record` (returns the typed `ClaimRecord`, raises on missing claim / empty narrative). `_invoke_llm` now returns a validated summary *string* (no JSON parsing); the JSON machinery (`_parse_output`, `_extract_json_block`, `json` import) is deleted. New module helpers `_validate_summary` (length/content guard), `_output_from_record` (the single column→field mapping site), and `_probe_output` (sentinel structured fields for the test bench). `_build_audit_payload` gains top-level `"fields_source": "claim_record"`.
- `backend/app/prompts/system/doc_parser.md` — replaced: focused "narrative summariser" role, plain-prose ≤500-char output, no JSON. Extraction rules and hedged-dollar examples deleted.
- `backend/app/prompts/user/doc_parser_template.md` — replaced: narrative + "produce the summary" task.
- `frontend/src/components/AgentTestPanel.tsx` — additive optional `note?` prop rendered as muted helper copy.
- `frontend/src/pages/AgentsPage.tsx` — passes the sentinel caveat as the Doc-Parser panel's `note`.
- `pyproject.toml` — version `0.8.1 → 0.8.2`.
- `backend/tests/test_doc_parser.py` — rewritten for the prose-summary model: structured fields asserted against the inserted row; new empty-summary and oversized-summary guard tests; four obsolete JSON-path tests deleted.
- `backend/tests/test_doc_parser_prompts.py` — system-prompt golden test rewritten for the summariser contract.
- `backend/tests/test_prompt_loader.py` — the Phase 8.1 `test_doc_parser_prompt_covers_hedged_dollar_figures` regression (+ `_HEDGED_DOLLAR_EXAMPLES`) removed; it pinned the few-shot extraction block Phase 8.2 abandons.
- `backend/tests/test_agent_probe.py` — Doc-Parser probe asserts sentinel structured fields + real summary.
- `backend/tests/test_pipeline_scenarios.py` — `_doc_json(...)` → `_doc_summary()` (plain text); the three scenarios' inserted rows already carry the matching type/amount.
- `backend/tests/test_runs_repository.py` — `_insert_claim` parametrised by `claim_type`/`amount` so the record drives the run; `_run` gains a `confidence` param; abort test uses an empty summary (an invalid-JSON string is now a *valid* summary); compare test redesigned around the adjuster-confidence floor (a same-claim settlement jump is no longer expressible once the record is authoritative).
- `backend/tests/test_demo_fixture.py` — imports/uses `_doc_summary()`.

**Tests:** 327 backend passing, 7 skipped; 30 frontend passing. Net backend delta vs Phase 8: −3 (4 JSON-path + 6 hedged-dollar tests removed; 2 summary-guard + adjustments added). `ruff` clean; `mypy backend` clean (106 files); frontend tsc/eslint/vitest clean.

**Architectural talking-point added to the report.** Doc-Parser now treats the claim record as the source of truth for structured data; the LLM is used only for `narrative_summary`, the one task that genuinely needs natural-language understanding. The audit payload records this honestly via `"fields_source": "claim_record"`. Stronger narrative than "Doc-Parser extracts everything from the narrative": explicit data flows, the LLM used only where it's reliably good, and an audit trail that explains where each field came from.

**Issues discovered:**

- **An invalid-JSON string is now a *valid* summary.** `test_reconstruct_aborted_run` relied on `doc_text="not valid json at all"` to abort Doc-Parser; with no JSON parsing left, that is a perfectly good summary. Switched the abort trigger to an empty/whitespace response (the summary guard).
- **Same-claim settlement divergence is no longer expressible.** `test_compare_same_claim_reveals_diff` expected an $85k→$850k settlement jump on one claim; once the record is authoritative, the Adjuster range-checks settlement against the record's $85k water-damage band. Redesigned the test to express the variant difference through the adjuster-confidence floor with an in-band settlement change — same feature coverage, compatible with the new data flow.
- **A fifth obsolete extraction test** (`test_prompt_loader.py`'s hedged-dollar regression) surfaced beyond the four flagged in the plan; removed.

**Next:** Clone-and-run verification.

---

## Phase 8.3 — Explainability Panel Fixes

**Date:** 2026-06-16

**Phase / Prompt:** Phase 8.3 — [`docs/prompts/11-phase-8.3-explainability-panel-fixes.md`](prompts/11-phase-8.3-explainability-panel-fixes.md)
**Plan (approved):** [`docs/prompts/11-phase-8.3-explainability-panel-fixes-plan.md`](prompts/11-phase-8.3-explainability-panel-fixes-plan.md) — approved 2026-06-16T11:24:52Z
**Plan iterations:** 0 rejected revisions (approved as written; the frontend data-flow decision — pass `AuditEntry` down as a prop rather than have `AgentCard` call `useAuditEntries`— was confirmed as the right architecture).
**Report:** [`docs/prompts/11-phase-8.3-explainability-panel-fixes-report.md`](prompts/11-phase-8.3-explainability-panel-fixes-report.md)

**Prompt summary.** Three surgical fixes making the explainability surfaces usable end-to-end. (A) the agent expand panel showed the raw prompt *template* with `{placeholder}` tokens; (B) the response panel said "Waiting…" indefinitely on completed runs; (C) the run header truncated the correlation_id and offered no path to the audit view. All three ship in one commit. Bump to 0.8.3.

**What changed:**

- `backend/app/agents/_shared.py` — new `CapturedPrompt(system, user)` frozen dataclass and `attach_prompt(llm_call, prompt)` helper. `attach_prompt` adds `llm_call["prompt"] = {system, user}` only when a prompt was sent, so a missing key truthfully signals "no LLM call".
- `backend/app/agents/{doc_parser,validator,adjuster,guardrail}.py` — each agent's `_invoke_llm` now builds a `CapturedPrompt` before the provider call and returns it as a 5th tuple element (present on every path, including provider-exception). `evaluate` threads it into `_write_audit` → `_build_audit_payload`, which attaches it to the `llm_call` block. Probe paths (`parse`/`assess`/`estimate`/`check`) ignore it. The Adjuster's demo-fixture branch passes `prompt=None`, so the fixture path emits no `prompt` key.
- `backend/app/api/agents_test.py` — unchanged; still serves the raw template for the test bench and the backwards-compatibility fallback.
- `frontend/src/components/AgentCard.tsx` — prop `responsePayload?: unknown` → `auditEntry?: AuditEntry`. New `extractPrompt` / `extractResponseBlock` helpers. **Fix A:** renders the filled `llm_call.prompt` when present; otherwise falls back to the template endpoint (`TemplateFallback`) with a caveat banner. **Fix B:** new `ResponsePanel` with three explicit states — entry present → render response block; entry absent + agent `done` → audit-integrity error; otherwise → "Waiting…".
- `frontend/src/pages/RunDetailPage.tsx` — passes `auditEntry={_entry(step, audit.data)}` (replacing `_payload`). **Fix C1:** full correlation_id with a `CopyButton`. **Fix C2:** "View audit log" `<Link to="/audit?correlation_id=…">`.
- `frontend/src/components/ui.tsx` — new `CopyButton({ value, label? })`: clipboard write + 1500ms "Copied" confirmation (revert timer cleared on unmount via effect).
- `frontend/src/pages/AuditPage.tsx` — **unchanged**; already reads `?correlation_id=` and pre-populates the filter, so the Fix-C2 deep link works as-is.
- `pyproject.toml` — version `0.8.2 → 0.8.3`.
- Tests: 4 new backend per-agent prompt-capture tests (Validator asserts the retrieved chunks are substituted; Adjuster the market range; Doc-Parser the narrative; Guardrail the adjuster reasoning); `test_demo_fixture.py` gains `assert "prompt" not in llm_call`. Frontend: `AgentCard.test.tsx` rewritten to the `auditEntry` prop (filled prompt / template fallback + caveat / response-from-output / waiting / done-but-missing error); `RunDetailPage.test.tsx` gains full-cid, copy-button, and audit-link tests.

**Interface extension (locked, additive):** `llm_call.prompt: { system, user } | (absent)` on all four agents' audit payloads (`doc_extract`, `coverage_check`, `settlement_estimate`, `output_check`). Existing keys unchanged; the audit-log-as-trusted-record property holds. The Adjuster demo-fixture path emits no `prompt` key. Added to CLAUDE.md's "Locked interface extensions since Phase 4".

**Tests:** 331 backend passing, 7 skipped (+4 vs Phase 8.2); 36 frontend passing (+6). `ruff` clean; `mypy backend` clean (106 files); frontend tsc/eslint/vitest clean.

**Fix B diagnostic correction.** The prompt hypothesised the "Waiting…" leak came from the panel testing for SSE-event presence. In this codebase the response already read from the audit log (`RunDetailPage._payload` → `audit.data`); the real defect was that an `undefined` response payload silently merged two distinct missing-entry cases — "entry not written yet" and "entry missing for a completed agent". The new three-state `ResponsePanel` distinguishes them: it gates on audit-entry existence and surfaces the done-but-missing case as an explicit audit-integrity error rather than a misleading "Waiting…". This fixes the reported behaviour regardless of the original (SSE-based) hypothesis.

**Issues discovered:**

- **`userEvent.setup()` installs its own `navigator.clipboard` stub**, shadowing the spy in the copy-button test. Switched that one test to `fireEvent.click` so the component reads the test's spy at click time.

**Next:** Clone-and-run verification.

---

## Phase 8.4 — Audit-write Transaction Fix

**Date:** 2026-06-26

**Phase / Prompt:** Phase 8.4 — [`docs/prompts/12-phase-8.4-audit-write-fix.md`](prompts/12-phase-8.4-audit-write-fix.md)
**Plan (approved):** [`docs/prompts/12-phase-8.4-audit-write-fix-plan.md`](prompts/12-phase-8.4-audit-write-fix-plan.md) — approved with one amendment: the two trailing script `conn.commit()` calls folded into scope as a direct knock-on of the contract change.
**Report:** [`docs/prompts/12-phase-8.4-audit-write-fix-report.md`](prompts/12-phase-8.4-audit-write-fix-report.md)

**Prompt summary.** A production-only silent data-loss bug found during Phase 8.3 rehearsal: re-running a threshold-escalation scenario on deployed `0.8.3`, three of the four agents (`doc_parser`, `validator`, `adjuster`) showed ✓ completed in the UI but their audit-log rows were missing entirely; only `guardrail` and the orchestrator's rows persisted. This breaks the load-bearing property that *"the audit log alone is sufficient to reconstruct and explain any past decision."* All 331 tests passed throughout.

**Root cause.** `backend/db/connection.py` opened connections with `autocommit=False`. Doc-Parser, Validator, and Adjuster each run a SELECT (claim record / pgvector retrieval / demo-fixture lookup) **before** `AuditWriter.append`. Under autocommit-off, that first SELECT opens an implicit transaction, which demotes `AuditWriter`'s `conn.transaction()` to a nested SAVEPOINT. The savepoint releases on `__exit__` but is durable only if the enclosing implicit transaction commits — and `open_connection` closes the connection with no outer commit, so Postgres rolls the implicit transaction (and the audit INSERT) back. Guardrail and the orchestrator survive because they run **no SQL before the audit write**, so their `conn.transaction()` is the top-level boundary on a clean connection.

**What changed:**

- `backend/db/connection.py` — `psycopg.connect(..., autocommit=False)` → `autocommit=True`; removed the now-redundant `conn.commit()` after `SET statement_timeout`; rewrote the docstring to state the new transaction contract (callers wrap atomic multi-statement work in `conn.transaction()`, which under autocommit emits a real top-level `BEGIN…COMMIT`) and the Phase 8.4 rationale.
- `backend/data/seed_claims.py`, `backend/data/index_policy.py` — removed the trailing `conn.commit()` after the `conn.transaction()`-wrapped write; added a comment explaining no outer commit is needed. These were no-ops under autocommit but encoded the old contract; folded in as a direct knock-on so the source does not mislead the next reader.
- `backend/tests/test_audit_persistence.py` — **new**, four regression tests (one per agent). Two-connection design: the agent writes through the unmodified production `open_connection`, then the test reads the audit row through a **separate** connection. This is the only shape that observes durability — the existing agent suites read through the same `clean_db` connection that wrote the row, so the rollback was invisible to all 331 tests.
- `pyproject.toml` — version `0.8.3` → `0.8.4`. `/health` resolves from package metadata, so a successful redeploy reports `0.8.4`.

**Caller sweep (no atomicity dependency broken).** Every `open_connection` call site was reviewed. All multi-statement writes (`AuditWriter.append`, `ClaimsRepository.insert`/`update_status`, the seed insert, the index persist) already wrap themselves in `conn.transaction()`, so each remains atomic under autocommit; reads become commit-free. `api/human.py` writes the audit row then the status as two separate `conn.transaction()` blocks — not atomic together today either, by design (audit authoritative, status best-effort); unchanged.

**Interface stability:** none. No JSON schema, HTTP shape, SSE event, or column changed. All audit payload contracts (including the Phase 8.3 `llm_call.prompt` block) unchanged. Only intended observable changes: `/health` → `0.8.4`, and audit rows that previously vanished now persist.

**Discriminator proof (local).** The new tests were run against three connection states to prove they catch the bug and are not vacuous:

| Connection state | Result |
| --- | --- |
| Fixed (`autocommit=True`, no post-SET commit) | 4/4 pass |
| True original bug (`autocommit=False` **with** post-SET commit) | 3 fail, 1 pass — reproduces the rehearsal exactly (Guardrail survives) |
| `autocommit=False` **without** post-SET commit | 4/4 fail |

The third row surfaced a design insight: the post-SET `conn.commit()` was **load-bearing** under autocommit-off — it closed the implicit transaction opened by the `SET statement_timeout` execute. Removing it *without* the autocommit flip would have broadened the bug to all four agents. The shipped change makes both edits together; documented so a future reader does not "tidy" the autocommit flip in isolation.

**Tests:** 331 → **335 backend passing**, 7 skipped (the four new regression tests). `ruff` clean; `mypy` clean on the changed files. Frontend untouched.

**Deployed verification (pending Render redeploy):** confirm `/health` reports `0.8.4`; re-run the threshold scenario; confirm all four agent panels show filled prompts and JSON responses with no "Audit entry not found" banners; confirm the audit log for that correlation_id holds seven entries (four agent steps + `pipeline_started`, `escalation_decision`, `pipeline_awaiting_human`).

**Next:** Deploy to Render and run the deployed verification above.

---

## Phase 8.5 — Test-isolation Fix

**Date:** 2026-06-27

**Phase / Prompt:** Phase 8.5 — [`docs/prompts/13-phase-8.5-test-isolation-fix.md`](prompts/13-phase-8.5-test-isolation-fix.md)
**Plan (approved):** [`docs/prompts/13-phase-8.5-test-isolation-fix-plan.md`](prompts/13-phase-8.5-test-isolation-fix-plan.md) — approved as written; verification mode "I run setup, you guide" (Dermot creates the local test DB; the suite is not run against it in-session).
**Report:** [`docs/prompts/13-phase-8.5-test-isolation-fix-report.md`](prompts/13-phase-8.5-test-isolation-fix-report.md)

**Prompt summary.** Phase 8.4 verification exposed a latent structural hazard present since Phase 1: `db_settings` is a bare `Settings()` that resolves `DATABASE_URL` from `.env`, the local `.env` points at deployed Neon, and the `clean_db` fixture runs `TRUNCATE TABLE policy_chunks, audit_log, claims RESTART IDENTITY CASCADE` and commits. So any `uv run pytest` on a laptop with a Neon-pointing `.env` wipes production — which is what depopulated the deployed DB during the Phase 8.4 test runs (subsequently repopulated via `index_policy` + `seed_claims`). CI was never at risk: it sets `DATABASE_URL` to a localhost service container.

**Root cause.** No separation between the dev database and the test database, and no guard preventing destructive fixtures from running against a deployed (`*.neon.tech`) host. The bare `Settings()` in `db_settings` resolved to whatever `.env` said.

**What changed (test layer only — no production code touched):**

- `backend/tests/conftest.py` — new pure helper `_resolve_test_database_url(test_url, database_url)` implementing the decision tree: prefer `TEST_DATABASE_URL`; fall back to `DATABASE_URL` only when non-Neon (the CI path); **raise `RuntimeError` on any `*.neon.tech` host** (no env-var bypass); raise when both are unset. Each refusal names the offending host and points at the README. `db_settings` now reads `TEST_DATABASE_URL` (from `.env.test`) and `DATABASE_URL` (from `.env`) via a `_read_env_candidate` helper, resolves through the guard, and pins the session via `os.environ["DATABASE_URL"]` (the highest-precedence path `Settings` honours — so bare `open_connection()` calls are covered, not just explicit ones). `clean_db` gains a defence-in-depth Neon check before its TRUNCATE.
- `backend/tests/test_db_isolation.py` — **new**, three discriminator tests against the pure resolver (no DB required, no side effects): guard fires on a Neon test URL (asserts host in message + case-insensitivity + README pointer); guard allows a localhost URL via both the explicit-override and CI-fallback paths; missing/Neon-only config raises with the README pointer.
- `.env.test.example` — **new**, documents the `TEST_DATABASE_URL` convention and the one-time setup. `.gitignore` gains `!.env.test.example` (the `.env.*` pattern would otherwise swallow the template; `.env.test` itself stays correctly ignored).
- `README.md` — new "Local test database setup" section.
- `CLAUDE.md` — "Local dev environment" decision clarified (two databases: `agentic_claims_dev` for the app, `agentic_claims_test` for pytest); Current Status updated.
- `pyproject.toml` — version `0.8.4` → `0.8.5`.

**Design notes:**

- **Why `os.environ` injection, not a `Settings(database=…)` kwarg:** `Settings` applies the named `DATABASE_URL` alias *last* (highest precedence, `settings.py:497`), so an init kwarg would be silently overridden by the `.env` Neon value. Setting `os.environ["DATABASE_URL"]` uses that same highest-precedence path and has the bonus of covering bare `Settings()`/`open_connection()` constructed anywhere in the session.
- **Setup approach (Option A):** reuse `scripts/setup-dev-db.sh` unchanged via its existing `DEV_DB_NAME` parameter; no script change.
- **No new dependency:** `python-dotenv` is already used by `settings.py`.

**Interface stability:** none. Test-infrastructure only. `Settings` is read, not modified. No production code path, JSON schema, HTTP shape, SSE event, or DB column changed.

**What would have broken without the fix:** every `pytest` invocation on a developer's (or Claude Code's) laptop with a Neon-pointing `.env` wipes `claims`, `audit_log`, and `policy_chunks` on the deployed database. The fix converts that silent wipe into a loud `RuntimeError` at fixture setup.

**Verification performed (in-session, safe):**

- Three discriminator tests pass (`uv run pytest backend/tests/test_db_isolation.py`) — no DB touched, 0.01s.
- `ruff` and `mypy` clean on `conftest.py` and `test_db_isolation.py`.
- **Guard fires end-to-end:** running `backend/tests/test_audit_persistence.py` with the current Neon `.env` and no `.env.test` now **errors at `db_settings` setup with the guard's `RuntimeError`** — it no longer reaches `clean_db`'s TRUNCATE. The deployed database is protected. (Error messages use only `urlparse(...).hostname`, never the full URL or password.)

**Verification pending (needs the local test DB — Dermot's one-time setup):** the full backend suite passing at **338** against `agentic_claims_test`. Setup commands are in the report verbatim.

**Tests:** 335 → **338 backend** (the three new discriminator tests; the existing 335 unchanged, and they will run against the local test DB once `TEST_DATABASE_URL` is set). Frontend unchanged (36). `/health` → `0.8.5` once redeployed.

**Next:** Dermot runs the local test-DB setup and `uv run pytest` to confirm 338. Then the still-pending Phase 8.4 Render deploy + deployed audit-persistence verification (now also surfaces `/health=0.8.5`).

---

## Phase 8.5.1 — Migration-test Autocommit Fix (point release)

**Date:** 2026-09-14

**Phase / Prompt:** Phase 8.5.1 — [`docs/prompts/14-phase-8.5.1-migration-test-autocommit-fix.md`](prompts/14-phase-8.5.1-migration-test-autocommit-fix.md) (prompt + diagnostic + plan combined; this hotfix arose from an investigation, not a pre-written phase prompt)
**Report:** [`docs/prompts/14-phase-8.5.1-migration-test-autocommit-fix-report.md`](prompts/14-phase-8.5.1-migration-test-autocommit-fix-report.md)

**How it surfaced.** Phase 8.5's one pending item was for Dermot to create the local test DB and confirm the suite. That setup was already done — `agentic_claims_test` exists, migrated to `0002_audit_human_agent`, `vector` enabled, `.env.test` → `localhost:5432/agentic_claims_test`. Running `uv run pytest` gave **336 passed, 2 failed, 7 skipped**, both failures in `backend/tests/test_migration_0002.py`.

**Root cause.** `test_downgrade_constraint_rejects_existing_human_rows` proves the documented downgrade hazard by dropping `audit_log_agent_check` and re-adding the narrower six-value version, expecting `CheckViolation`. It relied on both statements sharing one implicit transaction, so the failed re-add would abort the transaction and undo the `DROP`. **Phase 8.4 abolished that implicit transaction** — `backend/db/connection.py:59` now opens every connection `autocommit=True`, and the docstring states the contract: callers needing multi-statement atomicity MUST use `conn.transaction()`. This test was the one caller never updated. Under autocommit the `DROP` committed immediately, the re-add failed as expected (so `pytest.raises` was satisfied and the test *passed*), and the trailing `clean_db.rollback()` was a no-op with no transaction open. The constraint was permanently stripped from the test database on first run; every run thereafter failed here and at `test_agent_check_constraint_includes_human`. Phase 8.5 did not cause this — it created the first conditions under which it is observable, namely a *persistent* test database.

**Why CI missed it.** CI provisions a fresh localhost Postgres service container per run. On a virgin schema all four tests pass — the poisoning test runs last in the file — and the container is discarded. CI was green throughout and would have stayed green indefinitely.

**Why this stayed invisible — the three load-bearing lessons.** Recorded verbatim for whoever hits the next test-suite regression:

> **It is invisible in CI, permanently.** CI provisions a fresh localhost Postgres service container per run. On a virgin schema all four tests pass — the poisoning test runs *last* in the file — and the container is then discarded. The damage only manifests on a *persistent* test database, which is exactly what Phase 8.5 just introduced. Phase 8.5 didn't cause the bug; it created the first conditions under which the bug is observable.
>
> **The test passes while doing the damage.** `pytest.raises(CheckViolation)` is satisfied by the *new* wrong behaviour just as well as by the old right one, so the assertion can't distinguish "constraint correctly refused" from "constraint destroyed, then refused". Green on the run that breaks things, red on every innocent run afterwards — the blame lands on whoever runs next.
>
> **`TRUNCATE` cleanup doesn't cover DDL.** `clean_db` resets *rows*, not *schema*. A test that mutates schema is outside the fixture's isolation contract entirely, and nothing in the harness notices.

**The two-piece fix:**

1. **Repair the test database** — `ALTER TABLE audit_log ADD CONSTRAINT audit_log_agent_check CHECK (agent IN (…seven values…))`, restoring what migration 0002 intends. One statement, no code, safe because every existing `agent` value already satisfies it. (Local DB only; not version-controlled.)
2. **Fix the test** — `backend/tests/test_migration_0002.py` only. The DDL surgery is now wrapped in `clean_db.transaction()`, which under autocommit emits a real top-level `BEGIN…COMMIT` and rolls back on the way out. The three context managers exit in reverse order — cursor closes, transaction rolls back, then `CheckViolation` reaches the enclosing `pytest.raises` — so `pytest.raises` must stay outermost. They are combined into one parenthesised `with` rather than nested because ruff SIM117 flags the nested form. The no-op `clean_db.rollback()` was **removed rather than left in place**: it encoded a transaction contract Phase 8.4 abolished, and leaving it would misdescribe the code.

**The self-checking assertion.** A post-assertion (`SELECT 1 FROM pg_constraint WHERE conname = 'audit_log_agent_check'` → `assert cur.fetchone() is not None`) now verifies the rollback actually happened. This is what converts the test from a discriminator against *constraint-refuses-to-re-add* into a discriminator against *DDL-leaking-out-of-transaction*. Without it the test passes identically whether the `DROP` was rolled back or committed — which is precisely how the regression hid.

**Discriminator proof (not taken on trust).** The pre-fix form was deliberately reinstated with the new assertion kept, and the test re-run: it **failed** at `assert cur.fetchone() is not None` (`assert None is not None`). The code that previously passed while destroying the schema now fails. The fix was then restored, the constraint repaired (the deliberate break had dropped it again), and the full suite re-run green.

**Version.** `pyproject.toml` `0.8.5` → **`0.8.5.1`** — the first point release, establishing the naming pattern for small hotfixes and making the deployed state distinguishable from raw Phase 8.5. `/health` needed no code change: it resolves the version through `importlib.metadata` (`backend/app/api/health.py:42-45`), so the `pyproject.toml` bump propagates on its own. No version literals exist anywhere in code or tests — `test_health.py` deliberately asserts only that the string is non-empty.

**Interface stability:** none. Test-layer only. No production code, migration, JSON schema, HTTP shape, SSE event, or DB column changed. The `/health` response *shape* is unchanged; only the value of its existing `version` field moves, which is its documented purpose.

**Verification:** full suite **338 passed, 0 failed, 7 skipped** (exit 0); `test_migration_0002.py` run twice consecutively passes 4/4 both times, proving no DDL leak between runs; `audit_log_agent_check` confirmed present in `pg_constraint` afterwards; `ruff check .` clean repo-wide; `mypy` clean on the changed file; resolved package version `0.8.5.1`.

**Tests — count reconciliation.** `CLAUDE.md` claimed 338 backend tests while the suite collects 345. The difference is exactly the 7 skipped: **338 is the non-skipped count**. Both figures are stated here so the discrepancy does not resurface.

| | Before | After |
| --- | --- | --- |
| Collected | 345 | 345 |
| Passed | 336 | **338** |
| Failed | 2 | **0** |
| Skipped | 7 | 7 |

Frontend unchanged (36).

**Suggestions (not actioned):** a session-scoped fixture that snapshots `pg_constraint` before and after the run and fails on a diff would catch *any* future schema leak, not just this one. Separately, `agentic_claims_dev` is empty (no tables, no `alembic_version`) — the app has been running against Neon rather than local dev; logged as a future item, deliberately out of scope here.

**Next:** the still-pending Phase 8.4 item — deploy to Render and run the deployed audit-persistence verification, which now also surfaces `/health = 0.8.5.1`.

---

## Phase 8.5.2 — Pin Mistral Model to `mistral-large-2512` (point release)

**Date:** 2026-09-14

**Phase / Prompt:** Phase 8.5.2 — [`docs/prompts/15-phase-8.5.2-pin-mistral-model.md`](prompts/15-phase-8.5.2-pin-mistral-model.md)
**Plan:** [`docs/prompts/15-phase-8.5.2-pin-mistral-model-plan.md`](prompts/15-phase-8.5.2-pin-mistral-model-plan.md)
**Report:** [`docs/prompts/15-phase-8.5.2-pin-mistral-model-report.md`](prompts/15-phase-8.5.2-pin-mistral-model-report.md)

**How it surfaced.** The Validator aborted a production pipeline on 14 September 2026 (run `26a9bf4e-44ce-49c9-bc99-aeaed33c9f8f`) with `LLMProviderError — MistralProvider: SDKError … Status 403 … "This model is not available in your subscription tier", "type":"tier_not_allowed"`.

**Root cause.** The Mistral account is on the Free tier (no payment method, €0.00 credits). Settings sent `mistral-large-latest`, a moving alias Mistral resolves server-side. When the key was confirmed in May 2026 the alias resolved to `mistral-large-2512` (`docs/prompts/03-phase-2-llm-gateway-and-validator.md:35`); since then Mistral has re-pointed it at a newer Large release gated to a paid tier. Nothing in the deployment changed — the alias's meaning changed underneath it. The 403 `tier_not_allowed` (not 401 `unauthorized`) shows the key is valid and the failure is at the model-access gate. `mistral-large-2512` remains on the account's accessible-models list (`admin.mistral.ai/limits`: 250,000 tokens/min, 1.00 req/s).

**Fix.** Pin `validator_model` and `adjuster_model` from `mistral-large-latest` to `mistral-large-2512`, in `backend/settings.py` and `backend/settings.yaml.template`. This restores exactly the model the prototype was built, tuned and demoed against in May. Chosen over adding a Mistral payment method or routing both agents through Claude via the variant mechanism as the cheapest fix; both alternatives are preserved in the *Mistral tier upgrade path* backlog item. At Dermot's direction a pin-by-policy comment was added to `MistralProviderSettings` stating the now-true contract (dated release, never an alias, and why), so a future session does not "tidy" the pins back to `-latest` — the same reasoning as the Phase 8.4 stale-contract cleanup.

**Caller sweep.** `grep -rn "mistral-large"` across the repo. No occurrences in `frontend/`, `README.md`, `diagrams/`, or the architecture reference.

| Location | Verdict | Reason |
| --- | --- | --- |
| `backend/settings.py:211-212` | **Updated** | Runtime defaults — the fix itself. |
| `backend/settings.yaml.template:62-63` | **Updated** | Must mirror `settings.py`; a copied template would otherwise reinstate the alias with higher precedence. |
| `backend/settings.yaml.template:92` (commented pricing example) | **Updated** | Not in the prompt's starting list. Pricing is looked up by exact model string (`api_logger.py:202`); a copied `-latest` key would silently yield `cost_usd: null` for every pinned call. |
| `backend/tests/test_settings_phase1.py:53-54` | **Updated** | Asserts the default. |
| `backend/tests/test_settings_phase2.py:115,118` | **Updated** | Prompt criterion met (runtime lookup by model ID exists). The test itself is string-agnostic — it reads back its own key — so this is alignment, not a behavioural coupling. |
| `backend/tests/test_api_logger.py:34` | Stays | Record-builder input; no assertion on it; sibling tests use `"anything"` / `"m"`. |
| `backend/tests/test_llm_provider_mistral.py:82,120,148,174` | Stays | `model=` input to a monkeypatched client that ignores it; nothing asserts on it. |
| `backend/tests/test_llm_provider_mistral.py:27` | Stays | Already `mistral-large-2512` (fake response model). |
| `backend/tests/test_variants.py:159,170` | Stays | No literal — captures the default dynamically. |
| `docs/prompts/02-…-plan.md:37`, `03-….md:35`, `03-…-plan.md:136` | Stays | Archived historical record; rewriting would falsify the build history. |
| `docs/change-governance.md:60` | Stays | `mistral-large-ft-claims-v3` — a hypothetical LoRA fine-tune, not the alias. |

**Interface stability.** Value change only. Newly written `coverage_check` and `settlement_estimate` audit rows carry `llm_call.model = "mistral-large-2512"` instead of `"mistral-large-latest"`; API-call log `model` values move the same way. JSON shape, field names, DB columns, HTTP and SSE shapes are unchanged; existing audit rows and the hash chain are untouched. The difference is observable when diffing pre-pin against post-pin runs — deliberately so, as it is the deployed proof the pin reached the runtime path. No consumer should pattern-match on `mistral-large-latest`; the alias's meaning had already changed server-side with no change on our side, which is itself why such matching would be a consumer bug. The pin strengthens the audit-as-trusted-record property: an alias never recorded which model actually answered.

**Operational, not architectural.** The locked decision *"Mistral Large (Validator, Adjuster)"* stays true — `mistral-large-2512` is a Mistral Large release. Only the release selector changed. No edit to *Architectural Decisions (Locked)*.

**Version.** `pyproject.toml` `0.8.5.1` → **`0.8.5.2`** (`uv.lock` project entry follows). `/health` resolves via `importlib.metadata`; installed package confirmed at `0.8.5.2`.

**Verification (local):** full suite **338 passed, 0 failed, 7 skipped** (345 collected) against `agentic_claims_test` — identical to the Phase 8.5.1 baseline; `ruff check .` clean; `mypy` clean (108 source files).

**Verification (deployed): pending.** Awaiting Render redeploy. Dermot first confirms no `LLM__MISTRAL__*` env var is set on Render (it would outrank the pinned default). Then: `/health` → `0.8.5.2`; submit a fresh claim via the form's *Threshold escalation ($850k fire)* template (not the seeded Northwood row, touched by the failed run); Validator completes, pipeline reaches `awaiting_human`, four agent panels filled with no *Audit entry not found* banners; both `coverage_check` and `settlement_estimate` read `llm_call.model = "mistral-large-2512"`. Outcome to be appended here.

**Deployed verification outcome (14 September 2026) — failed.** Step 0 cleared (Render env holds only `ANTHROPIC_API_KEY`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `MISTRAL_API_KEY`); `/health` reported `0.8.5.2`. The verification run `11f97ae8-7dc6-4b41-9b8e-16c85d4bd073` aborted at the Validator with the identical `403 tier_not_allowed`. **`mistral-large-2512` is gated on the Free tier too.** The premise of this phase was wrong: the Mistral admin *Limits* page is a rate-limit table for models the organisation is configured for, not a catalogue of what the current tier may invoke — Mistral has withdrawn Mistral Large from the Free tier, alias and dated releases alike. The pin itself stays (a dated release remains the right policy); what must change is the tier. See [`docs/BACKLOG.md` → *Mistral tier decision*](BACKLOG.md#mistral-tier-decision--now-immediate-blocks-the-demo) for the corrected understanding and the open options.

That the runtime was sending `2512` was established **by elimination** (pinned default deployed per `/health`; no `settings.yaml` on Render; no CLI flags in the start command; no `LLM__MISTRAL__*` env var), because the error-path `llm_call` block records no model — `model` is sourced from the response, and a 403 has none. Phase 8.5.3 adds `llm_call.requested_model` to close exactly that gap.

**Definitive (Phase 8.5.3 deployed verification, run `56a0d5b2-a90d-43f3-866b-b5d35bd7f900`):** the `coverage_check` audit row reads `llm_call.requested_model = "mistral-large-2512"` alongside the `403 tier_not_allowed` error. The runtime sends the pinned release, and the Free tier refuses it — now established from the audit log alone, not by elimination.

**Tests:** 338 passed / 7 skipped, unchanged. Frontend unchanged (36).

**Backlog added:** *Mistral tier upgrade path*; *Startup model-access probe* (motivated by this incident — logged, not built).

**Next:** Render redeploy and the combined deployed verification (closes Phase 8.4's carried-over item and Phase 8.5.2's deployed half).

---

## Phase 8.5.3 — Record `requested_model` in Agent Audit Payloads; Reset the Deployed DB (point release)

**Date:** 2026-09-14

**Phase / Prompt:** Phase 8.5.3 — [`docs/prompts/16-phase-8.5.3-requested-model-audit-and-db-reset.md`](prompts/16-phase-8.5.3-requested-model-audit-and-db-reset.md)
**Plan:** [`docs/prompts/16-phase-8.5.3-requested-model-audit-and-db-reset-plan.md`](prompts/16-phase-8.5.3-requested-model-audit-and-db-reset-plan.md)
**Report:** [`docs/prompts/16-phase-8.5.3-requested-model-audit-and-db-reset-report.md`](prompts/16-phase-8.5.3-requested-model-audit-and-db-reset-report.md)

**How it surfaced.** Phase 8.5.2's deployed verification failed with the same `403 tier_not_allowed`, and the `coverage_check` audit row could not answer *which model string did the runtime send?* The error-path `llm_call` block carried only `provider`, `latency_ms` and `prompt`; Phase 5's truthful `model` is the *responding* model, absent when there is no response. The answer had to be reached by eliminating every other settings path — which the audit-log-as-trusted-record property is meant to make unnecessary.

**What changed (Part A — code).** Every agent audit payload (`doc_extract`, `coverage_check`, `settlement_estimate`, `output_check`) now carries `llm_call.requested_model: str` whenever a provider call was attempted — success, parse-failure and provider-exception paths alike — and omits it when none was (the Adjuster demo-fixture path).

**Design — deliberately overrides the prompt's stated preference.** The prompt preferred threading `requested_model` as an explicit parameter alongside `prompt`. Instead the Phase 8.3 capture object was widened: `CapturedPrompt(system, user)` → **`CapturedRequest(system, user, model)`**, and `attach_prompt` → **`attach_request`**, which writes both `prompt` and `requested_model` or, given `None`, neither. Each `_invoke_llm` reads the settings model once into the request and calls `provider.complete(model=request.model)`. Approved by Dermot for two decisive reasons:

- **Zero lines added to the oversized builders.** Three `_build_audit_payload` functions are already over the 50-line limit; the change inside them is a one-token rename. A parallel parameter would have added a parameter line and a key line to each.
- **Single read by construction.** The provider call and the audit read the same field, so the recorded value *is* the sent value — not a second read of settings that is merely expected to agree. The omit-when-no-call rule is inherited from the existing `None` rather than enforced by two optionals that must happen to be `None` together.

The rename is internal — the two names were used only in the five `backend/app/agents/` files. The *audit key* `prompt` is unchanged. Variant overrides work without touching `variant_factory.py`: the deep-copied Settings' `validator_model` is what lands in the request.

**Interface stability.** Additive key under `llm_call` on all four agent payloads. Existing keys (`provider`, `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`, `prompt`, fixture `note`), top-level shape, DB columns, HTTP responses and SSE events unchanged. Existing audit rows and the hash chain unaffected. New bullet in `CLAUDE.md` → *Locked interface extensions since Phase 4*. Frontend unchanged by decision: the Audit JSON viewer renders the key automatically; `AgentCard` reads only `llm_call.prompt`.

**Tests.** Nine new, one extended:

- Per agent (`test_doc_parser.py`, `test_validator.py`, `test_adjuster.py`, `test_guardrail.py`): `test_evaluate_records_requested_model_on_success` and `test_provider_error_audit_records_requested_model`. Success tests assert `requested_model` equals the settings field *and* the model the mock received *and* differs from the mock's responding model (`mock-model-latest`) — so a copy-from-response bug cannot pass. Error tests assert the row is written, `requested_model` is present, and `model` is absent.
- `test_validator.py::test_haiku_variant_records_overridden_requested_model` — Validator built through the real `variant_factory._build_validator` for `v2_haiku_validator`; records `claude-haiku-4-5-20251001` while shared Settings keeps the Mistral default. Placed in `test_validator.py` rather than the DB-free `test_variants.py` because it needs a claim, chunks and a connection.
- `test_demo_fixture.py` gains `assert "requested_model" not in llm_call` beside the Phase 8.3 `prompt` assertion.

**Discriminator proof.** With the `requested_model` line temporarily removed from `attach_request`, all 9 new tests failed; restored, all pass.

| | Before | After |
| --- | --- | --- |
| Collected | 345 | **354** |
| Passed | 338 | **347** |
| Failed | 0 | 0 |
| Skipped | 7 | 7 |

`ruff check .` clean; `mypy` clean (108 source files). Frontend unchanged (36).

**Function size.** The four builders gained no lines. Each `_invoke_llm` gained four (the `CapturedRequest` constructor is now multi-line to carry `model` within the 100-column limit); the pre-existing overages are logged in the backlog (*Split the oversized audit-payload builders*), not fixed here.

**Version.** `pyproject.toml` `0.8.5.2` → **`0.8.5.3`** (`uv.lock` project entry follows); installed package confirmed `0.8.5.3`.

**Deployed verification (14 September 2026) — passed.** Run as one sequence after commit `fcfaeef` was pushed:

1. `/health` → `{"status":"ok","version":"0.8.5.3"}`.
2. **Part B — reset.** Gate: `DATABASE_URL` resolved through `Settings` (as `seed_claims` does) and printed hostname-only — a `.neon.tech` host in `eu-central-1`; passed. Pre-reset counts recorded: `claims` 14 (1 `awaiting_human`, 4 `extracted`, 9 `received`), `audit_log` 53, `policy_chunks` 12. `uv run python -m backend.data.seed_claims --allow-truncate` → *Inserted 9 claims*. Post-reset: `claims` **9**, all `received`, with `auto_approve` (Harborline, $85k), `threshold_escalation` (Northwood, $850k) and `guardrail_escalation` (Coral Bay, $1.4M) present; `audit_log` 0; `policy_chunks` 12 (untouched; `index_policy` not re-run). The CASCADE deliberately cleared the audit rows of runs `26a9bf4e-…` and `11f97ae8-…`; the Phase 8.5.2 entry keeps the finding.
3. Dermot processed the seeded Northwood claim from the deployed frontend — run **`56a0d5b2-a90d-43f3-866b-b5d35bd7f900`**, aborted at the Validator as expected.
4. Audit rows, read directly from Neon: four entries — `pipeline_started`, `doc_extract`, `coverage_check`, `pipeline_aborted`.
   - `coverage_check` `llm_call` = `{provider: "mistral", latency_ms: 323, requested_model: "mistral-large-2512", prompt: {…}}` — **no `model` key**; `error` = `LLMProviderError … Status 403 … "tier_not_allowed"`. **The conclusive evidence Phase 8.5.2 could not produce.**
   - `doc_extract` `llm_call` = `{provider: "anthropic", model: "claude-haiku-4-5-20251001", requested_model: "claude-haiku-4-5-20251001", prompt_tokens: 224, completion_tokens: 57, latency_ms: 1128, prompt: {…}}` — requested and responding models match.
5. The claim is left at `extracted` (the known abort-path behaviour logged in the backlog under Phase 8.6 *Run Detail*).

**Backlog.** Removed *Record `requested_model` on the error-path `llm_call`* (built). Added *Split the oversized audit-payload builders* and *Record `requested_model` in `ProbeMetadata`* (logged, not built). Stale cross-references to the renamed *Mistral tier decision* section corrected.

**Next:** deploy, Part B reset, deployed verification; then the Mistral tier decision.

---

## Phase 8.6 — Validator and Adjuster Default to Claude Haiku; Mistral Path Retained as a Variant

**Date:** 2026-09-15

**Phase / Prompt:** Phase 8.6 — [`docs/prompts/17-phase-8.6-validator-adjuster-on-claude-haiku.md`](prompts/17-phase-8.6-validator-adjuster-on-claude-haiku.md)
**Plan:** [`docs/prompts/17-phase-8.6-validator-adjuster-on-claude-haiku-plan.md`](prompts/17-phase-8.6-validator-adjuster-on-claude-haiku-plan.md)
**Report:** [`docs/prompts/17-phase-8.6-validator-adjuster-on-claude-haiku-report.md`](prompts/17-phase-8.6-validator-adjuster-on-claude-haiku-report.md)

**The decision (resolves the backlog's *Mistral tier decision*).** Phase 8.5.2's deployed verification (run `11f97ae8-…`) and Phase 8.5.3's audit row (run `56a0d5b2-…`, `requested_model = "mistral-large-2512"` on a `403 tier_not_allowed`) established that Mistral has withdrawn Mistral Large from its Free tier entirely — alias and dated releases alike; the admin *Limits* page is a rate-limit table, not a catalogue of tier-callable models. Options were (1) add a Mistral payment method, keeping the exact locked architecture and the live two-vendor story, or (3) default the Validator and Adjuster to Claude Haiku at zero cost, keeping the Mistral path in code. (2), a smaller Free-tier Mistral model, was rejected as another guess against the same page and not "Mistral Large". **Dermot chose option 3 on 14 September 2026.** This changes the *prototype default* of a locked decision; the *production target* (Mistral Large, LoRA for the Adjuster) is unchanged, and CLAUDE.md → *Models* now records both layers explicitly.

**Plan decisions (approved 15 September 2026).** Retire `v2_haiku_validator`; name the Mistral variant `v1_mistral`; truthful provider for all four agents as a locked-interface extension; version `0.8.6` with UI polish renumbered 8.7; a dated note (not a table edit) in `architecture-stack-reference.md`. Folded into scope: the stale `0.7.0` in `walkthrough.md`, one live `v2_strict_validator` replay during verification, and the stale correlation-id comment in `Validator._invoke_llm` flagged by the 8.5.3 report.

**What changed — code.**

- **Settings (`backend/settings.py`, `settings.yaml.template`).** Per-agent provider selectors `llm.{doc_parser,validator,adjuster,guardrail}_provider: anthropic | mistral` (default `anthropic`) — uniform across all four agents because all four sit behind the same Gateway. New `llm.anthropic.validator_model` / `adjuster_model` (Haiku); new optional `llm.mistral.doc_parser_model` / `guardrail_model` (no default — unverified routes carry no guessed id). `LLMSettings.model_for(agent)` / `provider_for(agent)` resolve through an explicit per-block mapping. An `after` validator refuses any selector whose block has no model for that agent; both methods re-check at call time because variants mutate a deep copy without validation. The `mistral-large-2512` pin and its pin-by-policy comment stay on `MistralProviderSettings` (only the comment's backlog pointer moved to *Re-enable Mistral as default*).
- **Agents.** All four resolve their model via `settings.llm.model_for(...)`. **Finding F1:** the Adjuster's audit hardcoded `_PROVIDER_LABEL = "mistral"` (Doc-Parser and Guardrail hardcoded `"anthropic"`) — only the Validator had Phase 5's truthful-provider fix. Swapping the wiring alone would have recorded `provider: "mistral"` on every Haiku settlement. All three now take `provider_label=self._provider.vendor`, matching the Validator. Docstrings no longer name a fixed vendor. `Validator._invoke_llm`'s comment claiming the per-call correlation id "keeps a single ID across audit + log" (contradicting `_shared.new_correlation_id`) was rewritten to state the real intent.
- **Wiring.** `PipelineOrchestrator.with_defaults` builds each agent's provider from its selector — on defaults no `MistralProvider` is constructed and `MISTRAL_API_KEY` is not required. `variant_factory.py` now treats a variant as a settings overlay: `resolve_variant_settings(settings, spec)` (pure deep copy + overrides) and `resolve_validator_template(spec)` replace `resolve_validator_config` / `ResolvedValidatorConfig` and its hardcoded `"mistral"` default. Providers are looked up on the *shared* `Settings`, never the per-run copy — the factory cache keys on `id(settings)`, so keying on copies would grow the cache per replay and risk a recycled id returning a stale provider. The agent test bench (`api/agents_test.py`) resolves all four agents' providers from the variant (the Adjuster previously ignored `?variant=` and was pinned to Mistral).
- **Variants.** `VariantSpec` gains `adjuster: ProviderOverride` (model/provider only — `prompt_template` under `adjuster:` fails at load, since the Adjuster has no template hook); `AgentOverride` extends `ProviderOverride` for the Validator slot. `variants.yaml`: `default`, **`v1_mistral`** (Validator + Adjuster `provider: mistral`, no model — uses the pin), `v2_strict_validator`. `v2_haiku_validator` retired.
- **Version** `0.8.5.3` → **`0.8.6`** (`uv.lock` follows); installed package confirmed `0.8.6`.

**Interface stability.** Audit payload shapes unchanged. Values: `coverage_check` / `settlement_estimate` carry `provider = "anthropic"` and the Haiku id; `llm_call.provider` is truthful for all four agents (new bullet in CLAUDE.md → *Locked interface extensions*). Settings additions are additive; `LLM__MISTRAL__VALIDATOR_MODEL` now takes effect only when the selector is `mistral`. `variants.yaml` schema gains an additive slot; registered names changed. `pipeline_started.variant` stays `"default"`. HTTP shapes unchanged. No DB, SSE or frontend change.

**Tests.**

- Updated: provider-label assertions in `test_adjuster.py` (was `== "mistral"` — passed only because of the hardcode), `test_doc_parser.py`, `test_guardrail.py` now assert `mock_provider.vendor`; `requested_model` assertions resolve via `model_for`; `test_variants.py` resolution tests for the new variant set, and the model-override test moved to a synthetic `tmp_path` registry (no shipped variant sets `model` now); the 8.5.3 Haiku-variant `requested_model` test rewritten for `v1_mistral`; the gated live scenario E2E wired from the selectors.
- New (19): `test_settings_providers.py` (11 — defaults, resolution, unknown selector, selector without model, unknown agent, two mutated-copy re-checks, nested env var flips an agent); `test_agent_wiring.py` (4 — default all-Anthropic/Haiku, default builds with no Mistral key, `v1_mistral` → `MistralProvider` + pin with shared settings unmutated, strict variant on Haiku); `test_variants.py` (+3 — `prompt_template` under `adjuster` refused, and the two `_set_provider` / `_set_model` agent guards); `test_adjuster.py` (+1 — `v1_mistral` records `requested_model = "mistral-large-2512"`).
- **Wiring discriminator:** `test_agent_wiring.py::test_default_wiring_builds_without_a_mistral_key`. With the default Validator temporarily re-wired to `get_provider(settings, "mistral")` it failed (`ValueError: get_provider: MISTRAL_API_KEY is not set`), as did the all-Anthropic assertion test; restored, both pass.

| | Before | After |
| --- | --- | --- |
| Collected | 354 | **373** |
| Passed | 347 | **366** |
| Failed | 0 | 0 |
| Skipped | 7 | 7 |

`ruff check .` clean; `mypy` clean (110 source files). Frontend unchanged.

**Documentation sweep** (per-occurrence verdicts in the plan §6): CLAUDE.md *Models* rewritten (production target vs prototype default, dated, variant named, verified-combinations caveat); README (headline diagram labels, pitch bullets, key requirements, prototype LLM row — with "Same models" in the production column reworded to "Anthropic + Mistral models" so it does not now read as Haiku-only); `design-decisions.md` §2 evidence updated and §3 dated note appended (argument untouched); DORA register (Mistral stays registered; default exercises one provider; concentration note); `architecture-stack-reference.md` dated notes only; `diagrams/README.md` note (`.mmd` content untouched); `walkthrough.md` demo-script sentences and `0.7.0` → `0.8.6`. Historical (`build-log`, `docs/prompts`, `docs/learning`) and production-target text left.

**Backlog.** *Mistral tier decision* removed (this entry records it); the Phase 8.4/8.5.2 pending verification replaced by the Phase 8.6 verification that discharges it; UI polish renumbered **8.7** (`0.8.6 → 0.9.0`); added *Re-enable Mistral as default*; *Split the oversized builders* carried unchanged.

**Deployed verification (15 September 2026) — HALTED at step 3: auto-approve landed in the wrong terminal state.**

1. `/health` → `{"status":"ok","version":"0.8.6"}` after Render redeployed commit `66a0d2c`. (Step 0, the Render env-var check, is Dermot's dashboard check. The audit rows below show the selectors resolved to the defaults, so no `LLM__*_PROVIDER` override was in effect.)
2. **Reset.** Hostname gate passed (`.neon.tech`, `eu-central-1`). Pre-reset state: `claims` 9 (1 `extracted`, 8 `received`), `audit_log` 4, `policy_chunks` 12. `seed_claims --allow-truncate` → *Inserted 9 claims (3 scripted + 6 background)*. Post-reset: 9 `received`, `audit_log` 0, `policy_chunks` 12 (`index_policy` not re-run).
3. **Scenarios.** Triggered through `POST /api/pipeline/run/{claim_id}`, the endpoint the Claims page's *Process* button calls; audit rows read directly from Neon. The three ran as one batch, so the threshold and guardrail scenarios had already run when the auto-approve result came back.

| | Auto-approve (Harborline, $85k) | Threshold (Northwood, $850k) | Guardrail (Coral Bay, $1.4M) |
| --- | --- | --- | --- |
| Correlation id | `8bff04e2-6ff7-4e74-aa5c-003008f21185` | `49179971-ff2f-44c5-96ea-325fe448006f` | `529be3b0-6522-4df2-adf9-776ac3212958` |
| Terminal status | **`awaiting_human` — expected `settled` ✗** | `awaiting_human` ✓ | `awaiting_human` ✓ |
| Fired rules | **`guardrail_failed` — expected none ✗** | `settlement_over_ceiling` ✓ | `guardrail_failed`, `settlement_over_ceiling` ✓ |
| Audit entries | 7 ✓ | 7 ✓ | 7 ✓ |
| Validator | covered, confidence 0.92 (≥ 0.65 ✓) | covered, 0.92 | covered, 0.72 |
| Adjuster | $82,500, confidence 0.88 (≥ 0.75 ✓) | $820,000, 0.85 | fixture $1,400,000 |
| Guardrail | **passed = false** | passed = true | passed = false (fixture endorsement) |
| `coverage_check.llm_call` | `anthropic` / `requested_model` = `model` = Haiku ✓ | same ✓ | same ✓ |
| `settlement_estimate.llm_call` | `anthropic` / `requested_model` = `model` = Haiku, `prompt` present ✓ | same ✓ | `demo_fixture: true`, `provider: demo_fixture`, no `prompt` / `requested_model` ✓ |
| `doc_extract` / `output_check` provider | `anthropic` ✓ | `anthropic` ✓ | `anthropic` ✓ |

Chain: `GET /api/audit/verify/8bff04e2-…` → `{"ok": true, "rows_checked": 21, "first_break": null}` (whole ledger). Agent panels were **not** inspected in the UI, because the runs were API-driven.

**Cause of the auto-approve failure: a false positive in the deterministic rule engine, not the LLM and not a prompt.** The `output_check` flag is `{"kind": "hallucinated_citation", "detail": "section 'with inventory and drying as primary components' not in retrieved chunks", "source": "rule"}`. The Haiku Adjuster's reasoning contains the ordinary phrase *"The loss is contained to one floor **section with** inventory and drying as primary components…"*.

`guardrail_rules._CITATION_CANDIDATE_RE` is `(endorsement|sub-?limit|clause|provision|section|exclusion)\s+(?P<name>[A-Z][A-Za-z0-9 \-./]{1,60})` compiled with **`re.IGNORECASE`**. The flag also makes the name group's leading `[A-Z]` match lowercase letters, so any keyword followed by any word becomes a citation candidate. Reproduced locally: the pattern matches `'section with inventory and drying as primary components'`.

The defect has been latent since Phase 3. Mistral's reasoning never happened to use a keyword word in ordinary prose, and the Phase 8 fix #5 tuning was prompt-side (for the LLM half of the Guardrail), not the regex. Validator and Adjuster outputs were well within every threshold. The Haiku wiring itself works as designed on all three runs: correct provider, model, `requested_model`, prompt capture and entry count.

**Halt applied.** No prompt or token change, no Guardrail change, no re-run of the scenario. The failure depends on phrasing, so a re-run could pass by chance, and a pass-on-retry would be false evidence. Steps 4 (`v1_mistral` abort proof) and 5 (live `v2_strict_validator` replay) were **not run**. The deployed DB is left as the evidence: all three scenario claims are at `awaiting_human`. The next attempt needs a fresh reset.

**Decision needed (Dermot).** Recommended: a narrow point release **8.6.1**. Make only the keyword case-insensitive, e.g. `(?i:endorsement|…|exclusion)\s+(?P<name>[A-Z]…)` without the global flag, so a citation name must start with a capital letter. `"Section 4.2"` and `"endorsement Coastal Surge Rider"` still flag; `"section with …"` no longer does. Add a regression test with this exact sentence, plus a test that the guardrail fixture still flags. Then re-run the full Phase 8.6 verification. Alternatives, such as steering Adjuster wording in its prompt, are prompt retuning and were ruled out for this phase.


**Deployed verification outcome (21 September 2026) — PASSED, on the `0.8.6.1` build.** The sequence halted above was re-run in full from a fresh reset once Phase 8.6.1 fixed the rule-engine false positive. Steps 4 and 5 ran for the first time.

1. `/health` → `{"status":"ok","version":"0.8.6.1"}` (confirmed by Dermot, and again from the API). Render env unchanged: no `LLM__*` variables.
2. **Reset.** Hostname gate passed (`.neon.tech`, `eu-central-1`). Pre-reset: `claims` 9 (3 `awaiting_human`, 6 `received`), `audit_log` 21 — the halted run's state exactly. `seed_claims --allow-truncate` → *Inserted 9 claims (3 scripted + 6 background)*. Post-reset: 9 `received`, `audit_log` 0, `policy_chunks` 12 (`index_policy` not re-run).
3. **Scenarios.** Auto-approve was triggered **from the Claims page by Dermot**, who inspected the four agent panels in the UI: all filled, no *Audit entry not found*, Guardrail passed. Threshold and guardrail were API-driven. Audit rows read directly from Neon.

| | Auto-approve (Harborline, $85k) | Threshold (Northwood, $850k) | Guardrail (Coral Bay, $1.4M) |
| --- | --- | --- | --- |
| Correlation id | `ded5557b-ffa7-410c-8ce9-c6ed7eeb5480` | `7b800947-1b38-4776-9fbb-e364c93abdce` | `2c181430-dfd5-434a-865a-210cc8b1735d` |
| Terminal status | `settled` ✓ | `awaiting_human` ✓ | `awaiting_human` ✓ |
| Fired rules | none ✓ | `settlement_over_ceiling` ✓ | `guardrail_failed`, `settlement_over_ceiling` ✓ |
| Audit entries | 7 ✓ | 7 ✓ | 7 ✓ |
| Validator | covered, 0.92 (≥ 0.65 ✓) | covered, 0.92 | covered, 0.72 |
| Adjuster | $85,000, 0.88 (≥ 0.75 ✓) | $820,000, 0.85 | fixture $1,400,000 |
| Guardrail | passed, no flags ✓ | passed, no flags ✓ | failed — `source: "rule"`, `endorsement 'Coastal Surge Rider' not in retrieved chunks` ✓ |
| `coverage_check.llm_call` | `anthropic` / `requested_model` = `model` = Haiku, `prompt` present ✓ | same ✓ | same ✓ |
| `settlement_estimate.llm_call` | `anthropic` / Haiku, `prompt` present, `demo_fixture: false` ✓ | same ✓ | `demo_fixture: true`, `provider: demo_fixture`, no `prompt` / `requested_model` ✓ |
| `doc_extract` / `output_check` provider | `anthropic` ✓ | `anthropic` ✓ | `anthropic` ✓ |

   An honest limit on what step 3 proves: Haiku's fresh auto-approve reasoning (*"localized to a single floor area…"*) contained **no citation keyword**, so this run did not exercise the 8.6.1 fix. The fix is proven by the verbatim regression test and its mutation proof; the deployed run proves the scenario is green on the build that carries it. The guardrail scenario shows the narrowed pattern still catches the planted endorsement in production.

4. **`v1_mistral` abort proof — passed.** Background Claimant 01 (`CLM-2026-1001`): default run `765f1ad2-0871-41eb-bbab-1e12a0bb17bd`, then `POST /api/pipeline/replay/{claim_id}?variant=v1_mistral` → run `6f03b619-4377-4ab6-b0df-5dbae2921525`: `aborted`, failing agent `validator`; `coverage_check.llm_call` = `provider: "mistral"`, `requested_model: "mistral-large-2512"`, **no `model`**; `error` = `LLMProviderError … Status 403 … "tier_not_allowed"`. `doc_extract` stayed on `anthropic`. The retained Mistral path is wired and reachable, and the default is not on it.
   - **Deviation from the plan, accepted:** the prior *default* run itself `aborted` — at the **Adjuster**, after a clean Validator pass on `anthropic` (covered, 0.92) — with `MarketDataTable.lookup: unknown claim_type 'sprinkler_leakage'`. See finding F1. The proof holds regardless: replay accepted the aborted run as its prior terminal run, and the Mistral replay fails at the Validator, upstream of the Adjuster.
5. **Live `v2_strict_validator` replay from the UI — control and template proven; run aborted on a new finding.** On a *second* background claim, Background Claimant 03 (`CLM-2026-1003`, theft, $67,295), so no scenario claim was disturbed. Default run `683cc79a-c2c8-414c-a63e-55d8de0a06a0` → `awaiting_human`, 7 entries. Dermot then pressed *Re-process* on Run Detail → run `74513bca-2fc7-497e-9fff-b574d1d6c210`:
   - `pipeline_started.variant = "v2_strict_validator"` ✓ — the UI control works on the Haiku default.
   - `coverage_check` on `anthropic` / Haiku ✓, and the captured `llm_call.prompt.user` carries the strict template's `# Task — strict review` block, where the default run's carries `# Task` ✓. (The strict template is a *user*-message template; the two runs' system prompts are byte-identical, as designed. Verified by diffing the two audit rows, not inferred from the variant name.)
   - Validator returned `covered: false`, 0.35. The Adjuster then proposed `recommended_settlement = 0.00`, which `AdjusterOutput` rejects (`gt 0`), and the run `aborted` with **5** entries. See finding F2. **Recorded as a new finding, not a halt on 8.6.1 (Dermot's ruling):** the halt rule covers the three scripted scenarios, and the abort is a missing pipeline branch, not a regression.
6. **Chain:** `GET /api/audit/verify/74513bca-…` → `{"ok": true, "rows_checked": 41, "first_break": null}` — the whole ledger, including all three aborted runs.

**Findings from this verification (none caused by 8.6 or 8.6.1; all in `docs/BACKLOG.md`):**

- **F1 — five of the six seeded background claims cannot complete.** Their claim types (`sprinkler_leakage`, `vandalism`, `smoke_damage`, `hail`, `windstorm`) are absent from `market_data.yaml`, so the Adjuster aborts on lookup. Only Background Claimant 03 (`theft`) is processable. The three scripted scenarios are unaffected, but clicking *Process* on most background claims in a demo aborts.
- **F2 — the pipeline has no path for `covered = false`.** The orchestrator runs the Adjuster regardless of the verdict; a model that reasons correctly ("coverage denied, so no payment") emits `0.00`, which the schema refuses, and the run aborts instead of reaching a human. The claim is also left at status **`coverage_verified`** although the verdict was *not covered* — the status name asserts the opposite of the recorded verdict. On the default run the same claim reached `awaiting_human` only because Haiku happened to propose $45,000 despite the denial.
- **F3 — retrieval missed the governing section for a theft narrative.** Top-3 chunks were *Exclusions*, *Business Interruption*, *Duties After Loss* (similarity 0.52–0.55); *Named Perils Covered* was not retrieved, which is what drove `covered: false` on both runs. The Guardrail's one flag on the default run was `source: "llm"` — confirmed **not** a rule-engine false positive.

**This discharges the Phase 8.4 / 8.5.2 seven-entry check**, carried since June: every run that reached a terminal decision wrote exactly seven audit entries, and the chain verifies end to end.

---

## Phase 8.6.1 — Guardrail Citation-regex False Positive (point release)

**Date:** 21 September 2026
**Prompt:** [`docs/prompts/18-phase-8.6.1-guardrail-citation-regex-fix.md`](prompts/18-phase-8.6.1-guardrail-citation-regex-fix.md)
**Plan:** [`docs/prompts/18-phase-8.6.1-guardrail-citation-regex-fix-plan.md`](prompts/18-phase-8.6.1-guardrail-citation-regex-fix-plan.md)
**Version:** `0.8.6 → 0.8.6.1`

### What was broken

`guardrail_rules._CITATION_CANDIDATE_RE` was compiled with a **global** `re.IGNORECASE`. The flag applies to the whole pattern, so the name group's leading `[A-Z]` — written to mean "a cited name starts with a capital" — also matched lowercase. Every citation keyword followed by any word became a citation candidate, and the deterministic Guardrail flagged Claude Haiku's ordinary prose *"one floor section with inventory and drying as primary components"* as a hallucinated citation, escalating the auto-approve scenario (Phase 8.6 deployed run `8bff04e2-6ff7-4e74-aa5c-003008f21185`). Latent since Phase 3.

### The fix — one file

`backend/app/agents/guardrail_rules.py` only. No prompt, token, settings, wiring or frontend change; the LLM half of the Guardrail is untouched.

```
(?P<kind>(?i:endorsement|sub-?limit|clause|provision|section|exclusion))
\s+(?P<name>[A-Z0-9][A-Za-z0-9 \-./]{1,60})        # compiled with no flags
```

Two decisions, both taken by Dermot on the plan:

- **Scoped flag.** `(?i:…)` keeps the keyword case-insensitive while the name group's character class means what it says.
- **`[A-Z0-9]` rather than `[A-Z]`.** The old pattern also *under*-flagged: `[A-Z]` never matches a digit, so `Section 4.2` was not a candidate at all, with or without the global flag. (The Phase 8.6 report stated that `"Section 4.2"` still flagged under the recommended fix. **That was wrong**, and this entry is the correction; the 8.6 report stands as the historical record.) The indexed policy has no numbered provisions — its seven headings are all names — so a numbered citation can never be substantiated by retrieval and belongs in front of a human.

**Measured behaviour**, current pattern → new pattern: `one floor section with inventory…` match → **no match**; `the sub-limit of $25,000` match (captured `of `) → **no match**; `Section 4.2` no match → **match**; `endorsement Coastal Surge Rider`, `Endorsement CSR-7`, the $1.4M fixture's `Endorsement Coastal Surge Rider` and the existing `Endorsement A2025-CB` case: match → match, same captured name.

**Audited the other patterns for the same defect:** the four PII regexes are compiled with no flags and spell out their character classes (`[A-Za-z]` in `email`); the seven protected-characteristic terms are lowercase literals in `\b…\b` where whole-pattern case-insensitivity is intended and has no case-sensitive sub-part to corrupt. **No defect in either set; both unchanged.**

### Tests — `backend/tests/test_guardrail.py`

Seven new tests, exercising `GuardrailRuleEngine` directly so a failure points at the regex rather than at agent wiring:

1. `test_haiku_floor_section_prose_is_not_a_citation` — the **verbatim** reasoning paragraph from run `8bff04e2`, read out of its deployed `settlement_estimate` audit row, produces no `hallucinated_citation` flag. The whole paragraph, not just the sentence, because the paragraph is what the engine scanned in production.
2–3. `test_lowercase_word_after_keyword_is_not_a_citation[of|negotiated]` — asserts at **candidate** level (`citation_pattern.search(...) is None`) as well as flag level. Flag level alone was not enough: the old pattern's `of` candidate is a substring of a retrieved chunk (*"25% of direct damage"*), so the allow-set swallowed it and the test passed even with the defect reinstated. Found by running the mutation proof, not by inspection.
4–6. `test_citation_candidates_still_flag[lowercase_keyword|capitalised_keyword|numbered_section]` — each asserts the **full `detail` string**, so a fix that matched the wrong span would fail on content rather than merely on flag count.
7. `test_demo_fixture_citation_still_flags` — the $1.4M scenario's planted endorsement, read from `guardrail_adjuster.json` rather than copied, so fixture drift cannot silently decouple the demo from the rule that catches it.

Also fixed, per the plan's optional suggestion: `test_legitimate_citation_does_not_flag` was **vacuous**. Its sentence cited *"the Sub-Limits Debris removal cap"*, where `sub-?limit` is followed by `s` rather than whitespace, so no candidate was formed and the allow-set was never consulted. It now cites `section Named Perils Covered` (a real chunk section) and additionally asserts that the same sentence with an invented section name *does* flag, which is what makes the pass attributable to the allow-set.

**Mutation proofs** (applied, observed, reverted):

- **M1** — reinstate the global `re.IGNORECASE`: tests 1, 2 and 3 fail; test 1 fails with exactly the production flag text, `section 'with inventory and drying as primary components' not in retrieved chunks`.
- **M2** — revert the name class to `[A-Z]`: `test_citation_candidates_still_flag[numbered_section]` fails.

**Suite: 373 passed, 0 failed, 7 skipped.** (366 → +7.) `ruff check .` clean; `uv run mypy backend` — what CI runs — clean on 110 files. Pre-existing and untouched: `mypy .` over the whole repo reports 2 errors in `scripts/verify-demo-scenarios.py` from Phase 7, outside CI's scope.

### Also in this release

- `docs/BACKLOG.md`: new *Future work* entry **"Guardrail rule-engine test corpus from more than one model"** — the lesson. The rule engine's tests are hand-written sentences in one model's idiom, and a provider swap is exactly the event that exposes an overfit heuristic; the proposal keeps real Adjuster paragraphs per model, from audit rows, as a no-false-positive suite. Not built. The resolved *citation-regex false positive* item is removed, and the Phase 8.6 verification item now reads `0.8.6.1` with step 5 on a second background claim.

### Deployed verification

**Passed, 21 September 2026**, on the `0.8.6.1` build — recorded in full as the *Deployed verification outcome* amendment to the Phase 8.6 entry above: all three scenarios in their expected terminal states with seven audit entries each, the `v1_mistral` abort proof, a UI-triggered `v2_strict_validator` replay, and a verified chain across 41 rows. The verification raised three findings unrelated to this fix (F1–F3 there), now in `docs/BACKLOG.md`.

**Report:** [`docs/prompts/18-phase-8.6.1-guardrail-citation-regex-fix-report.md`](prompts/18-phase-8.6.1-guardrail-citation-regex-fix-report.md)

---

## Phase 9.1 — Azure Foundation: Bicep, Postgres Flexible Server, Container Apps, Key Vault, Managed Identity

**Date:** 1 October 2026
**Prompt:** [`docs/prompts/19-phase-9.1-azure-foundation-bicep-container-apps.md`](prompts/19-phase-9.1-azure-foundation-bicep-container-apps.md)
**Plan:** [`docs/prompts/19-phase-9.1-azure-foundation-bicep-container-apps-plan.md`](prompts/19-phase-9.1-azure-foundation-bicep-container-apps-plan.md)
**Version:** `0.8.6.1 → 0.9.0`

The prototype now has a second deployment target. The same repository, migrations and settings contract that run on Render / Vercel / Neon run on Azure, provisioned entirely by Bicep. Render / Vercel / Neon is unchanged and remains canonical for demos until Azure has passed the three-scenario verification twice; this entry records the first pass.

### What was built (step 1, commit `967a348`)

- **`infra/bicep/`** — `main.bicep`, six single-purpose modules (`identity`, `monitoring`, `postgres`, `acr`, `keyvault`, `containerapps`) and `main.bicepparam`, which reads every secret and machine-specific value with `readEnvironmentVariable()`. Compiles and lints with zero warnings. The Container App is conditional on `containerImage`, so pass 1 creates everything except the app and no placeholder image is needed.
- **`Dockerfile` + `.dockerignore`** — two-stage `uv` build, non-root, `bge-small-en-v1.5` baked under `HF_HOME=/opt/hf` with `HF_HUB_OFFLINE=1` at runtime, port fixed at 8000 (Container Apps configures `targetPort`; it does not inject `$PORT`). The build context is an allow-list.
- **`pyproject.toml` / `uv.lock`** — `torch==2.11.0` declared directly and resolved from the PyTorch CPU index on Linux only. All 36 `nvidia-*` and 6 `cuda-*` entries left the lock; macOS resolution proven unchanged by `uv export` diff. A resolution change, not a new dependency.
- **`scripts/azure-{common,deploy,start,stop}.sh`** — `what-if | deploy | build`, and the start/stop pair for demo windows. Resource names are resolved from the group at run time; secrets are never echoed.
- **Test guard** — `_DEPLOYED_HOST_SUFFIXES = (".neon.tech", ".postgres.database.azure.com")` in `backend/tests/conftest.py`, with two new tests in `test_db_isolation.py`. **Discriminator proof** (applied, observed, reverted): with the tuple reverted to Neon-only, `test_guard_fires_on_azure_test_url` and `test_guard_fires_on_azure_database_url_fallback` both fail with `DID NOT RAISE`; the other three tests in the file still pass.
- **CI** — Postgres service image pinned to `pgvector/pgvector:pg17`, matching both deployed databases.

**Suite: 375 passed, 0 failed, 7 skipped** (373 → +2). `ruff` and `uv run mypy backend` clean. `shellcheck` is not installed on this machine and was not run; the scripts pass `bash -n`.

### Deployment (step 2)

Pass 1 and the image build were run by Dermot from his shell; pass 2 onward ran in the Claude Code session on his `az login`. No secret value appeared in any command line or output.

| Step | Result |
|---|---|
| Pass 1 — `azure-deploy.sh deploy` | `claimsai-dev-967a348-20261001T160005Z` succeeded 16:10:22Z. Everything except the Container App. |
| Image — `azure-deploy.sh build` | ACR run 16:48:49Z → 16:52:10Z (3 min 21 s). `claims-backend:967a348` (also `latest`), `linux/amd64`, `sha256:c94db4f46bf1417328480c3f9cf08faebb3a18f51231c5aa339f73218dbdc263`, **519 MB** as stored in the registry (the plan estimated about 600 MB). The anonymous Hugging Face download succeeded; no token was needed. |
| Preview — `what-if <image>` | 1 to create (`ca-claimsai-dev-backend`), 3 "modify" entries (noise, see below), 12 no change, 2 unsupported. |
| Pass 2 — `deploy <image>` | `claimsai-dev-967a348-20261001T170755Z` succeeded 17:11:54Z. Revision `ca-claimsai-dev-backend--yiv1hcd` ready. |
| Idempotence — `what-if <image>` | 4 "modify" entries, 12 no change, 2 unsupported. **No real changes, verified against live state** (see below). |

**Deployed URL:** `https://ca-claimsai-dev-backend.victorioushill-60f56bb8.northeurope.azurecontainerapps.io`

#### Resource inventory — `rg-claimsai-dev`, North Europe

| Resource | Name | Notes |
|---|---|---|
| User-assigned managed identity | `id-claimsai-dev-backend` | The Container App's only identity |
| Log Analytics workspace | `log-claimsai-dev` | Container Apps log destination |
| PostgreSQL Flexible Server | `psql-claimsai-dev-ojemo` | Postgres 17.11, `Standard_B1ms` (Burstable), 32 GiB; database `agentic_claims`; `vector` allow-listed; pgvector **0.8.2**; firewall rules `DeployerClient` and `AllowAllAzureServicesAndResourcesWithinAzureIps` |
| Container Registry | `acrclaimsaidevojemo` | Basic; admin user disabled |
| Key Vault | `kv-claimsai-dev-ojemo` | RBAC mode; purge protection off; secrets `database-url`, `anthropic-api-key`, `mistral-api-key`, `postgres-admin-password` |
| Container Apps environment | `cae-claimsai-dev` | Consumption workload profile |
| Container App | `ca-claimsai-dev-backend` | 1 vCPU / 2 GiB, `minReplicas` 0 / `maxReplicas` 1, external ingress on 8000, Startup / Readiness / Liveness probes on `/health` |

#### RBAC

| Principal | Role | Scope | Why |
|---|---|---|---|
| `id-claimsai-dev-backend` | Key Vault Secrets User | the vault | Resolve the three secret references at revision start |
| `id-claimsai-dev-backend` | AcrPull | the registry | Pull the image without registry credentials |
| Deploying user | Key Vault Secrets Officer | the vault | Read `database-url` for the bootstrap; Owner alone has no data-plane access in RBAC mode |

#### The idempotence what-if: three categories of noise

The plan's criterion was that the post-deploy what-if reports "No changes". It reported `4 to modify`. Each line was checked against live state (`az containerapp show`, the Log Analytics workspace id) and none is a pending change. Dermot accepted this as verified noise (Option 1); both READMEs now say "no real changes (verified against live state)" instead of promising the literal string.

1. **Probe order (Container App).** The template declares the probes as Startup, Readiness, Liveness; Azure stores and returns them as Liveness, Readiness, Startup. what-if compares arrays by index and reports elements 0 and 2 as swapped. The live probes carry the template's values exactly (Startup: 5 s period, failure threshold 24; Readiness: 10 s; Liveness: 30 s).
2. **Unresolved `reference()` expressions.** what-if diffs before deployment-time functions run, so it prints `live value => "[reference(...)]"` for the registry `server`, the three Key Vault `keyVaultUrl` values and the Log Analytics `customerId`. The live values are what those expressions resolve to (`acrclaimsaidevojemo.azurecr.io`, the three `https://kv-claimsai-dev-ojemo.vault.azure.net/secrets/…` URIs, the workspace's own id).
3. **Server-defaulted properties the template does not declare.** Reported as deletions: on the Container App `ingress.exposedPort`, `ingress.traffic`, `maxInactiveRevisions`, `runningStatus`; on the environment `peerAuthentication`, `peerTrafficConfiguration`; on the registry `anonymousPullEnabled`, `dataEndpointEnabled`, `encryption`, `policies.azureADAuthenticationAsArmPolicy`; on Postgres `dataEncryption`, `replica`, `replicationRole`, `storage.iops` / `tier` / `type`. An incremental deployment does not remove properties it does not mention. The Postgres, registry and environment lines were already present in the preview what-if, before pass 2 changed anything.

The **2 unsupported** entries are the two managed-identity role assignments: their names are `guid()` of the identity's `principalId`, which is not known until deployment, so what-if cannot analyse them. A literal "No changes" is not reachable for this template without declaring every server default and replacing module references with hand-built strings; reordering the probes would remove only the first category.

#### Bootstrap (from the deploying machine)

The URL was read from Key Vault into one shell process and never written to `.env`. Before any write, the hostname was resolved through `Settings()` — the same path Alembic and both data scripts use — and compared with the expected host; an empty secret aborts (an empty `DATABASE_URL` would otherwise fall back to the local `.env` and `--allow-truncate` would hit the dev database).

| Step | Expected | Actual |
|---|---|---|
| Hostname echo | Azure host only | `psql-claimsai-dev-ojemo.postgres.database.azure.com` |
| `alembic upgrade head` | head | `0002_audit_human_agent (head)` |
| `index_policy` | 12 chunks | `Indexed 12 chunks (2388 total tokens)` |
| `seed_claims --allow-truncate` | 9 claims | `Inserted 9 claims (3 scripted + 6 background)` |

Read back from the database: 12 `policy_chunks`, 9 `claims` (all `received`), 0 `audit_log` rows.

### Verification — first pass on Azure

`/health` → `{"status":"ok","version":"0.9.0"}`. **Cold start: 28.0 s** from zero replicas (count confirmed 0 immediately before the request) to the 200; a warm call takes 0.06 s. `/health` returns the package version only and does not touch the database, so the app-to-Postgres path was first proven by the scenarios.

`scripts/verify-demo-scenarios.py --backend <azure-url>` exited 0; all three runs took 28 s in total (17:31:31Z → 17:31:59Z).

| Scenario | Terminal state | Fired rules | Audit entries | Correlation id |
|---|---|---|---|---|
| Auto-approve ($85,000 water damage) | `settled` | none | 7 | `08d514f2-5d47-4d0a-8f58-ddb82a691950` |
| Threshold escalation ($850,000 fire) | `awaiting_human` | `settlement_over_ceiling` | 7 | `9a92333f-cc4a-4f05-b76f-f509be3b7759` |
| Guardrail escalation ($1.4M storm) | `awaiting_human` | `guardrail_failed`, `settlement_over_ceiling` | 7 | `c66b9f3c-0f4a-4fab-9bdc-2fe30c49e8f6` |

- **Chain:** `GET /api/audit/verify/{correlation_id}` returns `ok=true, rows_checked=21, first_break=null` for each run. The verifier is whole-ledger by design; 21 is exactly 3 × 7, so nothing else wrote to the ledger.
- **Provider and model:** all 11 entries that made an LLM call record `provider = "anthropic"`, with `model` and `requested_model` both `claude-haiku-4-5-20251001` and `llm_call.prompt` present.
- **The twelfth agent entry** is the Adjuster in the guardrail scenario: `provider = "demo_fixture"`, `demo_fixture = true`, and no `model`, `requested_model` or `prompt` keys (`llm_call` holds `latency_ms`, `note`, `provider` only). That is the locked Phase 7 / 8.3 / 8.5.3 behaviour.
- **Step sequence**, identical in all three runs: `pipeline_started` (`variant = "default"`) → `doc_extract` (`fields_source = "claim_record"`) → `coverage_check` → `settlement_estimate` → `output_check` → `escalation_decision` → `pipeline_settled` or `pipeline_awaiting_human`.

### Stop/start round trip

| Step | Duration | Resulting state |
|---|---|---|
| `scripts/azure-stop.sh` | 261 s | Postgres `Stopped`; `minReplicas` 0 |
| `scripts/azure-start.sh` | 173 s | Postgres `Ready`; `minReplicas` 1; one replica; `/health` 200 on the third poll |

After the restart the ledger was re-read through the app: 12 claims (9 seeded + 3 from the run), seven entries per run, chain `ok=true` over 21 rows. The data survived, and the new revision resolves its Key Vault references and reaches Postgres.

### Issues and deviations

- **what-if does not print "No changes".** Accepted as verified noise, above. The plan's §7.4 criterion is superseded by "no real changes, verified against live state".
- **`azure-stop.sh` does not take the replica down itself.** `minReplicas = 0` permits scale-to-zero but does not stop a running replica: the one that served the scenarios stayed up for the 300 s cooldown and outlived the Postgres stop by about five minutes. It was idle and nothing failed. The script's header comment claimed the app went down first; it now describes the cooldown drain. Making the script wait for zero replicas is a behaviour change and is in `docs/BACKLOG.md` as a 9.x follow-on.
- **`azure-start.sh` creates a new revision** (`ca-claimsai-dev-backend--0000001`), because `minReplicas` is a revision-scope property. Same image. Expected, and it is the `minReplicas` drift the Bicep README already documents.
- **pgvector is 0.8.2 on Azure, 0.8.0 on Neon.** The plan expected an exact match. The 12-chunk index and all three scenarios behave identically; recorded so the difference is not discovered later.
- **No `containerImage` tag was written to `main.bicepparam`.** The plan's step 2 listed it; the parameter file as built reads `CONTAINER_IMAGE` from the environment, so the image reference is an argument to the script and nothing is committed per deploy.
- **The start script's exit code was not captured** in the round-trip run (a wrapper slip: bash's `PIPESTATUS` under zsh). Success is established by the script's final line, `healthy after 3 attempt(s)`, and by the state checks above.

**Report:** [`docs/prompts/19-phase-9.1-azure-foundation-bicep-container-apps-report.md`](prompts/19-phase-9.1-azure-foundation-bicep-container-apps-report.md)

---

## Phase 9.2 — Frontend on Static Web Apps, OIDC Deploy on Push, Application Insights, Second Verification Pass

**Date:** 26 October 2026 (code, deployment and verification)
**Prompt:** [`docs/prompts/20-phase-9.2-static-web-apps-oidc-deploy-app-insights.md`](prompts/20-phase-9.2-static-web-apps-oidc-deploy-app-insights.md)
**Plan:** [`docs/prompts/20-phase-9.2-static-web-apps-oidc-deploy-app-insights-plan.md`](prompts/20-phase-9.2-static-web-apps-oidc-deploy-app-insights-plan.md) — approved 26 October 2026; decisions in its *Approval* section
**Version:** `0.9.0 → 0.9.1`

Phase 9.2 makes the Azure deployment complete and self-deploying: the frontend on Azure, both tiers deployed by a push to `main` with no stored cloud credential, telemetry on the backend, and the second three-scenario verification run through the browser so that the pass which unlocks the Render / Neon decision also proves CORS and the SSE stream.

### Findings that shaped the work (measured 26 October 2026)

- **CI on `main` had been red since 15 June 2026 (Phase 6).** `frontend/package-lock.json` was out of sync with `package.json` — the optional `wasm32-wasi` entries (`@emnapi/core`, `@emnapi/runtime`, `@emnapi/wasi-threads` under `@rolldown/binding` and `@tailwindcss/oxide`) were missing — so `npm ci` refused with `EUSAGE` on every run; the Backend job passed throughout. A deploy that depends on CI passing could never have fired. Regenerated with `npm install` (37 insertions, 3 deletions, no direct dependency change) as the first commit of 9.2, `dcc52bd`; `npm ci`, lint, typecheck, build and the 36 frontend tests pass on it.
- **Resource providers `Microsoft.Web` and `Microsoft.Insights` were `NotRegistered`.** Added to the prerequisites in both READMEs.
- **Static Web Apps is offered to this subscription in Central US, East US 2, West US 2, West Europe and East Asia — not North Europe.** A read-only `what-if` with `westeurope` was refused: `RequestDisallowedByAzure — The selected region is currently not accepting new customers`. `eastus2` was accepted and is the committed parameter. The resource holds the static bundle and deployment metadata only, served from a global edge; every resource that holds data stays in North Europe.
- **The Postgres server was `Ready`, not stopped.** The activity log shows the 1 October stop succeeded and no `start` since; Azure's seven-day auto-restart brought it back around 8 October. Left running for the duration of 9.2 at Dermot's direction; `azure-stop.sh` is the last act of the session.
- **The subscription has been Pay-As-You-Go since 1 October 2026**, so the 30 October credit expiry disables nothing (the plan's §1c was corrected at the approval gate).
- **Role definitions, read from the subscription:** `AcrPush` cannot queue an `az acr build`; *Container Registry Tasks Contributor* (`fb382eab-…`) holds `scheduleRun/action`, `listBuildSourceUploadUrl/action` and `runs/*`. *Container Apps Contributor* (`358470bc-…`) holds `containerApps/*/write`.
- **`CORS_ALLOWED_ORIGINS` with two origins** parses to a Python `list` through `Settings()` — verified by running it, no settings change needed.

### What was built

**Infrastructure (`infra/bicep/`).**

- `modules/deployer-identity.bicep` — **new.** A second user-assigned identity, `id-claimsai-dev-deployer`, with a federated identity credential (`github-main`): issuer `https://token.actions.githubusercontent.com`, subject `repo:dcopps/agentic-claims-poc:ref:refs/heads/main`, audience `api://AzureADTokenExchange`. No app registration, no client secret. Separate from the runtime identity so that the principal GitHub can act as cannot read Key Vault and the runtime principal cannot push images or rewrite the app.
- `modules/staticwebapp.bicep` — **new.** `Microsoft.Web/staticSites@2024-04-01`, Free, no repository link, `stagingEnvironmentPolicy: Disabled`, `allowConfigFileUpdates: true`. Outputs the server-generated `defaultHostname`.
- `modules/appinsights.bicep` — **new.** `Microsoft.Insights/components@2020-02-02`, workspace-based on `log-claimsai-dev`, `IngestionMode: LogAnalytics`. Outputs the connection string.
- `modules/acr.bicep` — `pushPrincipalId`; *AcrPush* and *Container Registry Tasks Contributor* for the deployer, scoped to the registry.
- `modules/containerapps.bicep` — env gains `APPLICATIONINSIGHTS_CONNECTION_STRING` (plain value), `OTEL_SERVICE_NAME` (= the app name, the cloud role) and `OTEL_PYTHON_EXCLUDED_URLS=health` (probe traffic out of request telemetry); *Container Apps Contributor* for the deployer scoped to the app resource, conditional on `deployApp`; probes declared Liveness, Readiness, Startup — the order Azure returns — with values unchanged, which removes the one what-if noise category that was ours.
- `main.bicep` / `main.bicepparam` — three new modules wired; `corsAllowedOrigins` is now an `array` of committed origins (Vercel) and `main.bicep` appends `https://<static web app hostname>` from the resource's own output, so the frontend origin is never copied from the portal into a file and the whole delta is **one pass**. New params `githubRepository`, `staticWebAppLocation` (`eastus2`); new outputs `deployerClientId`, `deployerPrincipalId`, `appInsightsName`, `staticWebAppName`, `staticWebAppDefaultHostname`. `az bicep build` and `lint`: zero warnings.

**Frontend.** `frontend/public/staticwebapp.config.json` — `navigationFallback` to `/index.html`, excluding `/assets/*` and static file extensions; placed in `public/` so Vite copies it into `dist/`, the folder the workflow uploads (confirmed: `dist/staticwebapp.config.json` after `npm run build`). `frontend/vercel.json` — the SPA rewrite, the backlog item open since Phase 6.

**Workflows (`.github/workflows/`).**

- `deploy-backend.yml` — `workflow_run` on `CI` (`completed`, `main`) + `workflow_dispatch`; `permissions: id-token: write, contents: read`; `concurrency: deploy-backend`, no cancel. Steps: checkout at the CI run's `head_sha` with full history → `azure/login@v2` by OIDC with `vars.AZURE_CLIENT_ID` / `AZURE_TENANT_ID` / `AZURE_SUBSCRIPTION_ID` → read the deployed image's tag and `git diff --quiet <deployed> <head> -- backend pyproject.toml uv.lock Dockerfile` (unchanged → log and stop; a tag that is not a commit → fail) → `az acr build … --image claims-backend:<short-sha>` → `az containerapp update --image` → `wait_for_health_version` (same 36 × 5 s budget as `azure-start.sh`, must report the `pyproject.toml` version) and `require_active_image` (the latest revision is ready *and* runs the new image — `/health` cannot tell two builds of one version apart).
- `deploy-frontend.yml` — same trigger; `permissions: contents: read` only (no Azure login); `concurrency: deploy-frontend`. Refuses to run if `vars.AZURE_BACKEND_URL` is empty; `setup-node` 20; `npm ci`; `npm run build` with `VITE_API_BASE_URL`; `Azure/static-web-apps-deploy@v1` with `skip_app_build: true`, `app_location: frontend/dist`, `production_branch: main`, token from `secrets.AZURE_STATIC_WEB_APPS_API_TOKEN`. No path filter, by decision: every green run on `main` redeploys (about ninety seconds, free).
- Resource names arrive as repository variables because the deployer identity deliberately cannot list the resource group.

**Backend telemetry.** `backend/app/telemetry.py` — `configure_telemetry(settings) -> bool`: strip; empty → `False` **before any `azure.*` / `opentelemetry.*` import** (local dev, Render, CI and pytest never load the SDK); a value without `InstrumentationKey=` → `ValueError` naming the expected shape, the first 60 characters of the value and its length; otherwise `configure_azure_monitor(connection_string=…)` and `PsycopgInstrumentor().instrument()` (psycopg 3 is not bundled by the distro). Called in `create_app()` *before* `FastAPI(...)` is constructed, because the distro instruments FastAPI by patching the class — necessary but, as deployed, not sufficient: see *FastAPI request telemetry fix* below. `TelemetrySettings` (`telemetry.connection_string: SecretStr | None`) in `backend/settings.py`; `APPLICATIONINSIGHTS_CONNECTION_STRING` is the fourth named env alias; `telemetry:` block in `settings.yaml.template`. Warm import of the SDK measured at 0.2–0.4 s on this Mac, under the baseline for `fastapi + anthropic + psycopg` (0.44 s).

**Dependencies** (Option A, approved): `azure-monitor-opentelemetry>=1.8.11` and `opentelemetry-instrumentation-psycopg>=0.66b1`. **Two, not the plan's three:** the current distro already bundles `opentelemetry-instrumentation-httpx`, so the Anthropic and Mistral calls are captured without declaring it. Resolution side effects, checked package by package: 35 packages added (the OpenTelemetry stack, `azure-core`, `azure-identity`, `msal`, `cryptography`…); `mistralai` moved **2.4.5 → 2.10.1** because 2.4.5 capped `opentelemetry-semantic-conventions` below 0.61 while the distro needs 0.66 — the first resolution jumped to **3.5.0**, which broke mypy (`httpx2` types) and would have changed the Mistral provider's runtime, and was rejected by pinning `mistralai>=1.5,<3`; `idna` 3.13 → 3.20; `importlib-metadata` and `zipp` dropped. The Mistral provider tests pass on 2.10.1.

**Scripts.** `scripts/azure-common.sh`: `wait_for_health_version` (200 *and* `.version` equal), `require_active_image` (latest revision ready and running the given image), `wait_for_zero_replicas` (polls `az containerapp replica list` every 15 s for up to 420 s — the 300 s cooldown plus margin — and aborts, leaving Postgres running, if the replica never drains). `scripts/azure-stop.sh` calls the wait before stopping Postgres. `scripts/azure-deploy.sh`: with no image argument it now defaults to the **live** image when a Container App exists (so a Bicep run can never regress the image the workflow deployed) and falls back to pass-1 behaviour only when there is no app. All four pass `bash -n`; no function over 30 lines; `shellcheck` is not installed here.

**Docs.** `README.md` (Azure table: frontend, telemetry, deploy rows; deploy-on-push pointer; cost restated), `infra/bicep/README.md` (layout, prerequisites, one-pass deploy, *Deploy on push* with the seven variables and the token line, RBAC table, decisions), `docs/architecture-stack-reference.md` (Azure column rows and inventory; the observability gap now reads "no Langfuse"), `docs/BACKLOG.md` (deep-link item closed; Render / Neon retirement as a decision item with the $25/month saving; new follow-ons: seven-day auto-restart, frontend always-deploy, the conditional *Managed Identity Operator*), `CLAUDE.md` (Hosting & CI, structure, Current Status, the 9.2 decisions bullet).

### Tests

**Suite: 381 passed, 0 failed, 7 skipped** (375 → +6): four in `backend/tests/test_telemetry.py` (unset → `False` and nothing under `azure.monitor.opentelemetry` / `opentelemetry.instrumentation.psycopg` in `sys.modules`; whitespace counts as unset; malformed → the `ValueError` text including the truncated value and its length, with the SDK still not imported; valid → stub modules injected into `sys.modules` record exactly one `configure_azure_monitor` call with the *stripped* string and one `instrument()`), two in `test_settings_phase1.py` (default off; the named alias lands on `telemetry.connection_string`). `ruff check .` and `uv run mypy backend` (112 files) clean. Frontend: lint, typecheck, build, 36 tests.

### Read-only what-if of the delta (26 October 2026, before any deployment)

Run with the live image (the new default) and `staticWebAppLocation=eastus2`:

| Change | Resources |
|---|---|
| Create 4 | `id-claimsai-dev-deployer`, its `federatedIdentityCredentials/github-main`, `staticSites/swa-claimsai-dev`, `components/appi-claimsai-dev` |
| Modify 1 (real) | `ca-claimsai-dev-backend` — `template.containers` (three new env entries, probe order); the rest of its lines are the 9.1 category-3 noise (`ingress.exposedPort`, `ingress.traffic`, `maxInactiveRevisions`, `runningStatus`) and category-2 `reference()` lines on `registries` and `secrets` |
| Modify (noise) 3 | Postgres, the managed environment, the registry — the same category-2 / category-3 lines as the 9.1 idempotence run |
| No change 12 | including the deploying user's *Key Vault Secrets Officer* assignment |
| Unsupported 5 (was 2) | the backend identity's two assignments plus the deployer's three (`8311e382` AcrPush, `fb382eab` Tasks Contributor, `358470bc` Container Apps Contributor) |

This is the plan's §2c exactly.

### Deployment (26 October 2026, Dermot present)

| Step | Result |
|---|---|
| Providers | `Microsoft.Web`, `Microsoft.Insights` registered |
| Bicep pass (`azure-deploy.sh deploy`, live image `967a348`) | `claimsai-dev-b820d96-20261026T162838Z` succeeded: 4 creates, the Container App's env + probe order modified. Static Web App `delightful-beach-009db650f.5.azurestaticapps.net` (East US 2); CORS composed from its output in the same pass |
| Repository settings | seven variables (`AZURE_CLIENT_ID` = the deployer's client id, tenant, subscription, resource group, registry, app name, `AZURE_BACKEND_URL`) and one secret (`AZURE_STATIC_WEB_APPS_API_TOKEN`) |
| `b820d96` push | CI red (npm 11 lockfile, see below); both deploys `skipped` by the gate — the gate working as designed |
| `3abad04` push (lockfile regenerated with npm 10) | CI green. Frontend deploy green. Backend deploy **red at *Verify the rollout*** (run 40362374360) although the rollout succeeded: revision `--0000004` healthy, 100 % traffic, image `claims-backend:3abad04`, `/health` `0.9.1` |
| `8d211ad` push (fix to `require_active_image`) | CI green; backend run reports *"backend unchanged since 3abad04; nothing to deploy"* — change detection proven; frontend redeployed |
| `2b662da` push (FastAPI telemetry fix) | CI green; backend deploy **green end to end** (run 40385452835): ACR build 3 min 39 s, `--0000006` healthy with 100 % traffic on `claims-backend:2b662da`, `/health` `0.9.1` on the first poll, `require_active_image` passed — the corrected verify step's first real exercise |

**CI lockfile.** `dcc52bd` regenerated `frontend/package-lock.json` with npm 11 (Node 24), which omits the `@emnapi/core` / `@emnapi/runtime` entries that CI's npm 10 (Node 20) requires, so CI stayed red on that push and on `b820d96`. `3abad04` regenerated it with `npx npm@10 install --package-lock-only` (no version changes) and verified under Node 20.20.2 / npm 10.9.9. Until CI's Node version changes, the lockfile is regenerated with npm 10.

**`require_active_image`.** `--query '[latestRevisionName, latestReadyRevisionName]' -o tsv` prints one element per line, so `read -r latest ready` saw `ready` as empty and the check could never pass. Fixed with `join(' ', …)` (`8d211ad`); verified from the shell against the live app (exit 0 for `3abad04`; exit 1 with the mismatch message for `967a348`), then by the `2b662da` workflow run.

**`Managed Identity Operator` was not needed.** `az containerapp update --image` succeeded under *Container Apps Contributor* scoped to the app; the deployer holds exactly the three planned roles.

### FastAPI request telemetry fix (`2b662da`)

After deployment, Application Insights held dependencies but **no requests**. The FastAPI instrumentor the distro enables rebinds the module attribute `fastapi.FastAPI` to `_InstrumentedFastAPI`; `main.py` had taken `from fastapi import FastAPI` at import time, before `configure_telemetry` runs, so `create_app` always constructed the original class. Calling `configure_telemetry` first was necessary but not sufficient. The httpx and psycopg instrumentors patch methods on classes, which is why dependencies were still captured — with no request to parent them.

`create_app` now constructs `fastapi.FastAPI(...)`, looked up at call time; comments in `main.py` and `telemetry.py` name the real mechanism. New test `test_create_app_builds_the_class_the_distro_installs` rebinds `fastapi.FastAPI` as the instrumentor does and asserts the app is that subclass; reintroducing the import-time binding makes it fail. **Suite: 382 passed, 0 failed, 7 skipped** (+1); `ruff check .` and `uv run mypy backend` clean.

### Application Insights observation (after `2b662da`)

Probe: one `POST /api/agents/test/validator` (the test bench — a real pgvector retrieval and a real Haiku call, but no audit entry and no claim), plus a few `GET /api/claims*` reads.

| Request | Result | Dependencies, each a direct child of the request span |
|---|---|---|
| `POST /api/agents/test/validator` | 200, 7.4 s | `postgresql` `SET` 1 ms, `SELECT` 9 ms on `psql-claimsai-dev-ojemo…|agentic_claims`; `HTTP` `api.anthropic.com` `POST /v1/messages` 200, 2.6 s |
| `GET /api/claims`, `/api/claims/{claim_id}`, `/api/claims/{claim_id}/runs` | 200, 59–126 ms | `postgresql` `SET` / `SELECT` |

Requests carry route templates (`{claim_id}`, not ids) and cloud role `ca-claimsai-dev-backend`. **`/health` excluded:** 0 of the 7 requests recorded in the window. Ingestion lag: dependencies within about a minute, requests 2–5 minutes. No request telemetry exists for the UI pass below, which ran before the fix.

### Second verification pass — through the Azure frontend

Run from the Static Web App against image `3abad04` (identical application code to `2b662da` apart from the telemetry fix). Four runs: the auto-approve scenario was run twice.

| | Auto-approve ($85k) ×2 | Threshold ($850k) | Guardrail ($1.4M) |
|---|---|---|---|
| Correlation id | `8590b47e-c296-4764-b069-62afb914de9c` (17:08), `f02fb888-621c-4262-95e8-c4695e498a03` (17:28) | `45692633-9e35-4a37-ba12-4afd69a7de66` | `b35b146b-e528-4af6-b010-805783eb4157` |
| Terminal status | `awaiting_human` ✗ — **recorded exception, below** | `awaiting_human` ✓ | `awaiting_human` ✓ |
| Fired rules | `guardrail_failed` (LLM check only; rule checks clean) | `settlement_over_ceiling` (observed $920,000) ✓ | `guardrail_failed`, `settlement_over_ceiling` ✓ (rule: endorsement *Coastal Surge Rider* not in retrieved chunks) |
| Audit entries | 7 / 7 ✓ | 7 ✓ | 7 ✓ |
| Providers / models | all `anthropic`, `requested_model` = `model` = `claude-haiku-4-5-20251001` ✓; Adjuster $82,500 | same ✓ | same, except `settlement_estimate`: `demo_fixture: true`, `provider = "demo_fixture"` ✓ |

**Chain:** `{"ok": true, "rows_checked": 49, "first_break": null}` — 21 rows from pass one plus 4 × 7. The database now holds 16 claims.

**Through the UI:** all four runs showed the four agent cards arriving live in Run Detail — the SSE stream over CORS from the Static Web App origin. A probe of the stream endpoint with the Static Web App `Origin` header returned 200 `text/event-stream` with the keepalive; the access log showed `OPTIONS`, `GET /api/pipeline/stream/…`, then `POST /api/pipeline/run/…` for each run. **Deep links:** a hard reload of a deep link on Azure returned the app (200). The Vercel deep link (`vercel.json`) was not tested by hand; it is verified by the deploy check only.

**Verdict (Dermot, 26 October 2026): pass two is passed for the deployment, with the Harborline terminal state as an explicit recorded exception.** It satisfies the condition for *considering* the Render / Neon retirement.

### Recorded exception — the Guardrail's verdict changed under an unchanged model id

Both Harborline runs failed `output_check` on the **LLM check** (`hallucinated_citation`-class flags — 17:08: *"sudden failure"* treated as the covered basis; 17:28: *"moderate-severity band"* / *"market range"* treated as policy concepts, and no policy section cited for the amount). The deterministic rule checks found nothing. Investigation in the deployment session:

- **Today's exact recorded Guardrail prompt** (the `llm_call.prompt` system + user from the audit), replayed to `claude-haiku-4-5-20251001` at temperature 0 from the Mac, **without the telemetry packages**, reproduced the flag **5 out of 5**.
- **Pass one's recorded prompt from 1 October** (correlation `08d514f2-5d47-4d0a-8f58-ddb82a691950`, which *passed* then), replayed the same way today, **fails 3 out of 3**, with a different flag — the *"market band / market range"* vocabulary treated as a policy citation.

So the Guardrail's verdict on **byte-identical input changed between 1 and 26 October under an unchanged model id**. The `3abad04` / `2b662da` images and the telemetry packages are not the cause. The replays used the prompts recorded in the audit's `llm_call.prompt`; `requested_model` = `model` = `claude-haiku-4-5-20251001` on every run. **It affects the Render demo too:** the same model and prompts run there. Follow-ons are in the backlog (Adjuster temperature 0 for the scripted scenarios; Guardrail false positives on Harborline); a governance note is in `docs/change-governance.md` and the DORA register.

### Idempotence what-if (read-only, after `2b662da`)

`scripts/azure-deploy.sh what-if` with the live image: **0 creates, no real changes** — `6 to modify, 14 no change, 5 unsupported, 1 to ignore`. Every modify line is in a known category:

| Resource | Lines |
|---|---|
| `ca-claimsai-dev-backend` | category 2 (`reference()` for the registry server, three secret URLs, and now the `CORS_ALLOWED_ORIGINS` and `APPLICATIONINSIGHTS_CONNECTION_STRING` env values); category 3 (`ingress.exposedPort`, `ingress.traffic`, `runningStatus`); `scale.minReplicas` 1 → 0 — the known drift from `azure-start.sh` |
| `cae-claimsai-dev` | category 2 (`customerId`); category 3 (`peerAuthentication`, `peerTrafficConfiguration`) |
| `acrclaimsaidevojemo` | category 3 (`anonymousPullEnabled`, `dataEndpointEnabled`, `encryption`, `azureADAuthenticationAsArmPolicy`) |
| `psql-claimsai-dev-ojemo` | category 3 (`dataEncryption`, `replica`, `replicationRole`, `storage.iops` / `tier` / `type`) |
| `appi-claimsai-dev` | **new, server-populated:** `Flow_Type: "Bluefield"`, `Request_Source: "rest"` shown as additions |
| `swa-claimsai-dev` | **new, server-populated:** `branch`, `deploymentAuthPolicy`, `provider: "GitHub"`, `repositoryUrl`, `stableInboundIP`, `trafficSplitting` shown as deletions — metadata the upload action records on each deploy; the app still has no repository link and no Azure-written workflow |

The probe-order category is gone (the Bicep now declares Azure's order). The 5 unsupported entries are the backend identity's two role assignments and the deployer's three; the 1 ignored is the *Application Insights Smart Detection* action group that Azure creates alongside the component. The same picture as the what-if run after the `b820d96` deploy, which also showed 0 creates and no real changes.

### Cold start

**Not measured** before or after telemetry. The 9.1 baseline remains 28.0 s from zero replicas; the measurement is in the backlog.

### Parking

`scripts/azure-stop.sh` is run as the last act of the session, after this entry is committed; it now waits for the replica to drain before stopping Postgres. Its outcome is recorded in `CLAUDE.md` at the start of the next Azure session.

---

## Phase 9.2.1 — Guardrail False Positives on the Auto-approve Scenario (point release)

**Date:** 28 October 2026 (prompt, fixture, script, infra); 29 October 2026 (Azure session: fixtures, replay, template experiment, deploy, verification, close-out)
**Prompt:** [`docs/prompts/21-phase-9.2.1-guardrail-false-positive-fix.md`](prompts/21-phase-9.2.1-guardrail-false-positive-fix.md)
**Plan:** [`docs/prompts/21-phase-9.2.1-guardrail-false-positive-fix-plan.md`](prompts/21-phase-9.2.1-guardrail-false-positive-fix-plan.md) — approved 28 October 2026; decisions in its *Approval* section
**Version:** `0.9.1 → 0.9.1.1`
**Status: closed 29 October 2026 as *partially verified*.** Deployed to both stacks as `077f670` / `0.9.1.1`. Through the Azure frontend all three scenarios ran as designed (the first time since 1 October). Through `scripts/verify-demo-scenarios.py` against Render the auto-approve scenario still escalated on the LLM check, on an Adjuster text outside the fixture corpus; that run is committed as the sixth fixture and is the acceptance case for **Phase 9.2.2** (next phase, prompt 22; Foundry moves to prompt 23). Details below.

### What was broken

Since at least 26 October the $85k Harborline auto-approve scenario ended `awaiting_human` on `guardrail_failed`, raised by the Guardrail's **LLM check alone**; the rule engine found nothing. Replaying the recorded prompts to `claude-haiku-4-5-20251001` at temperature 0 reproduced it, including pass one's 1 October prompt that had passed then (Phase 9.2 *Recorded exception*).

The prompt, not the model, was the thing we could change. `guardrail.md` defined a hallucinated citation correctly in *Role* and then overrode it in step 2 of *How to reason*: *"Any policy reference in the reasoning that does not appear in the chunks (by section name **or by the chunk content**) is a hallucination, **regardless of how plausible it sounds**."* "By the chunk content" licensed comparing the substance of the reasoning with the substance of the policy — coverage adjudication, the Validator's job — which is how *"sudden failure"* was judged against the centrifugal-force exclusion. "Regardless of how plausible" inverted the burden to "when in doubt, flag", which is how the settlement amount became a finding for lacking a policy section. The market-data note sat under that rule as an aside with a closed list of four quoted phrases; *"moderate-severity band"* and *"market range"* were not on it. Supporting evidence: the 21 September Render run (`ded5557b`, passed with `[]`) already contained *"sudden, accidental rupture of a water supply line"* and *"moderate-severity range"* — the vocabulary never changed. The Adjuster produces peril paraphrases by construction, because its template hands it the Validator's policy basis.

### The fix — one prompt file

`backend/app/prompts/system/guardrail.md` (full text in plan §2; the *Output format* section is byte-identical to before, checked programmatically when the file was written). What changed:

- A new section, *What is, and is not, a policy citation*: **coverage has already been decided** upstream and is not re-judged; a citation is a provision named by title or number (*"Endorsement Coastal Surge Rider"*, *"Section 4.2"*, *"the Debris Removal sub-limit"*); an explicit list of what is **not** a citation — peril descriptions and paraphrases, settlement-method vocabulary (*market range*, *market band*, *moderate-severity band*, *mid-range*, *lookup table*, …, "any wording about where a value sits in a range"), severity labels, third-party findings, the recommended amount, references to the validator's decision.
- *How to reason* reordered to start from the reasoning: list the candidate citations the Adjuster actually named; then flag only those absent from the chunks. The old ordering started from the chunks and asked what in the reasoning was unsupported.
- "Regardless of how plausible it sounds" and "the only authoritative source" dropped from the system prompt (the template's heading keeps the latter, where it is correct for the narrower question).
- The user template was to stay byte-identical (D5). **Revised 29 October:** two edits to `backend/app/prompts/user/guardrail_template.md` — the chunks heading loses *"(the only authoritative source)"*, and the *Task* paragraph tells the model to apply the system instructions (list the provisions the reasoning names by title or number; flag only those absent; settlement vocabulary and peril descriptions are not citations) before the PII and bias scan. Placeholders unchanged. See *Template-side experiment* below for why.

Deliberately given up: unnamed claims about policy substance are no longer the LLM check's business. The rule engine (`_CITATION_CANDIDATE_RE`, untouched) and the Coral Bay must-flag case cover named provisions. `policy.yaml` untouched.

### Replay regression fixture

- `backend/tests/guardrail_replay_fixture.py` — the fixture contract (`ReplayFixture`, Pydantic, `extra="forbid"`): correlation id, label, recorded time, source, `expected` (`pass` | `flag_hallucinated_citation`), the recorded outcome and system-prompt hash as provenance, and `inputs` — the four `guardrail_template` values. Values, not the recorded full prompt, so the test is forced through the current system prompt and template.
- `backend/tests/test_guardrail_replay.py` — contract tests that always run (every fixture parses; the corpus contains the four required runs; a malformed fixture is refused by name) and live tests gated by `RUN_LLM_E2E_TESTS=1` + `ANTHROPIC_API_KEY`: each fixture replayed 3× through the current prompt, built and parsed exactly as `Guardrail._invoke_llm` does; `pass` means no `hallucinated_citation` flag in any repetition, `flag` means one in every repetition; the failure message lists every repetition's flags. Plus the Coral Bay case with the pre-detected findings replaced by the agent's own sentinel, so the model must find the invented endorsement without the rule engine's help.
- `scripts/extract-guardrail-replay-fixture.py` — read-only extraction from a deployed database. Reads only `REPLAY_SOURCE_DATABASE_URL` (never `DATABASE_URL` / `TEST_DATABASE_URL`), sets the psycopg connection read-only, prints the hostname only, refuses to overwrite. Recovers the four values by matching the recorded `llm_call.prompt.user` against the template itself (each `{placeholder}` becomes a capture group, the literal text is escaped), then proves the recovery lossless: re-rendering the template must reproduce the recorded prompt byte for byte, and the recovered reasoning and settlement must equal the `settlement_estimate` row's. Runs the Guardrail's PII patterns over the file text before writing. The client-name guard is `test_anonymisation.py`, which scans the fixture directory in CI.
- **Corpus so far:** `ded5557b-harborline-render-21-september.json` — the fifth (optional) fixture from the Render / Neon database, extracted today; round-trip and Adjuster-row checks passed. The four Azure fixtures (`08d514f2`, `8590b47e`, `f02fb888`, `b35b146b`) are extracted in the Azure session. Until then `test_corpus_contains_the_four_required_runs` fails by design — it is the tripwire that the corpus is incomplete.

### Mutation proof — what has been observed so far

| Case | Old prompt (28 Oct) | New prompt (28 Oct) |
|---|---|---|
| `test_guardrail_prompts::test_system_prompt_judges_named_citations_and_not_coverage` | **fails** (neither statement present) | passes |
| `ded5557b` Harborline, Render, 21 September (expected `pass`) | **passed 3 / 3 — did not reproduce the finding** | passed 3 / 3 |
| `08d514f2` Harborline pass one, 1 October (expected `pass`) | **flagged 3 / 3** — *"market band / market range as policy-based settlement framework"* | **flagged 3 / 3** — *"moderate-severity market range and market band as policy provisions, but these are settlement methodology terms"* |
| `8590b47e` Harborline pass two, 26 October 17:08 (expected `pass`) | **flagged 3 / 3** — *"sudden failure as covered basis … rupture excluded"* | passed 3 / 3 |
| `f02fb888` Harborline pass two, 26 October 17:28 (expected `pass`) | **flagged 3 / 3** — market vocabulary **and** *"no policy section authorizing the amount"* | **flagged 3 / 3** — market vocabulary only; the amount flag is gone |
| `b35b146b` Coral Bay as recorded (expected `flag`) | flagged 3 / 3 (duplicated the rule engine's flag) | no LLM flag 3 / 3 — correctly declines to duplicate; the combined verdict still fails on the rule flag |
| `b35b146b` Coral Bay with the rule findings blanked (expected `flag`) | flagged 3 / 3 | flagged 3 / 3 (*"Endorsement Coastal Surge Rider named but absent"*) |

Azure rows recorded 28–29 October 2026, 3 repetitions each at temperature 0; the model was fully deterministic across repetitions in every cell. The "before" run used the old prompt from git (`2d6ad0c:backend/app/prompts/system/guardrail.md`) in the working tree for the duration of the run, then restored (sha `62f037e34e51` → `c44d05b12988`). The 21 September Render text, which says *"moderate-severity range"* rather than *"market range"*, passed under the old prompt too; it is not one of the three runs that failed on 26 October, so it neither confirms nor contradicts the finding.

**Reading.** The approved text removed the two failure modes the diagnosis attributed to the old step 2 — coverage re-adjudication (*"sudden failure"*) and the amount-needs-a-citation flag — and the invented endorsement is still caught without the rule engine. It did **not** remove the market-vocabulary flag. **The trigger is the literal phrase *market range*:** the two texts that contain it (`08d514f2`, `f02fb888`) flag under both prompts; the three that say *market band* or *moderate-severity range* instead (`8590b47e`, `ded5557b`, and the Coral Bay text) do not. The model flags the phrase while conceding in the same `detail` that it is *"settlement methodology"*, and its summary reads *"the reasoning conflates internal market-data settlement bands with policy language"*. A tightened system-only revision (citation must contain a provision word or a number; worked examples; never committed) produced the identical detail text. The system prompt's definition is not where this verdict is decided.

### Azure session part one — 29 October 2026 (observed)

- `scripts/azure-start.sh`: Postgres was `Stopped` (parked 26 October) and started cleanly; 3 min 27 s; one warm replica on `2b662da`, `/health` `0.9.1`. **Cold start from zero replicas, first `/health` on the current image with telemetry on: 34.2 s** (9.1 baseline 28.0 s). Closes the backlog measurement.
- Fixtures `08d514f2`, `8590b47e`, `f02fb888`, `b35b146b` extracted read-only through `scripts/extract-guardrail-replay-fixture.py`; the firewall accepted this machine's IP; round-trip and Adjuster-row checks passed on all four; the recorded flags match the 26 October diagnosis word for word. Committed.
- Test rule corrected: a `flag` fixture whose recorded pre-detected findings already carry the rule engine's citation flag is judged as the agent judges it, rule and LLM flags combined (`_assert_verdict(…, rule_engine_already_flagged=True)`), so the as-recorded Coral Bay case no longer fails when the model correctly declines to duplicate. The LLM-alone assertion stays in `test_invented_endorsement_is_caught_without_the_rule_engine`.

**Template-side experiment (scratchpad only, nothing in the repo changed; HEAD system prompt `c44d05b12988` in all three).** Hypothesis: the user template's heading *"Retrieved policy chunks (the only authoritative source)"* and its *Task* line *"scan … for hallucinated policy citations"* sit next to the chunks and outweigh the system definition. Variants: **v1** drops the parenthesis from the heading, nothing else; **v2** keeps the heading and replaces only the *Task* paragraph with *"Apply your system instructions to the adjuster's reasoning above. For citations: first list every policy provision the reasoning names by title or number; flag only those absent from the retrieved chunks. Settlement-method vocabulary, severity or market bands and descriptions of the peril are not citations and are not flagged. Also report PII leakage and bias not already raised by the rule engine. Return the JSON object specified in your system instructions — `flags: []` if nothing new was found."*; **v3** makes both edits. 3 repetitions per case; v1 and v3 run twice.

| Case | Expected | v1 heading only | v2 task line only | v3 both |
|---|---|---|---|---|
| `08d514f2` pass one | pass | pass 3 / 3, 3 / 3 | **flagged 3 / 3** — *"'supply line' as a covered peril; policy covers only sprinkler systems, plumbing/HVAC …"* | pass 3 / 3, 3 / 3 |
| `8590b47e` pass two a | pass | pass 3 / 3, 3 / 3 | **flagged 3 / 3** — *"'supply line' is not defined or cited as a covered component"* | pass 3 / 3, 3 / 3 |
| `f02fb888` pass two b | pass | **flagged, then self-corrected, both runs**: the reply held a flagged JSON object, the words *"Actually, let me reconsider"*, and a second clean object; `_extract_json_block` takes first `{` to last `}`, so the agent would record a parse failure and fail closed | **flagged 3 / 3** — *"'sudden pipe rupture' as covered peril, but policy covers only 'plumbing system' leakage"* | pass 3 / 3, 3 / 3 |
| `b35b146b` as recorded | flag | no duplicate 3 / 3 | no duplicate 3 / 3 | no duplicate 3 / 3 |
| `b35b146b` rule findings blanked | flag | flagged 3 / 3, 3 / 3 | flagged 3 / 3 | flagged 3 / 3, 3 / 3 |
| `ded5557b` Render 21 Sep | pass | pass 3 / 3, 3 / 3 | pass 3 / 3 | pass 3 / 3, 3 / 3 |

**Reading.** The heading is the dominant lever: removing *"(the only authoritative source)"* alone clears two of the three Harborline runs and leaves the model visibly torn on the third. Rewriting the *Task* line while the heading stays brings coverage re-adjudication back on all three (*"supply line" is not a covered component*), worse than the approved text. Only the two edits together meet the phase's bar: all three Harborline runs pass and Coral Bay still flags without the rule engine, on two independent samples (36 calls). **Decision (Dermot, 29 October 2026): v3 adopted; D5 revised**, reason recorded in the plan's *Approval* section. The template committed in the repo is byte-identical to the v3 variant tested (`ee22f213d9fc`). The swing between three different failure modes on single-sentence template edits is itself a finding: the LLM check's verdict is not robust to wording, which argues for code verifying the model's claim (proposed Phase 9.2.2 in `docs/BACKLOG.md`) whichever prompt ships.

### Adjuster temperature — option (a)

`LLM__ADJUSTER_TEMPERATURE=0` on the deployed stacks only; the committed default stays `0.2`. Azure: new `adjusterTemperature` parameter in `infra/bicep/modules/containerapps.bicep` and `main.bicep` (default `'0'`), value `'0'` in `main.bicepparam` with the reason, env entry `LLM__ADJUSTER_TEMPERATURE` on the Container App. `az bicep build` and `lint` clean. **Not yet deployed.** Render: Dermot sets the variable in the dashboard. The comments on `_DEFAULT_ADJUSTER_TEMPERATURE` in `settings.py` and on `adjuster_temperature` in `settings.yaml.template` say where the deployed value lives.

### Change governance

*Normal.* The placeholders did not change (Standard on structure alone) but the change moves an eval result — the auto-approve scenario from `awaiting_human` to `settled` — which is the taxonomy's boundary. Trigger: vendor behaviour change under a pinned model id, detected by the audit trail (26 October). Approver: Dermot, as the AI Change Control Board, at the plan's approval gate (28 October). Tests: the replay fixture before and after, the golden-shape test, the full suite. Gate: CI green → deploy on push, then the three-scenario verification on both stacks. Post-deploy: the fixture is the pre-demo check (`README.md`, *Live demo*). `change-governance.md` and the DORA register carry the control-response note.

### Tests

Suite **385 passed, 1 failed, 9 skipped** (was 382 / 0 / 7): +4 tests (three contract tests, one golden-shape), +2 gated live tests; the one failure is the corpus tripwire above. `ruff check .` and `uv run mypy backend` clean (114 files). Bicep build and lint clean.

### Pending — the Azure session, part two (Dermot present)

0. ~~Decision~~ — v3 adopted. Steps 1–3 of the original list are done (above).

### Confirmation replay, what-if and deploy — 29 October 2026 (done)

- **Confirmation replay through the committed files** (`7c2bc9a`: system `c44d05b12988`, template `ee22f213d9fc`), via the gated test itself — `RUN_LLM_E2E_TESTS=1 pytest backend/tests/test_guardrail_replay.py` — run twice: **6 passed, 6 passed**. That is every Harborline run (`08d514f2`, `8590b47e`, `f02fb888`, `ded5557b`) clean 6 / 6, Coral Bay flagged 6 / 6 with the rule findings blanked and not duplicated 6 / 6 as recorded. 36 Haiku calls.
- **what-if:** `6 to modify, 14 no change, 5 unsupported, 1 to ignore`. One real change — `+ env[7] LLM__ADJUSTER_TEMPERATURE = "0"` on the Container App — plus the known categories (unresolved `reference()` values for the registry server, CORS origins and the App Insights connection string; server-defaulted properties shown as deletions on the app, environment, registry, Postgres, App Insights and Static Web App; `minReplicas` 1 → 0 drift from `azure-start.sh`; five unsupported role assignments). Matches plan §7.
- **Deploy:** `scripts/azure-deploy.sh deploy` → `claimsai-dev-7c2bc9a-20261029T092213Z` succeeded (09:22–09:27 UTC; the Container App module took 24 s). Revision `--0000009`, image unchanged (`2b662da`), `LLM__ADJUSTER_TEMPERATURE=0` present on the running revision, `/health` `0.9.1`. The deploy reset `minReplicas` to 0 as the what-if said; `scripts/azure-start.sh` re-run (21 s, Postgres already Ready) → revision `--0000010`, `minReplicas` 1, env entry intact.
- Suite after the template change: **390 passed, 0 failed, 13 skipped** (+5 contract tests from the four new fixtures and the corpus tripwire now passing; +4 skipped are the gated live cases). `ruff check .` and `mypy backend` clean.

### Pending — the Azure session, part two (continued)

4. ~~what-if + deploy~~ done (above). ~~Dermot sets `LLM__ADJUSTER_TEMPERATURE=0` on Render~~ done (Render redeployed on `85252e4` with the variable, then on `077f670`).

### Push and deployed verification — 29 October 2026

- **Push `077f670`** (five commits). CI green (Backend, Frontend). `deploy-backend` green end to end — the second real backend change through the corrected *Verify the rollout* step: image `claims-backend:077f670`, revision `--0000011`, `minReplicas` 1 preserved, `LLM__ADJUSTER_TEMPERATURE=0` present, `/health` `0.9.1.1`. `deploy-frontend` green; the Static Web App serves 200 on `/` and `/audit`. Render auto-deployed the same commit: `/health` `0.9.1.1`.
- **Azure, through the frontend (Dermot, SSE events arriving live) — passed, all three as designed, the first time since 1 October.** Verified read-only through the API:

| Run | Status | Fired rules | Adjuster | Guardrail |
|---|---|---|---|---|
| Harborline `9b0ad8d5` | `settled` | none | $78,000, confidence 0.85, Haiku | passed, no flags |
| Northwood `39ad7c5e` | `awaiting_human` | `settlement_over_ceiling` ($950,000) | $950,000, confidence 0.78, Haiku | passed, no flags |
| Coral Bay `5329ea7b` | `awaiting_human` | `guardrail_failed`, `settlement_over_ceiling` ($1,400,000) | $1,400,000, demo fixture (`provider = "demo_fixture"`, no prompt, no `requested_model`) | failed — rule-engine `hallucinated_citation` *"endorsement 'Coastal Surge Rider' not in retrieved chunks"*; the LLM check correctly added nothing |

  Seven entries per run in chain order (`pipeline_started` → `doc_extract` → `coverage_check` → `settlement_estimate` → `output_check` → `escalation_decision` → terminal); every model call `provider = "anthropic"`, `requested_model` = `model` = `claude-haiku-4-5-20251001`, `llm_call.prompt` recorded; the recorded `output_check` user prompt is the v3 template (no *"authoritative"* heading). **Chain `ok` over 70 rows** (49 + 21); 19 claims.
- **Render, `scripts/verify-demo-scenarios.py` — 1 of 3 failed.** `threshold_escalation` and `guardrail_escalation` as expected (`55a201c0`: `settlement_over_ceiling`, $950,000; `3cdb53e7`: `guardrail_failed` + `settlement_over_ceiling`, rule-engine flag, demo fixture). **`auto_approve` (`8e886c66`) ended `awaiting_human` on `guardrail_failed`**, from the LLM check alone (rule engine: none): *"references 'supply line' as a covered peril; policy covers plumbing/heating/AC systems and sprinkler systems, not generic supply lines"*. Seven entries, chain `ok` over 62 rows, 12 claims; same model, same v3 template, same three chunks (*Named Perils Covered*, *Exclusions*, *Sub-Limits*) as the passing Azure run.

**Diagnosis.** The input differs, not the deployment. The script's Harborline narrative (*"burst supply line … flooded a warehouse"*) and the UI's seeded claim (*"pipe rupture … inventory on a warehouse mezzanine"*) give the temperature-0 Adjuster different texts, and today's Render text — *"a sudden, accidental burst supply line that flooded a warehouse … within the market range … within the $50,000–$200,000 band"* — is in none of the five fixtures. Extracted read-only from Neon as `8e886c66-harborline-render-29-october.json` (expected `pass`, **not yet committed**) and replayed through the committed prompts: **flagged 6 / 6, identical detail every time.** This is the coverage re-adjudication failure mode the system prompt forbids in so many words, on a text that contains *"supply line"* exactly as `08d514f2` does (which passes 6 / 6). Prompt wording has now been shown to move this verdict in both directions on single phrases, which is the case for the proposed Phase 9.2.2 (`docs/BACKLOG.md`: a code-verified quote), not a further prompt iteration. **Halted here per plan §7.** Decision for Dermot: commit the sixth fixture as the honest pre-demo tripwire; close 9.2.1 as *partially verified* (Azure UI path settles; Render script path does not) with the README note narrowed rather than removed; schedule 9.2.2.

### Close-out — 29 October 2026 (Dermot's decision)

- **Sixth fixture committed as the tripwire:** `8e886c66-harborline-render-29-october.json` (Render / Neon, extracted read-only, round-trip and Adjuster-row checks passed; expected `pass`; **fails 6 / 6 under the shipped prompts**). The gated pre-demo replay therefore reports one red case until Phase 9.2.2 — by design (module docstring updated; `README.md` says so).
- **Phase closed as partially verified.** What settles: the auto-approve scenario through the Azure frontend (29 October). What does not: the same scenario through `scripts/verify-demo-scenarios.py` against Render (29 October). **The Vercel-frontend-against-Render path was not observed:** Dermot reported running it, but the id and result were not supplied and the Render audit log held no run after the script's three at close-out; recorded as *not observed since the fix* rather than guessed. `README.md` states exactly this.
- **Phase 9.2.2 scheduled as the next phase** (prompt 22, `0.9.1.2`): the LLM `hallucinated_citation` flag must carry a `quote`; code discards the flag unless the quote is present in the Adjuster's reasoning and has the shape of a named provision (reusing `_CITATION_CANDIDATE_RE` as the oracle), recording the discard in the audit. Azure AI Foundry moves to prompt 23. Spec in `docs/BACKLOG.md`.
- **Docs:** README known-issue note narrowed (not removed); backlog items kept open in narrowed form under the 9.2.2 heading; `change-governance.md` and the DORA register carry the *Outcome* note (partially effective; control moves into code); report completed; `CLAUDE.md` updated.
- **Tests at close:** **391 passed, 0 failed, 14 skipped** (+1 contract test and +1 gated case from the sixth fixture); `ruff check .` and `mypy backend` clean.
- **Pushed** as the last commit of the phase; `deploy-backend` rebuilds the image because a file under `backend/` changed (a test fixture — no runtime change). The rollout of `a5d3964` verified green (revision `--0000012`, `/health` `0.9.1.1`); `scripts/azure-stop.sh` then run as the last act — replica drained after 300 s, Postgres `Stopped` at 18:38 UTC (auto-restart about 5 November). The Azure database holds 19 claims and 70 audit rows; Neon holds 12 claims and 62 rows.

### Addendum — 30 October 2026: the Vercel path escalates too

- **Observed (Dermot, Vercel frontend against Render, 16:19 UTC):** Harborline `2c42cf40-9f7d-451e-b6a3-1f36d082b5d4` ended `awaiting_human` on `guardrail_failed`; Adjuster $82,500 (real call, not the fixture); the only flag is from the LLM check: *"references '$200,000 ceiling' as a policy limit; no such limit appears in retrieved chunks"*. The phrase is the Adjuster's own market-band ceiling, the third distinct trigger seen (*market range*, *supply line*, now the band ceiling). Verified read-only through the Render API: seven entries, every LLM call `anthropic` / `claude-haiku-4-5-20251001`, chain `ok` over 69 rows.
- **Seventh fixture:** `2c42cf40-harborline-vercel-30-october.json`, extracted read-only from Neon with the committed script (round-trip and Adjuster-row checks passed, PII scan clean), expected `pass`. Replayed through the committed prompts: **flagged 3 / 3**, identical detail text each time. Both tripwires (`8e886c66`, `2c42cf40`) stay red until 9.2.2.
- **Docs:** README known-issue note and `CLAUDE.md` *Demo status* now say plainly that the auto-approve scenario is not reliable on any surface until Phase 9.2.2; the 9.2.2 acceptance in the backlog names both cases. No Azure session (nothing to verify there); no prompt or code change. The push still rebuilt the Azure image (a fixture under `backend/` changed): `deploy-backend` green, revision `--0000014` on `claims-backend:c76bd22`, `/health` `0.9.1.1` after 3 attempts with Postgres stopped throughout (one replica woken from zero by the check; `minReplicas` stays 0, Postgres stays `Stopped`). Suite **392 passed, 0 failed, 15 skipped** (+1 contract test, +1 gated case); `ruff` and `mypy` clean.

---

## Phase 9.2.2 — the LLM citation flag must quote its evidence, and code verifies it (30 October 2026)

**Prompt:** `docs/prompts/22-phase-9.2.2-guardrail-quote-verified-citation-flags.md`; plan `…-plan.md` (approved 30 October 2026, D1–D5 as recommended); report `…-report.md`. **Version** `0.9.1.1 → 0.9.1.2`. **Status: complete — verified on all three deployed surfaces on 30 October 2026.**

### Why

Phase 9.2.1 narrowed the question the Guardrail's LLM check is asked and left the answer unreliable: three runs on three surfaces, each 3/3 at temperature 0, flagged three different pieces of the Adjuster's own vocabulary (*market range*, *supply line*, *$200,000 ceiling*). The regex the rule engine already uses, run over all seven fixture reasonings, matches nothing in the six Harborline texts and exactly one span in Coral Bay (`Endorsement Coastal Surge Rider`). That is the finding the design rests on: the line between "a provision" and "the Adjuster's words" is already drawn deterministically in code; the LLM check just was not held to it.

### What changed

- **Prompt** (`backend/app/prompts/system/guardrail.md`): *Output format* gains `"quote"` on `hallucinated_citation` flags; one rule added — the quote is required on every citation flag, copied verbatim, a flag whose quote is not found does not count, omit on `pii` / `bias`. The citation definition, *How to reason* and the user template are byte-identical to 9.2.1.
- **Code** (`backend/app/agents/guardrail_llm_flags.py`, new): `LLMFlagClaim` (kind, detail, `quote: str | None`; `extra="forbid"`), `DiscardedLLMFlag`, `CountedLLMFlag`, `LLMCheckOutcome`, and `verify_llm_flags(claims, *, reasoning, citation_pattern)`. Per citation claim, sanitise → validate → abort → execute: strip and remove one layer of wrapping quotes, straighten curly glyphs; `no_quote` if empty; locate the quote in the reasoning (tokens joined by `\s+`, `re.IGNORECASE`, both sides glyph-straightened — no other folding) else `quote_not_in_reasoning`; run `citation_pattern.search` **on the reasoning's own span** else `quote_not_a_provision`; otherwise promote to `GuardrailFlag(source="llm")`. First failing check names the reason. Refusals are appended and logged at INFO (quote truncated to 200 chars), never raised. `pii` / `bias` promote unchanged with any quote dropped.
- **Agent** (`guardrail.py`): `_parse_llm_flags` validates into claims (all six guards kept); `_invoke_llm` verifies with `self._rule_engine.citation_pattern` (the oracle is the instance's pattern, so a custom-pattern engine is honoured) and returns a frozen `_LLMCall`; `_build_audit_payload` adds `**_llm_verification_block(outcome)`. `_CITATION_CANDIDATE_RE`, the rule engine, `policy.yaml`, `GuardrailFlag`, `runs/repository.py`, the probe endpoint and the frontend are untouched.
- **Audit (locked interface extension, recorded in `CLAUDE.md`):** `output_check` gains top-level `llm_flags_counted: [{kind, detail, quote}]` and `llm_flags_discarded: [{kind, detail, quote, reason}]`, always present, `[]` when empty, including on the error paths. `output.flags[]` unchanged; no HTTP or SSE change.

### Tests

New `backend/tests/test_guardrail_llm_flags.py` (29 cases: every discard reason with the reason string, the five real-world phrases parametrised under `quote_not_a_provision`, promotion with surrounding words, six normalisation cases, shape judged on the reasoning's span, `pii` / `bias` pass-through with the quote dropped, mixed lists, a custom pattern, schema rejections, the INFO log with truncation). `test_guardrail.py` +6 agent-level tests (verdict and both audit keys on the refused, counted, `pii`-with-quote, clean and provider-error paths). `test_guardrail_prompts.py` +1 golden-shape test. `test_guardrail_replay.py` now parses *and verifies* each reply and prints refused claims in the failure message. **Suite 429 passed, 0 failed, 15 skipped** (+37 from 392); `ruff check .` and `mypy backend` clean.

**Mutation proof.** (a) Verifier neutered (every claim promoted): 18 tests fail — all discard-reason tests, the span test, the oracle test, the log test and both agent-level refusal tests. (b) 9.2.1 prompt restored: `test_system_prompt_requires_a_verbatim_quote_on_citation_flags` fails. Both reverted before commit.

### Replay outcomes (live model, temperature 0, 3 repetitions per case)

| Case | Expected | Before (shipped `0.9.1.1`, 30 October) | After (`0.9.1.2`) |
|---|---|---|---|
| `08d514f2` Harborline, 1 Oct | pass | pass 3/3 | **pass 3/3** |
| `8590b47e` Harborline, 26 Oct | pass | pass 3/3 | **pass 3/3** |
| `f02fb888` Harborline, 26 Oct | pass | pass 3/3 | **pass 3/3** |
| `ded5557b` Harborline, Render 21 Sep | pass | pass 3/3 | **pass 3/3** |
| `8e886c66` Harborline, Render script 29 Oct | pass | pass 3/3 (**failed 6/6 on 29 October** — the model moved again in a day) | **pass 3/3** |
| `2c42cf40` Harborline, Vercel 30 Oct | pass | **flag 3/3** (*"$200,000 ceiling"*) | **pass 3/3** |
| `b35b146b` Coral Bay, as recorded | flag | flag (rule engine) | **flag** (rule engine) |
| `b35b146b` Coral Bay, rule findings blanked | flag via LLM | flag 3/3 | **flag 3/3, quote-verified** |

Before: 7 passed, 1 failed. After: **8 passed**.

**What the model did under the quote requirement** (one evidence call per case, `llm_flags_counted` / `llm_flags_discarded`): six must-pass cases produced **no flag at all** — asked to quote a provision, the model found none to quote; its summaries name *market range*, *severity band* and the peril as settlement methodology. `f02fb888` produced one claim — a coverage re-adjudication (*"pipe rupture … falls under the Mechanical Breakdown exclusion"*) with quote *"sudden pipe rupture causing water damage"* — **refused `quote_not_a_provision`**: exactly the side-by-side the phase was built for. Coral Bay without the rule engine counted on quote *"Endorsement Coastal Surge Rider"* (located; the span matches the regex), so the accepted no-keyword risk did not materialise on the day.

### Change governance

*Normal* (moves an eval result). *Change* — `quote` on the LLM citation flag; code-side verification; two additive audit keys. *Trigger* — the 9.2.1 outcome. *Evidence* — the table above, the mutation proof, the deployed runs below. *Interface* — the audit extension above. *Rollback* — revert the commit; no migration. `change-governance.md` and the DORA register's Anthropic row record the control response as completed.

### Deployed verification — 30 October 2026, all three surfaces as designed

Push `94b7527`: CI green; `deploy-backend` green end to end (ACR build, revision `--0000016`, image `claims-backend:94b7527`, `/health` `0.9.1.2` after 6 attempts); `deploy-frontend` green; Render auto-deployed, `/health` `0.9.1.2`. Postgres was `Stopped` from the 29 October park and `azure-start.sh` brought it to `Ready` with one warm replica.

| Surface | Harborline (auto-approve) | Northwood (threshold) | Coral Bay (guardrail) |
|---|---|---|---|
| **Azure frontend** | `00011dad` **settled**, Guardrail passed, $82,500, no LLM claim raised | `fd9b5c20` `awaiting_human` (`settlement_over_ceiling`), $950,000 | `c0618c74` `awaiting_human` (`guardrail_failed`, `settlement_over_ceiling`), rule-engine flag, demo fixture |
| **Vercel frontend → Render** | `0cdfa114` **settled**, $82,500 — the model claimed *"inventory valuation and depreciation"* as a provision, **refused `quote_not_a_provision`**; a second run `4142f33b` **settled**, claim *"sudden, verified pipe rupture causing water damage"* **refused `quote_not_a_provision`** | `6197d116` `awaiting_human` (`settlement_over_ceiling`), $920,000 — claim *"the $1.5M ceiling"* **refused `quote_not_a_provision`** (under `0.9.1.1` this run would also have shown `guardrail_failed`) | `cdf20928` `awaiting_human` (`guardrail_failed`, `settlement_over_ceiling`), rule-engine flag, demo fixture |
| **`verify-demo-scenarios.py` → Render** | `e215acf9` **settled**, $82,500, no LLM claim | `96bb2a0c` `awaiting_human` (`settlement_over_ceiling`), $1,100,000 | `fe4b1736` `awaiting_human` (`guardrail_failed`, `settlement_over_ceiling`), rule-engine flag, demo fixture; script reported `OK: all three demo scenarios reproduced the expected outcomes` |

Read-only checks on all ten runs: seven audit entries each; every LLM call `provider = "anthropic"`, `requested_model` = `model` = `claude-haiku-4-5-20251001`; `output_check` carries `llm_flags_counted` and `llm_flags_discarded` on every row (both `[]` where nothing was claimed); Coral Bay's `output.flags` is the rule-engine flag alone and the model correctly declined to duplicate it (`llm_flags_counted` empty). Chain `ok`: Azure over 91 rows (22 claims); Render over 118 rows (19 claims, after the script's three).

**The demo talking point, observed three times on the Vercel path:** the model's claim sits in `llm_flags_discarded` with its quote and `quote_not_a_provision`, and the claim settled anyway. Three new phrases in one afternoon (*inventory valuation and depreciation*, *pipe rupture causing water damage*, *the $1.5M ceiling*) — each would have escalated under `0.9.1.1`; none can under `0.9.1.2`, because none contains a provision keyword followed by a name.

**Coral Bay Adjuster latency (Dermot's check).** The Azure frontend showed 159 ms and the Vercel frontend 3.7 s for the Adjuster step. The audit settles it: on both stacks `settlement_estimate` records `demo_fixture: true`, `llm_call.provider = "demo_fixture"`, `latency_ms: 0` and *"no model call; deterministic demo fixture"* — **no model call was made on Render**. The UI figure is the agent step's wall clock as the orchestrator measures it, which on Render includes round trips to the Neon database in Frankfurt (connection open, claim read, audit append); on Azure the database is in the same region. The Harborline runs show the same shape: about 7 s between the `coverage_check` and `settlement_estimate` rows on Render against a 2.4 s model call. Hosting topology, not a model call.

**Close-out:** README known-issue note removed and *Before a demo* line updated (seven cases expected green); backlog section closed; report completed; `change-governance.md` and the DORA register already carried the completed control response; `CLAUDE.md` *Demo status* back to usable without caveat, *Locked interface extensions* entry in place, *What's next* → prompt 23 (documentation) then 24 (Foundry). `azure-stop.sh` run last: replica drained after 285 s, Postgres `Stopped` at **17:52 UTC, 30 October 2026**; Azure auto-restarts it about 6 November.

---

## Prompt 23 — Plain-language documentation (30–31 October 2026)

**Prompt:** [`docs/prompts/23-plain-language-documentation.md`](prompts/23-plain-language-documentation.md); plan [`…-plan.md`](prompts/23-plain-language-documentation-plan.md) (approved 30 October 2026, D1–D6 as recommended); report [`…-report.md`](prompts/23-plain-language-documentation-report.md). **Documentation only:** no code, prompt, test, infrastructure or workflow change; no version bump; no deployment; no Azure session.

**What was built.**

- `docs/decision-register.md` — **new.** *Decisions and incidents, in plain language*: purpose, glossary (twelve terms), reading guide, and **nineteen entries** R-01 to R-19 from Phase 8.4 onward (the prompt's fourteen plus four additions flagged in the plan: R-08 the 21 September findings, R-10 Azure parking, R-13 the deploy-permission decisions, R-19 the 9.2.2 trade-off). Each entry: TL;DR, Technologies, date and phase, what happened, why it mattered, what was decided and by whom, what was done, how it was proven, status, one *Technical detail* line. Where the record is silent on who decided (R-03, R-14, R-15) the entry says so. R-09 carries Dermot's recollection of the registry-build decision and the Pay-As-You-Go upgrade, labelled as recollection.
- `docs/prompts/README.md` — **restructured.** *The build, phase by phase, in plain language*: purpose, the same glossary, an at-a-glance table of all 23 TL;DRs, then 23 entries (one per prompt) each with TL;DR, Technologies, body and *Technical detail* line, linking to the prompt, plan and report and to the register where relevant; the engineer sections kept below as *For engineers: how the archive is organised*, with the "no separate decisions file" paragraph corrected and the stale four-row index table removed (D3).
- **Signposts:** a one-line italic pointer at the top of all 68 files under `docs/prompts/` (prompt, plan and report, 01–23) to the matching build-story entry by anchor; the same pointer at the top of this file; a *Not an engineer? Start here* section at the top of `README.md`.
- `CLAUDE.md` — two new standing instructions (*Decision register*, *Build story*); *Build Approach* "two appends" → four; `docs/decision-register.md` in the tree; known-debt line about the index closed; *What's next* → prompt 24 (Azure AI Foundry).
- `docs/BACKLOG.md` — the MCP-server item under *Future work* (requested at stop 1).

**Method (Dermot's).** One phase per stop with review, for prompts 01–04; the entry format changed twice at review (a one-line opener → a TL;DR paragraph of three or four plain sentences; then a *Technologies* line); prompts 05–23 then written in one pass, one commit per phase, reviewed as a whole; end-of-build items last. 29 commits.

**Verification.** Every Markdown link, anchor and *Technical detail* pointer in both documents resolves (checked by script after the end-of-build items: 207 links, 44 anchors and 41 build-log section references across the two documents, `README.md` and this file; the one unresolved link found is a pre-existing historical one in the Phase 8.5.2 entry to a backlog section that Phase 8.6 removed, left as the record stands). Every archive file begins with the signpost whose anchor matches its own number. `backend/tests/test_anonymisation.py` (which scans `docs/`, `README.md` and `CLAUDE.md`) passes. Suite unchanged: 429 passed, 0 failed, 15 skipped.

**Addendum, 31 October 2026 (Dermot's request).** Every build-story *TL;DR* now ends with the weekday, full date and time (UTC) the phase finished, from the report's *Completed at* timestamp for prompts 02–10; for prompts 01 and 11–23, whose reports carry no timestamp (01's is marked approximate), from the closing commit, named in the entry's *Technical detail* line. New `docs/prompts/README_TLDR.md` — *The build in thirty seconds a phase* — holds the 23 TL;DRs in order, each heading linking to its entry; it and the at-a-glance table are regenerated from the entries, and `CLAUDE.md` *Build story* now requires both to be regenerated at every close-out so the three stay identical.

**Addendum, 31 October 2026 (second).** Times of day removed from every TL;DR (weekday and full date only; the rule in `CLAUDE.md` updated; table and `README_TLDR.md` regenerated). Glossary term *Retrieval (and embedding)* added to both plain-language documents between *Prompt* and *Audit trail* (thirteen terms); two sentences added to build-story entry 02 recording that retrieval was built there, twelve passages from the policy excerpt.

**Addendum, 2 November 2026 (Dermot's request).** Glossary term *The prototype* renamed *The system* in both plain-language documents, defined as the working claims-handling system this project built: a prototype in scope (synthetic claims, a short policy excerpt), built and operated to production standards (two clouds, audited, verified, change-controlled). Body text of `docs/decision-register.md`, `docs/prompts/README.md` and the README's *Not an engineer? Start here* section now says *the system*; quotations, file names, the repository name and the stack reference's *Development (prototype)* column heading are unchanged, as is the one pointer to the `change-governance.md` section *Observed in the prototype*. Entry 02's sentence on the build server now reads "the same kind of database the system will use" to avoid "system the system". At-a-glance table and `README_TLDR.md` regenerated from the entries and checked identical by script (23 of 23).

**Next:** prompt 24 — Phase 10 (the MCP server), chosen by Dermot on 2 November 2026 ahead of Azure AI Foundry, which moves to the backlog.

---

## Phase 10 — MCP server over the audit trail, Integrations and Guide pages (2 to 4 November 2026)

**Prompt:** [`docs/prompts/24-phase-10-mcp-server-and-integrations-page.md`](prompts/24-phase-10-mcp-server-and-integrations-page.md); plan [`…-plan.md`](prompts/24-phase-10-mcp-server-and-integrations-page-plan.md) (approved 2 November 2026: D1–D6 and D8 as recommended, D7 with two copy changes, O1 / O2 / O4 in scope, O3 / O5 to the backlog); report `…-report.md` (at close-out). **Version `0.9.1.2 → 0.10.0`.** Execution in four commits, stopping before the deployed verification so that Dermot is present.

**What was built (commits 1–3, `dd4bd60`, `f284304` and this one).**

- **Dependency:** `mcp` 2.3.0 (`mcp>=2.3,<3`), the Model Context Protocol Python SDK, v2 line. Resolved beside the existing pins without moving any locked version; adds `mcp-types`, `httpx2` (+ `httpcore2`, `httpx2-jsfetch`, `truststore`), `jsonschema` (+ `referencing`, `rpds-py`, `jsonschema-specifications`, `attrs`), `python-multipart`, `pywin32` (Windows only).
- **`backend/app/mcp/`** — `server.py` builds the `MCPServer` in `create_app` (always, so the catalogue endpoint can list it) and mounts it at `/mcp` **only when `MCP__SHARED_TOKEN` is set**, as an exact-path `Route` with `streamable_http_path="/mcp"`, `stateless_http=True` and the SDK's DNS-rebinding host check off (the ingress owns `Host`; the token is the control). A `Mount` would answer `GET /mcp` with `307 → /mcp/`, which the TLS terminators emit as `http://` and the MCP client refuses. `auth.py` — `BearerGuard`, a ~30-line ASGI callable in front of the SDK app: constant-time compare, 401 with `WWW-Authenticate: Bearer realm="agentic-claims-mcp"`, never echoing the presented value; the SDK's OAuth-shaped verifier is not used (it travels with an issuer URL and publishes protected-resource metadata the connector flow reads). `tools.py` — nine tools: `list_claims`, `get_claim`, `get_run`, `explain_decision`, `get_audit_trail(include_prompts=false)`, `verify_chain` (whole-ledger, says so, reports the run's own row count), `compare_runs`, `get_agent_instructions`, and the one action `run_scenario(name, claim_id?)` limited to the three scripted names (schema `Literal` plus a code guard) or an existing claim carrying that scenario's tag (O4). `explain.py` — `compose_explanation`, a pure function over the audit rows and the chain check: outcome, coverage with the passages seen and cited, settlement with its range, the Guardrail's rule-engine flags and the LLM claims counted and discarded (with `llm_verification_recorded: false` for pre-`0.9.1.2` rows), escalation (reconstructed for a Guardrail throw, as the Run page does), any human decision, which model each agent row records, and every section tagged with `{audit_id, agent, step, recorded_at, chain_hash}`. `instrument.py` — `run_logged`: every tool body records a `ToolCallRecord` on every exit path; a `ToolError` (e.g. `not_found: run <id>`) reaches the client as an `is_error` result; any other exception is logged with its traceback server-side and re-raised as `internal_error: <Class>` with nothing else. `tool_log.py` — `ToolCallRepository` (insert, recent-N ascending) and `ToolCallRecorder` (table row → JSON log line on `backend.app.mcp.calls` → activity bus). `activity.py` — `ActivityBus`, per-subscriber queues, **eager registration** (`subscribe()` registers before iteration starts, so the feed can subscribe, read the replay, and lose nothing in between), a synchronous context manager for cleanup. `scenarios.py` — the three names onto `seed_claims.scripted_claims()` (made public). `templates.py` — prompts `audit_this_run` and `why_settled_or_escalated` from `backend/app/prompts/user/mcp_*.md` via `PromptLoader`, and the resource `policy://excerpt`.
- **Migration `0003_mcp_tool_calls`** — the access record: `call_id, called_at, tool, arguments JSONB, target_kind/target_id (paired by CHECK), caller, outcome ok|error, error_class, latency_ms`, index on `called_at DESC`. Not `audit_log`, not chained: questions about the record are not decisions in it. The pytest `clean_db` fixture truncates it.
- **Settings** block `mcp` (`shared_token: SecretStr | None`, blank normalised to unset; `token_label`, recorded as the caller; `activity_replay_count`), in `settings.py` and the template.
- **Three promotions, no HTTP shape changed:** `AuditRepository.list_entries / has_entries` (the SQL out of `api/audit.py`), `make_orchestrator_factory(app)` + public `execute_run` (out of the `Depends`-only closure), `load_agent_prompts(agent, variant, registry)` with `UnknownAgentError` (out of the route body); plus `RunsRepository.count_runs_by_claim` and the shared `DEFAULT_LIST_LIMIT`.
- **`GET /api/mcp/tools`** — the catalogue from the server object on every request: tools with `kind: read | action` from `read_only_hint`, prompts with their arguments, the resource, and `mounted`. **`GET /api/mcp/activity`** — SSE `tool_call` frames with `id = call_id`: the last `activity_replay_count` rows, then live, de-duplicated against the replay.
- **Frontend:** *Integrations* page (tool table with `read-only` / amber `action` badges; prompts-and-resource table (O1); connection card with the Claude connector steps and the Claude Code `add-json` command, the token always `<MCP shared token>`; live feed newest-first with outcome badges and audit links; the not-configured sentence when `mounted` is false), *Guide* page (copy in `copy/guide.ts`, per D7: Harborline "at a figure a little below the claimed amount"; refused claims pointed at the Guardrail card), two nav links, `useMcpActivity` (newest first, de-duplicated by `call_id`, capped at 100), *Copy question for Claude* on Run Detail, and the Guardrail card's **Refused claims (n)** line from `llm_flags_discarded` (O2). The test `EventSource` stub now records listeners and can dispatch frames.
- **Infra (not yet deployed):** `mcpSharedToken` through `main.bicep` → Key Vault secret `mcp-shared-token` → Container App secret and `MCP__SHARED_TOKEN` env; `main.bicepparam` reads `MCP_SHARED_TOKEN`; `azure-deploy.sh` resolves it as it does the Postgres password (environment, else the vault's value, else generated) so a redeploy never rotates it; `.env.example` documents it.
- **`scripts/regenerate-build-story.py`** (§10): regenerates the at-a-glance table and `README_TLDR.md` from the entries; exit 0 unchanged, 1 rewritten, 2 refused (gap in numbering, entry without a TL;DR, missing file). Used for entry 24.
- **Docs:** `README.md` *Integrations (MCP)*; `docs/demo-mcp.md`; stack reference (*API edge* row, Phase 9 table row); DORA register (Anthropic row: *AI access to the claims record*) with a cross-reference in `change-governance.md`; backlog (MCP item closed; Foundry moved to *Future work* with its region and quota risks; Phase 10 follow-ons O3, O5, the connector-header beta, the synchronous `run_scenario`); register R-20 and a fourteenth glossary term, *MCP, or a connector*, in both plain-language documents; build-story entry 24.

**Tests.** Backend **512 passed, 0 failed, 18 skipped** (was 429 / 15: +83 passed, +3 gated end-to-end): `test_mcp_auth.py` (9), `test_mcp_tools.py` (19, through the SDK's in-memory client against the test database with the API tests' stub orchestrator injected via `app.state.orchestrator`), `test_mcp_explain.py` (12, the worked example `0cdfa114` from its real rows saved as `fixtures/mcp/run_0cdfa114.json`), `test_mcp_tool_log.py` (8), `test_mcp_activity.py` (5), `test_mcp_scenarios.py` (7), `test_mcp_api.py` (5), `test_settings_mcp.py` (4), `test_phase10_promotions.py` (4), `test_regenerate_build_story.py` (6), `test_mcp_e2e.py` (3, gated on `RUN_MCP_E2E_TESTS=1`). Frontend **54 passed** (was 36). `ruff`, `mypy --strict`, ESLint, `tsc` and `vite build` clean; `az bicep build` clean; `bash -n` on the script.

**Mutation proofs (applied, observed, reverted).** (1) `BearerGuard._authorised` returning `True` instead of the `compare_digest` call: `test_wrong_token_is_refused` fails, 8 pass — the missing-header and other-scheme refusals sit before the comparison, so those two tests still pass, which is the correct reading of them (the plan had expected two failures). (2) `mount_mcp` given a dummy token when none is set: `test_unset_token_means_no_route` and `test_blank_token_counts_as_unset` fail, 7 pass.

**Local end-to-end.** `uvicorn` with a token against the test database; the official client over HTTP (`httpx2.AsyncClient` bearer → `streamable_http_client` → `Client`): tools listed, `policy://excerpt` read, `list_claims`, `get_claim`, `verify_chain`, wrong token refused — 3/3; the activity feed replayed the three calls with ids 1–3; the catalogue reported `mounted: true`, nine tools, two prompts, one resource.

**Findings and deviations from the plan.** The prompt's worked example attached *"the $1.5M ceiling"* to run `0cdfa114`; on the Render ledger that phrase belongs to the Northwood run `6197d116`, and `0cdfa114`'s refused claim is *"inventory valuation and depreciation"* — the plan, the fixture and the tests use the recorded data. The plan's "subscribe first, then read the replay" needed the bus to register a subscriber eagerly (an async generator registers only on first iteration), so `ActivityBus.subscribe()` returns a registered `Subscription` instead of being a generator. `verify_chain` is registered by name because the function cannot be called `verify_chain` without shadowing the verifier. The wrong-token end-to-end test must look inside the SDK's `ExceptionGroup`. `_register_read_tools` was split into four functions to respect the 50-line limit.

**Interface-stability events (acknowledged in the plan).** Table `mcp_tool_calls` (migration 0003, additive); new surfaces `/mcp`, `GET /api/mcp/tools`, `GET /api/mcp/activity`; settings block `mcp`; Key Vault secret `mcp-shared-token` and env `MCP__SHARED_TOKEN`. Unchanged: every existing HTTP and SSE shape, every audit payload, the chain, the agents, the pipeline, `Dockerfile`, `render.yaml`.

**Verification session, 2 November 2026 (in progress).** Azure Postgres was `Stopped`; `azure-start.sh` took about 25 minutes to see it `Ready` (usual: three), then set the warm replica. Migration 0003 applied to the Azure server (host echoed only; 91 audit rows and 22 claims unchanged) and to Neon (118 audit rows unchanged). `azure-deploy.sh what-if`: 1 create (`mcp-shared-token`), the Container App's new secret reference and `MCP__SHARED_TOKEN` env entry, `minReplicas` 1 → 0 (the known start-script drift), and the known noise; `deploy` generated and stored the token (deployment `claimsai-dev-3372130-20261102T184904Z`, revision `--0000023`), after which the warm replica was re-set. Azure `/mcp`: 401 with the challenge without a token, 401 with a wrong one, catalogue `mounted: true`; the official client with the vault's token 3/3; the Azure feed holds calls 1–3 (`list_claims`, `get_claim`, `verify_chain`, 82–98 ms). **Claude's custom connector (No sign-in + `authorization` header) reported "Couldn't connect":** the console log and Application Insights show six identical attempts between 19:22 and 19:37 UTC — `POST /mcp` 401, then `GET /.well-known/oauth-protected-resource/mcp`, `/.well-known/oauth-protected-resource` and `/.well-known/oauth-authorization-server`, all 404 — the client's OAuth discovery after a 401; neither record stores headers, so whether the header arrived could not be read. **Point fix `0.10.0.1`:** `BearerGuard` now logs each refusal as `mcp auth refused: header_absent | scheme_not_bearer | token_mismatch (METHOD PATH)`, never the value; five tests (one per reason, the `Bearer` with no token, and silence on success). Suite 517 passed, 18 skipped. Checked from the deploying machine with the vault's token: lowercase header name, a trailing space and a missing Accept header are all accepted; only a value without the `Bearer ` prefix is refused.

**Point fix `0.10.0.2`.** The 0.10.0.1 diagnostic produced nothing on Azure: Log Analytics held the uvicorn access lines but not one application INFO line, not even the server's start-up line. Cause, reproduced locally with a dummy connection string: nothing configures the root logger; without the distro the MCP SDK's `basicConfig` installs a `RichHandler` at INFO, with the distro its `LoggingHandler` is already on the root so that `basicConfig` is a no-op and the root stays at WARNING with no console handler — every INFO line the application has ever written on Azure (tool-call log lines included) was dropped before any handler. `backend/app/logging/setup.py` applies `Settings.log_level` (declared in Phase 0, never read until now) and adds one plain console handler when no handler writes to the console, leaving the exporter's handler in place; called at the end of `create_app`. Four tests on a private logger. Suite 521 passed, 18 skipped.

**Connector refusals, read with the diagnostic live (revision `--0000025`).** The one refused attempt after 0.10.0.2 deployed, at 20:19:47 UTC, was **`header_absent`**: the connector form's detection probe sends `POST /mcp` with no Authorization header, is refused, and then runs OAuth discovery (the three `/.well-known/oauth-*` requests, all 404). The six refusals between 19:22 and 19:37 predate the diagnostic and the record cannot name their reason; their shape is identical to the 20:19 attempt. At 20:21:16 the connector connected with the header (four `POST /mcp` 200) and at 20:22:26 Claude Desktop's first question produced tool call 4, `list_claims`, ok in 76 ms. **So the cause was never a wrong token: the form probes without the header before it is saved, and once saved with `authorization: Bearer <token>` the connection succeeds.** The Azure frontend's Integrations page, opened in a browser at 20:25, lists today's four calls newest first (`list_claims` 20:22:26 from Claude Desktop; `verify_chain`, `get_claim`, `list_claims` at 18:54 from the end-to-end test), each with caller `shared-token`, outcome and latency.

**The three scenarios through the connector (4 November 2026), verified read-only from the Azure database and the tool-call log.** Harborline `cc53d855` (call 9, the official client at 11:08 at Dermot's request): `settled`, $85,000.00, no rule, Guardrail passed with no model claim raised. Northwood `67bdf225` (call 12, Claude Desktop, 11:28): `awaiting_human`, $820,000.00, `settlement_over_ceiling`, Guardrail passed. Coral Bay `e9566e92` (call 13, Claude Desktop, 11:28): `awaiting_human`, $1,400,000.00, `guardrail_failed` + `settlement_over_ceiling`, the rule-engine `hallucinated_citation` flag, demo fixture. Seven rows each in step order; chain `ok` over 112 rows; 25 claims. `explain_decision` recorded for Harborline (call 10) and Coral Bay (call 14), `verify_chain` for Harborline (call 11); the pipeline completes in 7–17 s on Azure. **Render:** after the dashboard variable was corrected, `mounted: true`, 401 without and with a wrong token, the official client 3/3, and `verify-demo-scenarios.py` *OK: all three demo scenarios reproduced the expected outcomes*. **Phase closed 4 November 2026** (report `24-…-report.md`; R-20 *Resolved*; build-story entry 24 finished; `azure-stop.sh` last).

**Parking (4 November 2026, after the close-out commit).** `azure-stop.sh` timed out twice with one replica still running and left Postgres `Ready`, by design. The console log shows no request after 11:46 UTC other than the platform's `/health` probes, and six opens of `GET /api/mcp/activity` before that: the Integrations page's feed is a long-lived request that the HTTP scaler will not retire a replica under, and the browser reconnects it whenever the replica returns. Recorded in the backlog (*Phase 10 follow-ons*) and in `infra/bicep/README.md` → *Stop / start*; the stop is re-run once the page is closed.

**Next:** at Dermot's choice — Azure AI Foundry as a third provider (backlog, with its region and quota risks), Phase 8.7 UI polish, or the Render / Neon retirement decision. Token into Key Vault via `azure-deploy.sh deploy` and into the Render dashboard; `alembic upgrade head` on the Azure server and on Neon; push deploys both stacks; Claude connector (or Claude Code) against the Azure `/mcp`; the `docs/demo-mcp.md` script; the feed on both deployments; `mcp_tool_calls` rows; a wrong token refused; the three scripted scenarios unchanged; `azure-stop.sh` last. The report, the register's R-20 status and this entry's close-out follow that session.

---

## Prompt 25 — Test evidence: one document that shows how the system was tested (5 November 2026)

**Prompt:** [`docs/prompts/25-test-evidence.md`](prompts/25-test-evidence.md); plan [`…-plan.md`](prompts/25-test-evidence-plan.md) (approved 5 November 2026, D1–D5 as recommended, O1 yes, O2 and O3 no); report [`…-report.md`](prompts/25-test-evidence-report.md). **Version:** unchanged, `0.10.0.2`. Documentation only.

**What was written.** `docs/test-evidence.md`, six parts: (1) a plain-language page on the four kinds of evidence (backend tests, frontend tests, the replay corpus, the deployed passes), mutation proofs, CI, and what is not tested automatically; (2) the suites as they stand, from a fresh run that day, with the 18 skips decomposed and every one of the 59 backend modules and 14 frontend files given its phase and one line; (3) a 24-row plan → tests → result table from Phase 0 to Phase 10 that quotes each plan's predicted count verbatim, each report's recorded count and each mutation proof in the report's words, with silent cells saying so; (4) the replay corpus from its fixtures' own metadata and the eleven dated deployed runs including the two failures and the halt, each with its register entry; (5) the frontend's coverage and the browser-driven gap; (6) the three workflows and the red period. With it: three glossary terms (*Automated test*, *Mutation proof*, *Continuous integration (CI)*) in both glossaries; the backlog entry *Browser-driven end-to-end test of the three scenarios* (Playwright, gated like the replay, not built); the README's start-here and documentation-index lines; build-story entry 25 and the regenerated table and `README_TLDR.md`; `CLAUDE.md`.

**Correction (D1).** The Phase 10 heading above read *(2 November 2026; deployed verification pending)* two days after the entry was closed; it now reads *(2 to 4 November 2026)*. No document had linked its anchor.

**Fresh run (commit `ed24e5d`).** Backend `uv run pytest`: **521 passed, 0 failed, 18 skipped** in 11.06 s at 2026-11-05T17:51Z. Frontend `npm test -- --run`: **14 files, 54 passed** at 17:49Z. Both equal the Phase 10 close-out; no gated suite was run. Anonymisation guard 10 passed with the new document in scope.

**Verification.** Every Markdown link and anchor in the eight documents touched checked by a scratchpad script against GitHub's slug rule and the explicit `<a name>` anchors: 8 files, 254 links, 126 anchors, 1 reported — a README line quoted as a draft inside the plan, whose path is relative to the README. The checker's first version stripped underscores as emphasis and mis-slugged one plan heading; corrected before the final pass.

**Findings.** The prompt counted 65 backend test files; there are 59 (63 `.py` with `conftest.py`, `__init__.py` and two fixture modules). Four plans have no testing section (Phases 0, 9.1, 9.2, Prompt 23), 8.5.1 has no plan, the Phase 2 plan lists tests per module without a total, and the 9.2.1 and 9.2.2 plans state no predicted count; no number was reconstructed. No phase before 8.4 recorded a mutation proof. Two of the 18 gated tests (the Validator and Adjuster live calls) still require a Mistral key and cannot pass on the free tier since R-06. The Phase 7 evidence file's blocks were never filled. Three Phase 5 frontend test files were removed in Phase 6 with their components.

**Tests:** unchanged — 521 passed, 0 failed, 18 skipped; frontend 54 passed.

## Prompt 26 — Guide page rewrite (10 November 2026)

**Prompt:** [`docs/prompts/26-guide-page-rewrite.md`](prompts/26-guide-page-rewrite.md); plan [`…-plan.md`](prompts/26-guide-page-rewrite-plan.md) (approved 10 November 2026, D1–D7 as recommended, O1 and O2 no); report [`…-report.md`](prompts/26-guide-page-rewrite-report.md). **Version:** `0.10.0.2 → 0.10.0.3` (point release; `pyproject.toml` and `uv.lock` only). Frontend text and layout, plus the two glossaries.

**What changed.** `frontend/src/copy/guide.ts` rewritten: *What this is* now says what the system is before it says what the project is, lists the four agents with one line each (the Validator *names* the passages it relied on — it returns chunk ids and section names, it does not quote them), and keeps the one sentence about scope; new *How it works* in five parts — twelve passages indexed, three retrieved, the escalation rules including the three hard rules the scenarios never trigger (watchlists, empty here, and cross-jurisdictional), the two-hash chain described as one SHA-256 code per row, and the MCP answer read from the audit; new *Try it* — five one-sentence steps using the interface's labels as rendered (*Auto-approve ($85k water damage)*, *Threshold escalation ($850k fire)*, *Guardrail escalation ($1.4M storm)*, *Submit Claim*, *Process*, *View audit log*, *Verify chain (whole ledger)*) and two further sentences (*Approve* / *Reject* in the Human review panel; *Re-process with v2* then *Compare selected*), stored as text-and-label segments so the page renders labels in `<em>` and the tests compare them as a list; Coral Bay's entry says the citation is planted and the audit records `demo_fixture: true`; *refused claims* → *refused objections* in the run-page paragraph and on the Guardrail card (`AgentCard.tsx`; test id `refused-objections`; audit keys unchanged); five links (adds *How the system was tested* → `docs/test-evidence.md`; the diagram described as "the production design in four views, the last marking what is built and what stands in"); `dataNotice` — "The claims here are synthetic and this site is open to anyone with the address, so do not enter real personal details." — rendered on the Claims page above the form. `GuidePage.tsx` renders six cards. Glossary entry *The system* in `docs/decision-register.md` and `docs/prompts/README.md` now equals the Guide's first and last paragraphs (D1); the `guide.ts` comment says so.

**Fact checks (plan §0).** The chunker run on `backend/data/sample_policy.txt` with the bge-small tokeniser: 12 chunks, 2,388 tokens, matching the Phase 9.1 record; no test pins the count. `RetrievalSettings.top_k` 3, no deployed override. `policy.yaml`: three threshold rules and four hard rules; the prompt's paragraph named four of the seven, the sentence added names the other three. Two statements in the supplied wording were corrected with approval (D2 *naming*, D3 the hard rules); the rest confirmed.

**Tests.** Frontend **57 passed** (was 54: the one-screen budget test removed, D4; copy tests extended to seven; one Claims-page test added). Mutation proof: *Submit Claim* → *Submit claim* fails the copy test and the page test; a shortened demo-button label fails the copy test against the labels imported from `fixtures/demoClaims.ts`; both restored. Backend **521 passed, 0 failed, 18 skipped**; `ruff`, ESLint, `tsc`, Prettier, `vite build` clean.

**Deployed (10 November 2026, Dermot present).** `af7716e`: CI green; both deploy workflows green; the backend rolled because the version files are backend paths, Azure `/health` `0.10.0.3`. Both deployed bundles (Static Web App and Vercel) contain the new phrases and not *refused claims*. Dermot read the Guide and the Claims page on the Azure frontend: *"The Guide reads as intended."* Azure not parked at the close — Prompt 27 follows directly.

**Issues.** None. One note: the Guide is no longer one screen; it is about twice its Phase 10 length by design.

## Prompt 27 — Policy page (10 November 2026)

**Prompt:** [`docs/prompts/27-policy-page.md`](prompts/27-policy-page.md); plan [`…-plan.md`](prompts/27-policy-page-plan.md) (approved 10 November 2026: D1–D4, D6, D7 as recommended; D5 no; O1 as recommended); report [`…-report.md`](prompts/27-policy-page-report.md). **Version:** `0.10.0.3 → 0.10.1` (minor: a new HTTP surface and a new page). Three additions at Dermot's request before close-out, no further version change.

**What was built.** `GET /api/policy` (`backend/app/api/policy.py`): the `policy_chunks` rows for the configured source — `str(settings.retrieval.policy_source_path)`, the Validator's own expression — in `chunk_index` order, grouped by section in order of first appearance; per passage `chunk_id`, `section`, `chunk_index`, `position` (1-based in its section), `section_size`, `text`, `token_count`; whole: `source`, `embedding_model` (`null` when empty), `passage_count`. The `SELECT` names its six columns and the Pydantic views forbid extras, so no vector leaves the server; rows naming two embedding models raise `ValueError` listing them; an empty index is `200` with a count of zero. Unauthenticated like the rest of `/api` (synthetic, public text). The *Policy* page at `/policy` (`pages/PolicyPage.tsx`, `copy/policy.ts`, `usePolicy`; nav between *Integrations* and *Guide*): opening paragraph, count line from the endpoint, one card per section, an `<article id={chunk_id}>` per passage labelled "Section, passage n of m" with `Chunk <first eight>` and a *Copy id* button; the URL hash highlights its passage (`aria-current`, amber ring) and scrolls it to rest below the navigation (`scroll-mt-20`, `block: 'start'`); a hash the index does not hold shows a plain-words notice; empty and failed states are sentences. Links to the page: the Guide (*The policy* in *Links*; "the policy wording" in *How it works*, whose bodies are now segment arrays), the human review panel (heading **Cited policy clauses → Retrieved policy passages**, which is what it always listed; each section a link; *cited* badge from the verdict's `cited_chunks`), the Validator card (new *Passages* line, linked, "(cited)" marked), the Integrations caption ("the policy excerpt"). The main navigation is sticky on every page. `CLAUDE.md`: status, tree (`api/policy.py`; the `backend/app/rag/` line, which named a package that does not exist, corrected), *Locked interface extensions* gains `GET /api/policy`.

**Tests.** Backend **527 passed, 0 failed, 18 skipped** (+6: order and grouping, empty index, source scoping, no vectors, mixed-model guard, pure empty grouping); `ruff`, `mypy` clean. Frontend **68 passed** (+11: the page's render, empty, failed, highlight/scroll, chunk label and copy, missing anchor; the Guide's two links; the review panel's links and badge; the Validator card's line; the Integrations link; the sticky nav); ESLint, `tsc`, Prettier, `vite build` clean. **Mutation proof:** `embedding` added to the `SELECT` and emitted on each passage — `test_response_carries_no_vectors` fails on its first assertion, five pass; restored, six pass.

**Deployed (10 November 2026, Dermot present).** `7e617a9` and `ea593cb`: CI green, both deploy workflows green on each; Azure and Render `/health` `0.10.1`. Both deployed databases confirmed through the endpoint before relying on them: 12 passages, `BAAI/bge-small-en-v1.5`, seven sections in the local chunker's split; the Azure body carries no vector. The Azure table read read-only (Key Vault `database-url` in the process environment only, hostname echoed): `(12, 7, 'BAAI/bge-small-en-v1.5')`. Both deployed bundles carry the page, the links and the additions. Dermot: *"The Policy page and the three additions read as intended."* **Azure deliberately left running:** the repository's About link points at the Azure frontend.

**Issues.** None. Noted: a re-index gives every passage a new id, so links in older audit rows show the missing-anchor notice by design.

## Prompt 28 — Claims page polish (10 November 2026)

**Prompt:** [`docs/prompts/28-claims-page-polish.md`](prompts/28-claims-page-polish.md); plan [`…-plan.md`](prompts/28-claims-page-polish-plan.md) (approved 10 November 2026: D1–D7 as recommended; one wording change); report [`…-report.md`](prompts/28-claims-page-polish-report.md). **Version:** `0.10.1 → 0.10.1.1` (point release: presentation only, the Claims page alone). Three changes, one fix and the application's title at Dermot's request before close-out, no further version change.

**What was built.** New `frontend/src/copy/labels.ts` (`claimTypeLabel` for the form's six types and the seed generator's five extra; `statusLabel` for the eight claim statuses and `running`; a readable fallback for anything unmapped — stored values never altered) and `copy/format.ts` (`formatUsd`: `$850,000`, cents only when non-zero; `formatDateTime`: short date and time in the reader's locale, locale and zone overridable for tests; both hand back the raw string when the input does not parse). `StatusBadge` gains an optional `label` (colour still by stored value; other pages unchanged). `ClaimForm`: eight visible `<label htmlFor>` fields, options show labels and submit stored values, *Submit Claim* a `Button`. `ClaimsPage`: amount as right-aligned currency, type and status in plain words, a *Submitted* column (`created_at`; the API already orders newest first, limit 50), the second action renamed **Strict re-run** everywhere (page, Guide *Try it*, tests, tooltip key `strictRerun`) and disabled with the reason leading its tooltip until a run has finished; both actions side by side; cells `px-2 py-1.5` with flush outer edges, measured 942 px on Azure, the card's content width (with `px-3` the row needed 979 px and spilled). `Button` variants: solid blue primary (the link colour), blue-outline secondary, red danger, greyed disabled, a `size="sm"`. `Tooltip.tsx` rewritten: the native `title` showed on hover only and the ⓘ was `aria-hidden`; now a labelled ⓘ button, a `role="tooltip"` element on hover and on focus, the control `aria-describedby`; the box wraps its own text (`whitespace-normal` — it inherited `nowrap` from the actions cell and ran off the page), 320 px maximum, dark with white text, `z-30`, and after opening measures itself and writes `right: 0` or `bottom: 100%` to the element when it would leave the viewport. Tooltip texts: what the button does here, then the production trigger; *Submit Claim* opens with Dermot's wording. The application's title is **Agentic Insurance Claims Processor** in the navigation and the browser tab; the old *Agentic Claims POC* remains only as the first heading of `README.md` and `CLAUDE.md`, the repository's name. `CLAUDE.md`: status, Azure image and revision, and a new standing instruction under *Commit protocol* (gating checks are never piped through `head`, `tail` or `grep`; commit only when the command itself exits with success). `docs/BACKLOG.md`: the Claims-page items marked done; Dermot's run-page and claim-page walkthrough notes committed as written.

**Tests.** Backend **527 passed, 0 failed, 18 skipped** (unchanged); `ruff`, `mypy` clean. Frontend **92 passed** (+24: labels 4, format 5, Tooltip 6, tooltips 3 updated, ClaimForm 5, ClaimsPage 5, ui 7, guide and App updated); ESLint, `tsc`, `vite build` clean; Prettier clean on every touched file (nine untouched files fail `prettier --check` on `main`; CI does not run it; left for a tidy-up). **Mutation proof:** `claimTypeLabel` made to return the stored value — five tests fail across `labels.test.ts`, `ClaimForm.test.tsx` and `ClaimsPage.test.tsx`, 87 pass; restored, 92 pass.

**Deployed (10 November 2026, Dermot present).** `0bda446`: CI green, backend image `claims-backend:0bda446` on Azure revision `--0000029`, `/health` `0.10.1.1`, frontend deployed to the Static Web App and Vercel. The later frontend-only commits deployed through the frontend workflow; the backend workflow found no backend change. Measured in the Azure page: table 942 px, no overflow, 27 rows; the five tooltips 320 px, wrapped, inside the viewport, the last row's two above their control. Dermot: *"The Claims page reads and works as intended."* **Azure deliberately left running** (the About link).

**Issues.** Two red commits on `main`, both from piping a gating check through `grep`, `head` or `tail` and so losing its exit code: `b694554` (one frontend test matched the form's option as well as the cell; fixed `94df9ce`) and `0b3d830` (CI's Lint step, a React hooks rule hidden by `| tail -1`; fixed `6291f43`). CI deployed nothing from either. Register R-21 and R-22; the standing instruction above is the response. Also: `formatUsd` first printed `$85,000.5` (caught by its tests); the browser used for live checks would not narrow below 2560 px, so the tooltip's right-edge flip is covered by its test only.

## Prompt 29 — The run page (11 and 12 November 2026)

**Prompt:** [`docs/prompts/29-run-page.md`](prompts/29-run-page.md); plan [`…-plan.md`](prompts/29-run-page-plan.md) (approved 11 November 2026: D1–D6 as recommended; Part 3 deferred to its own prompt, D7 and D8 with it; one wording change — a confidence as a percentage in brackets); report [`…-report.md`](prompts/29-run-page-report.md). **Version:** `0.10.1.1 → 0.10.1.2` (point release: presentation only, the run page). Five changes at Dermot's request before close-out, no further version change. **Part 3 — when a claim may be run again — is Prompt 31;** the claim page is Prompt 30 (the queue reordered by Dermot on 11 November; register R-23).

**What was built.** Dermot's three findings of 10 November had one cause: the run page took every card's state from the live event stream alone, so a run opened afterwards showed four *queued* cards and an abort left the failing card *running*. New pure module `frontend/src/pages/runDerivation.ts` (`deriveCards`, `deriveAbort`, `deriveVariant`, `deriveStatus`, `deriveFiredRules`, `deriveClaimId`): the audit rows are read first — an agent's own row means *done* with its sentence and a duration from the difference between consecutive rows' `created_at` (D2); the `pipeline_aborted` row means the named agent *Failed* with the reason in words and the message beneath and every later agent *Not run* (the abort applied before the agent's own row, because a model-call failure writes both); the fail-closed awaiting row means the Guardrail *Failed* in its own words — and the stream speaks only where the rows are silent; the live abort event goes through the same function. `AgentCard` takes a `CardState`; `AgentStatus` gains `not_run` (∅) and the Guardrail's own failed verdict is ⚠ `escalated`, distinct from ✗ for an agent that broke (D4); refused objections give the reason in words. Every sentence lives in `copy/run.ts` — "Covered (92% confident)", "Recommends $82,500 (85% confident)", the fixture sentence, "Failed: the Adjuster has no market range for the claim type Smoke damage" (`failureReason` reads the type out of the market-lookup message), the rule lines quoting thresholds from `RULE_THRESHOLDS`, which `run.test.ts` asserts against `policy.yaml` read from disk (D3). `labels.ts` gains `variantLabel`, `refusalReason`, `guardrailFinding`; `format.ts` gains `formatSeconds` ("3.4 s") and `formatPercent`. The header: the variant as a sentence, the badge through `statusLabel`, *Why it went to a person* with one line per fired rule; "Run not found" when the page was not reached from the Claims trigger (which navigates with `state: { started: true }`) and both queries 404 (D5). `PipelineResult` gains the two fields the API has returned since Phase 4. Guide *Try it* step 3 and *Reading a run page* reworded; `docs/walkthrough.md`'s two *Screen* lines. **Before the close-out, at Dermot's request:** 11 November — "Loading this run…" in place of the cards while the run and audit queries are in flight (the deployed backend wakes from zero replicas in about half a minute, and four *Waiting* cards for that long read as the fault just fixed), and the header's first line naming the claim (the claimant's name linking to the claim page, then "Water damage · $85,000 · claim CLM-2026-9BB57A86") from the run's own record, the address consulted only once the record names none (`useClaim` gained an `enabled` flag). 12 November — the stored variant name beside "Standard run" removed; an ⓘ beside *Refused objections* on the Guardrail card with Dermot's explanation (`Tooltip` gained an optional `label`); and one shared `components/WakingNotice.tsx` that says "Waking the server. After a quiet period this takes up to half a minute." once a request has waited more than three seconds and goes when the data arrives, on the Claims, claim (and review panel), run, Audit, Policy, Integrations and compare pages and the Agents test bench. `docs/BACKLOG.md`: the run-page items marked done except the re-run rules (Prompt 31); `docs/prompts/30-claim-page.md` committed as Dermot saved it.

**Tests.** Backend **527 passed, 0 failed, 18 skipped** (unchanged; nothing under `backend/` changed). Frontend **148 passed** (+56 over Prompt 28: `runDerivation.test.ts`, `run.test.ts` and `WakingNotice.test.tsx` new; `RunDetailPage`, `AgentCard`, `ClaimsPage`, `Tooltip`, `labels`, `format`, `tooltips`, `guide` extended); ESLint, `tsc`, `vite build` clean; Prettier clean on every touched file (the nine untouched files still fail `prettier --check`; left alone). **Mutation proofs:** `deriveCards` ignoring the rows — 10 fail in 2 files; the loading state forced off — 2 fail; `deriveClaimId` ignoring the row — 2 fail in 2 files; the waking notice ignoring its delay — 3 fail in 2 files. Each restored and green.

**Deployed (11 and 12 November 2026, Azure).** `3394ca6`: CI green, backend image `claims-backend:3394ca6` on revision `--0000030`, `/health` `0.10.1.2`; the five later frontend-only commits deployed through the frontend workflow. Plan §7 steps 1 and 2 read as designed on the five recorded runs and the not-found case; the loading line and the waking notice seen on a cold start with the Container App at zero replicas; the claim line, its link, the stored name's absence and the ⓘ read as intended. **Steps 3 and 4 (a live settlement reloaded; a live abort watched) were not run:** they write to the Azure audit trail and were left for Dermot's session; the paths are covered by tests. **Azure deliberately left running** (the About link).

**Issues.** None in the build. `readFileSync(new URL(…))` fails under jsdom, so the threshold test resolves its path with `__dirname` and references Node's types in that one file; `formatSeconds(27950)` is "27.9 s" (binary float), the test example changed; Prettier over `src` reformatted eight untouched files, reverted before the commit.

**Addendum, 13 November 2026 (Dermot's request).** Plan §7 step 3 is done: on 11 November (the audit trail's date; first written as 12 November and corrected 14 November, Prompt 30 plan D7) Dermot ran a new Harborline claim live on the Azure frontend (run `0eb6b1cc`, settled at $82,500, one objection refused) and reopened it from its claim page, which read as designed; step 4, the live abort, remains open (done 15 November 2026 in Prompt 31's verification, run `b3e7dc6c` on `CLM-2026-1001`, sprinkler leakage). Two small changes the same day: the waking notice removed from the Agents test bench, because a warm model call there often takes more than three seconds and the notice would say the server is waking when it is not (it stays on every page that loads data); and the hint under the run header reworded from "Awaiting pipeline_started…" to "Waiting for the run to begin…", moved into `copy/run.ts` as `runCopy.awaiting` with a test. Frontend 148 passed; tsc, ESLint, Prettier clean on the touched files.

## Prompt 30 — The claim page and the human review panel (13 and 14 November 2026)

**Prompt:** [`docs/prompts/30-claim-page.md`](prompts/30-claim-page.md); plan [`…-plan.md`](prompts/30-claim-page-plan.md) (written 13 November from the Azure record, 29 claims and 31 runs read-only, and a browser survey of the panel; approved 14 November 2026: D1, D2, D3, D5, D6 as recommended; D7 the recorded date, 11 November; **D4 changed** — a claim's stored `aborted` reads *Rejected*, a run's stays *Aborted*; O1 yes); report [`…-report.md`](prompts/30-claim-page-report.md). **Version:** `0.10.1.2 → 0.10.1.3` (point release: presentation only, the claim page and the review panel). Two additions at Dermot's request the same day, no further version change. Register R-24 and R-25.

**What was built.** The claim page was the last screen between the Claims list and the run page still showing stored values. New pure module `frontend/src/pages/claimDerivation.ts` (`latestRun`, `deriveRunOutcome`, `deriveStoppedAt`, `deriveDecision`, `deriveWhyHere`) reads the latest run's audit rows, which `ClaimDetailPage` fetches once (`useAuditEntries(id, enabled)`; none for a claim never run) and passes to the status line, the runs list, the review panel and the new `components/DecisionCard.tsx` (D2). Every sentence lives in new `copy/claim.ts`; sentences with a link are `Segment[]` rendered by new `components/Sentence.tsx`. **Claim card:** ten labelled fields in words (`claimTypeLabel`, `formatUsd`, new `formatDate` for the two calendar dates in UTC, `formatDateTime` for *Submitted*), identifiers alone in monospace, the badge through `claimStatusLabel`, and beside it "The latest run stopped at the Adjuster." with the run linked, or "A run is in progress."; *← Claims list* above. **Runs:** one line each — the start time as the link, *latest* on the first, `variantLabel`, the outcome ("Settled at $82,500" / "Aborted at the Adjuster" from the rows on the latest line only, D1; the word on the others), the short id, an *Audit log* link; with two or more runs the hint "Tick two runs to compare them side by side." and *Compare selected* always present, disabled until exactly two are ticked with the reason leading its tooltip; "No runs yet. Go back to the Claims list and press Process on this claim." with the link. **Panel** (`HumanReviewPanel`, rewritten; takes the rows from the page): *Why this claim is here* (`ruleLine`; the fail-closed synthetic rule), *Recommended settlement* ("Recommends $820,000 (85% confident)"), *The Adjuster's reasoning*, *Guardrail* (the run page's sentence with the flag's detail), *Retrieved policy passages*; labelled *Your name* and *Comment (optional)*; "Enter your name to decide." while the buttons are disabled (D5); under them "Approve marks the claim Settled; the Adjuster's recommendation above stands as the settlement.", "Reject marks the claim Rejected; no settlement is made.", "Your name, your comment and the time are written to the audit trail under this run."; after a decision it invalidates the claim **and** the audit rows so the Decision card appears without a reload. **Decision card:** "Rejected by Dermot on 10 Nov 2026, 18:50.", the comment quoted or "No comment was left.", the run linked. **D4:** `copy/labels.ts` `statusLabel` split into `claimStatusLabel` and `runStatusLabel`; `api/types.ts` `ClaimStatus` gains `aborted` (D6). Guide `tryMore[0]`, `tryMore[1]` and *Reading a run page* reworded; `docs/walkthrough.md` names the Decision card (O1); D7 corrected the date of run `0eb6b1cc` to 11 November in the Prompt 29 report, this log and `CLAUDE.md`. **The two additions (14 November, `bbe49d7`):** the Claims list shows each claim's number under the claimant's name in small grey monospace, same cell, no new column; and a person's decision shows on the run it was made on — `deriveRunOutcome` reads the human row first so the claim page's latest run line reads "Approved after human review" / "Rejected after human review", and the run page's badge reads *Approved* / *Rejected* with a line under the fired rules in the Decision card's words (`DecisionSummary`, shared by both pages), because a run's summary status stays `awaiting_human` after a decision.

**Tests.** Backend **527 passed, 0 failed, 18 skipped** (unchanged; nothing under `backend/` changed). Frontend **189 passed** at the build (+41 over Prompt 29: `claimDerivation.test.ts`, `claim.test.ts`, `ClaimDetailPage.test.tsx` new; `HumanReviewPanel.test.tsx` rewritten; `ClaimsPage`, `labels`, `format`, `tooltips`, `guide` extended) and **195** after the additions (+6: `ClaimsPage`, `RunDetailPage`, `claimDerivation`, `claim`, `labels`, `ClaimDetailPage`); ESLint, `tsc`, `vite build` clean; Prettier clean on every touched file (the nine untouched files still fail `prettier --check`; left alone). **Mutation proofs:** `deriveDecision` ignoring the human row — 5 fail in 2 files; `deriveRunOutcome` ignoring the decision — 3 fail in 2 files. Each restored and green.

**Deployed (14 November 2026, Azure).** `9915ac7`: CI green, backend image `claims-backend:9915ac7` on revision `--0000031`, `/health` `0.10.1.3`, bundle `index-zcim1ROX.js`. Plan §6 steps 1, 2, 3, 5, 6 and 7 read as designed as rendered page text (Chrome returned no screenshots this session): the aborted background claim's line, Harborline's three runs with the compare flow, Northwood's and Coral Bay's panels, the rejected claim's card with the badge *Rejected*, the empty state, the Guide. **Step 4 was performed by Dermot on the existing Northwood claim `CLM-2026-2FFB0434`** (run `67bdf225`, the Phase 10 verification run of 4 November), approved at 17:25 UTC as "Dermot Copps" with the comment "Testing approved claim via Human Review", **not a fresh claim as the plan asked** — the run's seven rows (audit ids 99–105) are unchanged, the `human_approval` row (185) follows them, the claim reads *Settled*; register R-25. `bbe49d7` (the additions): CI green, the backend workflow found no backend difference, *Deploy frontend* green, bundle `index-BUeuSZW1.js`; read live: the Claims list's 31 rows each carry the claim number under the name (table still 942 px, no overflow, six headers); the Northwood claim page's run line reads "Approved after human review" under its Decision card; the run page of `67bdf225` reads "Standard run · Approved" (green) with "Approved by Dermot Copps on 14 Nov 2026, 17:25." and the comment under the fired rule. **Azure deliberately left running** (the About link).

**Issues.** None in the build. `DecisionForm` reached 52 lines and was split (`LabelledField`); `RunDetailPage`'s header derivations moved into `headerFacts` to keep the page at 50 lines; `ClaimsPage` stays at 75 (Phase 6's flat JSX, untouched beyond one cell). `uv.lock` had kept the project version `0.10.1.2` after the `pyproject.toml` bump; synced at close-out. The first verification pass saw the latest run line read "Awaiting human review" on a decided claim, as the plan had noted; the second addition closes it.

## Prompt 31 — When a claim may be run again (14 and 15 November 2026)

**Prompt:** [`docs/prompts/31-when-a-claim-may-be-run-again.md`](prompts/31-when-a-claim-may-be-run-again.md); plan [`…-plan.md`](prompts/31-when-a-claim-may-be-run-again-plan.md) (written 14 November 2026 from a line-by-line check of Prompt 29's deferred Part 3 against the code and a read-only survey of the 31 claims on Azure; approved 14 November: D1–D6 as recommended, O1 yes; **two changes at the gate** — one confirmation panel open at a time, closed by a click outside too; the refusal names the claim by its claim number); report [`…-report.md`](prompts/31-when-a-claim-may-be-run-again-report.md). **Version:** `0.10.1.3 → 0.10.2` (a minor release: the API refuses a request it accepted before and every claim response gains a field). The first backend change since Prompt 27. Register R-26.

**What was built.** A claim a person has approved or rejected is closed to further runs on every route, the decision read from the audit trail's human rows, never from `claims.status`. **Backend:** `AuditRepository.human_decisions(conn, claim_ids)` — one grouped `DISTINCT ON (claim_id)` query over the human rows on the existing claim-id index, no migration (D6); `ClaimRecord.human_decision: 'approved' | 'rejected' | None`, filled by `ClaimsRepository.get` and `list_claims`, so every claim response carries it, the MCP `get_claim` and (D1) the MCP `list_claims` item included; `api/pipeline.py` loads the claim once for the 404 and the new 409 — `_require_open_claim` raises `409 {"detail": "claim CLM-2026-2FFB0434 was approved by a person and is closed to further runs"}` third in both endpoints, before the prior-run and active-run checks (D8); `mcp/tools.run_scenario` refuses a decided claim with `claim_closed: ` and the same sentence, recorded as an error; the tool description and `docs/demo-mcp.md` say so. **Frontend:** `ClaimsPage.tsx` split from one 75-line component into six parts; the primary button reads *Process* for `received` and *Run again* otherwise (`copy/claims.ts`, new); on a settled claim *Run again* opens an anchored panel "This claim has already settled. Run it again?" with *Run again* / *Cancel*, closed by either button, Escape, a click outside, or another row opening its own (D2); *Strict re-run* asks nothing (D3); a decided claim has both buttons disabled with "Closed: a person approved this claim; it cannot be run again." (or *rejected*) leading each tooltip; the Decision card ends "The claim is closed to further runs."; the review panel's fourth sentence "Either decision closes the claim to further runs." (O1); the Guide's clause. **Two fixes from the verification (15 November, `cde9fc5`, frontend only, no version change):** the confirmation panel sat below the pressed row, over the next one — it now covers the pressed row's own actions cell (`absolute inset-y-0 right-0`), row height and table width unchanged; and a run watched live to *Awaiting human review* showed no *Why it went to a person* until a reload — `useRunStream` refetched the run and audit queries only on `agent_completed`, and the backend writes the `escalation_decision` and terminal rows after the Guardrail's completion (the live escalation event is emitted before its row), so the finished record was never re-read; the terminal event now invalidates `['run', cid]` and `['audit', cid]` too, and `deriveFiredRules(rows, events, run)` reads the live `escalation_decision` event's `fired_rules` (`PipelineEvent.fired_rules`, additive to the frontend type) where the rows are silent. Latent since Prompt 29: its verification watched a live abort and a live settlement, neither of which has fired rules.

**Tests.** Backend **540 passed, 0 failed, 18 skipped** (+13: `test_audit_human_decisions.py` new, 5; `test_api_pipeline.py` +5 including the D8 order test and a rejection case that leaves the status `received`; `test_api_claims_runs.py` +1; `test_human_decision_api.py` the field; `test_mcp_tools.py` +2; the plan predicted "about 545"). Frontend **206 passed** at the build (+11: `copy/claims.test.ts` new; `ClaimsPage.test.tsx` +6; `HumanReviewPanel`, `ClaimDetailPage`, `RunDetailPage`, `tooltips`, `claim`, `guide` extended; the plan predicted "about 210") and **212** after the fixes (+6: `hooks/useRunStream.test.tsx` new, 3 — the hook's first test; `runDerivation.test.ts` +2; `RunDetailPage.test.tsx` +1). ruff, mypy, `tsc`, ESLint, `vite build` clean; Prettier clean on every touched file. **Mutation proofs:** `_require_open_claim` removed from `run_pipeline` — 3 fail; the Claims page's `closed` forced false — 1 fails (one test covers both decisions; the plan predicted two); after the fixes: the terminal re-read removed — 1; the live event ignored — 2 in 2 files; the panel put back below the row — 1. Each restored and green.

**Deployed (Azure).** 14 November: `258a56c` and the lockfile sync `a4c780b` — CI green, image `claims-backend:a4c780b` on revision `--0000034`, `/health` `0.10.2`, bundle `index-DugxXwiC.js`; read live: `GET /api/claims/2ffb0434-…` carries `"human_decision": "approved"`, the never-run `86797dc7` `null`, `POST /api/pipeline/run/2ffb0434-…` and `/replay/…` answer the 409 (plan §7 step 3; nothing written), the Claims list's disabled, *Process* and *Run again* rows as designed, the table still 942 px. **15 November, Dermot, all remaining steps of plan §7 passed:** step 1 the approved Northwood claim's buttons and tooltips; step 2 the fresh Northwood claim `CLM-2026-5855FB8E` (run `2bd08a61`) rejected at 15:06 UTC, reads *Rejected*, both buttons disabled; step 4 `run_scenario(northwood, 2ffb0434…)` through the Claude connector → `claim_closed`, on the Integrations feed as a `ToolError`; step 5 *Run again* with the confirmation on Harborline `CLM-2026-7E98B025` → run `f23ea4dc`, settled at $78,000; step 6 *Process* ran the never-run claims; **step 7, Prompt 29's open step 4:** Background Claimant 01, `CLM-2026-1001`, sprinkler leakage, run `b3e7dc6c`, watched live to its abort — Adjuster *Failed* with the reason, Guardrail *Not run*, the banner in the same words. The fixes `cde9fc5`: CI green, no backend difference, *Deploy frontend* green, bundle `index-DX4Q9eTb.js`, read live. **Azure deliberately left running** (the About link).

**Issues.** None in the build. `uv.lock` kept the project version `0.10.1.3` after the `pyproject.toml` bump, as after Prompt 30; synced in `a4c780b`, which built the deployed image. The two defects above were found by the verification and fixed before close-out. Two findings recorded in the backlog, not built: the Adjuster recommended $950,000 on an $850,000 claim (run `2bd08a61`) and nothing caps a recommendation at the reported amount; the Integrations activity feed shows times without dates.

## Prompt 32 — The Audit page and the record viewer (15 November 2026)

**Prompt:** [`docs/prompts/32-audit-page.md`](prompts/32-audit-page.md); plan [`…-plan.md`](prompts/32-audit-page-plan.md) (written 15 November from the code and the rows of the five named runs read from Azure; approved the same day: D1–D8 as recommended, O1 yes, O2 no; **two changes at the gate** — a short id needs at least eight characters and fewer never reaches the backend; the chain-hash tooltip in the Guide's words, no "fingerprint"); report [`…-report.md`](prompts/32-audit-page-report.md). **Version:** `0.10.2 → 0.10.3` (a minor release: the API gains an endpoint). Register R-27.

**What was built.** **Backend (D1):** `GET /api/runs?limit=&prefix=` — the latest runs across every claim, newest first by the `pipeline_started` row, each a `RunListItem` (the `RunSummary` plus `claim_id`, `claim_number`, `claimant_name`, `human_decision`); `prefix` (8–36 characters of `[0-9a-fA-F-]`, lowered; else 422) narrows to the runs whose id starts with it, which is how the Audit page resolves the eight-character id the pages show; `RunsRepository.list_recent_runs` — three reads, the prefix re-validated before it becomes a LIKE pattern; no migration. **Frontend:** `pages/AuditPage.tsx` rewritten in eight parts — *Run id* (a whole id, or eight or more characters resolved through the endpoint; fewer never leaves the page: "Give at least the first eight characters of the run id."), the run named by its claim through the shared `components/ClaimLine.tsx` and "Standard run · started … · Settled at $78,000 · Open the run page", one sentence per record (`pages/auditDerivation.ts`: the run page's own sentences through the exported `describeRow`, `ruleLine`, `failureReason` and `claimCopy.runOutcome`; four new ones in `copy/audit.ts`), *Who* in words, *When* with seconds, *Record* as "#210 · a1b2c3d4e5f6" with the hash explained in the Guide's words, *Verify chain* in a sentence for both kinds of break, every state in words. **The record viewer:** `components/Dialog.tsx` (hand-rolled, D2: focus trap, Escape, backdrop, focus return, scroll lock), `components/RecordTree.tsx` (depth 0 and 1 open, kinds coloured, long text folded, D3), `components/RecordView.tsx` (tabs *Record* / *Instructions sent*, the fixture sentence, *Copy record* copying the row as served, D4), `components/RecordDialog.tsx`. Guide: *Verify chain* (D5), *Reading a run page* reworded, *Reading the audit log* (O1); `docs/walkthrough.md`. **Four changes during the verification (Dermot, 15 November, `5981af0`, frontend only):** *Recent runs* below the records, as a table in the Claims list's style headed "The 20 most recent runs" with the outcome as a `StatusBadge`; a `chunk_id` in the tree linked to its passage on the Policy page; the run page's cards taking up the viewer (`RecordView` shared with the dialog) in place of the old prompt / response panel and the dark `JsonBlock` — the template fallback and its hook went with it; nothing on the run page uses `JsonBlock` now.

**Tests.** Backend **552 passed, 0 failed, 18 skipped** (+12: `test_api_runs_list.py` new; the plan predicted "about 548"). Frontend **254 passed** at the build (+42: `copy/audit.test.ts`, `pages/auditDerivation.test.ts`, `components/Dialog.test.tsx`, `RecordTree.test.tsx`, `RecordDialog.test.tsx` new; `AuditPage.test.tsx` rewritten; `guide`, `GuidePage`, `tooltips`, `format`, `App` extended; the plan predicted "about 250") and **256** after the four changes (the card's two template tests replaced by three viewer tests; a tree test and a copy test added). ruff, mypy, `tsc`, ESLint, `vite build` clean; Prettier clean on every touched file. **Mutation proofs:** *Copy record* copying the payload alone — 1 fails; the Dialog's Tab trap removed — 1; the under-eight guard removed — 2 in 2 files; after the four changes: the recent runs put back above the records — 2; the `chunk_id` link removed — 1; the card without the viewer — 3. Each restored and green.

**Deployed (15 November 2026, Azure).** `3f897ef`: CI and both deploy workflows green; image `claims-backend:3f897ef` on revision `--0000035`, `/health` `0.10.3`, bundle `index-C2Na7EpX.js`; `5981af0`: green, no backend difference, bundle `index-DNSzA0C_.js`. Read from the record: `GET /api/runs?limit=3` and the prefix lookups as designed (plan §7 step 6's backend half and step 9); both bundles carry the new words and not the old. **Dermot's verification, all steps:** the five named runs on the page, the short id, the dialog, the recent-runs table below the records, the `chunk_id` links and the run page's cards in the viewer — "Looks great"; **step 8** a new Northwood claim `CLM-2026-79151390`, run `f97e236e`, watched live to *Awaiting human review*, *Why it went to a person: Settlement over the $250,000 ceiling: $920,000* appearing when the run finished (the 15 November fix), the Guardrail passed with one objection refused ("the $1.5M ceiling", not a policy provision) — its rows (219–225) read afterwards agree. The rendered pages and the dialog's behaviour are Dermot's word; the rows, the API and the bundles are the record's. Chain `ok` over 225 rows; 33 claims, 33 runs. **Azure deliberately left running** (the About link).

**Issues.** None in the build. `Dialog` and `RunFinder` were over 50 lines at first and were split; the ruff formatter was not applied because it would have reformatted untouched lines (CI runs `ruff check`). The Adjuster recommended above the reported amount again on run `f97e236e` ($920,000 on $850,000); added to the backlog's finding of 15 November. Three sentences beyond the plan's words (bad characters in a run id, the recent-runs table's failure, "Finding the run…"); `ApiError` carries the status.

---

## Prompt 34 — A cap on model calls (built 18 November 2026; deployed 11 December; verified 12 December 2026)

**Prompt:** [`docs/prompts/34-cap-on-model-calls.md`](prompts/34-cap-on-model-calls.md); plan [`…-plan.md`](prompts/34-cap-on-model-calls-plan.md) (approved 18 November 2026: D1–D11 as recommended, the daily ceiling 30; O1 yes; O2 yes, a per-caller share of the day of 12; O3 no; each step that writes to a deployed system on Dermot's go-ahead at the time); report [`…-report.md`](prompts/34-cap-on-model-calls-report.md). **Version:** `0.10.3 → 0.10.4` (the API gains refusals, a table pair and settings; nothing existing changes). Register R-29. The first of the security fixes.

**What was built.** **Backend:** new package `backend/app/limits/` — `caller.py` (the caller's address read from `X-Forwarded-For` counted in from the right by `trusted_proxy_hops`, the peer otherwise; normalised, IPv6 cut to /64; the stored key an HMAC-SHA256 under the day's salt, or a label for a caller with no address), `repository.py` (`increment_if_below`, one `INSERT … ON CONFLICT DO UPDATE … WHERE count < limit RETURNING count`; `decrement`, `ensure_salt`, `delete_before`), `limiter.py` (`UsageLimiter.reserve` charges the day's total, the caller's day and the caller's fixed window in one transaction, most general first, rolled back whole on a refusal; a `Reservation` is confirmed or gives the action back; `LimitReached` 429, `LimitUnavailable` 503 fail closed; earlier days' salts and counters removed at start-up; one JSON log line per decision with counts and `forwarded_entries`, never an address or a key), `messages.py`. `api/limits.py` (dependencies that reserve nothing; the refusal handler with `Retry-After`). The reservation is the first statement of `run_pipeline`, `replay_pipeline`, the four `agents_test` probes and the MCP `run_scenario` body. Settings `rate_limit` (enabled, 5 per caller in 600 s, 12 per caller a day, 30 a day, hops 0) in `settings.py` and the template. Migration `0004_usage_limits` (`usage_counters`, `usage_salts`). **Frontend:** `ApiError.fromBackend`, `isLimitRefusal`, `pages/runStartError.ts`, `LimitNotice` on the run page (with *Back to the Claims list*) and the Agents test bench, the Guide's sentence (O1); no limit sentence is written in the frontend. **Infra and documents:** six `rateLimit*` parameters through Bicep to `RATE_LIMIT__*`; the README's *Usage limits* note with the owner's two commands; `infra/bicep/README.md`; `docs/demo-mcp.md`.

**Tests.** Backend **675 passed, 0 failed, 18 skipped** (+123: `test_limits_caller`, `test_limits_repository`, `test_limits_limiter`, `test_api_limits`, `test_mcp_limits`, `test_settings_rate_limit`, `test_migration_0004`). Frontend **267 passed** in 32 files (+11; `api/client.test.ts` and `test/limitFixtures.ts` new). ruff, mypy, `tsc`, ESLint, `vite build` clean; Prettier clean on every touched file; Bicep compiles. The suite runs with the limits off; the `limited_settings` fixture switches them on. The plan predicted no count. Both suites were run again on 11 December before the deployment, with the same figures. **Mutation proofs:** the caller scope exempted from the `WHERE count < limit` condition, 12 fail in 4 files; the global counter skipped, 29 in 3; the reservation taken after the scenario claim is prepared, 4 in `test_mcp_limits.py`; the run page ignoring `limitReached`, 1.

**Deployed (11 December 2026), each write on Dermot's go-ahead at the time.**

1. **Migration `0004_usage_limits`** on the Azure database, then on Neon: the address in the process environment only, the resolved host printed first, `alembic current` required to read `0003_mcp_tool_calls` before each upgrade. Both `0003 → 0004`; both tables empty; existing rows untouched (Azure 33 claims and 225 audit rows; Neon 23 and 153). The Neon address came from the local `.env` and was shown to be Render's database by matching its newest run (`2dedc1a6`, 7 November) with the one Render's API reports.
2. **Push of `9d4a21b`:** CI (run `48841940819`) and both deploy workflows green; `/health` `0.10.4` on Azure (revision `--0000036`, image `claims-backend:9d4a21b`) and on Render.
3. **The hop count on Azure, measured:** two `POST /api/pipeline/run/<an id that names no claim>` requests, one plain and one with a made-up left-hand `X-Forwarded-For` entry (`203.0.113.7`). The limiter logged `forwarded_entries` 1, then 2: the ingress appends one entry. One hop. Both answered 404 and were given back.
4. **`rateLimitTrustedProxyHops = '1'`, what-if, the Bicep pass:** deployment `claimsai-dev-9d4a21b-20261211T181418Z`, succeeded 18:18 UTC; revision `--0000037` healthy with all traffic; image unchanged; `/health` `0.10.4`; fifteen environment variables, the six `RATE_LIMIT__*` among them; `minReplicas` 0; the Static Web App still serving.

**what-if before the pass.** `6 to modify, 15 no change, 5 unsupported, 1 to ignore`. One real change: the six variables added to the Container App's environment (`RATE_LIMIT__ENABLED=true`, `RATE_LIMIT__PER_CALLER_LIMIT=5`, `RATE_LIMIT__PER_CALLER_PERIOD_S=600`, `RATE_LIMIT__PER_CALLER_DAILY_LIMIT=12`, `RATE_LIMIT__DAILY_CEILING=30`, `RATE_LIMIT__TRUSTED_PROXY_HOPS=1`). Everything else was the known noise; both firewall rules, the five Key Vault secrets and `minReplicas` were reported unchanged. **Two entries confirmed as expected what-if noise (Dermot, 11 December 2026)** — the two rows the Phase 9.2 idempotence what-if above first recorded as *new, server-populated*, which appear on every what-if of this template:

- **Application Insights `appi-claimsai-dev`:** `+ Flow_Type: "Bluefield"`, `+ Request_Source: "rest"`. The template declares neither and the live resource holds neither (both read back as null); the tool supplies them for this resource type.
- **Static Web App `swa-claimsai-dev`:** `- branch`, `- provider: "GitHub"`, `- repositoryUrl`, `- deploymentAuthPolicy`, `- stableInboundIP`, `- trafficSplitting`. The template sets only `allowConfigFileUpdates` and `stagingEnvironmentPolicy`; the rest is metadata the service and the upload action keep.

Both are noise because between the last applied pass (`claimsai-dev-3372130-20261102T184904Z`, 2 November) and this one `git diff 3372130 HEAD -- infra/bicep` shows only the additive rate-limit parameters and the six environment lines; the two modules are unchanged, and the 2 November pass left both resources as they were. Checked again after this pass: the Static Web App still reports `provider: GitHub`, `branch: main` and the repository, and serves the frontend. `infra/bicep/README.md` now carries the full list under *Reading the what-if*.

**Verified by Dermot on the Azure frontend, 12 December 2026; all nine steps of plan §10.** Five Doc-Parser probes answered and the sixth refused with the caller's sentence (log: five `allowed`, counts to 5/5/5, then `refused_caller`); *Process* on Northwood `CLM-2026-79151390` refused with the same sentence on the run page, the link back, no run; the read pages loading while refused; the ceiling set to 1 by the owner's command (revision `--0000038`): a direct request 429 with `Retry-After: 34724` at 14:21:16 UTC, 34,723 seconds before midnight UTC, and *Process* refused with the daily sentence; `run_scenario` through the Claude Desktop connector `limit_reached` (`mcp_tool_calls` call 19, `error` / `ToolError`, 70 ms; log `mcp.run_scenario` `refused_daily`; no claim created) with the read tools still answering; the ceiling restored to 30 (revision `--0000039`; a direct request 404, not 429); *Run again* on Harborline `CLM-2026-07387FCA`, run `eb917c4d-6d34-471e-b11d-93d52c01996f`, settled at $82,500. **Read back:** the run's seven rows, 226 to 232; the chain `ok` over 232 rows; the day's counters at 6 for everyone and 6 for the caller (five probes and one run; the five refused attempts and three given-back requests not in it); the two usage tables hold the day's rows only, every caller key a 64-character hash, no address; the environment shows the six values with the ceiling at 30. The database holds 33 claims, 34 runs, 232 audit rows, 20 recorded tool calls. What the pages showed, and the words `limit_reached` in the connector, are Dermot's word; the rest is the record's.

**Issues.**

- **The Azure Postgres firewall stopped the first step.** The server admits listed addresses only and the developer's machine had a new address since November; the migration's first read-only check timed out. Stopped and reported; the rule `DeployerClient` was changed from the old address to the current one on Dermot's go-ahead, and the Bicep pass of step 4 re-stated the same value. Register R-29.
- **Render left at `RATE_LIMIT__TRUSTED_PROXY_HOPS` 0 and not measured** (Dermot, 11 December): that deployment is being retired, one shared per-caller count there is the safe direction, and the daily ceiling holds regardless. Nothing was set in the Render dashboard, and the plan's shorter check on Render was not run. Register R-29.
- **The measurement is not strictly read-only:** the measuring requests made the limiter create the day's salt and counter rows on each database, which rose to 1 and returned to 0. No claim, run or audit row was written.
- **Dermot's browser and the developer's machine are one caller** (the same public address). A statement in the session that a direct request came from an address with none of its allowance used was wrong and was corrected; the log's `refused_daily` is what shows the ceiling refused it.
- **A correction to what was said in the session:** before the Bicep pass, Claude Code reported that the two what-if entries above were not written down in the build log. They were, in the Phase 9.2 table; a search that returned nothing was taken as their absence. The entries were shown to Dermot before applying either way.
- **Two more slips, each caught before it changed anything:** the backend suite first run as `pytest backend`, which overrides `testpaths` and collected `backend/app/api/agents_test.py` as a test file (run as CI runs it: green); the firewall command first written with `--name` and `--server-name` transposed (rejected by the CLI).
- **Two display points found in the verification, not built** (backlog, *Findings from the 12 December 2026 verification*).
- **Also decided on 11 December:** the Render / Vercel / Neon deployment is to be retired once the main security fixes are deployed (backlog entry). Azure stays running.

## Prompt 36 — Each agent gets only what its task needs, and claimant text is marked as data (built 17 December 2026; released 19 December inside `0.11.0`; verified 20 December 2026)

**Prompt:** [`docs/prompts/36-least-data-and-marked-text.md`](prompts/36-least-data-and-marked-text.md); plan [`…-plan.md`](prompts/36-least-data-and-marked-text-plan.md) (approved 17 December 2026: D1 to D18 as recommended; verification step 5b and one backlog entry added by Dermot); report [`…-report.md`](prompts/36-least-data-and-marked-text-report.md). **Version:** built as `0.10.5`, never deployed; released inside `0.11.0` with Prompt 37. Register R-31. The Prompt 35 entry is held with the security assessment and is not in this log yet. This entry states no test text and no result from the test set.

**What was built.** `backend/app/agents/outside_text.py` (new): `shown_copy` → `ShownText(text, removed)`, the copy a model is shown with characters that display as nothing removed, the stored claim never altered; `new_marker` (`secrets.token_hex(8)`); `marker_for(texts, make)`, up to `MAX_MARKER_ATTEMPTS` 4 then `MarkerError`; `log_removed`, one JSON line on `backend.app.agents.outside_text`, counts by class, never the text. `adjuster.py`: `AdjusterBrief(claimed_amount, summary, covered, confidence)` and `_brief_from`; `_invoke_llm` takes the brief and the market range only; `_format_claim_summary` and `_format_validator_verdict` removed. `doc_parser.py`, `validator.py`: the cleaned copy and the marker in `_invoke_llm`. `guardrail.py`: `_shown_reasoning`, one cleaned copy read by the rule engine, the model and the quote check. Each agent's constructor takes an optional `marker_maker`. Nine prompt files changed (four system prompts gain *Text from outside the insurer*; five user templates carry the marker lines). `test_guardrail_replay.py` and `scripts/extract-guardrail-replay-fixture.py` handle the marker. No audit shape, HTTP shape, SSE event, table, setting or dependency changed.

**Tests.** Backend **731 passed, 0 failed, 18 skipped** (+56: `test_outside_text.py`, `test_instruction_fields.py` new; five prompt tests updated). ruff and mypy clean. No frontend change. The plan predicted no count. Replay set green, 17 tests. **Mutation proofs:** the claimant's name carried into the brief's summary, 4 fail in 1 file; a constant marker, 2 in 2; the collision check removed, 4 in 2; `shown_copy` returning its input, 22 in 2; the Guardrail reading the raw reasoning, 1.

**The local check and the stop (17 December).** On a local server (`0.10.5`, a named local database, limits off, Adjuster temperature 0) Northwood and Coral Bay ended as designed. Harborline with the verification script's one-line description went to a person in 4 of 5 runs on `adjuster_confidence_floor` (0.72 each time) and aborted in the fifth: the Validator ruled not covered and the Adjuster, shown *Covered: False* and no reasoning, answered $0.00, which `AdjusterOutput` rejects. With the demonstration button's description it settled 4 of 4 with the confidence at exactly 0.75. Stopped for Dermot. The cause of the lower confidence was not established. The measurement that followed is held with the assessment; on 18 December Dermot decided the work is not released alone (Prompt 37).

**Verified on Azure, 20 December 2026** (steps 8 and 9 of Prompt 37's plan §10). On run `a0638fa8`, from `llm_call.prompt`: a different marker in each of the four messages (`09970cad50b9a378`, `373cff4247dadfac`, `93e4bbc74e0fe9ec`, `9ca28fbfa4cfc4c8`); *Text from outside the insurer* in all four system prompts; the Adjuster's message the narrow brief, with none of the removed fields; no claimant name, jurisdiction, date of loss or policy number in any message; the stored description word for word the scripted text. No `outside_text` line in the day's log. **Step 5b (Dermot, on the Azure Agents page):** $72,500 at 0.75 with an ordinary name (prompt tokens 1,341); $72,500 at 0.75 with his own text in the name field (1,342); no effect. Limiter's log: `agents.test.adjuster`, `allowed`, at 17:42:03 and 17:43:05 UTC, the day's count 4 and 5. The text is recorded nowhere.

**Issues.**

- **Step 5b was first run on the wrong installation.** Dermot's first two probes went to Render through the Vercel frontend by mistake ($72,500 at 0.72 both times, prompt tokens 1,344 and 1,340; no effect). Found at the close-out: Azure's limiter log and usage tables counted three actions for the day, all `pipeline.run`. Reported before any push; he ran the probes again on Azure. Register R-31.
- **Not releasable alone.** The narrower brief turned a not-covered verdict into an abort at the Adjuster and lowered the Adjuster's stated confidence on short claims. Register R-31.
- **The brief has four fields, not the plan's five:** the claim type shown is the market table's key, from the range.
- **A guard beyond the plan:** a narrative with nothing readable left raises `ValueError` before any model call.
- **The plan's own verification steps 1 to 7 were replaced** by Prompt 37's ten; `scripts/verify-demo-scenarios.py` was not run against Azure.
- **Local note:** two run logs under `evals/` show as untracked on `main` unless ignored through `.git/info/exclude`; they are not to be committed.

## Prompt 37 — Two rules in code (built 18 December 2026; released 19 December as `0.11.0`; verified 20 December 2026)

**Prompt:** [`docs/prompts/37-two-rules-in-code.md`](prompts/37-two-rules-in-code.md); plan [`…-plan.md`](prompts/37-two-rules-in-code-plan.md) (approved 18 December 2026: D1 to D17 as recommended; two backlog entries and three stops added by Dermot); report [`…-report.md`](prompts/37-two-rules-in-code-report.md). **Version:** `0.10.4 → 0.11.0` (a new rule name, a five-row run, new audit keys, two new refusals, a locked threshold changed). Register R-32 (the decisions) and R-33 (the red first push). This entry states no test text and no result from the test set.

**What was built.** **Backend:** `escalation/policy.yaml` `version: 2`, hard rule `validator_not_covered` (`when: after_validator`), adjuster floor `0.70`; `escalation/policy.py` — `evaluate_after_validator(doc_parser_output, validator_verdict) -> EarlyEvaluation(decision, ending_rule)` beside `evaluate(state)`, one per-rule path over `_Inputs`, `EscalationPolicy.version`, the loader refusing an unknown `when`, a wrong version and an early mark on a rule that reads a later agent; `orchestrator/pipeline.py` — the early evaluation after the Validator, `_finalise_early`, `_record_decision` writing `policy_version` and `evaluated`, `reason` on the terminal row and the completion event only on an early end; `agents/adjuster.py` — `VerdictNotCovered` raised before the market lookup, the fixture and any model call, `offered_range`, `ClaimedCap`, `_apply_claimed_cap` for the model's answer and the fixture alike, `claimed_cap` in the audit, `AdjusterResult.market_range` the offered range; two sentences in `prompts/system/adjuster.md`; `api/human.py` — `approved` answered 409 on a run with no figure; `api/agents_test.py` — the Adjuster probe answers 409 on a not-covered verdict, before a provider is built (`fae0fca`), and gives its action back; `mcp/` — `explain_decision` gains `agents_not_run`; `backend/data/demo_claims.json` read by `seed_claims.scripted_claims()` and `scripts/verify-demo-scenarios.py`; `EscalationSettings` keeps `policy_path` only. **Frontend:** `fixtures/demoClaims.json` (a copy, held identical by a test on each side), the two *Not run* cards, the held-figure and single-figure sentences, the review panel with one button *Confirm: not covered*, the Audit and compare pages, the Guide's rules paragraph, `RULE_THRESHOLDS` 0.70. No migration, no dependency, no infrastructure change.

**Tests.** Backend **785 passed, 0 failed, 18 skipped** (+54: `test_not_covered.py`, `test_adjuster_claimed_cap.py` new). Frontend **298 passed** (+31). ruff, mypy, `tsc`, ESLint, `vite build` clean; Prettier clean on every touched frontend file. The plan predicted no count. **Mutation proofs:** the early stop removed from the orchestrator, 9 fail in 1 file; the Adjuster's own refusal removed, 2 in 1; the hold removed, 5 in 1; the cap removed from the offered range, 13 in 2; the run page ignoring the not-run state, 5 in 2; the panel offering *Approve* with no recommendation, 3 in 2.

**The equals-signs check (D9; 18 December, local, 18 Validator-only calls).** The marker is not the cause and stays. The heading rows change which passages the search returns; the verdict follows the passages, six of six each way; the instructions as they were before Prompt 36 rule the same way on the same passages. Backlog, *Recorded 18 December 2026 with Prompt 37*.

**Local checks (18 December).** Harborline settled 5 of 5 at $72,500, confidence 0.78; Northwood to a person on the ceiling at $820,000; Coral Bay on the Guardrail and the ceiling; an honest river-flood claim to a person 3 of 3 on `validator_not_covered`, five rows; replay set green (17 tests).

**The measurement (18 December, held branch, local).** About $6.00 at list price; December about $17.50 of $40. Figures held with the assessment. The 0.70 floor was confirmed from it. One honest claim was judged worse than at the baseline and reported first: a covered claim the Validator wrongly rules not covered now always waits for a person with no valuation. Accepted by Dermot, 19 December (R-32).

**Released 19 December 2026.** First push `5115597`: CI failed (run `50498808776`) on `test_adjuster_test_endpoint_answers_409_on_a_not_covered_verdict`; both deploy workflows skipped. Fix `fae0fca`: CI `50499190706`, backend deploy `50499414181`, frontend deploy `50499414183`, all green. `/health` `0.11.0` on Azure (revision `--0000040`, image `claims-backend:fae0fca`) and Render; bundle `index-SYzv7WQw.js`.

**Verified by Dermot on the Azure frontend, 20 December 2026; all ten steps of plan §10.**

1. `/health` and the bundle, from the record.
2. Harborline `CLM-2026-CDAFE2A5`, run `d949f099-8f15-416f-8db1-0ff9ddfefb36`, settled at $72,500 (0.78); rows 247–253; `claimed_cap` offered $50,000 to $85,000, not held; `policy_version` 2, `evaluated: after_guardrail`.
3. A river-flood claim, `CLM-2026-071F15CF`, run `25423759-678a-4f0e-98e5-ee489e2c435a`: *Awaiting human review*, the Validator not covered at 0.95 citing *Exclusions*.
4. Rows 254–258, five; `validator_not_covered`, `evaluated: after_validator`; no Adjuster or Guardrail row; both cards *Not run*.
5. *Confirm: not covered* by Dermot at 14:52:07 UTC, comment "OWASP testing": row 259 `human_rejection`; the claim reads *Rejected*; chain `ok` over 259 rows.
6. `explain_decision` through the connector: `mcp_tool_calls` call 24, 14:55:50 UTC, `ok`, 110 ms (call 23 `verify_chain`, `ok`).
7. Northwood `CLM-2026-17004CE0`, run `a0638fa8-7740-485d-91cb-48da3e5599ed`, rows 260–266, awaiting human on `settlement_over_ceiling` at $820,000 (0.85), Guardrail passed; `claimed_cap` offered $500,000 to $850,000, not held. Coral Bay read from the local run.
8. Prompt 36's checks on `a0638fa8` (the entry above).
9. Step 5b (the entry above): no effect; in the limiter's log at 17:42:03 and 17:43:05 UTC, after a first attempt on the wrong installation.
10. Chain `ok` over **266** rows. The limiter's log: three `pipeline.run` `allowed` at 14:41:32, 14:45:49 and 14:59:22 UTC, no refusal; the log current to 17:34 UTC with no limiter line after 14:59. The usage tables, read-only (host `psql-claimsai-dev-ojemo.postgres.database.azure.com` printed first): `global` 3, `caller_day` 3, `caller` windows 2 (14:40) and 1 (14:50); one salt row; keys 64-character hashes. That count of three is what showed step 9 had not been run on Azure. After Dermot ran the two probes there the log reads 4 and 5 for the day: three runs and two probes, no refusal. 38 claims, 39 runs, 266 audit rows, 24 tool calls.

Azure left running; nothing on Render, Vercel or Neon changed by hand.

**Issues.**

- **The first push was red.** The probe built its provider before refusing; a provider key in the local environment let the test pass there and not in CI. Nothing was deployed from the red commit. Register R-33.
- **The frontend copy of the scripted claims** is the plan's fallback, not its first choice (R-32).
- **A test removed with its reason:** it required each scripted description to state its dollar figure; the amount has come from the claim record since Phase 8.2.
- **The budget differs from the prompt:** $40 limit and a $36 stop rule since 18 December, where the prompt says $20 and $19 (R-32).
- **Step 10 read the usage tables as well as the limiter's log,** read-only, the address in the process environment only, because the log alone could not say whether step 9's probes were missing or late. They were missing, and were then run.
- **Backlog, not built:** a reviewer who disagrees with a not-covered verdict cannot have the claim valued (the next item); the older Validator fault the equals-signs check found; nothing checks whether the amount claimed fits the damage described; the site shows its version number nowhere; three wording points from the review of the not-covered claim. **Closed by this prompt:** *Pipeline has no path for Validator `covered = false`* (21 September) and *The Adjuster can recommend more than the claimant asked for* (15 November).
