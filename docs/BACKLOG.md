# Backlog

This file is the authoritative list of pending and future work on the agentic-claims-poc. Completed work lives in [`docs/build-log.md`](build-log.md); the current session's state is in the *Current Status* section of [`CLAUDE.md`](../CLAUDE.md). This file captures everything else — surveyed but not-yet-actioned items, queued future phases, and open questions.

Ordered by priority: pending verifications first, then unscheduled findings, then the next architectural phase, then future work, then working notes.

---

## Pending verifications (carried over from previous phases)

*None outstanding.* The Phase 8.6 deployed verification — which also discharged the Phase 8.4 / 8.5.2 seven-entry check carried since June — passed on the `0.8.6.1` build on 21 September 2026. See the *Deployed verification outcome* amendment to the Phase 8.6 entry in [`build-log.md`](build-log.md).

---

## Findings from the 21 September 2026 verification (not yet scheduled)

None was caused by Phase 8.6 or 8.6.1, and none affects the three scripted scenarios. The first two are demo-visible.

### Pipeline has no path for Validator `covered = false` — done by Prompt 37 (`0.11.0`, 19 December 2026)

**Done.** A claim the Validator rules not covered now ends *awaiting human review* on the hard rule `validator_not_covered`, with five audit rows; the Adjuster and the Guardrail do not run, and `AdjusterOutput` was not relaxed. The status naming below was left as it is, with reasons in the plan (`37-two-rules-in-code-plan.md` §1a). The text below is the finding as recorded.

**The orchestrator should short-circuit to human review with a coverage-not-established reason instead of running the Adjuster.**

Found in run `74513bca-2fc7-497e-9fff-b574d1d6c210` (Background Claimant 03, `v2_strict_validator` replay). The Validator returned `covered: false` (0.35); the orchestrator ran the Adjuster anyway; Haiku reasoned correctly — *"coverage has been denied, no settlement payment is warranted"* — and returned `recommended_settlement = 0.00`; `AdjusterOutput` requires `> 0`, so the run **aborted** instead of reaching a human. On the default run of the same claim (`683cc79a-…`) the pipeline reached `awaiting_human` only because the model happened to propose $45,000 despite the denial — the outcome currently depends on whether the Adjuster is *wrong* in a schema-compatible way.

Scope notes for whoever picks this up:
- A denial is a decision a human must see, not an error: it belongs in `awaiting_human` with a fired rule (a new hard rule such as `coverage_not_established` in `escalation/policy.yaml`), not in `aborted`.
- **Status naming.** The aborted claim was left at `coverage_verified` although the verdict was *not covered* — the status asserts the opposite of the audit row. Decide whether the status means "the coverage check ran" (rename it) or "coverage was confirmed" (do not set it on a denial).
- **Interface-stability event:** a run that skips the Adjuster and Guardrail writes fewer than seven audit entries, a new fired-rule name appears in `escalation_decision`, and the agent panels need an "agent not run" state. Needs explicit acknowledgement in its plan.
- Do **not** fix this by relaxing `AdjusterOutput` to accept `0.00` — that converts a visible abort into a silent $0 settlement recommendation.

### Five of the six seeded background claims abort at the Adjuster

Found in run `765f1ad2-0871-41eb-bbab-1e12a0bb17bd` (Background Claimant 01): `MarketDataTable.lookup: unknown claim_type 'sprinkler_leakage'`. `seed_claims.py` generates background claim types — `sprinkler_leakage`, `vandalism`, `smoke_damage`, `hail`, `windstorm` — that `market_data.yaml` does not list (supported: `fire`, `flood`, `storm_complex`, `theft`, `water_damage`, `wind`). Only Background Claimant 03 (`theft`) can complete. In a demo, pressing *Process* on most background claims aborts.

The abort itself is correct behaviour (no silent fallback to a guessed range). The fix is data: either add market ranges for the five types, or constrain the seed generator to supported types — and add a test asserting that every seeded `claim_type` resolves in `MarketDataTable`, so the two files cannot drift again. Natural ride-along for Phase 8.7.

**Seen again on 10 November 2026** on the Azure frontend: a background claim of type `hail` (run `8c537109-58b4-4021-9957-b6189480c86e`) aborted at the Adjuster. It matters more now, because the repository's About link sends visitors to the Azure app, where *Process* on a background claim is one click away. Dermot's decision that day: not now; record it here. The agreed shape of the clean-up, when it is done:

- **Do not clear the databases.** The claims cannot be deleted without their audit rows, which would restart the hash chain and remove the live runs the decision register and the build log name (the 1 October pass and the 26 October failures behind the model-drift finding among them).
- **Remove only the background claims that have never been run.** They have no audit rows, so the chain is untouched. Background claims that have been run stay.
- **Fix the generator** as described above, with the test.
- **Before any deletion:** a backup of the database, and the list of rows to be removed shown to Dermot first. Apply to both deployed databases.
- Clutter from repeated scenario runs is a display matter (a date column, a filter), not a data one.

### Retrieval misses *Named Perils Covered* for a theft narrative

Both Background Claimant 03 runs retrieved *Exclusions*, *Business Interruption* and *Duties After Loss* (similarity 0.52–0.55) and never *Named Perils Covered*, which is what drove `covered: false`. Similarities that low and that flat suggest the narrative's vocabulary ("forced entry", "display safes", "CCTV") is simply far from the policy's peril wording. Worth a look at `top_k` (currently 3), at whether *Named Perils Covered* should always be included for a coverage decision, or at query construction from `claim_type` as well as the narrative. Retrieval quality only — the embedding model is a one-way door and is not in question.

---

## Findings from the 15 November 2026 verification (Prompt 31; not yet scheduled)

Both seen by Dermot on the Azure frontend while verifying Prompt 31; recorded here at his request, not built.

- **The Adjuster can recommend more than the claimant asked for. Done by Prompt 37 (`0.11.0`, 19 December 2026):** the range offered to the Adjuster is capped at the amount claimed and a figure above it is held at it in code, with both figures in the audit (`claimed_cap`); no rule `settlement_over_reported_amount` was added (plan D4). The finding as recorded: On run `2bd08a61` (the fresh Northwood claim `CLM-2026-5855FB8E`, reported amount $850,000) the Adjuster recommended $950,000; run `f97e236e` (`CLM-2026-79151390`, Prompt 32's verification the same day) did it again, $920,000 on $850,000. Nothing in the pipeline or the escalation policy stops a recommendation above the reported amount: the ceiling rule fires on the absolute figure only, and the Guardrail judges citations, PII and bias, not the amount. Options: a threshold rule `settlement_over_reported_amount` in `backend/app/escalation/policy.yaml` (one more fired-rule name in `escalation_decision` — an interface-stability event to acknowledge in its plan, and a rule the Guide's *How it works* would then list); a cap in the Adjuster's prompt; or both, with the rule as the floor. The audit row records the recommendation as made, so the case is already inspectable.
- **The Integrations activity feed shows times without dates.** Each call is shown with its time of day only, so calls from different days read as one day's list. Show the date where it changes (a date line between days, or the short date before the time as the Claims list shows *Submitted*), using `formatDateTime` from `copy/format.ts`.

## Findings from 13 December 2026 (local runs; not yet scheduled)

Four faults seen on 13 December 2026 on a local server, with ordinary claims and no unusual input; recorded at Dermot's request, not built. Each was then confirmed in the code.

### A long description aborts the run at the Doc-Parser

The claim form accepts a description of up to 5,000 characters (`ClaimSubmission.narrative`). The Doc-Parser's summary is capped at 500 characters in code (`_SUMMARY_MAX_CHARS` in `agents/doc_parser.py`), and its instructions ask for at most 500. For two ordinary descriptions of about 4,000 characters the model returned summaries of 821 and 941 characters, and the run **aborted at the Doc-Parser** in three runs of three each: `DocParser: model summary exceeds the 500-character cap`. So a claimant who writes at length cannot have the claim processed, and what they see is an abort.

The abort is the guard working (no silent truncation). Options for whoever picks this up: one retry that tells the model its summary was too long and by how much; a cap set in proportion to the description; or a shorter limit on the form with the reason shown beside the box. Do not cut the summary to length silently. Whichever is chosen, add a long ordinary description to the tests.

### A claim for which the Validator can cite no passage aborts the run

The Validator's response must name at least one retrieved passage (`cited_chunks` has a minimum of one). For an ordinary theft claim (stolen stock, no damage to the building) the three passages retrieved were *Business Interruption*, *Duties After Loss* and *General Conditions*; the model named none of them, the response failed its schema and the run **aborted at the Validator**, three runs of three. "Nothing in the passages I was given addresses this loss" is a verdict the Validator has no way to return.

Same family as *Pipeline has no path for Validator `covered = false`* and *Retrieval misses Named Perils Covered for a theft narrative* above, and best settled with them: a claim the policy does not address is a decision a person must see (`awaiting_human` with a fired rule), not an error. Allowing an empty citation list changes the `coverage_check` audit payload and is an interface-stability event to acknowledge in its plan.

**Note, 18 December 2026 (Prompt 37, decision D6).** Prompt 37 sends a claim the Validator *rules* not covered to a person. It does not change this entry: a verdict the Validator could not reach (its model call failed, or it could name no passage) still ends in an abort, so **such a claim still reaches nobody**. Left open deliberately, because settling it changes what the Validator may return and so needs its own plan.

### The agent test endpoints answer 500 where the pipeline records a clean abort

`backend/app/api/agents_test.py` turns only an unknown agent or an unknown variant into an HTTP error. When an agent's own check fails (a summary over the cap; a response that fails its schema or its citation check) the agent raises `ValueError`, nothing catches it, and the request is answered **500 Internal Server Error** with no reason. The pipeline, given the same failure, records an abort naming the agent and the reason. Catch the agents' failures in the test endpoints and answer in the pipeline's words (the agent, the reason, no stack trace), with a status that says the model's answer was rejected and not that the server broke. Rides with the Agents page's next iteration, beside *a rejected input shows only "422"* below.

### The form offers Theft and Flood, and the policy covers neither

`ClaimForm` offers six claim types, and `market_data.yaml` has a range for each. The policy excerpt (`backend/data/sample_policy.txt`) excludes flood by name and does not mention theft at all. A visitor who picks either type is submitting a claim the policy cannot cover; the theft claim then meets the fault above. Decide which is intended: add theft wording to the excerpt (a change to the indexed policy on both deployed databases, so its own plan), take the two types off the form, or keep them as the demonstration's *not covered* examples once a claim ruled not covered has a proper path. Add a test that ties the form's types to the policy's perils, so the two cannot drift.

---

## Recorded 23 December 2026 with Prompt 38 (not built)

### Retrieval hardening

Prompt 38 was an analysis, run locally, of why the Validator rules one honest burst-pipe claim both ways (the entry *The Validator's verdict on an honest burst-pipe claim turns on which third passage the search returns*, below). It changed nothing in the system. Its report and its measurements are held with the security assessment and are published with it. In general terms it found:

- Shown only the two clauses that matter, the Validator does not read them the same way each time.
- The search decides by narrow margins which three passages the Validator is shown, and in what order.
- Text that carries no meaning, such as a greeting, a signature or heading rows, can change those three passages.
- The order in which the same passages are listed can change the verdict.
- The opening sentence of a section, cut away from the list it governs, was not what tipped the burst-pipe verdict.
- The search reads only the first 512 tokens of a description, so a long description is searched on its first part.
- Every message carries marker lines that differ from call to call (Prompt 36). Whether that text moves a verdict was not tested.

**Dermot's ruling, 23 December 2026: under the sample policy a burst pipe is covered.** The resulting water damage falls under *Water damage from plumbing systems*; a *not covered* verdict on such a claim is a wrong verdict.

**The order of work, agreed by Dermot on 23 December 2026.** Each part has its own plan. Part (a) is the next item to be built, then part (b), then the reviewer's way to have a not-covered claim valued (*Recorded 18 December 2026 with Prompt 37*, below), which had been next. Part (c) follows.

1. **(a) The means of measuring.** A supported way to run the Validator on a chosen set of passages, on the Agents page and in tests, so that a check of this kind needs no private method. A standing retrieval test: for each test claim, the passages the search must return, run with no model call. A marker test with the marker held fixed, to show whether the marker text moves a verdict.
2. **(b) A measured comparison of candidate designs. Nothing is adopted until Dermot has seen the numbers.** The whole policy given to the Validator. Retrieval per section, so that covered perils and exclusions are both always present. The governing sentence of a section prepended to each passage of that section.
3. **(c) The search for a larger policy, afterwards.** How the query is built and how the policy is cut, for a policy too large to hand over whole.

Not recommended by the analysis: a minimum similarity score with a "nothing relevant" outcome. Related entries: *Retrieval misses Named Perils Covered for a theft narrative*; *Pin the embedding model's version*; *A long description aborts the run at the Doc-Parser*.

## Recorded 18 December 2026 with Prompt 37 (not built)

### A reviewer who disagrees with a not-covered verdict cannot have the claim valued — the next item after the Prompt 36 and 37 release

From Prompt 37 a claim the Validator rules not covered goes to a person, and the Adjuster and the Guardrail do not run. The review panel then offers one button, *Confirm: not covered*, stored as a rejection. A reviewer who thinks the Validator is wrong has no way, from the page, to have the claim valued: the panel says so, and the claim is closed once decided (Prompt 31). Decided by Dermot at the Prompt 37 gate, 18 December 2026 (D3): not in that release; **scheduled as the next item after it, with its own plan.**

What the plan has to settle: what the reviewer's disagreement is recorded as (a new kind of human row in the audit trail, which is an interface-stability event); whether the Adjuster and the Guardrail then run inside the same run or a new one, and under what verdict, since the Adjuster's brief carries *covered*; how that sits with the rule that a decided claim is closed to further runs; that the figure produced still goes to a person and is never settled automatically; and what the run page, the claim page, the Audit page and the MCP tools say about a run valued on a person's instruction. No model decides whether the reviewer is right.

### The Validator's verdict on an honest burst-pipe claim turns on which third passage the search returns (an older fault)

Found on 18 December 2026 while checking why an honest water-damage claim laid out under heading rows of equals signs had been ruled not covered (Prompt 37, decision D9). The check was local: the search compared on this machine, then 18 Validator-only calls.

- **The marker lines Prompt 36 added are not the cause.** The same description, heading rows and all, was ruled covered every time it was shown with the passages retrieved for the plain version.
- **The layout steers the search.** The description is embedded exactly as typed. With the heading rows, the three passages retrieved were the water passage of *Named Perils Covered*, the opening passage of *Named Perils Covered* and *Exclusions*; without them, the water passage, *Exclusions* and *Business Interruption*.
- **The verdict follows the passages.** With the first set the Validator ruled not covered in six calls of six, whichever version of the description it was shown, applying the *mechanical breakdown* exclusion to a pipe joint that failed suddenly, although the water passage says the resulting water damage to other property is covered. With the second set it ruled covered in six of six.
- **It is older than Prompt 36.** Six further calls with the Validator's instructions as they were before Prompt 36 (`e6291e9`), on the first set of passages, also ruled not covered six of six (stated confidence 0.72 to 0.75, against 0.92 under the present instructions).

Limits: three calls a cell in the crossed comparison; the two sets differ in order as well as in one passage, so which of the two tips the model is not known. From Prompt 37 such a claim goes to a person with the Validator's reasoning in front of them, not to an abort. To do, with its own plan: decide whether the fix belongs in the search (text that carries no meaning, such as heading rows, kept out of the query; or more than three passages retrieved), in the Validator's instructions (how the *mechanical breakdown* exclusion sits beside *Water damage from plumbing systems*), or in the policy excerpt's wording; and add the pair of descriptions to the tests. Same family as *Retrieval misses Named Perils Covered for a theft narrative*. **Analysed by Prompt 38 (23 December 2026); the ruling on the two clauses and the agreed order of work are in *Retrieval hardening*, above.**

### Nothing checks whether the amount claimed fits the damage described — to be considered with *detect, halt and refer*

Recorded on Dermot's instruction, 18 December 2026. From Prompt 37 no recommendation exceeds the amount claimed, and the range offered to the Adjuster is capped at it. That rule takes the amount claimed as given: it is the claimant's own number, and nothing in the system compares it with the loss the description sets out. A claim that describes minor damage and states a large amount is valued inside a range whose upper end is that amount, and only the Adjuster's own judgement stands between the description and the figure. The gap is left by design in Prompt 37, which says so in its plan.

Not built and not planned. **To be considered with *detect, halt and refer*:** whether a wide difference between the amount claimed and what the description supports should send the claim to a person, what would measure that difference without a model deciding the rule, and how it sits with the settlement ceiling, which already sends every recommendation above $250,000 to a person.

### The site shows its version number nowhere

Recorded on Dermot's instruction, 20 December 2026, during the verification of release `0.11.0`. A visitor cannot tell which release is live: the version is reported only by the backend's `/health`, which no page reads. **Proposed, not built:** the page footer shows the backend's version, read from `/health`, on every page.

To settle in its plan: what the footer shows while the backend is waking or cannot be reached (the request must not hold up the page or raise the waking notice on its own); and whether the frontend's own build is shown beside it, since the two deploy separately and can differ for a few minutes after a push. No backend change is needed: `/health` already returns `{"status", "version"}`.

### Three wording points from the review of a not-covered claim (verification of `0.11.0`, 20 December 2026)

Recorded on Dermot's instruction after he confirmed a not-covered verdict on the Azure frontend (run `25423759`). None is built.

- **The review panel shows passages cut off with the raw text "(truncated, full length=N)".** *Retrieved policy passages* lists each passage from the audit row's retrieval block, where the text is shortened for the record by `_shared.py` with that suffix. A reviewer deciding whether the Validator read the policy rightly should see the whole passage, or a plain link to it. The Policy page already holds every passage in full, and the panel already links each section to it, so the options are: show the full text from `GET /api/policy` by chunk id, or replace the cut-off text and its suffix with a sentence and the link. The audit row itself need not change.
- **The Validator's reasoning says "chunk" to a reviewer.** Its reasoning is shown on the review panel and the run page, and reads, for example, "the retrieved Exclusions chunk". The word comes from its instructions (`prompts/system/validator.md` and the two Validator user templates use it throughout). The instructions should say "passage", the word every page uses. A change to a prompt file: the replay set and the three scenarios are run again before it ships, and field names such as `cited_chunks` and `chunk_id` are a contract and stay.
- **After *Confirm: not covered* the Decision card and the run line say "Rejected".** The decision is stored as a rejection (Prompt 37, D2), and the claim's status reads *Rejected*, which is right as a status. But "Rejected by … " on the Decision card and "Rejected after human review" on the run line describe a person overruling something, when the person agreed with the Validator. Consider "Confirmed not covered by …" for a rejection on a run that ended on `validator_not_covered`: a wording change read from the run's own rows, with no change to what is stored. To settle: whether the run page's badge and the Audit page's sentence follow.

---

## Recorded 17 December 2026 with Prompt 36 (not built)

### Pin the embedding model's version

The embedding model is loaded by name alone in the Validator (`_load_embedding_model`), the indexer (`backend/data/index_policy.py`) and the `Dockerfile`, so each local start-up and each backend image build takes whatever revision is latest on the model-hosting site. The policy's stored vectors and the vectors of new queries are only comparable when both came from the same revision. To do: name the exact revision in settings and in the `Dockerfile`, record it beside the stored policy vectors, and refuse to start when they differ. The revision in use on 13 December 2026 was `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`.

### GitHub Pages deployment failed twice, on 13 and 16 December 2026

For the push of 13 December the *pages build and deployment* run failed at its deploy step (the build step passed), and failed the same way when re-run once on 16 December. The published diagram is unchanged, because that push touched nothing the page serves. To do: check the run on Prompt 36's first push and, if it fails a third time, find the cause. **Checked 17 December 2026: the run for Prompt 36's first push (`e6291e9`) succeeded, build and deploy.** The two failures were not repeated and their cause was not looked for; nothing further is planned unless it fails again.

### The Agents page's Adjuster form offers fields the Adjuster is no longer shown

From Prompt 36 the Adjuster's instructions no longer carry the claimant's name, the jurisdiction, the date of loss, the Validator's reasoning or the sections it relied on. The test endpoint still accepts all of them, so the Agents page's Adjuster form still offers them and a value typed there has no effect. To do, when the Agents page is reworked: say on the page which fields the Adjuster is shown.

## Findings from the 26 October 2026 verification — closed by Phase 9.2.2 (30 October 2026)

**Closed.** The Guardrail false positives on Harborline (26 October), the Adjuster temperature item and the Phase 9.2.2 specification itself are done: Phase 9.2.1 (`0.9.1.1`, 29 October) narrowed the question the LLM check is asked and set `LLM__ADJUSTER_TEMPERATURE=0` on both stacks; Phase 9.2.2 (`0.9.1.2`, 30 October, prompt 22) made the answer checkable — a `hallucinated_citation` flag from the LLM check counts only when code finds its `quote` in the Adjuster's reasoning with the shape of a named provision (the rule engine's own pattern as the oracle), and refused claims are recorded in the audit as `llm_flags_discarded` with the reason. The seven-run replay corpus is green under the new code and the Coral Bay invented endorsement still counts without the rule engine. The accepted trade-off: a citation phrased without a provision keyword no longer counts from the LLM path alone; the rule engine's regex is the place to widen if that ever matters. History and evidence: the *Phase 9.2.1* and *Phase 9.2.2* entries of [`build-log.md`](build-log.md); plans and reports under `prompts/21-…` and `prompts/22-…`. Deployed verification on the three surfaces (30 October 2026, all as designed; three further model claims refused in code on the Vercel path) is recorded in the 9.2.2 entry.

---

## Phase 9 — Azure deployment (in progress; 9.1 verified 1 October 2026, 9.2 deployed and verified 26 October 2026)

Phase 9 deploys the prototype to Azure in three sub-phases (prompts 19, 20 and 24; prompt 21 is the 9.2.1 point release, prompt 22 is the 9.2.2 point release, prompt 23 is the plain-language documentation phase): **9.1** foundation (Bicep, Flexible Server, Container Apps, Key Vault, managed identity — **complete**: deployed, bootstrapped and verified on 1 October 2026), **9.2** frontend on Static Web Apps + OIDC deploy on push + Application Insights + the second verification pass through the UI (**complete** 26 October 2026; pass two passed with the Harborline terminal state as a recorded exception — see the Phase 9.2 entry of [`build-log.md`](build-log.md)), **9.3** Azure AI Foundry as a third LLM provider — **moved to *Future work* on 2 November 2026**, when Dermot chose Phase 10 (the MCP server) ahead of it. Render / Vercel / Neon stay up throughout and remain canonical for demos until Azure has passed the three-scenario verification twice.

### Decision: retire Render / Neon? (open since 26 October 2026; decided 11 December 2026 — see the next entry)

The `CLAUDE.md` condition for *considering* retirement is two full passes of the three-scenario verification on Azure. Pass one: 1 October 2026 (headless). Pass two: 26 October 2026, through the Azure frontend — passed for the deployment, with the Harborline auto-approve run ending `awaiting_human` as a recorded exception (a model-behaviour change, not the deployment; see *Findings from the 26 October 2026 verification* above). The condition is met; the decision is open. Retirement is **not** done by 9.2; it is Dermot's decision. What it would remove: the Render web service (Render Standard, **$25 / month** saved), the Neon database, `render.yaml` and the Render-specific README text; the Vercel frontend could stay as a second surface or go with them. What would have to be true first: the Azure deployment is the demo URL in `README.md` and `docs/walkthrough.md`, the deploy-on-push workflows have run green more than once (the backend's first full green run was `2b662da` on 26 October), and the stop/start parking routine is reliable (see the seven-day auto-restart below).

### Retire the Render / Vercel / Neon deployment

**Decided, not yet done.** Dermot decided on 11 December 2026 to retire the Render / Vercel / Neon deployment once the main security fixes are deployed. The reason on the day was cost: Render billed **$50 for November** — a $25 server and a $25 workspace subscription (the entry above counted only the $25 server).

The work, in order:

1. **Back up the Neon data** before anything is removed.
2. **Update every document** that calls that stack the main deployment, or that refers to runs stored on it.
3. **Remove the Render-specific configuration** from the repository.
4. **Point the local `.env` away from Neon.**

Dermot then cancels the services himself.

### Phase 9 follow-ons (found while planning and deploying 9.1 and 9.2)

- **Entra authentication for Postgres.** Deferred from 9.1: the app connects with a static `DATABASE_URL`; Entra tokens expire hourly, so honouring them means a token-refreshing connection path in `backend/db/connection.py` plus `azure-identity`. Natural companion to 9.3, which brings `azure-identity` in for Foundry.
- **Hugging Face token for the image build — only if needed.** The `Dockerfile` downloads `bge-small-en-v1.5` anonymously inside `az acr build`; anonymous downloads are rate-limited per IP. If a build is ever refused, adding `HF_TOKEN` as a build secret is a flagged change, not a quiet fix.
- **what-if drift from `minReplicas`.** `scripts/azure-stop.sh` / `azure-start.sh` toggle `minReplicas` outside Bicep. Accepted for 9.1 and 9.2 (the deploy workflow deliberately does not run Bicep, so driving it from there is not an option).
- **Postgres restarts itself seven days after a stop.** Observed 26 October 2026: stopped on 1 October, running again by the 26th with no user action in the activity log. Parking is therefore good for a week at a time; a longer pause needs `azure-stop.sh` re-run. A scheduled re-stop from GitHub Actions would need a stop-capable role on the deployer identity — a widening of its grants, so not done quietly. Options: accept and re-run; a scheduled workflow with a narrowly scoped *Contributor* on the Postgres server only; or tear down between demo seasons.
- **Frontend deploys on every green CI run.** `deploy-frontend.yml` has no path filter (decided 26 October 2026): `workflow_run` ignores `paths:`, and a Static Web App exposes no deployed commit to diff against. Each run is about ninety seconds and free. If that ever matters, the alternatives are `push` + `paths:` gated by a check-runs poll (costs `checks: read`) or stamping the build with its commit and comparing against the live site.
- **Cold start with telemetry — measured 28 October 2026: 34.2 s** from zero replicas to the first `/health` on the `2b662da` image (telemetry on), against the 9.1 baseline of 28.0 s. The 6 s difference is not material for a parked demo; the control measurement with `APPLICATIONINSIGHTS_CONNECTION_STRING` cleared was not taken. Closed unless the start-up time becomes a demo problem.

## Next UI phase — Phase 8.7: Demo UI polish (in progress since Prompt 28, 10 November 2026; the Claims page, the run page, the claim page, the re-run rules and the Audit page done; the Agents page next, after the security fixes and not yet numbered, then the Integrations page)

The three scripted scenarios are showable again: the Phase 8.6 deployed verification passed on the `0.8.6.1` build (21 September 2026). Two findings from that run are demo-visible and sit naturally in this phase — see *Findings from the 21 September 2026 verification*. Phase 8.7 exists to lift the demo from *showable* to *portfolio-quality* — the interviewer-visible surface should not leak internal enum values, raw decimals, or unlabelled inputs, and must survive a page refresh.

### Deployment — highest priority in this phase (found 14 September 2026)

- **SPA deep links 404 on hard load — fixed in Phase 9.2 (26 October 2026).** `frontend/vercel.json` now carries the SPA rewrite for Vercel, and the Azure frontend gets the same from `navigationFallback` in `frontend/public/staticwebapp.config.json`. Latent since Phase 6: every deep URL (`/audit`, `/agents`, `/claims/:id/runs/:cid`) returned the host's 404 on a hard load because only client-side navigation ever reached the router. Verified by a hard reload of `/audit?correlation_id=<id>` on both hosts in the Phase 9.2 verification (see the build log).

### Claims page (surveyed 3 August 2026) — done by Prompt 28 (10 November 2026)

**Done.** All seven items below were closed by Prompt 28 (`0.10.1.1`): amounts as currency, visible form labels, claim types and statuses in plain words through `frontend/src/copy/labels.ts` (stored values untouched, badge colours kept), the second action renamed *Strict re-run* and disabled with its reason until a run has finished, a *Submitted* column, and tooltips that are real controls reachable by keyboard. Two notes against the survey: the second action had been a styled button since Phase 6, so only its name needed fixing; and the tooltips were wired to a native `title`, which is hover-only, so the gap was wider than the survey suspected. Evidence: [`prompts/28-claims-page-polish-report.md`](prompts/28-claims-page-polish-report.md); the *Prompt 28* entry of [`build-log.md`](build-log.md). The list is kept as the record of what was found:


- **Amount column formatting.** Currently renders as `850000.00`. Should be `$850,000` (currency-formatted, no trailing decimals for whole-dollar values). Use `Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 })` or equivalent. Applies to both the Claims list and any other view showing amounts.
- **Form field labels.** Currently placeholder-only; labels disappear as soon as the field is populated. An interviewer looking at a populated form sees no context for each field. Add persistent labels above each input (Claimant name, Policy number, Loss date, Reported date, Jurisdiction, Reported amount, Claim type, Narrative).
- **Claim type — raw enum values.** Both the form dropdown and the Claims list Type column show raw enums (`water_damage`, `storm_complex`, `sprinkler_leakage`). Should be human-readable ("Water damage", "Storm — complex", "Sprinkler leakage"). Consider a small mapping module rather than mutating the DB values.
- **Status badge — raw enum values.** Column shows `awaiting_human`, `received`, `settled`, `aborted`. Should be "Awaiting human review", "Received", "Settled", "Aborted". Keep the existing colour coding.
- **`Re-process with v2` interaction.** Currently reads like a text input. Interaction is unclear — is it a button? Does clicking it trigger a replay? Verify the intended UX; if it is a button, style it as one; if it is a trigger for a variant selector, make the affordance discoverable.
- **No timestamp column.** Claims list shows no submitted-at or loss-date. For an interviewer asking "when did this happen?", the answer requires clicking through. Add a *Submitted* or *Loss date* column.
- **(i) info-icon tooltips.** Icons appear next to *Submit Claim*, *Process*, and *Re-process with v2*. Verify tooltips are actually wired to a hover handler, and that the copy is useful (not just "click to submit"). If unwired or unhelpful, fix or remove.

### Audit page — done by Prompt 32 (15 November 2026, `0.10.3`)

**Done.** The page reads in words (*Run id*, the run named by its claim, one sentence per record, the chain check in a sentence), lists the twenty most recent runs to choose from, accepts the eight-character id, and opens a record in the record viewer — a dialog with the stored record as a wrapped tree and the instructions on a second tab — in place of the dark block below; the run page's cards took up the same viewer. Evidence: [`prompts/32-audit-page-report.md`](prompts/32-audit-page-report.md); the *Prompt 32* entry of [`build-log.md`](build-log.md); register R-27. The record of what was found:

- **JSON viewer overflows page width.** Expanding an audit-log entry shows the payload in a dark code block. Long string values — filled prompts, narrative text, multi-line user prompts — do not wrap; they extend horizontally past the right edge of the viewport, breaking the page layout and forcing horizontal scroll. Fix in the JSON viewer component: constrain container `max-width: 100%` with `overflow-x: auto` for internal scroll, or use `white-space: pre-wrap` / `word-break: break-word` for wrapping. Wrapping is more readable for prose-heavy fields like prompts and narratives.

### Run Detail page (partially observed 14 September 2026 — abort path only) — done by Prompt 29 (11 and 12 November 2026); the re-run rules by Prompt 31 (15 November 2026)

**Done.** Prompt 29 (`0.10.1.2`) made the audit rows the source of each card's state, so a run reads the same live and afterwards; an abort marks the failing agent *Failed* with the reason in words and the later agents *Not run*, live and on a reload; the cards speak in plain words with durations in seconds; the header names the claim, the variant as a sentence, the outcome, and the rules that sent the claim to a person; "Loading this run…" and a shared "Waking the server" notice cover the deployed backend's cold start. Evidence: [`prompts/29-run-page-report.md`](prompts/29-run-page-report.md); the *Prompt 29* entry of [`build-log.md`](build-log.md); register R-23. **Done by Prompt 31 (15 November 2026, `0.10.2`):** *Process can be pressed repeatedly on the same claim* (below); and Prompt 29's open verification step — a live abort watched on Azure — was performed in Prompt 31's verification (run `b3e7dc6c` on `CLM-2026-1001`, sprinkler leakage). **Still open:** *Pipeline abort leaves the claim in `extracted`* is unchanged (a locked-interface decision, not taken). The list is kept as the record of what was found:


- **Agent card stuck at "running" after a pipeline abort.** When the Validator raised the Mistral 403, the run header correctly showed `aborted` and the `ErrorBanner` carried the exception — but the Validator card stayed at *"running"* with the Phase 8 progress bar animating (*"Retrieving policy clauses… ~9s"*), and Adjuster/Guardrail stayed `queued`. The two surfaces disagree: run says aborted, card says running. Phase 8's `ErrorBanner` design (D6) covered the run-level surface and left per-card state untouched. Fix: on `pipeline_aborted`, transition the aborting agent's card to a failed state (name the exception type) and the downstream cards to a skipped/cancelled state. Verify with any forced-abort path (the agent test bench, or a deliberately bad model id).
- **Pipeline abort leaves the claim in `extracted`.** The orchestrator sets `claims.status = 'extracted'` after `doc_extract` succeeds; when a later agent aborts, the claim stays there. Truthful (extraction did happen) but it is a visible intermediate state in the Claims list with no explanation, and it is distinct from `aborted` (Phase 6 — a *human* rejection, terminal). Decision needed: should a *system* abort return the claim to `received` so it can be re-processed cleanly, or should there be a distinct non-terminal `failed` status? Either way the Claims list needs to explain it. Note the `claims.status` CHECK is a locked interface — adding a value is an interface-stability event.

**Added 10 November 2026 (Dermot's walkthrough of the Azure frontend) — for the run-page iteration; done by Prompt 29 except the last item, which is Prompt 31:**

- **A finished run opened later shows every card as "queued".** Reproduce: Claims → a claim → its run (*default*). The header shows the run's outcome (`settled`), but below it the page reads "Awaiting pipeline_started…" and all four agent cards say *queued*; only the Validator's *Passages* line (read from the audit) appears. The cards take their state from the live SSE stream, and a run opened after the event is gone has none. Fix: when the run is finished, derive each card's state, summary and duration from the run's audit entries. First item of the iteration: any visitor who opens an old run sees a page that looks broken. **Worse for an aborted run** (seen the same day on run `0aca331d-a148-4a70-93c8-5cd37f725995`): the header says *aborted*, every card says *queued*, and nothing says why, because the red error banner exists only while the run is live. A finished aborted run must show which agent failed and the reason, from the audit trail, with the later agents marked *not run*.
- **Agent card stuck at "running" after an abort** (above) seen again on run `8c537109` (claim type `hail`).
- **Raw values on the cards.** Summaries render as JSON (`{"covered":true}`, `{"recommended_settlement":"82500.00"}`), durations in milliseconds, and a refused objection's reason as its code (`quote_not_a_provision`). Use plain words, the Claims page's formatting helpers and labels module.
- **Process can be pressed repeatedly on the same claim — done by Prompt 31 (15 November 2026, `0.10.2`):** a decided claim is refused with a 409 on both pipeline endpoints and with `claim_closed` by `run_scenario`, the decision read from the audit trail; the Claims page reads *Process* / *Run again*, asks once before re-running a settled claim, and disables both buttons with the reason for a decided claim. Evidence: [`prompts/31-when-a-claim-may-be-run-again-report.md`](prompts/31-when-a-claim-may-be-run-again-report.md); the *Prompt 31* entry of [`build-log.md`](build-log.md); register R-26. The record of what was found (Part 3 of the run-page prompt, deferred at its gate; plan `prompts/29-run-page-plan.md` §4): Each press starts a new run; the only check is that no run is active. Useful for the demonstration (it is how runs are compared), but looser than it should be. Agreed shape: the button reads *Process* on a claim never run and *Run again* afterwards; re-running a settled claim asks for one confirmation; **no re-run once a person has approved or rejected the claim** (button disabled with the reason). The last needs a check in the backend as well as the page, so it is a small code change with an API behaviour change (a refusal where there was none) to acknowledge in the plan.

**For the claim-page iteration — Prompt 30, saved at `prompts/30-claim-page.md` — also from 10 November 2026. Done by Prompt 30 (14 November 2026, `0.10.1.3`):** the claim card in words with every field the record holds, the runs by start time with the outcome in words and *latest* marked, the compare hint and an always-present *Compare selected*, the review panel reading the fired rules first, and a Decision card (and, after the additions, the decision on the run's own page) read from the audit trail; a claim's rejection reads *Rejected*. Evidence: [`prompts/30-claim-page-report.md`](prompts/30-claim-page-report.md); the *Prompt 30* entry of [`build-log.md`](build-log.md); register R-24 and R-25. The record of what was found: the claim page still showed the raw type (`water_damage`), amount (`85000.00`) and status, and lists runs as "default · settled · f8d3cc84" with no time. Runs are newest first already. Show each run with its start time (`started_at` is already in the response) as the link, the outcome in plain words, the variant and the short id; use the Claims page's labels and formatting helpers.

### Findings from the 12 December 2026 verification (Prompt 34; not built)

Both seen by Dermot on the Azure frontend while verifying the cap on model calls; recorded here at his request, not to be built now. Each belongs with its page's next iteration.

- **Agents page: the previous result stays visible under the limit notice.** When a probe on the test bench is refused, the notice shows the sentence, but the result of the last probe that succeeded is still on the page beneath it, so it reads as the answer to the refused one. Clear the result panel when a probe is refused (or mark it as belonging to the earlier probe).
- **Run page: a refused start still looks like a run.** When *Process* is refused by a limit, the run page shows the sentence and the link back, and also a run id, *View audit log* and four *Waiting* cards, for a run that never started and has no record. On a limit refusal show only the notice and the link back.

### Findings from the 12 December 2026 walk-through (Dermot on the Azure frontend; not built)

Seen while Dermot used the Agents page and a run's records to study how each agent's instructions are assembled; recorded at his request. The first three belong with the Agents page's next iteration.

- **Agents page: a rejected input shows only "422".** Pasting a field the box does not accept (for example `claim_type` into the Doc-Parser's box) is refused by the server before any model is called, and the page shows the bare number. Say in words which field was not accepted and what the box takes.
- **Agents page: a probe does not show the instructions it sent.** A run's records have the *Instructions sent* tab; a test-bench probe writes no audit record, so the assembled system and user messages cannot be seen. Return the assembled instructions with the probe's result and show them in the same viewer.
- **Agents page: the Doc-Parser's box and the Validator's box take different inputs with nothing on the page saying so.** State each box's accepted fields beside it.
- **Record viewer: the model's answer sits under a different heading in each agent's record** (`output` for the Doc-Parser, `verdict` for the Validator). The stored shape is locked; the viewer can label the answer the same way for every agent ("The agent's answer") without changing the record.
- **Retrieval missed *Exclusions* for a river-flood narrative.** Run `123bafe9` (claim `CLM-2026-8ADD1481`): the three passages were Business Interruption, Named Perils Covered and Definitions, at similarities 0.69, 0.69 and 0.68; the passage that names flood was not among them. The verdict was right, reached from the peril's absence from the covered list. Same family as *Retrieval misses Named Perils Covered for a theft narrative* above; both are inputs to a retrieval-quality evaluation (a set of narratives with the passages each should retrieve, scored).
- **The claim record served through the connector states no currency (13 December 2026).** Asked to summarise claim `CLM-2026-3E4C038E`, Claude Desktop reported the amount as £85,000, "assumed sterling from the jurisdiction"; the system's amounts are US dollars (the pages print `$`). State the currency in the record the MCP tools return (an additive field, so an interface-stability note in the plan), or in the tool's description.

### Routes still un-surveyed

The Phase 6 SPA has six routes. *Claims* was swept by Prompt 28, *Run Detail* by Prompt 29, the claim page and *Human Review* by Prompt 30, *Audit* by Prompt 32; the *Agents* page (not yet numbered; it follows the security fixes) and the *Integrations* page remain. The list as it stood:

- **Run Detail** (`/claims/:id/runs/:correlationId`) — the four-agent live pipeline visualisation; done by Prompt 29 (and its cards show a record through the viewer since Prompt 32)
- **Audit** (`/audit`) — the audit-log browser; done by Prompt 32 (the JSON-overflow item above closed with it)
- **Agents** (`/agents`) — the agent test bench — **next after the security fixes** (not yet numbered); its result panel is the frontend's last `JsonBlock`
- **Human Review** — the escalation approval/reject panel; critical for the demo's headline story. It lives on the claim page (there is no separate route) and was surveyed and reworked by Prompt 30 (14 November 2026).
- Sixth route (need to confirm from Phase 6 report)

Each should be visited before Phase 8.7 lands, and any items found folded into the phase's scope. Human Review is the highest-priority of these because it is the visible surface for the escalation demo — if it is polish-deficient, it undermines the whole tamper-evident-audit + human-in-the-loop narrative.

### Phase 8.7 scoping notes

- Bundle **everything** in this section into one phase pass. Fixing three items now and three items later burns Claude Code's phase overhead twice.
- Include a *walk through all six routes and flag any additional polish items before the phase closes* step in the QA section. Any new items surface during rehearsal and are folded into the plan before code lands.
- Interface stability: none expected. All items are presentation-layer only. No JSON schema, HTTP shape, SSE event, or DB column changes.
- Version bump: `0.8.6.1 → 0.9.0` (minor bump appropriate for a polish pass that touches every route).

---

## Future work (queued, not next)

### Azure AI Foundry as a third LLM provider (formerly Phase 9.3; moved here 2 November 2026)

The production target reaches every model through Azure AI Foundry private endpoints; the prototype has never exercised that path. The phase would add a third provider behind the `LLMProvider` Gateway (`llm.<agent>_provider = foundry`), with `azure-identity` for the credential, and run the three scenarios through it on Azure. Two risks noted when it was deferred: **region** — the Claude and Mistral models may not be offered in North Europe, which would put the inference endpoint outside the region that holds the data; and **quota** — a pay-as-you-go subscription's default token-per-minute allowance may be too small for a demonstration without a quota request. Entra authentication for Postgres (above) is its natural companion.

### Phase 10 follow-ons (found while planning and building the MCP server, 2 November 2026)

- **One source for the three scripted scenarios (plan O3, declined for the phase).** They are defined three times: `backend/data/seed_claims.py` (which the MCP `run_scenario` tool now uses), `scripts/verify-demo-scenarios.py` and `frontend/src/fixtures/demoClaims.ts`. The script and the fixture could read them from the backend (`GET /api/scenarios`, or a generated file) instead of carrying copies.
- **`Last-Event-ID` on the activity feed (plan O5, declined for the phase).** The feed replays the last N records on every connect and the page de-duplicates by `call_id`. Resuming from the last seen id would make a long-lived page cheaper and exact; not needed at demo scale.
- **Claude's *Request headers* field is in beta.** The connector's fixed-credential header is documented as limited to some organisations. If an account lacks it, the Claude Code `add-json` command on the Integrations page is the path; record which path the deployed verification used.
- **An open Integrations page holds an Azure replica (found 4 November 2026 at the close-out).** The page's activity feed is a long-lived SSE request, and Container Apps' HTTP scaler will not retire a replica with an open request, so `azure-stop.sh` timed out twice (420 s each) with one replica still running and left Postgres up, as it is designed to. The browser's `EventSource` reconnects on its own after the replica restarts, so the only cure is to close the tab before parking. Options: the feed closes itself after an idle period and the page reconnects on focus; `azure-stop.sh` prints this cause when a replica survives the budget; or accept and document (done in `infra/bicep/README.md` → *Stop / start*). Cost of a held replica: about €0.10 an hour.
- **The `run_scenario` tool is synchronous** (about a minute while the pipeline runs). If a connector's tool timeout proves shorter, the planned fallback is a detached start that returns the correlation id immediately, with `get_run` to poll — a one-function change.

### Browser-driven end-to-end test of the three scenarios

**Gap, recorded by prompt 25 (5 November 2026).** The frontend's 14 test files render pages and components with the API mocked; nothing drives the real screens in a browser. The path a person takes — submit, run, watch the cards fill, open the audit — is covered only by the manual verification passes and by `scripts/verify-demo-scenarios.py`, which drives the API, not the browser. See `docs/test-evidence.md`, part 5.

**Proposal.** A Playwright run of the three scripted scenarios against a deployed frontend: submit each claim through the form, press *Process*, wait for the four cards and the terminal state, open the audit page and confirm seven rows and a green chain. Gated like the replay corpus (`RUN_BROWSER_E2E_TESTS=1` with the frontend URL), never in CI, run before a demo alongside the replay. Adds Playwright as a dev dependency — flagged for the phase that takes it. Not built.

### Guardrail rule-engine test corpus from more than one model

*Raised by Phase 8.6.1 — the lesson from the citation-regex false positive.*

The rule engine's tests are hand-written sentences in one model's idiom. That is precisely the blind spot a provider swap exposes: the `re.IGNORECASE` defect sat latent from Phase 3 to Phase 8.6 because Mistral never happened to put a citation keyword in front of a lowercase word, and Claude Haiku did so in its first deployed auto-approve run.

**Proposal.** Keep a small corpus of *real* Adjuster reasoning paragraphs — one file per model the prototype has run on (Mistral Large, Claude Haiku), pulled from `audit_log` `settlement_estimate` rows, which are already synthetic and anonymised — and run `GuardrailRuleEngine.scan` over every paragraph as a no-false-positive suite. Paragraphs known to contain a planted hallucination (the demo fixture) go in a matching must-flag corpus. Adding a provider then means adding a corpus file, and an overfit heuristic fails in CI rather than in a deployed demo run.

Phase 8.6.1 did this informally and by hand: all three deployed Haiku paragraphs were run through the old and new patterns before the fix was written. Three paragraphs from one model is not a corpus. **Not built.**

### Re-enable Mistral as default

*Replaces the resolved "Mistral tier decision" (option 3 chosen 14 September 2026, built in Phase 8.6; the decision and its reasoning live in the Phase 8.6 build-log entry).*

The locked production target is still Mistral Large for the Validator and Adjuster. Once a Mistral payment method exists (Mistral Large is not callable on the Free tier — alias or dated release), restoring the two-vendor default is configuration, not code:

- **Without a code change:** set `LLM__VALIDATOR_PROVIDER=mistral` and `LLM__ADJUSTER_PROVIDER=mistral` on Render (two env vars; Render restarts the service). The model ids come from the pinned `llm.mistral.validator_model` / `adjuster_model` defaults (`mistral-large-2512`) — no model env var needed. `MISTRAL_API_KEY` must be set.
- **As the committed default:** flip the two selector defaults in `backend/settings.py` and `settings.yaml.template` to `mistral`, and update the `v1_mistral` variant (it would then equal the default — retire it or invert it into a Haiku variant). Revert the Phase 8.6 prototype-default notes in `CLAUDE.md` *Models*, `README.md`, `docs/design-decisions.md` §3, `docs/dora-third-party-register.md`, `docs/architecture-stack-reference.md`, `diagrams/README.md` and `docs/walkthrough.md`.
- **Verify first:** replay one claim with `v1_mistral` and confirm the Validator completes (no 403) before flipping the default. Check the pin is still a current dated release; move it forward deliberately if not (never back to `-latest`).

Doc-Parser or Guardrail on Mistral is structurally possible via the same selectors but was never verified — out of scope for this item.

### Startup model-access probe

At application startup, call each provider's models-list endpoint and confirm every configured model identifier (`llm.anthropic.*_model`, `llm.mistral.*_model`) is accessible to the account. A missing model fails startup — or at minimum turns `/health` unhealthy — with a config error naming the model, the agent role that uses it, and the provider.

**Motivating incident.** On 14 September 2026 (run `26a9bf4e-44ce-49c9-bc99-aeaed33c9f8f`) the Validator aborted a production pipeline mid-run with `403 tier_not_allowed`: Mistral had re-pointed the `mistral-large-latest` alias at a paid-tier release. Nothing in the deployment had changed, so nothing surfaced the problem until a claim was already being processed. A startup probe would have reported it as a configuration error at deploy time, before any claim reached the pipeline. Phase 8.5.2 fixed the instance by pinning to `mistral-large-2512`; the probe is the long-term answer to the class, including the day the pin itself ages out (see *Re-enable Mistral as default*). The probe would check the model each agent's selector resolves to (`LLMSettings.model_for`), not every configured id.

**Design questions to settle when scoped:** fail startup vs degrade `/health` (a hard failure on Render means a crash loop rather than a visible error page); whether the probe's own API calls need audit or api-call logging; timeout and retry behaviour so a provider blip doesn't block a deploy; and whether variant-override models in `variants.yaml` are probed too.

Suggested during Phase 8.5.2 planning by Claude Code; logged, deliberately not built.

### Split the oversized audit-payload builders

`Validator._build_audit_payload` (~67 lines), `Adjuster._build_audit_payload` (~72) and `Guardrail._build_audit_payload` (~74) are over the 50-line hard limit in `CLAUDE.md`, and `Adjuster.evaluate` is ~63 including its docstring. All pre-date Phase 8.5.3, which deliberately added no lines to any of them (the `CapturedRequest` design was chosen partly for that reason).

**Change:** extract per-block helpers — `_input_block`, `_output_block`, `_error_block` — so each builder reads as a flat assembly of named parts and sits under 50 lines. The `error` block is **byte-identical across all four agents** (`{"type": type(error).__name__, "message": str(error)}` or `None`), so it belongs in `_shared.py` as `error_block(error)` rather than four private copies. Pure refactor: no payload key, value or ordering changes; the existing audit-payload tests are the regression net, and the canonical-JSON hash of a payload built before and after should be identical for the same inputs. A good small point release, or ride-along with any backend phase.

Suggested in the Phase 8.5.3 plan by Claude Code; logged, not built.

### Record `requested_model` in `ProbeMetadata` (agent test bench)

The agent test bench (`POST /agents/test`, Phase 6) returns `ProbeMetadata` — the *responding* `model`, latency and token counts — built from the provider response. On a probe failure there is no response, so the bench has the same blind spot the audit log had before Phase 8.5.3: it cannot say which model was asked for. The probe paths already hold the `CapturedRequest` (discarded as `_request` in `parse` / `assess` / `estimate` / `check`), so the value is one field away.

**Change:** add `requested_model: str` to `ProbeMetadata` and surface it in the bench's error and success responses. This is an **additive HTTP response-shape change** for `/agents/test`, so it needs its own interface-stability acknowledgement in the plan (and a frontend type update if the bench UI is to show it).

Suggested in the Phase 8.5.3 plan by Claude Code; logged, not built.

### Render environment-variable inventory in `render.yaml`

Risk 1 of the Phase 8.5.2 plan (*"is there an `LLM__MISTRAL__*` override on Render?"*) needed a dashboard visit to answer. Render's Blueprint format supports an `envVars` block where `sync: false` declares a variable's *name* without its value, so the inventory of what the deployed backend expects (`ANTHROPIC_API_KEY`, `CORS_ALLOWED_ORIGINS`, `DATABASE_URL`, `MISTRAL_API_KEY`, `LLM__ADJUSTER_TEMPERATURE` — the first non-secret override, set to `0` in Phase 9.2.1 — and any future `LLM__*` overrides) can live in the repo with no secrets. Turns the check into a file read and documents the deployment contract. Would also have shortened the July CORS diagnosis.

Suggested in the Phase 8.5.2 report by Claude Code; logged, not built. Considered again at the Phase 9.1 approval gate (1 October 2026) and kept here: Phase 9.1 forbids changes on Render, and the Azure side now documents the same four-variable contract in `infra/bicep/modules/containerapps.bicep`.

### In-UI "How it works" info page

A new SPA route (`/about` or `/how-it-works`) inside the deployed demo that hosts the architectural narrative. Contents:

- Prose explanation of what the demo does and the four-agent architecture
- Embedded architecture diagrams (the four Mermaid `.mmd` files rendered inline, plus the stack-comparison diagram once one is finalised)
- Tiered model strategy explanation
- DORA Article 28 provider substitutability rationale
- Audit-as-trusted-record explanation
- Links to the GitHub repo, this demo URL, and CLAUDE.md for the curious

**Partly met by Phase 10 (2 November 2026):** the *Guide* page is the one-screen plain-language introduction (what the system is, the three scenarios, how to read a run page, links to the diagram, the build story, the register and the repository). What remains of this item is the in-page rendering of the four diagrams and the longer architectural narrative.

**Currently blocked on:** the stack-comparison diagram. Three iterations attempted (inline SVG, Claude Design, ChatGPT); none landed. Parked deliberately until the diagram deliverable is settled — no useful info page without the diagram to anchor it.

The natural home for the four existing Mermaid sequence diagrams (`diagrams/1-headline-agent-flow.mmd` through `diagrams/4-production-architecture.mmd`) once the page exists.

### Local `agentic_claims_dev` bootstrap

The local dev database (`agentic_claims_dev`) is empty — no tables, no `alembic_version` — because the app has been running against Neon rather than local dev. This is inconsistent with the two-database model documented in CLAUDE.md.

Bring the local dev DB to parity:

1. `DEV_DB_NAME=agentic_claims_dev ./scripts/setup-dev-db.sh` (probably already done historically)
2. `alembic upgrade head` against the dev DB
3. `python -m backend.data.index_policy` against the dev DB
4. `python -m backend.data.seed_claims --allow-truncate` against the dev DB

Low urgency. Only needed for offline development or a Neon outage during interview prep. Surfaced during Phase 8.5.1 diagnostics.

### Clone-and-run verification (former task #9)

Full clone-and-run validation of the repo on a fresh machine: `git clone`, `./scripts/setup-dev-db.sh`, `uv sync`, `.env` setup, `alembic upgrade head`, index the policy, seed the claims, `uv run pytest`, `uv run uvicorn`, exercise the three demo scenarios.

Explicitly deprioritised — treated as code-loss insurance. Only worth running if the repo is being handed to someone else or after a large refactor.

### Session-scoped `pg_constraint` snapshot fixture (Phase 8.5.1 follow-on)

Generalise the protection Phase 8.5.1 added for one specific test. Add a session-scoped pytest fixture that snapshots `pg_constraint` (and optionally other schema-DDL views) at session start, and asserts no diff at session teardown. Fails loud with a diagnostic naming which constraints appeared or disappeared unexpectedly.

Would catch the entire class of *"test performed DDL and did not clean up"* regressions, not just the specific instance Phase 8.5.1 fixed. Currently deferred because the codebase has exactly one test doing DDL and it now has a self-checking post-assertion; adding session-level machinery for a class with a single instance is over-engineering. Revisit when a second DDL-mutating test appears (the memory of Phase 8.5.1 will make it obvious to add the fixture then), or if CI ever runs against a persistent test DB (which would create additional exposure).

Suggested at close of Phase 8.5.1 by Claude Code; deliberately deferred by Dermot.

### Debugger walkthrough of the audit-write bug (former task #17)

Write a ~30-line standalone Python script that reproduces Phase 8.4's silent-rollback mechanism in isolation:

- Open a psycopg connection with `autocommit=False`
- Run a SELECT to open an implicit transaction
- Wrap an INSERT into `audit_log` in a `conn.transaction()` block (becomes a SAVEPOINT)
- Exit without `conn.commit()`
- A separate connection confirms the row is missing
- Flip `autocommit=True` and re-run; row persists

Step through with `pdb` or a VS Code debugger, watching `conn.info.transaction_status` (0 = IDLE, 2 = INTRANS).

Purely pedagogical. Dermot wanted to see the bug mechanism directly rather than trust the diagnosis end-to-end. Not blocking anything. Parked until everything urgent is done.

---

## Working notes and open questions

### Diagram strategy

The stack-comparison diagram cycled through three iterations (Claude's inline SVG, three passes on Claude Design, one pass on ChatGPT plus a revision prompt) and did not land. Parked deliberately. When it is revisited, worth asking the deeper question first: is *"two stacks side by side"* the right visual metaphor, or does the narrative work better as a flow diagram, an annotated single stack, a table, or plain prose?

The production architecture diagram (`diagrams/4-production-architecture.mmd`) is currently a Mermaid *sequence* diagram. Unusual for a production topology — traditionally that would be a structural / component diagram (boxes containing boxes, VNets containing App Services). Reconsider when the info page is scoped: sequence works for showing request flow, structural works for showing topology; both may be useful, in which case one may need to be added rather than replaced.

### Phase-numbering convention (informal, worth codifying)

Recent phases have used two patterns:

- **Point releases** for narrow hotfixes: Phase 8.5.1 (test-migration autocommit fix). Bumps the fourth version segment (`0.8.5 → 0.8.5.1`).
- **Sub-phases** for scoped follow-ons: Phases 8.2, 8.3, 8.4, 8.5 (each addressing a distinct issue discovered during rehearsal of the previous phase). Bumps the third version segment (`0.8.0 → 0.8.5`).
- **Minor phases** for larger passes: Phase 8 (demo polish fixes pack). Would bump the second segment for a substantial polish pass (`0.8.5.1 → 0.9.0`).

Rough rule of thumb: point-release for a single-file hotfix; sub-phase for a focused multi-file change; minor-phase for a scope that touches multiple routes or modules. Phase 8.6 (Validator + Adjuster default to Claude Haiku — a locked-decision change across settings, wiring, variants and docs) was numbered a *sub-phase* (`0.8.5.3 → 0.8.6`) rather than an 8.5.x point release, because it is a design change, not an incident fix. Phase 8.7 (UI polish) fits *minor phase* on this scale.

---

## How this file is maintained

- Updated by Claude (in Cowork or Claude Code) before every phase scope is drafted and after every phase report closes.
- Items move from *Pending verifications* → *Next architectural phase* → *Future work* as they age.
- Items move from this file into `docs/build-log.md` when completed. Once in build-log they do not return here; refer to build-log for what was done.
- Deprioritised items stay in *Future work* rather than being deleted, so the historical scope of considered work is preserved.
