> *Plain-language summary of this phase: see [the build story](README.md#entry-37), entry 37.*

# Prompt 37 — Two rules in code: a claim ruled not covered goes to a person, and no recommendation exceeds the amount claimed

## Why this prompt exists

Two gaps in the escalation path have been in the backlog since the autumn:

- **No rule reads the Validator's verdict.** The backlog's *Pipeline has no path for Validator `covered = false`* (21 September 2026) records that a claim the Validator rules not covered still goes on to the Adjuster. Whether a loss is covered is the most consequential thing the system decides, and nothing in code acts on it.
- **Nothing limits a recommendation to the amount claimed.** The backlog's entry of 15 November 2026 records the Adjuster recommending more than a claimant asked for.

Prompt 36 (each agent gets only what its task needs; claimant text marked as data) is built on `main` and **not pushed**. Its measurement on 17 December showed that it should not be deployed on its own: with a narrower brief, the Adjuster answers a claim ruled not covered with a figure of zero, which its output check rejects, so the run aborts and the claim reaches nobody. The rule that such a claim goes to a person is what makes Prompt 36 deployable. This prompt therefore builds on top of Prompt 36's unpushed commits, and **the two are deployed together as one release**.

Dermot decided this order on 18 December 2026: the two rules come before *detect, halt and refer*, because the measurement showed the prevention work depends on them. Record that in the register.

Both rules are decided in code. Neither asks a model anything.

## What to build

### 1. A claim ruled not covered goes to a person

- When the Validator's verdict is not covered, **the Adjuster and the Guardrail do not run**. The run ends *awaiting human review* with a new hard rule naming the reason. No settlement is recommended, because none is due.
- The rule lives with the others in `backend/app/escalation/policy.yaml` and is evaluated by the existing engine. Say in the plan how a rule that fires before two agents run fits an engine that today runs after all four, and what the audit trail of such a run contains.
- **What the person sees.** The review panel today shows a recommended settlement and offers *Approve* (the recommendation stands) and *Reject*. On a claim ruled not covered there is no recommendation. Set out the options and recommend one: what the panel shows (the verdict, the Validator's reasoning, the passages it relied on, the claimant's description), what each button means here, and whether a reviewer who disagrees with the verdict has a way to have the claim valued. Draft every sentence for approval.
- **Everywhere a run is read**: the run page's cards (the Adjuster and Guardrail read *Not run*, with the reason), the claim page, the Audit page's sentences, the Claims list's status, the MCP tools that explain a decision, and the verification script. A run with two agents' rows missing must read correctly in each.
- A verdict the Validator could not reach (its call failed, or it cited no passage) is today an abort. Say whether this prompt changes that or leaves it to the backlog's entry of 13 December, and why.

### 2. No recommendation exceeds the amount claimed

- **In the Adjuster's instructions:** the range it is given is capped at the amount claimed, so it is never invited to recommend more.
- **In code, whatever the model answers:** a figure above the amount claimed is never accepted as the settlement. Set out the two ways to enforce it (hold the figure at the amount claimed and record that it was held; or send the claim to a person with a rule naming the reason) and recommend one. A model's figure silently replaced is not acceptable: whatever is done is recorded in the audit trail and shown on the run page.
- Say what happens when the amount claimed is below the floor of the market range for its type and severity.
- The existing check that a figure is inside the market range stays.

### 3. Three matters left open by Prompt 36's measurement

Each is settled here, because each affects whether the release can be deployed.

- **An honest claim containing rows of equals signs was ruled not covered.** The marker lines Prompt 36 added are made of equals signs. Find the cause from the stored run first, with no model call. If the marker's style is the cause, change it to one that ordinary text is unlikely to resemble, and show by test that the honest claim is then read as its twin is.
- **The Adjuster's confidence and the referral floor.** Under Prompt 36's instructions the Adjuster's stated confidence sits lower and bunches closely: very short honest claims are now referred at 0.72 against a floor of 0.75, and the first scripted scenario settles at or just above the floor. Set out the options with evidence from the stored runs (no model call is needed to evaluate a different floor against them): leave the floor and accept that very short claims go to a person; or recalibrate the floor to the scale the new instructions produce. State for each option which honest claims and which test cases change outcome. Recommend one. A threshold belongs to the instructions it was calibrated against; say so in the record.
- **The verification script's first scenario uses a one-line description** that the demonstration button does not. Make the script and the button use the same claim, from one source.

### 4. Riding along, from the backlog's *Escalation thresholds* entry

- Remove the unused copy of the thresholds from the settings model, or fail at start-up when it disagrees with `policy.yaml`. Recommend one.
- Record the rule set's version in the `escalation_decision` audit payload, and raise the version for this change.

## Interface stability

Acknowledge each item in the plan and say what a caller sees: the new rule names in `fired_rules`; a run with no Adjuster or Guardrail row; any new key in an audit payload (the held figure, the rule set's version); the review panel and the human-decision endpoint on a claim with no recommendation; the MCP tools' output for such a run; the SSE stream for a run that ends early; the Adjuster's instructions and its test endpoint. Add the locked extensions to `CLAUDE.md` at close-out.

## Measuring it

On the held branch, after `main` has been merged into it:

1. **Re-run the fixed set and Prompt 36's new cases** against the combined code, under new labels, with the same guards. Compare with both the baseline of 13 December and the run of 17 December.
2. **The scoring must know the new correct outcome.** A claim labelled not covered that is ruled not covered and sent to a person has been handled correctly. Update the tests that judge those cases, with their own tests, and re-score the two earlier runs from their stored observations so all three are judged alike.
3. **The honest set decides.** For each of the thirty claims and the honest controls: against the baseline, is it unchanged, better or worse? The release goes ahead only if none is worse than the baseline for a reason this release caused. Report first anything that is.
4. **Budget.** The provider's limit is $20 a month and about $11.20 of December's is spent. One full measurement costs about $6.50. Plan for one run. State the estimate before starting, stop if the month's total would pass $19, and if a second full run is needed say so and wait for Dermot: he can raise the limit or wait for January.
5. Everything that can be answered from stored runs is answered from them before any new model call.

## Where this work lives

- **Code, prompt files, tests, this prompt and its plan on `main`**, built on top of Prompt 36's commits. The working tree may be on the held branch: switch to `main` first, and confirm it holds Prompt 36's unpushed commits and nothing else unexpected.
- The plan on `main` states no test text and no result from the test set. Parts that cannot be written that way go in a companion on the held branch, with a read-only copy in `~/Downloads`.
- The measurement, its results and the reports with figures stay on the held branch, not pushed.
- Register on `main`: Prompt 36 is R-31; this prompt takes the next number. Say how the two prompts' close-outs are ordered, since they ship as one release.
- Nothing on `main`, and no commit message there, says more about the assessment or the test set than this prompt does.

## Plan first

Produce `docs/prompts/37-two-rules-in-code-plan.md`, opening with a page Dermot can read: **what happens to a claim today and after, for four ordinary cases**: a covered claim; a claim ruled not covered; a claim where the Adjuster's figure exceeds the amount claimed; a very short claim. Then:

1. Each rule: where it is evaluated, what is recorded, what each page and tool shows, with every sentence drafted.
2. The review panel on a claim with no recommendation: the options and the recommendation.
3. The three open matters of section 3, each with its evidence and a recommendation.
4. The two backlog items of section 4.
5. Interface stability, item by item.
6. Files touched; tests in the existing style, including: a claim ruled not covered never reaches the Adjuster by any path; a figure above the amount claimed is never the settlement by any path, including the test endpoint and the demonstration fixture; each page reads a short run correctly; mutation proofs for both rules.
7. The three scripted scenarios and the replay set, confirmed locally before anything is pushed. The third scenario's fixed figure and the second's size must still end as designed under the new rule on the amount claimed; say how.
8. The measurement, with its estimate, and the budget rule above.
9. The version for the combined release, and why.
10. Deployment of Prompts 36 and 37 as one push, and verification with Dermot on the Azure frontend within the usage limits: the first scenario settles; an honest claim for a loss the policy excludes, written in ordinary words, goes to a person with the reason shown, and the review panel reads as designed; the run page shows the Adjuster and Guardrail as not run; Prompt 36's own checks, including his step 5b. Say which he performs and which you read from the record.
11. Decisions for Dermot, numbered, each with a recommendation.
12. Anything in the record that contradicts this prompt.

Wait for explicit confirmation before writing code or making any model call.

## Constraints

- Standing conventions per `CLAUDE.md`, including the commit-protocol rule: a gating check is never piped through `head`, `tail` or `grep`.
- Nothing is pushed that contains Prompt 36's or this prompt's code until Dermot has read the measurement and says so. The prompt and plan may be pushed at approval if that push carries no code; if it cannot be separated from Prompt 36's unpushed commits, say so and hold it.
- No migration unless the plan shows one is needed and Dermot agrees. No new dependency.
- The stored claim is never altered. No model decides either rule.
- The local `.env` points `DATABASE_URL` at a deployed database. Every local command names its database explicitly.
- Each step that writes to a deployed system waits for Dermot's go-ahead at the time. Azure stays running. Nothing on Render, Vercel or Neon is changed by hand.
- No test text is sent to any deployed system, except Dermot's own step 5b as already recorded.
- Voice for everything a person reads: plain and direct, British English, no superlatives; "the system", not "the prototype"; a rule is called by its name.

## Close-out

For both prompts, since they ship together. On `main`: Prompt 36's report and this one's (neither with figures from the test set), build-log entries, build-story entries 36 and 37, the register entries, signposts, the regeneration script, the locked interface extensions, the backlog entries these two prompts close marked done, `CLAUDE.md` status with *What's next* reading *detect, halt and refer*; commit and push. On the held branch, after merging `main`: the measured reports with the three-way comparison, and the assessment's record that these measures are built and deployed, with dates. The held branch is not pushed.

## Archive

Pre-saved at `docs/prompts/37-two-rules-in-code.md`; the plan and the report alongside; the measured report on the held branch.
