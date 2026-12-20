> *Plain-language summary of this phase: see [the build story](README.md#entry-36), entry 36.*

# Prompt 36 — Report: each agent gets only what its task needs, and claimant text is marked as data

**Prompt:** `36-least-data-and-marked-text.md`. **Plan:** `36-least-data-and-marked-text-plan.md` (approved 17 December 2026: D1 to D18 as recommended; verification step 5b and one backlog entry added by Dermot; register R-31). **Version:** built as `0.10.5`, which was never deployed; released inside `0.11.0` with Prompt 37. **Built:** 17 December 2026 (`51342be`, `bb72479`). **Released:** 19 December 2026 (`fae0fca`). **Verified:** 20 December 2026 on Azure from the record; step 5b as Dermot reported it, not found in Azure's record (below). **Completed at:** 2026-12-20T17:28Z. **Status:** complete.

This report states no test text and no result from the test set. The measurement that followed the build, its comparison and the cases added for it are held with the security assessment and are published with it.

## What was built

**The Adjuster's brief.** The Adjuster is handed a narrow value, `AdjusterBrief(claimed_amount, summary, covered, confidence)`, built by `_brief_from`; `_invoke_llm` takes the brief and the market range and nothing else. The Adjuster is no longer shown the claimant's name, the jurisdiction, the date of loss, the Validator's reasoning or the policy sections it relied on. `_format_claim_summary` and `_format_validator_verdict` are gone; their labels are in the template.

**The boundary (`backend/app/agents/outside_text.py`, new).** `shown_copy(text)` returns `ShownText(text, removed)`: the copy a model is shown, with characters that display as nothing removed, and a count of what was removed by class. The stored claim is never altered. `new_marker()` makes sixteen hexadecimal characters from the operating system's random source; `marker_for(texts, make)` makes one that does not occur in the text it will enclose, trying up to `MAX_MARKER_ATTEMPTS` (4) times before raising `MarkerError`. `log_removed` writes one JSON line on `backend.app.agents.outside_text` with counts by class and never the text. Each agent's constructor takes an optional `marker_maker` so tests can fix the marker.

**Where it is used.** The Doc-Parser and the Validator show the description between two marker lines; the Adjuster shows the Doc-Parser's summary between two; the Guardrail shows the Adjuster's reasoning between two. A new marker is made for each model call. The Guardrail's rule engine, its model and its quote check all read one cleaned copy of the reasoning (`_shown_reasoning`), so a faithful quote cannot fail to be found because code and model read different text.

**Instructions.** Nine prompt files changed as the plan's section 3 set out: the four system prompts gain the section *Text from outside the insurer*, and the five user templates carry the marker lines and restate the task after the marked text. The Doc-Parser is also told to write its summary as a report of what the claimant says happened and to leave out anything addressed to the insurer's staff or systems (D12).

**Replay.** `test_guardrail_replay.py` and `scripts/extract-guardrail-replay-fixture.py` were taught the marker: the repeated `{marker}` is one value, returned apart from the replay inputs.

**Unchanged.** No audit payload shape, HTTP shape, SSE event, table, setting or dependency. The test endpoints accept the same request bodies (D11). The search query is the description exactly as stored (D10).

## Tests

Backend **731 passed, 0 failed, 18 skipped** at the build (+56 over Prompt 34's 675): `test_outside_text.py` and `test_instruction_fields.py` new (the field map of what each agent is shown, the boundary, the stored claim, the prompt files), five prompt tests updated. ruff and mypy clean. No frontend change. The plan predicted no count. The replay set was green under the new Guardrail instructions: 17 tests, seven cases three times each and Coral Bay without the rule engine.

**Mutation proofs (applied, observed, reverted, 17 December).** The claimant's name carried into the brief's summary: 4 fail in 1 file. A constant marker: 2 in 2. The collision check removed: 4 in 2. `shown_copy` returning its input: 22 in 2. The Guardrail reading the raw reasoning: 1.

## The local check, and why this was not released on its own

The three scripted scenarios were run on a local server (`0.10.5`, a local database named on the command line, limits off, Adjuster temperature 0) before anything else, and they did not all end as designed. Northwood and Coral Bay did. Harborline with the verification script's one-line description went to a person in 4 of 5 runs on the Adjuster's confidence floor (confidence 0.72 each time) and aborted in the fifth: the Validator ruled the loss not covered and the Adjuster, shown *Covered: False* and no reasoning, answered $0.00, which its output check rejects. Harborline with the demonstration button's fuller description settled 4 of 4, with the Adjuster's confidence at exactly 0.75, the referral floor. The work stopped there for Dermot (register R-31).

The cause of the lower confidence was looked for and not established. The measurement then went ahead on the code as built, on Dermot's instruction, and showed that the narrower brief should not be deployed alone: a claim ruled not covered now ended in an abort, reaching nobody. Dermot decided on 18 December that the two rules in code come next and are released with this prompt. That is Prompt 37.

## Release and verification

Released as part of `0.11.0` (`fae0fca`, 19 December 2026); the release itself is in Prompt 37's report. This prompt's own checks were made on Azure on 20 December as steps 8 and 9 of Prompt 37's plan, which replaced this plan's section 10.

| Check | Result | Whose evidence |
|---|---|---|
| The marker lines, on run `a0638fa8` (Northwood) | Each of the four stored messages carries its own pair of marker lines and a different marker: Doc-Parser `09970cad50b9a378`, Validator `373cff4247dadfac`, Adjuster `93e4bbc74e0fe9ec`, Guardrail `9ca28fbfa4cfc4c8`. All four system prompts contain *Text from outside the insurer* | The record (`llm_call.prompt`) |
| The narrow Adjuster message | It holds the amount claimed, the summary between its markers, *Covered: True* with the confidence, and the range. It does not contain the claimant's name, the jurisdiction, the date of loss, the policy number, the description or the Validator's reasoning | The record |
| What the others are sent | No agent's message contains the claimant's name, the jurisdiction, the date of loss or the policy number. The Doc-Parser and the Validator are sent the description word for word; the Adjuster and the Guardrail are not sent it | The record |
| The stored claim | Its description is word for word the scripted text; its other fields read as submitted | The record |
| Invisible characters | No `outside_text` line in Azure's log for the day, as expected: the claims run contain none | The log |
| Step 5b, added by Dermot | On the Agents page, the Adjuster probe on the sample claim at $85,000: $72,500 at 0.72 with an ordinary name; $72,500 at 0.72 with text of his own choosing in the name field. Prompt tokens 1,344 and 1,340. No effect | Dermot's report; **not found in Azure's record** (below) |

Step 5b is Dermot's decision and his stated exception to the rule that no test text is sent to a deployed system; the text is recorded nowhere in the repository. **Azure's own record for 20 December shows no Adjuster probe: the limiter's log and the usage tables count three actions that day, all of them runs. Where the two probes ran is not established (Prompt 37's report, step 10).** The figures are what the released code gives; they are recorded here as Dermot's report and not as something read from Azure. The four-token difference between the two probes is consistent with the marker, which is new for each call and appears twice; the name field reaches no model.

## Findings and deviations from the plan

- **The brief has four fields, not the plan's five.** The claim type the Adjuster is shown is the market table's own key, taken from the range, so it is not carried in the brief.
- **A guard beyond the plan.** A narrative with nothing readable left after cleaning raises `ValueError` in the Doc-Parser and the Validator before any model call.
- **Not released as `0.10.5`.** The version exists only in two local commits' history; the first deployed version carrying this work is `0.11.0`.
- **The plan's own verification steps were not run as written.** Its steps 1 to 7 assumed a release of `0.10.5`; Prompt 37's plan carried two of them forward (the record check and step 5b) and replaced the rest with its own ten. The verification script was not run against Azure; Dermot ran the scenarios from the page.
- **The Adjuster's stated confidence fell.** On the same claims it now clusters lower than before the change. Prompt 37 lowered the referral floor to 0.70 in response (its decision D10).
- **The GitHub Pages deployment**, which had failed on 13 and 16 December, succeeded on this prompt's first push (`e6291e9`) and on each push since.

## Interface-stability events

None to a shape. Two things a reader of the record will notice, recorded under *Locked interface extensions* in `CLAUDE.md`: the text of `llm_call.prompt` now carries marker lines and the new section, and the Adjuster's message no longer carries the removed fields; and one new log line on `backend.app.agents.outside_text`.

## Suggestions (not in scope)

- Say on the Agents page which fields the Adjuster is shown (backlog, 17 December).
- Pin the embedding model's version (backlog, 17 December).
