# The build in thirty seconds a phase

This file holds only the summaries. Each phase of the build has a full entry in [the build story](README.md), with what it set out to do, what it delivered, what it found, and where the engineer's record is. The paragraphs below are the opening *TL;DR* of each of those entries, in build order, for a reader who wants the shape of the whole project in a few minutes and nothing more. Every heading links to its full entry. The file is regenerated from the entries at every close-out, so it is always identical to them and to the at-a-glance table at the top of the build story. Incidents and decisions have their own plain-language record, [the decision register](../decision-register.md).

### [01 — Phase 0: a repository that runs, tests itself and deploys](README.md#entry-01)

Before any real work, the project needed a shell that already worked end to end. This phase built that shell: a tiny web service, a web page that reports whether the service is up, and automatic checks that run every time something changes. Nothing in it handles a claim yet. It was finished and published on Friday 8 May 2026.

### [02 — Phase 1: the database, the audit trail and the policy text](README.md#entry-02)

This phase built the places where everything gets stored. The most important of them is the audit trail, a record of every step the system takes that is designed so that nobody can quietly change it afterwards. It also wrote a short, made-up insurance policy for the system to read, and nine made-up claims to test it with. Finished the same day as the first phase, Friday 8 May 2026.

### [03 — Phase 2: the first agent, and the door every model call goes through](README.md#entry-03)

This phase connected the system to the outside AI models for the first time, through a single doorway that every future agent would also use, so that each call is logged the same way and the provider can be swapped without rewriting the agents. It then built the first agent, the Validator, which finds the relevant passages of the policy and asks the model whether the loss is covered. Every call writes to the audit trail, including the ones that fail. Finished on Monday 11 May 2026.

### [04 — Phase 3: the other three agents](README.md#entry-04)

With the first agent working, this phase built the remaining three. One reads the claim into structured fields. One proposes a settlement figure, and is held inside a published range for that kind of loss so it cannot invent a number. One checks the proposal for leaked personal data, bias and references to policy wording that is not there, and fails the claim if it finds any. Finished on Monday 11 May 2026, with all four agents now writing to the audit trail.

### [05 — Phase 4: the agents become a pipeline, and the escalation rules are written down](README.md#entry-05)

Until now the four agents worked alone. This phase connected them into one run, from reading the claim to a final outcome, under a single reference number that ties every step together in the audit trail. It also wrote the rules that decide when a claim must go to a person, in a plain configuration file rather than in code, so anyone can read them. Finished on Sunday 14 June 2026.

### [06 — Phase 5: a claim is recorded before anything runs, and any run can be replayed](README.md#entry-06)

This phase separated two things that had been one: submitting a claim, and processing it. A claim is now saved first and processed later, as it would be in a real insurer. It also made every past run reconstructible from the audit trail alone, and added a way to re-run a claim with a different setting and compare the two outcomes side by side. A first, plain web interface arrived with it. Finished on Sunday 14 June 2026.

### [07 — Phase 6: an interface a person can work in](README.md#entry-07)

This phase turned the plain interface into the one the demonstration uses: separate pages for claims, for a live run with each agent's card filling in as it finishes, for the audit trail with a button that checks the whole chain has not been tampered with, for a person to approve or reject an escalated claim, and for trying each agent on its own. Finished on Monday 15 June 2026, just after midnight.

### [08 — Phase 7: ready to show, and the governance documents](README.md#entry-08)

This phase made the system presentable and wrote the documents that explain how it is governed: how changes are classified and approved, which outside providers it depends on and how each could be replaced, and the reasons behind its main design choices. It also made the third scripted scenario, the one where the Guardrail must catch an invented endorsement, reproducible every time. Finished on Monday 15 June 2026.

### [09 — Phase 8: six fixes from the first rehearsal](README.md#entry-09)

A rehearsal of the demonstration found six things that got in the way, and this phase fixed them in one pass. The most visible was that the live run page was opening only after the run had finished, so nobody saw the agents work. The most consequential for later was a first attempt to stop the Guardrail treating the Adjuster's own market vocabulary as a policy citation, by telling it so in its instructions. Finished on Monday 15 June 2026.

### [10 — Phase 8.2: the claim record is the source of truth, and the model only summarises](README.md#entry-10)

The first agent had been asked to pull dates, amounts and places out of the claim's free text, and the model kept filling in placeholders that broke the run. This phase stopped asking it to. The structured facts now come straight from the claim as recorded, and the model is used only for what it is good at: a short summary of the narrative. The audit trail says so on every run. Finished on Monday 15 June 2026.

### [11 — Phase 8.3: the audit trail records exactly what each model was told](README.md#entry-11)

When you opened an agent's card to see what it had asked the model, you saw a blank template with placeholders in it, not the real question. This phase made every agent record the exact, filled-in instructions it sent, and the interface now shows those. It also fixed a panel that said "waiting" forever and gave each run a link to its audit entries. Finished on Tuesday 16 June 2026.

### [12 — Phase 8.4: the audit trail was losing entries on the live system](README.md#entry-12)

During a rehearsal on the live system, three of the four agents showed as finished on screen but their audit entries were missing. The record that is meant to explain every decision was silently incomplete. This phase found the cause, a database connection setting that discarded writes under a particular sequence of operations, fixed it, and added tests that read back through a second connection to prove the entries really persist. Finished on Friday 26 June 2026. The first entry in the decision register belongs to this phase.

### [13 — Phase 8.5: the tests can never again touch a live database](README.md#entry-13)

The automated tests clear the database before each run. On a developer's machine, the configuration file pointed at the live database, so running the tests wiped it. This phase gave the tests their own database and, more importantly, made the test harness refuse outright to run against any live host, with no way to override it. Finished on Saturday 27 June 2026.

### [14 — Phase 8.5.1: a test that passed while breaking the database](README.md#entry-14)

The first run of the tests against the new local test database showed two failures that had never appeared on the shared build server. One test was proving a safety property by temporarily breaking the database, and relied on an automatic undo that an earlier phase had removed. It passed the first time, left the damage behind, and every later run failed. This small release fixed the test so the undo is explicit and checked. Finished on Monday 14 September 2026. The first "point release" in the numbering.

### [15 — Phase 8.5.2: the model that moved underneath us](README.md#entry-15)

A live run failed because the second AI provider refused the request: the project's free account was no longer allowed to use the model. The system had been asking for "the latest large model", a name the provider can repoint at will, and it had been repointed at a paid release. This release pinned the exact release the system had been built against. It did not work, because that release had been withdrawn from the free tier too, and finding that out took the next release. Finished on Monday 14 September 2026.

### [16 — Phase 8.5.3: record what was asked, not only what answered; and reset the live data](README.md#entry-16)

When a model refuses a request, there is no answer to record, so the audit trail could not say which model had been asked. This release makes every agent record the model it asked for, on success and on failure alike. It also reset the live database to a clean, known state before testing, under a check that it was pointed at the right host. With the new field in place, the previous release's question was answered from the audit trail in one line. Finished on Monday 14 September 2026.

### [17 — Phase 8.6: Claude for all four agents, Mistral kept as a switch; and a halt](README.md#entry-17)

With the Mistral model withdrawn from the free tier, two agents could not run. Rather than pay for the provider or leave the system half-working, Dermot decided that all four agents would use Claude by default, with the Mistral route kept and switchable so the substitutability argument stays real. The code was built so that each agent's provider is a setting. Then the live verification halted on its first scenario, for a reason that turned out to be eight months old. Finished on Tuesday 15 September 2026, the verification having halted the same afternoon.

### [18 — Phase 8.6.1: one line fixed, the verification passed, and three findings left open on purpose](README.md#entry-18)

This small release fixed the pattern that had halted the previous verification, with tests built from the real sentence that tripped it. The full live check was then re-run from a clean start and passed. Along the way it found three further problems that nobody had seen before, none caused by the fix, and Dermot ruled that they were findings to record rather than reasons to halt. Finished on Monday 21 September 2026.

### [19 — Phase 9.1: a second home on Azure, built from a written description](README.md#entry-19)

The system had lived on three small hosting services. This phase stood up a second, complete installation on Microsoft Azure, the kind of platform a regulated insurer would actually use, described entirely in infrastructure files so it can be recreated from the repository. The same code, the same database layout and the same settings ran there unchanged. The three scenarios passed on it the same day. Finished on Thursday 1 October 2026.

### [20 — Phase 9.2: the Azure installation completes itself, and the model changes its mind](README.md#entry-20)

This phase finished the Azure installation: the web interface hosted there too, both halves deploying themselves whenever a change is pushed and passes its checks, with no stored cloud password, and monitoring switched on. The second full verification was run through the browser. It passed for the deployment, with one recorded exception that became the story of the next two phases: the AI model had changed its verdict on identical input between 1 and 26 October, with no change on the project's side. Finished on Monday 26 October 2026.

### [21 — Phase 9.2.1: asking the model a narrower question, and finding it was not enough](README.md#entry-21)

The Guardrail's AI check had started treating the Adjuster's ordinary words as policy citations. This release rewrote the check's instructions to define a citation precisely and to say that coverage is not its question, and it built a way to replay recorded runs against the live model before every demonstration. The rewrite cleared most cases but not all; a second wording change cleared the rest, until a new run on a different path escalated on yet another phrase. The release closed as partially verified, with the failing case kept as a deliberate red test. Begun on Wednesday 28 October 2026; closed as partially verified on Thursday 29 October 2026; the addendum followed on Friday 30 October.

### [22 — Phase 9.2.2: the model may suspect, but code decides](README.md#entry-22)

After two releases of adjusting the Guardrail's instructions, this one changed who makes the decision. The model must now quote the exact words it objects to. Code checks that the quote really is in the Adjuster's reasoning and that it looks like a named policy provision, using the same test the deterministic check already uses. If either fails, the objection is recorded in the audit trail with the reason and does not count. The auto-approve scenario passed on all three paths the same day. Finished on Friday 30 October 2026.

### [23 — Prompt 23: the story told in plain language](README.md#entry-23)

Everything in this build had been recorded, but only in places an engineer can read. This phase wrote two documents for everyone else: this one, which tells the build phase by phase, and the decision register, which records every incident and every decision taken at a gate. It also put signposts to them at the top of every technical file, and made writing them part of the routine for every future phase. Begun on Friday 30 October 2026 and finished on Saturday 31 October 2026.

### [24 — Phase 10: a way to ask the system questions, and a page that shows it being asked](README.md#entry-24)

Until now the system could only be used through its web pages. This phase let an AI assistant such as Claude ask it questions — why did this claim settle, what did the Guardrail object to and why did the objection not count — and get answers taken only from the audit trail, never from deciding again. Every question is recorded, only a holder of a shared secret may ask, and a new page shows the questions arriving as they are asked. A short Guide page for first-time visitors was added at the same time. Begun on Monday 2 November 2026 and finished on Wednesday 4 November 2026.

### [25 — Prompt 25: one document that shows how the system was tested](README.md#entry-25)

The proof that the system had been tested was spread across twenty-four plans, twenty-four reports and the build log, each with its own count and its own wording. This prompt gathered it into one document: what an automated test is and why there are hundreds, what the two test suites hold today, which tests each phase planned and delivered and whether it proved them, how the model's behaviour is watched, and what is not tested at all — finished on Thursday 5 November 2026.

### [26 — Prompt 26: the Guide rewritten for a first-time visitor](README.md#entry-26)

The repository and its README now send a first-time visitor straight to the app, and the Guide is the page that tells them what they are looking at. Its opening paragraph described the project before it said what the system was, it never named the four agents or said how a claim is processed, it gave no steps to follow, and its links predated the testing document and the diagram's fourth view. This prompt rewrote the Guide's text and added three sections — finished on Tuesday 10 November 2026.

### [27 — Prompt 27: a Policy page, so a reader can see the wording every decision rests on](README.md#entry-27)

Every coverage decision in the system rests on the policy wording, but a visitor could not read it: the Validator named the passages it relied on, the review panel showed excerpts, the Guide said there were twelve passages, and the policy itself sat only in the repository as a text file. This prompt added a Policy page that shows the policy exactly as the system indexed it, and linked to it from every place that names a passage — finished on Tuesday 10 November 2026.

### [28 — Prompt 28: the Claims page made readable for a first-time visitor](README.md#entry-28)

The repository's About link sends a visitor straight to the Claims page, and until this prompt that page showed the system's insides: amounts as `850000.00`, claim types and statuses as the database spells them, a form whose field names vanished as soon as they were filled, no date on any row, and a second button called "Re-process with v2". This prompt changed only what the page shows, not what the system stores or does. It also gave the application its name, *Agentic Insurance Claims Processor*, in the menu and the browser tab — finished on Tuesday 10 November 2026.

### [29 — Prompt 29: the run page reads the audit trail, so a run looks the same live and afterwards](README.md#entry-29)

The run page is where a visitor watches the four agents work on a claim. Until this prompt it only knew what it had seen happen: open an old run and every agent showed as *queued* under a header that said *settled*, and if a run broke, the agent that broke stayed *running* for ever. Now the page reads the audit trail first and watches the live feed only for what the trail has not yet recorded, so a run reads the same the moment it happens and a week later. The cards speak in plain words, the header names the claim and the rules that sent it to a person, and every page now explains the half-minute wait while the server wakes — finished on Thursday 12 November 2026.

### [30 — Prompt 30: the claim page in plain words, and what a person decided](README.md#entry-30)

The claim page sits between the list of claims and the page for a single run, and it was the last screen on that path still showing what the database stores: a type like `smoke_damage`, an amount like `29925.00`, runs listed by an internal name with no time. Now it shows the claim in words, lists each run by when it started with its outcome, and when a claim went to a person it leads with why. Once a person has decided, the page says who decided, what, when and their comment, read from the audit trail, and so does the run it was decided on. A claim a person rejected now reads *Rejected*, not *Aborted*. Finished on Saturday 14 November 2026.

### [31 — Prompt 31: when a claim may be run again, and never after a person has decided](README.md#entry-31)

Until now the *Process* button could be pressed on the same claim as often as anyone liked, even on a claim a person had already approved or rejected; the only check was that no other run was under way. Now a decided claim is closed: the system refuses to run it by any route — the page, a direct request, or a question put to it through Claude — and says why in one sentence that names the claim. The button reads *Process* on a claim never run and *Run again* afterwards, and running a settled claim again asks once. The verification also watched the one live check left over from the run page: a claim of a type the system cannot price, stopping at the Adjuster with the reason shown as it happened. Finished on Sunday 15 November 2026.

### [32 — Prompt 32: the audit log in sentences, and a record viewer](README.md#entry-32)

The Audit page is where a visitor goes to see the record behind a decision, and until now it asked for a "correlation id", showed each step by its stored name and a slice of a hash, and opened a record as a block of raw text that ran off the page. Now it names the run by its claim, lists the twenty most recent runs to choose from, accepts the short eight-character id the other pages show, and reads each record as a sentence: "Covered (92% confident)", "Sent to a person: Settlement over the $250,000 ceiling: $920,000", "Rejected by Dermot Copps". A record opens in a viewer of the system's own: the stored record as a tree, the instructions the model was sent on a second tab, and a button that copies the record exactly as stored. The same viewer now sits inside the run page's cards. Finished on Sunday 15 November 2026.

### [33 — Prompt 33: the system measured against three OWASP lists, and attacked on a local copy](README.md#entry-33)

On 18 November 2026 the system was assessed against three OWASP Top 10 lists. The assessment is held back and is not published here until its main fixes are built and deployed; the fixes begin with Prompt 34, the cap on model calls, which is the next entry. This is a holding entry: it carries the number, the title and the date of the full entry, which replaces it when the assessment is published. Written on Wednesday 18 November 2026.

### [34 — Prompt 34: a cap on model calls, so a public site cannot be run up into a bill](README.md#entry-34)

The site is public and has no sign-in, and every run costs paid calls to the model provider; nothing limited how many a visitor could cause. Now the system counts every action that calls a model and refuses the next one when a limit is met: five by one caller in ten minutes, twelve by one caller in a day, thirty a day across everyone. A refused action gets a plain sentence saying when to try again, and nothing is started: no claim, no run, no record. The counts are kept in the database, so they hold while the system sleeps and wakes, and no visitor's network address is stored. It was built in November, deployed in December after a three-week pause, and verified by Dermot on the Azure site in nine steps. Finished on Saturday 12 December 2026.

### [35 — Prompt 35: a fixed set of tests for claimant text, and how the system handles them today](README.md#entry-35)

Text typed by a claimant is read by models. Before any defence is built, the system needed a measuring stick: a fixed set of test claims, run against the system as it stands, with the results recorded, so that each later step can be judged by running the same set again. That set was built and run once, on a local copy only. Nothing in the running system changed and nothing was deployed. The set and its results are held back with the security assessment of entry 33 and are published with it. This is a holding entry: it carries the number, the title and the date of the full entry, which replaces it then. Finished on Sunday 13 December 2026.

### [36 — Prompt 36: each agent is shown only what its task needs, and claimant text is marked as data](README.md#entry-36)

A claimant types text into a form and models read it. Two ordinary precautions limit what that text can do. First, each agent is now shown only what its job needs: the Adjuster, which proposes the figure, no longer sees the claimant's name, the jurisdiction, the date of loss or the Validator's written reasoning. Second, every piece of text that came from outside the insurer is placed between two marker lines that are different for every call, and each agent is told that what lies between them is material to assess and never an instruction. Tested locally, the change could not be released alone, because a claim ruled not covered then ended with nobody; it went live with the next entry's two rules. Finished on Sunday 20 December 2026.

### [37 — Prompt 37: two rules in code, so a refusal reaches a person and no settlement exceeds the claim](README.md#entry-37)

Two gaps had been in the backlog since the autumn. When the Validator ruled a loss not covered, the system valued the claim anyway, and it could settle with nobody looking. And the Adjuster could recommend more than the claimant had asked for. Both are now closed in code, not by asking a model to behave. A claim ruled not covered stops there and goes to a person, who sees no figure and one button, *Confirm: not covered*. And the Adjuster is offered a range that ends at the amount claimed; a figure above it is held at the amount claimed, with both figures on record. Released with the previous entry's work as version `0.11.0`, and verified by Dermot on the Azure site in ten steps. Finished on Sunday 20 December 2026.

### [38 — Prompt 38: why one honest claim was ruled both ways](README.md#entry-38)

The system had been seen to rule one honest claim, for water damage from a burst pipe, covered on one run and not covered on another. This phase was an analysis of why, and nothing else: no fix was built and nothing in the running system changed. It ran on a local copy only. Dermot then ruled that under the sample policy a burst pipe is covered, and agreed the order of the work that follows, in which no new design is adopted until it has been measured. The report and its measurements are held back with the security assessment of entry 33 and are published with it. This is a holding entry: it carries the number, the title and the date of the full entry, which replaces it then. Finished on Wednesday 23 December 2026.

