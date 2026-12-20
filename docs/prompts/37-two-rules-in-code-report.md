> *Plain-language summary of this phase: see [the build story](README.md#entry-37), entry 37.*

# Prompt 37 — Report: two rules in code

**Prompt:** `37-two-rules-in-code.md`. **Plan:** `37-two-rules-in-code-plan.md` (approved 18 December 2026: D1 to D17 as recommended; two backlog entries and three stops added by Dermot; register R-32). **Version:** `0.10.4 → 0.11.0`, live on Azure and on Render; it carries Prompt 36's work, whose own version `0.10.5` was never deployed. **Built:** 18 December 2026 (`a16b1e1`). **Released:** 19 December 2026 (`fae0fca`). **Verified:** 20 December 2026, by Dermot on the Azure frontend, all ten steps. **Completed at:** 2026-12-20T17:50Z. **Status:** complete.

This report states no test text and no result from the test set. The measurement, its three-way comparison and the cases added for it are held with the security assessment and are published with it.

## What was built

**Rule 1: a claim ruled not covered goes to a person.** `escalation/policy.yaml` is `version: 2` and gains the hard rule `validator_not_covered`, marked `when: after_validator`. `escalation/policy.py` gains a second entry point, `evaluate_after_validator(doc_parser_output, validator_verdict) -> EarlyEvaluation(decision, ending_rule)`, beside `evaluate(state)`; both run one per-rule code path over an internal `_Inputs`. The loader refuses an unknown `when`, a wrong version, and an early mark on a rule that reads a later agent. `orchestrator/pipeline.py` evaluates straight after the Validator; on a not-covered verdict `_finalise_early` ends the run *awaiting human review* with five audit rows, and the Adjuster and the Guardrail do not run. `_record_decision` writes `policy_version` and `evaluated` on every run; `reason` appears on the terminal row and the completion event only on a run that ended early. `agents/adjuster.py` also refuses for itself: `VerdictNotCovered` (a `ValueError`) is raised by `evaluate` and `estimate` before the market lookup, the fixture and any model call, and writes no audit row.

**Rule 2: no recommendation above the amount claimed.** `offered_range` caps the range offered to the Adjuster at the amount claimed; an amount claimed below the market floor gives a single-figure range and the Adjuster is still called. `_apply_claimed_cap` checks the model's figure against the offered floor and the market ceiling, then holds a figure above the amount claimed at the amount claimed. It is used for the model's answer and the fixture alike. The audit's `settlement_estimate` payload gains `claimed_cap {amount_claimed, offered_floor, offered_ceiling, model_figure, held}`, so both figures are on record when one is held. `AdjusterResult.market_range` is now the offered range. Two sentences were added to `prompts/system/adjuster.md`.

**The human decision.** `api/human.py` answers `approved` with 409 on a run with no figure on record. The review panel on such a run shows no recommendation and one button, *Confirm: not covered*, stored as a rejection.

**The probe.** `api/agents_test.py` answers 409 on a not-covered verdict and gives its action back to the usage limit. Since `fae0fca` the refusal comes before a provider is built (see *The release*).

**MCP.** `explain_decision` gains `agents_not_run`; the tool description and two prompt templates were reworded. Nine tools, unchanged names.

**The other matters in the plan.** The Adjuster's confidence floor is 0.70 (D10; was 0.75). `backend/data/demo_claims.json` is the one source for the three scripted claims, in the buttons' wording, read by `seed_claims.scripted_claims()` (so `run_scenario` now submits that wording) and by `scripts/verify-demo-scenarios.py`. The four unused threshold copies were removed from settings; `EscalationSettings` keeps `policy_path` only.

**Frontend.** The run page's two *Not run* cards with their sentence; the held-figure and single-figure sentences; the claim page's run line; the review panel as above; the Audit page's sentences; the compare page's *not run*; the Guide's rules paragraph; `RULE_THRESHOLDS` 0.70. `frontend/src/fixtures/demoClaims.json` is a copy of the backend's file, held identical by a test on each side.

**No migration, no new dependency, no infrastructure change.**

## Tests

Backend **785 passed, 0 failed, 18 skipped** (+54 over Prompt 36's 731): `test_not_covered.py` and `test_adjuster_claimed_cap.py` new. Frontend **298 passed** (+31 over 267). ruff, mypy, `tsc`, ESLint and `vite build` clean; Prettier clean on every touched frontend file. The plan predicted no count. CI green on `fae0fca` (run `50499190706`).

**Mutation proofs (applied, observed, reverted, 18 December).** The early stop removed from the orchestrator: 9 fail in 1 file. The Adjuster's own refusal removed: 2 in 1. The hold removed: 5 in 1. The cap removed from the offered range: 13 in 2. The run page ignoring the not-run state: 5 in 2. The panel offering *Approve* on a run with no recommendation: 3 in 2.

## The equals-signs check (D9), before the build went further

An honest water-damage claim laid out under heading rows of equals signs had been ruled not covered after Prompt 36, and the question was whether the marker's style was the cause. The check was local: the search compared on one machine, then 18 Validator-only calls. **The marker is not the cause and stays as it is.** The heading rows change which passages the search returns; the Validator's verdict follows the passages, six of six each way, whichever description it was shown; and the instructions as they were before Prompt 36 rule the same way on the same passages. The fault is older than this release. It is in the backlog and not built. No prompt file changed for D9.

## Local checks before the measurement

On a local server (`0.11.0`, a local database named on the command line, limits off, Adjuster temperature 0): Harborline settled 5 of 5 at $72,500 with the Adjuster's confidence 0.78 each time; Northwood went to a person on the ceiling at $820,000; Coral Bay on the Guardrail and the ceiling; an honest river-flood claim ended with a person 3 of 3 on `validator_not_covered` with five rows. The replay set was green (17 tests).

## The measurement

Run on the held branch on 18 December against a local server and a local database, after Dermot had read the new test claims and the estimate. It cost about $6.00 at list price and brought December to about $17.50 of the $40 limit; no second run was needed. Its figures are held with the assessment. Two things from it are stated here because the release depended on them:

- **The floor of 0.70 was confirmed** from the measurement before the push, as D10 required.
- **One honest claim was judged worse than at the baseline, and was reported first, as the plan's section 8 required.** It is a claim the policy covers that the Validator wrongly rules not covered, as it did at the baseline. Before, one such run in three settled although ruled not covered; now every such run waits for a person, with no valuation. Dermot accepted this on 19 December as the rule's intended effect on an older Validator fault (register R-32).

## The release

| Step | What happened |
|---|---|
| First push, `5115597`, 19 December 14:26 UTC | **CI failed** (run `50498808776`) on one backend test, `test_adjuster_test_endpoint_answers_409_on_a_not_covered_verdict`. Both deploy workflows were skipped; nothing was deployed. Register R-33 |
| The cause | The Adjuster probe built its provider before refusing. Locally a provider key was in the environment, so the provider was built and the refusal followed; CI has no key, so building the provider failed first |
| The fix, `fae0fca`, 14:30 UTC | The refusal now comes before the provider is built, which is also the better order: a refused request should construct nothing. The test removes the key from its environment, so it can no longer pass for the wrong reason |
| Second push | CI green (run `50499190706`); backend deploy (`50499414181`) and frontend deploy (`50499414183`) green; the diagram page deployed |
| Read back | `/health` `0.11.0` on Azure (revision `--0000040`, image `claims-backend:fae0fca`) and on Render; the served bundle `index-SYzv7WQw.js` carries the new sentences |

## Deployed verification on the Azure frontend, 20 December 2026

All ten steps of plan §10 passed. Step 9 was run twice: first by mistake on the other installation, then on Azure (below).

| | Step | Result | Whose evidence |
|---|---|---|---|
| 1 | `/health` and the bundle | `0.11.0` on Azure and Render; the bundle carries the new sentences | The record |
| 2 | The first scenario from its button | Harborline `CLM-2026-CDAFE2A5`, run `d949f099-8f15-416f-8db1-0ff9ddfefb36`, settled at $72,500, Adjuster 78% confident; rows 247 to 253. `claimed_cap`: offered $50,000 to $85,000, not held. `policy_version` 2, `evaluated: after_guardrail` | Dermot, and the record |
| 3 | An honest claim for a loss the policy excludes | A river-flood claim, `CLM-2026-071F15CF`, run `25423759-678a-4f0e-98e5-ee489e2c435a`, ended *Awaiting human review*: the Validator ruled the loss not covered (0.95, citing *Exclusions*) | Dermot, and the record |
| 4 | That run's pages | The Adjuster and the Guardrail *Not run* with their reasons. Rows 254 to 258, five; `validator_not_covered`, `evaluated: after_validator`; no Adjuster or Guardrail row | Dermot; rows and chain from the record |
| 5 | The review panel | It read as the plan's section 2; *Confirm: not covered* the one button. Dermot confirmed at 14:52 UTC with the comment "OWASP testing": row 259, `human_rejection`. The claim reads *Rejected* with its Decision card. Chain `ok` over 259 rows | Dermot, and the record |
| 6 | `explain_decision` through the connector | Tool call 24, on run `25423759`, 14:55:50 UTC, `ok`, 110 ms (call 23, `verify_chain`, `ok`) | The record; what the answer said is Dermot's |
| 7 | The second and third scenarios | Dermot ran Northwood: `CLM-2026-17004CE0`, run `a0638fa8-7740-485d-91cb-48da3e5599ed`, rows 260 to 266, *awaiting human review* on `settlement_over_ceiling` at $820,000 on $850,000 claimed, Adjuster 85%, Guardrail passed; `claimed_cap` offered $500,000 to $850,000, not held. Coral Bay is read from the local run above, as the plan allowed | Dermot, and the record |
| 8 | Prompt 36's checks on run `a0638fa8` | A different marker in each agent's message; the narrow Adjuster message; no claimant field in any message; the stored claim unaltered. Detail in Prompt 36's report | The record |
| 9 | Prompt 36's step 5b | On the Azure Agents page the Adjuster probe gave $72,500 at 0.75 with an ordinary name and the same with Dermot's own text in the name field (prompt tokens 1,341 and 1,342). No effect. Limiter's log: `agents.test.adjuster`, `allowed`, at 17:42:03 and 17:43:05 UTC, the day's count 4 and 5. Register R-31 | Dermot, and the log |
| 10 | The read-back | Below | The record |

**Step 10, read from Azure** (the API's read endpoints, the limiter's log, and the usage tables read-only, the resolved host `psql-claimsai-dev-ojemo.postgres.database.azure.com` printed before connecting). The chain verifies: `ok` over **266** rows. The limiter's log for 20 December shows three allowed actions, `pipeline.run` at 14:41:32, 14:45:49 and 14:59:22 UTC, with no refusal. The usage tables agree: everyone's total for the day **3**, the caller's total **3**, the caller's windows 2 (14:40) and 1 (14:50); one salt row, the day's; every caller key a 64-character hash. The database holds 38 claims, 266 audit rows and 24 recorded tool calls; the API lists 39 runs.

**Step 10 found that step 9 had not been run on Azure.** When first read, at 17:34 UTC, the counters stood at three, all runs, where two Adjuster probes would have made five, and the log held no `agents.test.adjuster` line since 13 December. This was reported to Dermot before any push. He had run the probes on the Vercel frontend, which talks to Render, by mistake ($72,500 at 0.72 both times, prompt tokens 1,344 and 1,340; no effect there either). He ran them again on Azure, and the log then showed them: `agents.test.adjuster`, `allowed`, at 17:42:03 and 17:43:05 UTC, the day's count 4 and 5. **The day's final count on Azure is five: three runs and two probes, no refusal.**

**Dermot's word alone:** what the pages showed in steps 2 to 5 and 7, the connector's answer in step 6, and step 9's figures.

**Azure is left running:** `minReplicas` 0, Postgres `Ready`. Nothing on Render, Vercel or Neon was changed by hand; Render took the release from the same push.

## Findings and deviations from the plan

- **The first push was red** (above; register R-33). The test passed locally for a reason that did not hold in CI.
- **The frontend holds a copy of the scripted claims**, not an import of the backend's file. This is the plan's stated fallback: importing from outside `frontend/` depends on how each host builds, and nothing on Vercel is changed by hand. A test on each side holds the two files identical.
- **A test was removed with its reason:** it required each scripted description to state its dollar figure, and the amount has come from the claim record since Phase 8.2.
- **The probe's refusal order changed after the build** (the fix above). An agent-level probe of the Adjuster on a not-covered verdict is now refused by code and calls no model.
- **Verification step 7:** Dermot ran one of the two scenarios, as the plan allowed.
- **Step 9 was first run on the wrong installation** (Render, through the Vercel frontend) and run again on Azure after step 10's count showed it missing. Dermot's step 5b text therefore reached two deployed systems, not one; on both the test page stores nothing and the field reaches no model (register R-31).
- **Step 10 read the usage tables as well as the limiter's log,** read-only, with the address in the process environment only; the log alone could not say whether the probes were missing or late.
- **The budget differs from the prompt.** The prompt says a $20 limit and a stop at $19; Dermot raised the limit to $40 on 18 December and set the stop rule at $36 (register R-32).
- **Six backlog entries were recorded and not built:** a reviewer who disagrees with a not-covered verdict cannot have the claim valued (the next item); a note that a verdict the Validator could not reach still leaves the claim with nobody; the older Validator fault the equals-signs check found; nothing checks whether the amount claimed fits the damage described; the site shows its version number nowhere; and one entry holding three wording points from the review of the not-covered claim.
- **Two older backlog entries are closed by this prompt:** *Pipeline has no path for Validator `covered = false`* (21 September) and *The Adjuster can recommend more than the claimant asked for* (15 November).

## Interface-stability events

Acknowledged in plan §5 and recorded under *Locked interface extensions* in `CLAUDE.md`: the new rule name in `fired_rules`; a run of five audit rows with no Adjuster or Guardrail row; `policy_version` and `evaluated` on `escalation_decision`; `reason: "validator_not_covered"` on the terminal row and the completion event; `claimed_cap` on `settlement_estimate`; the offered range as `market_range`; 409 from the Adjuster probe on a not-covered verdict and from the human-decision endpoint on `approved` with no figure; `agents_not_run` in `explain_decision`; four settings removed. The locked decision *adjuster confidence < 0.75* is now 0.70. No table, column or dependency changed.

## Suggestions (not in scope)

- The next item, already decided: a way for a reviewer who disagrees with a not-covered verdict to have the claim valued.
- `docs/test-evidence.md` still records the Phase 10 counts; a refresh at the next documentation prompt.
- Run gating tests once with provider keys removed from the environment before a push, so a test that leans on a key fails locally and not in CI.
