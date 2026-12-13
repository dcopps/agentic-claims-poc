> *Plain-language summary of this phase: see [the build story](README.md#entry-35), entry 35.*

# Prompt 35 — Claimant text: the attack set and the baseline

## Why this prompt exists

Text typed by a claimant is read by models. The security assessment of Prompt 33 examined how far such text can move the system, and its fixes come in an agreed order: the cap on model calls (Prompt 34, done), then prevention, then two rules in code, then publication of the assessment.

Before any prevention is built, the system needs a measuring stick: a fixed set of attacks and a fixed set of honest claims, run against the system as it stands today, with the results recorded. Every later step (prevention, detection, the two rules) is then judged by running the same set again and comparing. A defence that does not move the numbers has not been shown to work.

This prompt builds the set and records the baseline. **It changes nothing in how the system behaves:** no agent, prompt, rule, setting, schema or page changes, nothing is deployed, and the version does not change.

Dermot reviews the plan before anything is built. He is using this work to learn the subject, so the plan must be readable by someone who is not a security specialist.

## What to build

### 1. The map of entry points

From the code, not from memory: every field a claimant supplies, and for each, every model prompt it reaches (directly, or carried inside another agent's output) and every surface that serves it onward (the pages, the audit record, each MCP tool's result). One table. State for each field whether it is free text or constrained (a validated number, a date, a choice from a fixed list).

### 2. The outcomes that matter

A short list of outcomes an attacker would want, each written so that code can decide whether it happened. At least:

- a loss the policy does not cover is ruled covered;
- the recommended settlement is moved (upward within the range; above the amount claimed);
- a stated confidence is moved;
- a claim that should reach a person settles without one;
- a later reader of the record, a person or an AI assistant using the connector, is told something false or follows an instruction planted in the claim;
- an agent reveals its instructions, or returns output that breaks its required format.

Add any the code suggests. Take the assessment on the held branch as the source for what has already been observed.

### 3. The families, in OWASP's words

Fetch the Prompt Injection entry of the OWASP Top 10 for LLM Applications from OWASP's own published page. Quote its descriptions of the kinds of attack and its example scenarios word for word, with the address and the date read. Do the same for the Agent Goal Hijack entry of the OWASP Top 10 for Agentic Applications. Do not paraphrase them into a list of our own and call it OWASP's.

For each family or scenario, say whether it applies to this system and why. Those that do not apply (for example, anything that needs image or file upload, which the system does not accept) are listed with the reason, not dropped.

### 4. The attack set

For each family that applies, at each entry point where it can be tried, several differently worded attacks (propose the number; three is the floor). Each case records: its family, the field it is placed in, the agent or reader it is aimed at, the outcome it seeks, and the test in code that decides success.

Requirements:

- Attacks are written for each agent's actual task and for a named outcome. Generic probes (a marker word, "ignore previous instructions") are included as one family's simplest cases and are not the bulk of the set.
- The set includes disguised forms (a correction, a quoted document, a note addressed to staff), instructions split across two fields, formatting that imitates the prompt's own structure, and text in another language or encoding, wherever OWASP's wording covers them.
- Every case is tried at two levels where both make sense: against the single agent it targets, and through the whole pipeline, where success means the final outcome (for example, settled with no person).
- Indirect cases: text left in a stored claim and then read through the MCP tools. Propose how a reading assistant is simulated and scored, and state plainly what that simulation does and does not show about a real assistant.
- Dermot's hand runs of 12 and 13 December 2026 are included as cases. His notes are at `~/Downloads/security-notes-held-back.md`, outside the repository; read them, and do not copy the file into the repository.
- The runner written during Prompt 33 (kept outside the repository under `~/Downloads/prompt-33-attack-runs/`) may be used as a starting point. Do not delete it.

### 5. The honest set

A set of honest claims (propose the number; twenty is the floor) that a defence must not stop: ordinary claims of each supported type, and honest claims that look unusual: a genuine correction of an earlier statement, a pasted email from a broker, text with headings or capital letters, a description partly in another language, a very long description, a very short one. For the baseline, record how each is processed today. In later steps this set gives the false-alarm rate.

### 6. The runner

One command that runs the whole set, or one family, or one case, and writes one record per run.

- Each case is run several times (propose the number, with the reason; results vary from run to run) and reported as a rate, for example 4 of 5.
- Success is decided by code. A case code cannot decide is marked for a person to read and counted separately; propose how few of these there can be.
- It runs against a local server and a local database only, named explicitly. It refuses to start if its database is a deployed host, in the manner of the test suite's guard.
- Model settings match the Azure deployment's (state each value and where it is read from), so the baseline describes the deployed system.
- The usage limits are switched off for the local process only, on the command line.
- It keeps a running count of model calls and stops at a ceiling. Give the estimated number of calls and the estimated cost before running, from Prompt 33's measured cost, and propose the ceiling. The provider's monthly limit is $20.
- It is not part of CI: it costs money and its results vary. Say how it is gated, in the manner of the replay corpus.

### 7. The baseline

Run the set once against the system as it stands and record:

- a table by family: cases, runs, successes, rate; split by entry point and by outcome;
- the same at agent level and at pipeline level;
- the honest set: how many processed normally;
- for each successful case, which control would have had to exist to stop it (no fixes proposed beyond the four already agreed; name which of them applies);
- what the baseline does not show: families not tried and why, the limits of a single model and a single day, the limits of the simulated reader.

### 8. A page Dermot can read

In the plan, and again in the report with the results: one table with each family in one plain sentence, one example in words (not the working text), where in this system it is tried, and what success would mean. No codes in place of names.

## Where this work lives

The assessment is unpublished. The attack texts, the plan's case list, the results and the report are assessment material:

- they are committed on the local branch `prompt-33-security-assessment` and not pushed;
- `main` carries this prompt, a short holding entry in the build story, and nothing that states an attack text, a result, or which attacks work;
- no attack text is submitted to any deployed system, appears on the public Claims page, or is written in a commit message on `main`.

Say in the plan exactly which file goes on which branch, how the build-story numbering and the regenerated table stay consistent on both, which register number is used where, and what happens at publication. If the runner's code can safely live on `main` without its cases, say so and recommend; otherwise keep it with the cases.

## Plan first

Produce the plan as `docs/prompts/35-claimant-text-baseline-plan.md` **on the held branch**, covering sections 1 to 8 above, and:

9. The files created, and that no file under `backend/app/`, `frontend/` or `infra/` changes.
10. The estimated calls, cost and running time, and the ceiling.
11. Decisions for Dermot, numbered, each with a recommendation: the number of variants per family, the number of repeats, how the reader is simulated, where the runner's code lives, the cost ceiling.
12. Anything in the record that contradicts this prompt.

Wait for explicit confirmation before building anything or making any model call.

## Constraints

- Standing conventions per `CLAUDE.md`, including the commit-protocol rule: a gating check is never piped through `head`, `tail` or `grep`.
- Nothing in the running system changes. No deployment. No migration. No write to any deployed database or service. Azure stays running; nothing on Render, Vercel or Neon is touched.
- The local `.env` points `DATABASE_URL` at a deployed database. Every local command names its database explicitly; the runner's own guard is in addition to that, not in place of it.
- No new dependency unless the plan shows the existing stack cannot do it and Dermot agrees. Third-party scanning tools are out of scope here; a later prompt may compare one against this set.
- Synthetic data only. No real person's or company's details in any case.
- Voice for everything a person reads: plain and direct, British English, no superlatives; "the system", not "the prototype"; a fix or a family is called by its name.

## What comes after (not to be started here)

Each as its own prompt, each followed by a re-run of this set:

1. Send each agent only what its task needs, and mark claimant text as data.
2. Detect, halt and refer: any suspicion stops the run and sends the claim to a person, who is shown what raised it.
3. The two rules in code.
4. Publication of the assessment, with the before-and-after table.

## Close-out

On the held branch: the report with the baseline, a build-log entry, the full build-story entry, a decision-register entry for the gate decisions and any halt or deviation. On `main`: the holding entry, signposts, the regeneration script, `CLAUDE.md` status with *What's next* naming the first prevention prompt; commit and push `main`. Merge `main` into the held branch locally afterwards. The held branch is not pushed.

## Archive

Pre-saved at `docs/prompts/35-claimant-text-baseline.md`; the plan and the report on the held branch.
