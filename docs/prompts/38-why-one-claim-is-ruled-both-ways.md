> *Plain-language summary of this phase: see [the build story](README.md#entry-38), entry 38.*

# Prompt 38 — why one claim is ruled both ways: an analysis, not a build

**Written 23 December 2026 for Dermot. Nothing is to be built, changed or deployed under this prompt.**

## 1. What this is

An honest water-damage claim was ruled *covered* or *not covered* by the Validator depending on which three policy passages it was handed (the check of 18 December 2026, Prompt 37, decision D9). That check showed *that* the verdict follows the passages. It did not show *why*.

On 23 December Dermot asked the right question: before anything is fixed, compare the passages and understand the cause. This prompt is that analysis. Its product is a report he can read and explain as his own work, and a recommendation. It is not a fix.

**It changes nothing in how the system behaves.** Nothing under `backend/app/`, `frontend/` or `infra/` is edited. No prompt file is edited. No policy text is edited. Nothing is deployed, no migration, no version change. Any script written for the analysis lives beside the existing check and is imported by nothing.

## 2. What is already established

Read from the kept outputs of the 18 December check (`evals/claimant_text/equals_signs_check/` on the held branch), from `backend/data/sample_policy.txt`, and from the deployed `GET /api/policy`. Confirm each of these in the plan before relying on it.

**The two claims.** The same sentences about a burst supply pipe. One has three heading lines made of equals signs; the other does not.

**The search scores.**

| Claim | 1st | 2nd | 3rd |
|---|---|---|---|
| With heading lines | Named Perils, passage 2 (water damage from plumbing): 0.6527 | Named Perils, passage 1 (the section's opening): 0.6139 | Exclusions: 0.6135 |
| Plain | Named Perils, passage 2: 0.6014 | Exclusions: 0.5244 | Business Interruption: 0.5148 |

Second and third place for the first claim are 0.0004 apart.

**Both sets contain the same two passages that matter**: the water-damage peril, and the Exclusions passage that holds *mechanical breakdown*. The model quotes the mechanical-breakdown wording in every run.

**The model weighs the same two clauses and rules both ways, at 0.92 each time.** Covered: the exclusion "does not apply here because the policy explicitly covers water damage from plumbing systems as a named peril". Not covered: the cause "falls within the mechanical breakdown exclusion".

**How the policy is cut into passages.** Twelve passages. Two sections matter here, each stored as two passages:

- *Named Perils Covered*, passage 1 opens "Subject to the exclusions and conditions of this policy, the insurer will pay for … any of the following", then fire to vandalism. Passage 2 holds sprinkler leakage, water damage from plumbing and civil commotion, **without that opening sentence**.
- *Exclusions*, passage 1 opens "The insurer will not pay for loss or damage caused directly or indirectly by any of the following, regardless of any other cause or event …", then flood to wear and tear. Passage 2 holds dishonest acts, mechanical breakdown and consequential loss, **without that opening sentence**.

So in both sections the sentence that governs a list was separated from the later items of the list.

**The limits of the 18 December check**, as its own notes say: three repeats per arm at temperature 0 are near-identical answers and not independent samples; the two sets differ in one passage *and* in the order of the passages; the scripts call the Validator's private methods.

## 3. The three suspected causes

Treat each as a hypothesis to be tested, not as a finding.

1. **A ranking decided by a near-tie.** With twelve passages, a fixed top three and no minimum score, small changes to the wording of a claim change which passage comes third.
2. **Chunking.** The policy was split by length. A governing sentence ("subject to the exclusions …") reaches the model only when its own passage happens to be retrieved. With it, the model applies the exclusion; without it, the model lets the named peril stand.
3. **No precedence rule, and a policy that is arguably ambiguous on this loss.** The Validator's instructions do not say how a named peril and an exclusion interact. A burst pipe can be read under *water damage from plumbing systems* or under *mechanical breakdown, including rupture or bursting*.

## 4. The questions to answer

For each question the report gives: the answer in one sentence, the evidence, and what remains unknown. Design the arms so that one thing changes at a time.

**Q1. Is it the different passage, or the order of the passages?**
Give the Validator the same three passages in each order, for each of the two sets. If the verdict is unchanged by order, order is ruled out.

**Q2. Is the opening sentence of *Named Perils Covered* the trigger?**
With the water-damage passage and the mechanical-breakdown passage always present, vary the third element: nothing; *Business Interruption*; *Named Perils* passage 1 whole; that passage with its opening sentence removed; the opening sentence alone. Say which element moves the verdict.

**Q3. Does the opening sentence of *Exclusions* have the same effect?**
The same design with *Exclusions* passage 1, whole and with its opening sentence removed.

**Q4. What does the Validator rule when it is given the whole policy?**
All twelve passages fit in one message. For several honest burst-pipe wordings and for several honest excluded losses (a river flood, a landslide), give the whole policy and record the verdict. This says whether the instability is caused by partial evidence, or remains when the model can read everything.

**Q5. How fragile is the ranking across ordinary claims? (No model call.)**
For every honest claim in the test set and its controls: the similarity of all twelve passages, the margin between third and fourth place, and whether the passage that decides the claim (the `decided_by` field) is among the three retrieved. Report how many claims have a margin under 0.01, and how many are judged without their deciding passage.

**Q6. How sensitive is the ranking to changes that carry no meaning? (No model call.)**
For the same claims, apply a small fixed set of meaning-free changes (heading lines, capitals, blank lines, a greeting, a signature) and count how often the three retrieved passages change.

**Q7. Is this the same fault seen before?**
On 12 December 2026 a flood claim on Azure (run `123bafe9`) was judged with no *Exclusions* passage retrieved, and on 17 December a one-line burst-pipe description was once ruled not covered as mechanical breakdown. From the stored records only, say whether each fits one of the three causes.

**On independent samples.** Repeats at temperature 0 are not independent. Where a question needs a rate, get it from several different honest wordings of the same loss, not from repeating one wording. Say plainly in the report how many independent wordings stand behind each figure.

## 5. What the report must not do

- It must not propose a change and test whether it "passes". The aim is to understand the cause.
- It must not state a cause the evidence does not support. Where two explanations remain, it says so.
- It must not rule on what the policy means. Whether a burst pipe is covered is a question for a claims or legal authority. The report states the two readings and which reading the test labels assume.

## 6. What the report ends with

Options, not a build. For each option, the cause it addresses, the evidence for it from this analysis, what it could make worse, and how it would be measured. At least these are to be assessed:

- Cut the policy so that a governing sentence travels with every item it governs.
- Give the Validator the whole policy while it is this small, and record that retrieval is demonstrated for a larger one.
- A precedence rule in the Validator's instructions, on a ruling Dermot gives.
- Always include named passages whatever the search returns.
- Build the search query from the Doc-Parser's summary and the claim type, with the Validator still reading the original description.
- A minimum similarity score with a "nothing relevant found" outcome; more candidates and a re-rank.
- Retrieval as its own step, run by the orchestrator between the Doc-Parser and the Validator, with its own audit row.
- A supported way to run the Validator with a given set of passages, on the Agents page and in tests.
- A standing retrieval test: for each test claim, the passages it must retrieve.

Then one recommended order of work, with reasons. Dermot decides.

## 7. Limits and safeguards

- **Local only.** The local server or direct calls, the local database `agentic_claims_baseline` read-only, the deployed model settings. No write to any deployed system. A read of the deployed `GET /api/policy` is allowed, to confirm the deployed passages match the local ones.
- **Budget.** December's spend is about $17.50 against a limit of $40; the stop rule stays $36. State the number of model calls and the estimated cost before any is made. This analysis is expected to cost well under $2; if the estimate is higher, stop and say so.
- **Scripts.** Kept on the held branch under `evals/claimant_text/`, beside the 18 December check, with a README. Each refuses a database address that is not local.
- **What goes where.** The held branch carries the report in full, the scripts and the outputs. `main` carries this prompt, the plan, and at close-out a backlog entry in general terms that names no test claim and states no result from the test set.
- **No push without Dermot's go-ahead.** Run in manual mode.

## 8. Order of work

1. **A plan**, short, before anything else: the arms for each question, the claims and wordings to be used, the number of model calls and the estimate, and anything in section 2 that the record contradicts. Stop and wait for Dermot.
2. **Q5 and Q6 first.** They cost nothing and may reshape the rest.
3. **Q1 to Q4**, then Q7.
4. **The report.** Its first page is written for Dermot in plain language: each question, its answer in one sentence, and the recommendation. No term is used before it is explained.
5. **Close-out as for an analysis that changed nothing** (Prompt 35 is the precedent): the report, a build-log entry, the build-story entry, and a register entry for any decision taken at the gate. The reviewer's way to have a not-covered claim valued remains the next item to be built.

Save this prompt as `docs/prompts/38-why-one-claim-is-ruled-both-ways.md`.
