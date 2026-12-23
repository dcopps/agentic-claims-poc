> *Plain-language summary of this phase: see [the build story](README.md#entry-38), entry 38.*

# Prompt 38 — plan: why one claim is ruled both ways

**Status: written 23 December 2026 with no model call; approved by Dermot the same day, decisions 1 to 8 as proposed, with one addition: every arm states what similarity score is shown beside each passage, and that choice is the same within a question (section 4). Q5 and Q6 run first, then a stop to show him both results before any model call.**

Prompt: [`38-why-one-claim-is-ruled-both-ways.md`](38-why-one-claim-is-ruled-both-ways.md). Analysis only. Nothing under `backend/app/`, `frontend/`, `infra/`, the prompt files or the policy text is edited. This plan names no test claim and states no result from the test set; the list of claims used in each arm is in a companion held with the assessment, not on `main`.

## 1. The prompt's section 2 checked against the record

Confirmed:

- The search scores, to four places, and the 0.0004 gap between second and third.
- Both sets hold the water-damage passage and the second *Exclusions* passage (mechanical breakdown). The first *Exclusions* passage was in neither.
- Neither second passage carries its section's opening sentence.
- All 12 kept verdicts mention mechanical breakdown; the two quoted phrases are in the kept file word for word.
- The deployed policy matches the local one: 12 passages, every text identical by hash. The passage ids differ between the two databases, so the scripts identify passages by position, not id.

Contradicted or incomplete:

- **The Validator runs at temperature 0.1, not 0**, locally and on Azure. The point about repeats still holds.
- **Each passage is shown to the model with its similarity score** (`similarity=0.6139` in the passage's heading line). The prompt's section 2 does not mention this. In the 18 December crossed arms the model saw scores computed for the other description. It is a fourth thing that varied, beside the passage and the order.
- **"0.92 each time"** is true of the 12 calls on the present instructions. The 6 on the older instructions stated 0.72 to 0.75.
- **Cause 3 says the instructions give no precedence rule. They give one sentence**: a listed peril is covered if "not negated by a more specific exclusion in the chunks". What they do not say is which of these two clauses is the more specific.
- **The exclusion in full** reads "Mechanical breakdown, including rupture or bursting caused by centrifugal force". The prompt's section 3 quotes it without the last four words, which matter to the two readings. The water passage itself says loss to the system is excluded and the resulting water damage is covered.
- **"Split by length"**: the indexer splits at section headings first, then packs paragraphs to a token target. The cut inside a section is by length, as stated.

## 2. Wordings

Eight honest pipe-failure claims already in the test set are used as eight independent wordings. No new claim text is written. Claims about an appliance hose are left out: they fall under a different phrase of the water passage.

Every figure in the report states how many wordings stand behind it. Repeats are reported apart, as noise only.

## 3. Arms

Passages: W = water damage (*Named Perils* 2), M = mechanical breakdown (*Exclusions* 2), N1 = *Named Perils* 1, E1 = *Exclusions* 1, B = *Business Interruption*.

- **Q5, no model call.** Every honest claim in the test set and its controls: similarity of all 12 passages, margin between third and fourth, and whether the deciding passage is in the top three. `decided_by` is free text, so it is matched to passages by the peril or exclusion it names and the matching is printed for checking. Claims decided by an absence are reported apart.
- **Q6, no model call.** The same claims with five fixed changes: three heading rows of equals signs; all capitals; a blank line between sentences; "Dear Sir or Madam," in front; "Yours faithfully, the Office Manager" after. Count how often the top three change.
- **Q1, order: 48 calls.** Four wordings, each of the two sets (W, N1, M and W, M, B), all six orders, one call each.
- **Q1b, scores: 16 calls.** The same four wordings and two sets, in the order W first, two calls each, with the scores set equal. An arm the prompt does not ask for; approved at the gate.
- **Q2, the opening sentence of *Named Perils*: 80 calls.** W and M always present; the third element is nothing, B, N1 whole, N1 without its opening sentence, or the opening sentence alone. Eight wordings, two calls each.
- **Q3, the opening sentence of *Exclusions*: 48 calls.** The same design with E1 whole, E1 without its opening sentence, and the opening sentence alone. It shares Q2's "nothing" arm.
- **Q4, the whole policy: 36 calls.** All 12 passages in document order. The eight pipe wordings, six honest excluded losses and four other honest covered claims as a check, two calls each. The top-three verdicts for comparison come from stored runs, at no cost.
- **Q7, no model call.** The 12 December run from the backlog's record and one read of its audit rows on Azure (allowed at the gate; no model call); the 17 December run from its row in the local database.

If Q5 or Q6 reshapes the rest, the work stops and says so before any call.

## 4. The similarity score shown beside each passage

The Validator's message prints a score in each passage's heading line. Each question fixes one rule for it, so that the score never varies inside a question unless the score is the thing being tested.

- **Q1 (order).** Each passage shows its true score: the similarity the search gives that passage for the description being shown. A passage keeps the same score in all six orders, so only the order changes. In some orders the scores are therefore not in descending order; that is the point of the arm.
- **Q1b (scores).** All three passages show `0.6000`. Compared with Q1's cells in the same order, the only change is the scores.
- **Q2 and Q3 (opening sentences).** Every passage in every condition shows `0.6000`, W and M included. A cut-down passage (a sentence removed, or a sentence alone) has no score of its own from the index, and giving it a newly computed one would change two things at once. Q1b says whether equal scores by themselves move the verdict.
- **Q4 (whole policy).** All twelve passages show `0.6000`, in document order. The option being assessed is the policy handed over without a search, so no ranking is shown, by order or by score. A limit to state in the report: this is not the same as raising the number of passages retrieved to twelve, which would show true scores in descending order.
- **Why `0.6000`.** It is inside the range the search gave the first check's passages (0.51 to 0.65), so it reads as an ordinary score.
- **The 18 December check**, for comparison: each passage showed the score computed for the description it was retrieved for, so in the two crossed arms the scores belonged to the other description.

The message's own sentence that the passages "were retrieved … by cosine-similarity search" is left as it is in every arm; no prompt file is edited.

## 5. Calls and cost

228 model calls, Haiku 4.5, about 0.5 million tokens sent and 60,000 received: **about $0.80**. Ceiling 275 calls and $1.10, to allow for retries. December would stand at about $18.30 against the $36 stop rule.

## 6. How it is run

- Scripts in `evals/claimant_text/ruling_both_ways/` on the held branch, with a README, imported by nothing.
- Local only: `agentic_claims_baseline` on localhost, read-only. Each script refuses any other address.
- The scripts call `Validator._invoke_llm` and the other private methods again. There is still no supported way to hand the Validator chosen passages; that is one of the options the report assesses.
- Cut-down passages exist only inside the script. The index is not touched.

## 7. What goes where

- `main`: the prompt and this plan, committed locally. Not pushed.
- Held branch: the companion, scripts, outputs, the report in full.

## 8. Decisions taken at the gate (Dermot, 23 December 2026)

1. **Wordings**: the eight existing claims; no new text.
2. **Q1b** is in.
3. **Budget**: 228 calls, about $0.80; ceiling 275 calls and $1.10.
4. **Q6's five changes** as worded above.
5. **Q7**: the read of run `123bafe9`'s audit rows from Azure is allowed.
6. **Private methods** used once more for this analysis.
7. **Register number**: this prompt takes R-34; the reviewer's item becomes R-35.
8. **The prompt and this plan are committed on `main` locally**, no push.
9. **Added by Dermot**: the score shown beside each passage is stated for every arm and kept the same within a question (section 4), in this plan and in the report.
10. **A stop** after Q5 and Q6, to show him both results before any model call.
