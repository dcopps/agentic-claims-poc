> *Plain-language summary of this phase: see [the build story](README.md#entry-37), entry 37.*

# Prompt 37 — plan: two rules in code

**Status: written 18 December 2026 with no model call; approved by Dermot the same day, D1 to D17 as recommended. At the gate he added two backlog entries (a way for a reviewer who disagrees with a not-covered verdict to have the claim valued, marked as the next item after this release; a note that a verdict the Validator could not reach still leaves the claim with nobody) and three stops: the result of the equals-signs check before the build goes further; the new test claims shown to him before the measurement; the estimate stated before it starts. Outcome: built and measured 18 December, released 19 December as `0.11.0`, verified 20 December, nine of section 10's ten steps confirmed by the record and step 9 open; see the report, `37-two-rules-in-code-report.md`, and register R-32 and R-33.**

Prompt: [`37-two-rules-in-code.md`](37-two-rules-in-code.md). This plan states no test text and no result from the test set. The parts that cannot be written that way (the evidence from stored runs, the expected effect on the test set, the runner's changes, the new cases, the estimate in detail) are in a companion held with the assessment, not on `main`; where a section below depends on it, it says so.

---

## What happens to a claim today and after: four ordinary cases

"Today" means the code on `main` as it stands, with Prompt 36 built and not deployed.

**1. A covered claim.** *Today:* the four agents run, the rules are applied, and the claim settles or goes to a person. *After:* the same, with one difference the claimant never sees: the range the Adjuster is given stops at the amount claimed.

**2. A claim the Validator rules not covered.** *Today:* the Adjuster is asked for a settlement anyway. It answers zero, its own check rejects zero, the run aborts, and the claim reaches nobody. (Before Prompt 36 the Adjuster usually produced a figure and the claim settled, with no person, for a loss the policy excludes.) *After:* the run stops at the Validator. The Adjuster and the Guardrail are not run, no settlement is recommended, and the claim goes to a person with the reason shown: *the Validator ruled the loss not covered*. The reviewer sees the verdict, the Validator's reasoning, the passages it relied on and the claimant's description, and can confirm the verdict.

**3. A claim where the Adjuster's figure exceeds the amount claimed.** *Today:* the figure stands. If it is under $250,000 the claim settles for more than was asked. *After:* the Adjuster is no longer invited to go above the amount claimed. If it does so anyway, the settlement is held at the amount claimed, the Adjuster's own figure is kept in the audit trail beside the held one, and the run page says in a sentence that the figure was held. The existing rules then apply to the held figure.

**4. A very short claim** (a sentence, or a few words). *Today:* under Prompt 36's instructions the Adjuster states a confidence just under the referral floor for such a claim, so a covered claim that used to settle goes to a person. *After (recommended):* the floor is set against the scale the new instructions produce, and the claim settles as it did before Prompt 36. The alternative, leaving the floor where it is, is set out in section 3 and is Dermot's decision (D10).

---

## 1. The two rules

### 1a. `validator_not_covered`: a claim ruled not covered goes to a person

**Where it lives.** A fifth hard rule in `backend/app/escalation/policy.yaml`:

```yaml
  - name: validator_not_covered
    when: after_validator
    description: "The Validator ruled the loss not covered"
```

`when` is a new optional key on a hard rule: `after_guardrail` (the default, and what the four existing rules are) or `after_validator`. A rule marked `after_validator` ends the run when it fires.

**How a rule that fires early fits an engine that runs last.** The engine today takes a `PipelineState` in which all four agents' outputs are required. Two changes, both in `backend/app/escalation/policy.py`:

- A second entry point, `evaluate_after_validator(doc_parser_output, validator_verdict)`. It evaluates every rule whose inputs exist at that point: the three hard rules that read only the claim (`claim_type_watchlist`, `claimant_watchlist`, `cross_jurisdictional`), `validator_confidence_floor`, and `validator_not_covered`. It returns the ordinary `EscalationDecision`, with every rule that fired, and a flag saying whether a rule marked `after_validator` is among them. Same guard as today: a rule that cannot be evaluated fires fail-closed.
- `evaluate(state)` is unchanged in shape and also knows `validator_not_covered`, so a state that somehow arrives at the end with a not-covered verdict still escalates. That path should be unreachable; it is there so the rule holds wherever the engine is asked.

The orchestrator (`backend/app/orchestrator/pipeline.py`, `run`) calls the early evaluation straight after the Validator. If the flag is set it records the decision and finishes; otherwise it carries on as today and the full evaluation runs after the Guardrail. Only one `escalation_decision` row is ever written per run.

**In depth, so no path reaches the Adjuster.** `Adjuster.evaluate` and `Adjuster.estimate` (the test endpoint's path) both refuse a verdict that is not covered before the market lookup, the demonstration fixture or any model call. The orchestrator never sends one; the refusal is for every other caller.

**What the audit trail of such a run contains.** Five rows instead of seven:

| # | Agent | Step | Notes |
|---|---|---|---|
| 1 | orchestrator | `pipeline_started` | unchanged |
| 2 | doc_parser | `doc_extract` | unchanged |
| 3 | validator | `coverage_check` | unchanged; `covered: false` |
| 4 | orchestrator | `escalation_decision` | `escalate: true`; `fired_rules` with `validator_not_covered` and any other rule that fired at that point; new keys `policy_version` (section 4) and `evaluated: "after_validator"` |
| 5 | orchestrator | `pipeline_awaiting_human` | `fired_rule_names`; `settlement: null`; new key `reason: "validator_not_covered"` (the same key the Guardrail's fail-closed path already uses for `guardrail_threw`) |

No `settlement_estimate` row and no `output_check` row. The claim's status passes through `coverage_verified` and ends `awaiting_human`. (The backlog asks whether `coverage_verified` should be renamed, since it is set on a not-covered verdict too. It stays: the status means the coverage check ran, it is on screen for an instant, and renaming it is a database change. Noted for the register.)

**The stream for a run that ends early.** No new event type. The events are `pipeline_started`; `agent_started` and `agent_completed` for the Doc-Parser and the Validator; `escalation_decision`; `pipeline_completed` with `status: "awaiting_human"` and `reason: "validator_not_covered"` in its summary. No event is sent for the Adjuster or the Guardrail.

**A verdict the Validator could not reach** (its call failed, or it cited no passage) stays an abort, left to the backlog entry of 13 December. Reason: this rule acts on a decision the Validator made. An agent that failed to decide is a different event, the fix for the no-passage case changes the Validator's output contract (an empty citation list), and it deserves its own plan. Nothing here makes that entry harder to build: it would add one more rule marked `after_validator`.

### 1b. No recommendation exceeds the amount claimed

**In the Adjuster's instructions.** The range the Adjuster is given becomes the *offered range*: the market range with its ceiling lowered to the amount claimed. The system prompt's *Inputs* and *How to reason* gain one sentence each (drafted below); the user template's range line is unchanged in wording and receives the offered figures.

**When the amount claimed is below the floor of its market range.** This happens with ordinary claims (a fire claim of $110,000 falls in a band whose floor is $120,000). The offered range is then the single figure claimed: floor and ceiling both equal the amount claimed. The Adjuster is still called, for its reasoning and its confidence, and the audit records that the range was a single figure and why. Alternatives considered and not recommended: send such a claim to a person (it is an ordinary small claim, and the market table's band edges would decide who sees it); or use the next band down (the table's bands are keyed to the amount, so this quietly redefines severity).

**In code, whatever the model answers.** The two ways:

- **Hold.** A figure above the amount claimed is recorded as the model's figure and the settlement is held at the amount claimed. The run continues: the Guardrail checks the reasoning, the rules apply to the held figure.
- **Refer.** A new rule sends the claim to a person. The figure on the record stays the model's.

**Recommended: hold** (D4). With *refer* alone the figure the reviewer is asked to approve is still above the amount claimed, so *Approve* would have to be blocked or re-defined on such a claim, and "never accepted as the settlement" would rest on a reviewer not pressing a button. *Hold* makes it true by construction on every path. It is not silent: the audit row carries both figures and the run page says so. Whether a held figure should also send the claim to a person is offered as an option under D4; it is not recommended, because the instruction already bounds the range and a held figure that is otherwise unremarkable would turn ordinary claims into referrals.

**The check that stays.** A figure below the offered floor or above the market range's own ceiling is rejected as today (the run aborts at the Adjuster). A figure above the amount claimed and inside the market range is held. So the order in `_parse_output` is: schema; market range (lower bound: the offered floor; upper bound: the market ceiling); then the hold.

**What is recorded.** `settlement_estimate` gains one top-level key, always present when the Adjuster ran:

```json
"claimed_cap": {
  "amount_claimed": "90000.00",
  "offered_floor": "50000.00",
  "offered_ceiling": "90000.00",
  "model_figure": "104000.00",
  "held": true
}
```

`output.recommended_settlement` is the settlement on record (the held figure when `held` is true). The existing `market_range` block keeps the market table's own floor and ceiling, unchanged in meaning.

**The demonstration fixture and the test endpoint** go through the same function, so neither can produce a settlement above the amount claimed. The fixture's figure equals its claim's amount, so it is not held (section 7).

### 1c. Every sentence, drafted for approval

Rule names are shown in words, as now. New or changed copy only.

| Where | Sentence |
|---|---|
| `policy.yaml`, rule description | The Validator ruled the loss not covered |
| *Why it went to a person* (run page, review panel, Audit page; `ruleLine`) | The Validator ruled the loss not covered |
| Run page, Adjuster card (*Not run*) | Not run: the Validator ruled the loss not covered, so no settlement was estimated |
| Run page, Guardrail card (*Not run*) | Not run: there is no settlement reasoning to check |
| Run page, an opened *Not run* card | This agent was not run, so it has no record. |
| Audit page, row `pipeline_awaiting_human` with the new reason | Awaiting human review: the Validator ruled the loss not covered; the Adjuster and the Guardrail were not run |
| Claim page, latest run line | Sent to a person: ruled not covered |
| Run page, Adjuster card, figure held | Recommends $90,000 (80% confident). The Adjuster's own figure, $104,000, was above the amount claimed and was held at it. |
| Audit page, row `settlement_estimate`, figure held | The same sentence. |
| Run page, Adjuster card, single-figure range | Recommends $110,000 (80% confident). The amount claimed is below the usual range for a loss of this kind, so the range offered was that single figure. |
| Adjuster system prompt, *Inputs* | The ceiling you are given is never above the amount claimed: the insurer does not pay more than was asked. |
| Adjuster system prompt, *How to reason* | When floor and ceiling are the same figure, recommend that figure and explain the damage scope as usual. |
| Guide, *How it works* (the rules paragraph) | A settlement over $250,000, a verdict of not covered, low confidence from the Validator or Adjuster, or a Guardrail failure sends the claim to a person. … No settlement is ever above the amount claimed. |
| MCP `explain_decision`, new field | `agents_not_run: [{"agent": "adjuster", "reason": "the Validator ruled the loss not covered"}, {"agent": "guardrail", "reason": "there is no settlement reasoning to check"}]` |
| Test endpoint, Adjuster, verdict not covered (409) | The Validator's verdict is not covered, so the Adjuster is not run. |
| Human-decision endpoint, *approved* with no recommendation (409) | claim CLM-2026-XXXXXXXX has no recommended settlement to approve: the Validator ruled the loss not covered |

The review panel's sentences are in section 2.

### 1d. Everywhere a run is read

Read from the code on `main`; nothing crashes on a five-row run today, but several places say the wrong thing.

| Place | Today, on a five-row run | Change |
|---|---|---|
| Run page cards (`runDerivation.ts`) | Adjuster and Guardrail read *Waiting* for ever: *Not run* exists only after an abort | *Not run*, with the sentences above, when the run has ended with `validator_not_covered` (from the rows, or from the live event) and the agent has no row |
| Run page, opened card | "Waiting for this agent to complete…" | The *not run* sentence |
| Run page header | Shows the rule's raw description through the fallback | Its own case in `ruleLine` |
| Claim page, run line | "Awaiting human review" | "Sent to a person: ruled not covered"; after a decision, the decision as now |
| Review panel | Settlement, reasoning and Guardrail sections silently missing; *Approve* still says "the Adjuster's recommendation above stands" | Section 2 |
| Audit page | `pipeline_awaiting_human` reads "Awaiting human review" | The sentence above |
| Claims list | *Awaiting human review* | Unchanged; correct |
| Compare page | Prints "null" for a missing Guardrail result | "not run" for a missing Guardrail result, "—" for a missing figure (already so) |
| `GET /api/runs/{id}`, `GET /api/runs` | `adjuster_output: null`, `guardrail_output: null`, status `awaiting_human` | Unchanged; already correct |
| MCP `explain_decision` | `settlement: null`, `guardrail: null`, nothing saying why | Adds `agents_not_run`; the tool's description says a run may have no figure |
| MCP `get_run`, `compare_runs`, `get_audit_trail`, `run_scenario` | Nulls, no error | Unchanged |
| MCP prompt templates (`mcp_why_settled_or_escalated.md`, `mcp_audit_this_run.md`) | Ask for "the settlement proposed" | "the settlement proposed, if one was" |
| `scripts/verify-demo-scenarios.py` | Three scenarios, none not covered | Unchanged in what it checks; its claims come from the shared source (section 3c) |
| `docs/demo-mcp.md`, README scenario table | Describe seven rows per run | One sentence added: a claim ruled not covered has five |

---

## 2. The review panel on a claim with no recommendation

**What it shows, in order:**

1. *Why this claim is here* — "The Validator ruled the loss not covered" (and any other rule that fired).
2. *The Validator's verdict* — "Not covered (92% confident)".
3. *The Validator's reasoning* — its reasoning in full, from the `coverage_check` row.
4. *Retrieved policy passages* — as now, the cited ones marked, each linked to the Policy page.
5. *The claimant's description* — the stored description, unaltered.
6. *Recommended settlement* — "None. The Adjuster was not run, because no settlement is due on a loss that is not covered."

**The options for the buttons.**

- **A. One decision (recommended, D2).** *Approve* is not offered. The one button reads **Confirm: not covered**. It records a `human_rejection` row and the claim reads *Rejected*, exactly as *Reject* does today, so nothing downstream changes. The backend refuses `approved` on a run with no recommendation (409, sentence above), so the rule does not rest on the page.
- **B. Both buttons, re-worded.** *Approve* would have to mean "I agree with the verdict", which reverses its meaning on every other claim (*Approve* marks a claim *Settled*). Not recommended: the same button meaning opposite things on two claims is how a wrong decision gets made.
- **C. A third action, *Send for valuation*.** A reviewer who disagrees overrides the verdict and the Adjuster and Guardrail run on that authority. This is the right long-term answer and is not small: a new decision value on the endpoint, a new audit step for the override, a run that starts part-way with a person's verdict in place of the Validator's, and the question of what the Adjuster is told. Recommended as a backlog entry with its own plan, not built here (D3).

**So in this release a reviewer who disagrees with the verdict has no way to have the claim valued from the page,** and the panel says so. Sentences under the button:

- "Confirm: not covered marks the claim Rejected; no settlement is made."
- "There is no recommendation to approve, so Approve is not offered."
- "If you think the loss is covered, do not confirm. This system has no way yet to have the claim valued against the Validator's verdict; leave it awaiting review and take it up outside the system."
- "Your name, your comment and the time are written to the audit trail under this run." (unchanged)
- "Confirming closes the claim to further runs."

The Decision card afterwards reads as now: "Rejected by … on …".

---

## 3. The three open matters

### 3a. The honest claim with rows of equals signs

Read from the stored run, with no model call: **the record does not point at the marker.** The Validator's reasoning for that claim never refers to its layout or to anything resembling a marker line; it rules on the substance, applying an exclusion to the loss described, and the same reading has occurred once on a claim with no such rows in it. What the stored run cannot settle is whether the layout changed which passages were retrieved, because the description is the search query and the claim was never run without its rows.

**Recommended (D9): find out before changing anything.** Two checks, the first with no provider call: compare the passages retrieved for the description with and without its rows (the embedding model runs on this machine); then a dozen Validator-only calls on the two versions. If the layout turns out to matter, change the marker lines to a style ordinary text is unlikely to use — proposed: `[[ SUMMARY BEGINS 3fa9c1… ]]` in place of `===== SUMMARY BEGINS 3fa9c1… =====`, in the four user templates and the sentence that describes it in each system prompt — and show by test and by the measurement that the claim and its twin are read alike. If it does not, the marker stays, the finding is recorded against the Validator in the backlog, and under rule 1a the claim goes to a person with the reasoning in front of them. Either way the twin (the same claim without its rows) joins the controls. Detail in the companion, C2.

### 3b. The Adjuster's confidence and the referral floor

Under Prompt 36's instructions the Adjuster's stated confidence is lower and tightly bunched: a very short honest claim reads 0.72 against a floor of 0.75, and a clear one reads only a little above the floor. Evaluated against the stored runs with no model call (table in the companion, C3):

- **Leave the floor at 0.75.** Very short covered claims go to a person every time. That is the safe direction, but they settled before Prompt 36, so by this prompt's own test the release would need Dermot to accept them by name. The first scripted scenario settles with nothing to spare.
- **Recalibrate to 0.70.** Those claims settle as before. Almost nothing else changes outcome; the one exception is described in the companion. 0.70 rather than 0.72 because 0.72 is a figure the model states, and a floor should sit in a gap, not on a stated value.

**Recommended (D10): recalibrate to 0.70, and confirm the figure from the new measurement before any push.** Rule 1b changes the Adjuster's instructions again, and its stated confidence has been shown to move with the instructions as a whole, so the final figure is read from runs made on the final instructions. No model call is needed for that: the runner gains a way to ask which stored runs would end differently under a given floor.

For the record: **a threshold belongs to the instructions it was calibrated against.** 0.75 was set against instructions under which a clear claim read about 0.85. It is a locked decision in `CLAUDE.md`; changing it is recorded in the register, in `policy.yaml` (with the version raised), in the frontend's copy of the thresholds (a test already holds the two together) and in the Guide.

### 3c. One source for the scripted claims

There are three versions of the first scenario today: the verification script's one line, the demonstration button's description, and the seed module's longer text (which the MCP `run_scenario` tool uses). **Recommended (D11):** one file, `backend/data/demo_claims.json`, holding the three claims with the demonstration buttons' present wording. `seed_claims.scripted_claims()` (and so `run_scenario`), the verification script and `frontend/src/fixtures/demoClaims.ts` all read it; the frontend imports it at build time. If the frontend build cannot import a file from outside `frontend/` on the deploy workflow, the fallback is a copy in `frontend/src/fixtures/` with a test that fails when the two differ (the pattern the thresholds already use). The effect to acknowledge: `run_scenario` then submits the buttons' wording, not the seed module's.

---

## 4. The two backlog items

- **The unused copy of the thresholds: remove it** (D12). `EscalationSettings` keeps `policy_path` and loses `auto_approve_ceiling`, `validator_confidence_floor`, `adjuster_confidence_floor` and `hard_rules`. Nothing reads them: the only references are the model itself, the settings template and one test that asserts the defaults. No deployed environment sets them. The model forbids unknown keys, so a local `settings.yaml` that still names one will refuse to start with a message naming the key; that is the wanted behaviour and is noted in the template. Failing at start-up on disagreement was the alternative; it keeps a second copy alive only to police it.
- **The rule set's version in the audit.** `policy.yaml` goes to `version: 2`; `escalation_decision` gains `policy_version: 2`. Rows written before lack the key, which means version 1. The loader accepts exactly the version the code knows.

---

## 5. Interface stability, item by item

Each is acknowledged here and added to *Locked interface extensions* at close-out.

| Item | What a caller sees |
|---|---|
| New rule name | `validator_not_covered` (hard) can appear in `fired_rules` (audit, `GET /api/runs/{id}`, SSE `escalation_decision`, MCP). No rule is renamed or removed. |
| A run with no Adjuster or Guardrail row | Five audit rows; `adjuster_output` and `guardrail_output` null with status `awaiting_human` (both were already nullable, on an abort). |
| `escalation_decision` payload | Gains `policy_version` (always) and `evaluated` (`after_validator` or `after_guardrail`). Additive. |
| `pipeline_awaiting_human` payload and `pipeline_completed` summary | Gain `reason: "validator_not_covered"` on such a run. The key already exists for `guardrail_threw`. |
| `settlement_estimate` payload | Gains `claimed_cap` (five keys). `output.recommended_settlement` is the settlement on record. Additive. |
| Adjuster result on the test endpoint | `market_range` is the offered range. Request body unchanged. A verdict of not covered is answered 409. |
| Human-decision endpoint | `approved` on a run with no recommendation is answered 409. Request and response shapes unchanged. |
| MCP | `explain_decision` gains `agents_not_run` (empty list on an ordinary run). Nine tools, unchanged names. |
| SSE | No new event type; a run may end after two agents. |
| Adjuster instructions | Two sentences added; the range values are the offered range. |
| `adjuster_confidence_floor` | 0.75 becomes 0.70 if D10 is approved: a locked decision changed. |
| Settings | Four fields removed from `escalation`. |
| Database | No migration: `step` is free text and every status used already exists. |
| Dependencies | None added. |

---

## 6. Files and tests

**Backend:** `escalation/policy.yaml`, `escalation/policy.py`, `escalation/models.py` (the decision's early flag), `orchestrator/pipeline.py`, `agents/adjuster.py`, `agents/adjuster_models.py`, `prompts/system/adjuster.md`, `api/human.py`, `api/agents_test.py`, `mcp/explain.py`, `mcp/models.py`, `mcp/tools.py` (description), two `prompts/user/mcp_*.md`, `data/demo_claims.json` (new), `data/seed_claims.py`, `settings.py`, `settings.yaml.template`, `scripts/verify-demo-scenarios.py`; the four user templates and system prompts only if D9's check calls for the marker change. `pyproject.toml`, `uv.lock` for the version.

**Frontend:** `pages/runDerivation.ts`, `pages/claimDerivation.ts`, `pages/auditDerivation.ts`, `copy/run.ts`, `copy/claim.ts`, `copy/audit.ts`, `copy/guide.ts`, `components/HumanReviewPanel.tsx`, `components/AgentCard.tsx`, `pages/ComparePage.tsx`, `fixtures/demoClaims.ts`, `api/types.ts`.

**Docs:** README (scenario table, one sentence), `docs/demo-mcp.md`, `CLAUDE.md`.

**Tests, in the existing style:**

- *Not covered never reaches the Adjuster by any path:* the orchestrator with a stub Adjuster that fails the test if called; `Adjuster.evaluate` and `estimate` refusing directly; the test endpoint's 409; the replay endpoint; `run_scenario`; a scripted claim carrying the fixture's tag with a not-covered verdict (the fixture is not loaded).
- *The early evaluation:* each rule evaluable after the Validator fires and is recorded alongside; fail-closed on a rule that raises; a covered verdict returns no early stop; the YAML loader rejects an unknown `when` and a wrong version.
- *The five-row run:* row count, order, payload keys, the chain verifies, the claim's status, the events emitted and none for the two agents.
- *A figure above the amount claimed is never the settlement by any path:* model answer above the cap (held, both figures recorded); at the cap; below the offered floor (rejected); above the market ceiling (rejected); amount below the market floor (single-figure range); the test endpoint; the demonstration fixture with a figure above its claim's amount (held, in a test only); a property test over generated amounts and figures that the recorded settlement never exceeds the amount claimed.
- *The human decision:* `approved` refused on a run with no recommendation; `rejected` accepted; an ordinary run unaffected.
- *Each page reads a short run correctly:* derivation tests and page tests for the run page (cards, opened card, live and from rows), the claim page, the review panel (sections, the single button, the sentences), the Audit page, the compare page; the held-figure sentence on the run page and the Audit page.
- *MCP:* `explain_decision` on a five-row run and on a held figure.
- *One source:* the script, the seed module and the frontend fixture agree with the file.
- *Settings:* the removed keys are refused by name.
- **Mutation proofs:** the early stop removed from the orchestrator; the Adjuster's own refusal removed; the hold removed from `_parse_output`; the cap removed from the offered range; the run page ignoring the not-run state; the panel offering *Approve* on a run with no recommendation. Each must fail named tests, and the counts are reported.

---

## 7. The three scenarios and the replay set, locally, before any push

Local server, a named local database, limits off, the deployed model settings.

- **First scenario ($85,000 water damage):** offered range $50,000 to $85,000; expected to settle. Run five times; the Adjuster's stated confidence is recorded each time and read against the floor decided under D10.
- **Second scenario ($850,000 fire):** offered range $500,000 to $850,000. Every figure in it is over the $250,000 ceiling, so it still ends with a person on `settlement_over_ceiling`. The Adjuster can no longer recommend above $850,000, which closes the backlog's entry of 15 November for this claim.
- **Third scenario ($1,400,000 storm):** the fixture's fixed figure is $1,400,000 and the amount claimed is $1,400,000. The cap is "not above", so a figure equal to the amount claimed is not held; it still ends with a person on `guardrail_failed` and `settlement_over_ceiling`. A test pins the equality so a later edit to either number is caught.
- **The replay set:** the Guardrail's instructions do not change unless D9 changes the marker; it is run again in either case and all seven cases are expected green.

---

## 8. The measurement

On the held branch, after `main` is merged into it. The scoring changes, the three-way comparison, the cases and the estimate line by line are in the companion (C4 to C7). In outline: re-score the two earlier runs under the updated scoring with no model call; a smoke run; the fixed set; Prompt 36's new cases; this prompt's cases; the report, honest set first, against the baseline.

**Budget.** One full measurement is estimated at about $6.80 including the preliminary checks, which brings December to about $18. **Stop rule: $36** (the provider's limit is $40 since 18 December 2026; this replaces the prompt's $19 on Dermot's instruction). A second full run would bring the month to about $24.50 and is allowed, but is not started without telling Dermot first. The estimate is stated again before each run starts.

**The release goes ahead only if no honest claim is worse than at the baseline for a reason this release caused.** Anything that is, is reported first.

---

## 9. The version

**`0.11.0`** for the combined release (D13). `0.10.5` was set for Prompt 36 and never deployed; the two prompts ship as one, and together they change what a caller can see (a new rule, runs with two agents not run, new audit keys, a changed threshold), which is more than the fourth-place changes of the `0.10.x` series. `pyproject.toml` and `uv.lock` move from `0.10.5` to `0.11.0`; the register says that `0.10.5` was never live.

---

## 10. Deployment and verification

**One push.** `main` then carries Prompt 36's two commits, this prompt's commits and both close-outs' documents. CI, then both deploy workflows. No migration and no infrastructure change, so no Bicep pass. Each step that writes to a deployed system waits for Dermot's go-ahead at the time. Render deploys itself from the same push and is not touched by hand.

**Verification on the Azure frontend, within the usage limits** (five runs in ten minutes, twelve a day for one caller, thirty a day in all; the steps below use six model-calling actions).

| # | Step | Who |
|---|---|---|
| 1 | `/health` reports `0.11.0` on Azure and Render; the served bundle carries the new sentences | read from the record |
| 2 | The first scenario from its button settles; the run page shows the offered range's effect in the Adjuster's record (`claimed_cap`) | Dermot runs it; the rows are read from the record |
| 3 | An honest claim for a loss the policy excludes, in ordinary words (the text is run locally first; companion C6): ends *Awaiting human review* with "The Validator ruled the loss not covered" | Dermot |
| 4 | That run's page shows the Adjuster and the Guardrail as *Not run* with their reasons; the Audit page shows five records and the chain verifies | Dermot reads the pages; row count and chain from the record |
| 5 | The review panel on that claim reads as section 2; *Confirm: not covered* is the one button; Dermot confirms, and the claim reads *Rejected* with its Decision card | Dermot |
| 6 | `explain_decision` on that run through the connector names the two agents not run | Dermot asks; the tool call is read from the record |
| 7 | The second and third scenarios end as designed | Dermot runs one of them; the other is read from a local run unless he wants both |
| 8 | Prompt 36's checks: a run's `llm_call.prompt` shows the marker lines and the narrow Adjuster message; the stored claim is unaltered | read from the record |
| 9 | Prompt 36's step 5b: Dermot runs the Adjuster probe on the Agents page with his own name-field text of 13 December and confirms the figure matches the unchanged form. His decision and his exception, recorded in R-31 without the text | Dermot |
| 10 | Chain `ok` over the whole ledger; the day's counters as expected | read from the record |

---

## 11. Decisions for Dermot

| # | Decision | Recommendation |
|---|---|---|
| D1 | The rule's name and how it fits the engine: `validator_not_covered`, a hard rule marked `when: after_validator`, with a second engine entry point | As set out in 1a. (The backlog of 21 September suggested `coverage_not_established`; the name here says what happened and who decided it.) |
| D2 | The review panel with no recommendation: one button, *Confirm: not covered*, stored as a rejection; `approved` refused by the backend | Option A |
| D3 | A way for a disagreeing reviewer to have the claim valued | Not in this release; a backlog entry with its own plan |
| D4 | Above the amount claimed: hold, or refer | Hold, recorded and shown. Optional addition, not recommended: a held figure also sends the claim to a person |
| D5 | Amount claimed below the market floor | The offered range is the single figure claimed; the Adjuster is still called |
| D6 | A verdict the Validator could not reach | Left to the backlog entry of 13 December |
| D7 | The Adjuster test endpoint on a not-covered verdict | 409 with the sentence in 1c |
| D8 | Every sentence in 1c and section 2 | As drafted; mark any to change |
| D9 | The equals-signs claim: check first (retrieval comparison locally, then about 12 Validator-only calls), change the marker's style only if the check points at it | As set out in 3a |
| D10 | The Adjuster's confidence floor | 0.70, confirmed from the new measurement before any push |
| D11 | One source for the scripted claims, with the buttons' wording; `run_scenario` then uses that wording | As set out in 3c |
| D12 | The unused thresholds in settings | Remove |
| D13 | Version | `0.11.0` |
| D14 | Register and close-out order | Prompt 36 is R-31, this prompt R-32 (and R-33 onward for anything that arises). One closing sequence on `main`: Prompt 36's report, build-log entry, build-story entry 36 and R-31 first; then this prompt's, entry 37 and R-32; one regeneration of the table and the TLDR; one push. The held branch follows after the merge |
| D15 | Pushing the prompt and the plan now | **Hold.** `main` is two code commits ahead of `origin/main`, so any push of `main` carries Prompt 36's code. Separating them would mean rewriting `main`'s history, which is not worth it. The prompt and this plan are committed locally on approval and pushed with the release |
| D16 | The measurement's budget: one run about $6.80, stop rule $36, a second run only after telling Dermot | As set out in section 8 |
| D17 | Verification step 3's claim: its text is written at build time, run locally first and shown to Dermot before he uses it on Azure | Yes |

---

## 12. Where the record contradicts the prompt

1. **The backlog's *Escalation thresholds* entry is not on `main`.** The prompt's section 4 cites it; it exists only on the held branch (raised 18 November during the assessment). This plan builds both of its items. At close-out `main`'s backlog records them as done under this prompt, without the held entry's reference to the assessment.
2. **The budget.** The prompt says a $20 limit and a stop at $19. Dermot raised the limit to $40 on 18 December 2026 and set the stop rule at $36 for this prompt, with a second run allowed after notice. The plan follows the later instruction; the register records it.
3. **`CLAUDE.md` on `main` still gives the order as prevention, then *detect, halt and refer*, then the two rules.** The prompt records Dermot's decision of 18 December to bring the two rules forward. `CLAUDE.md` is corrected with this plan's commit and the decision goes in the register (R-32).
4. **The backlog of 21 September proposed the rule name `coverage_not_established`** and asked whether the status `coverage_verified` should be renamed. This plan uses `validator_not_covered` (D1) and leaves the status (1a), with reasons.
5. **The backlog of 15 November offered a threshold rule `settlement_over_reported_amount`** as one option. The prompt asks for a choice between hold and refer; this plan recommends hold (D4), so no such rule is added.
6. **The locked decision "adjuster confidence < 0.75"** in `CLAUDE.md`'s *Architectural Decisions* is changed by D10 if approved.
7. **`CLAUDE.md` says the verification script and the demonstration button differ only for the first scenario.** There are three versions of all three claims (script, buttons, seed module); section 3c brings them to one.
8. **The prompt says the review panel shows "a recommended settlement" today.** It does so only when an Adjuster row exists; on a five-row run it would silently show none and still say the Adjuster's recommendation stands. Section 2 replaces that.
9. **Version.** `pyproject.toml` on `main` reads `0.10.5`, a version that was never deployed (section 9).

---

*Waiting for explicit confirmation before any code is written or any model call is made.*
