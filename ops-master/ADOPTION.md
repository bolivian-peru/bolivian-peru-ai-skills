# ops-master

## 1. What this is

One portable skill for running a company's sales, CRM, support replies, partner program, niche B2B outreach and operations board with AI agents. It is an operating manual and a contract, not a program. Your project supplies the workers, the verbs and the stores. One binding file tells the skill where they are. It is built in five layers, bottom up:

1. Authority: who may decide what, on one ladder from L0 to L3 with fixed ceilings.
2. Control plane: kill switch, pauses, caps, breakers and an audit log, in place before any loop acts.
3. Guarded send: one path for every message, from the typed plan to the read-back.
4. Evidence: a proof grade on every claim. Success is a verified paid outcome.
5. Record: one operations board for work and decisions, one CRM for people and conversations.

## 2. What it replaces

| Was | Now |
|---|---|
| A reply autopilot with a harness contract: chat, mail, tickets, ops loops | Merged. Its loop, lint ids, exit codes and binding headings are kept. See [SKILL.md](SKILL.md), [guarded-send](references/guarded-send.md), [architecture-and-binding](references/architecture-and-binding.md). |
| An operations board skill | Merged. See [board-of-record](references/board-of-record.md), [control-plane-and-authority](references/control-plane-and-authority.md), [sales-loops](references/sales-loops.md). |
| A niche pitch and outreach engine | Merged as the outreach lane. Its grant of automatic sending is dropped. See [niche-b2b-outreach](references/niche-b2b-outreach.md). |
| One brand's operating practice: reply standard, negotiation, partner exchange, field lessons | Merged with the brand facts removed. See [reply-standard](references/reply-standard.md), [negotiation-doctrine](references/negotiation-doctrine.md), [partner-program](references/partner-program.md), [evals-graduation-failures](references/evals-graduation-failures.md). |

Dropped on purpose: automatic cold sending, person-level lead monitoring, public pitch pages, cold messages on chat or on public platforms, and vendor benchmark figures.

Do not keep the older skills installed beside this one. Two definitions of the same control are a defect: an agent can follow the looser one and still say it followed a rule.

## 3. What it does not do

- It grants no authority. Authority is what your authority matrix, your policy register and your autosend list say.
- It holds no credential and asks for none.
- It starts no worker, deploys nothing and schedules nothing. A skill is not a runtime.
- It runs no proactive or outreach campaign without a campaign authorization that you recorded.
- It contains no brand facts and no binding. No price, offer, address or name ships with it.
- It does not make X or Discord work. Both are proposed designs that start on hold.

## 4. Install

1. Copy the `ops-master` directory into your project's skills folder.
2. Remove the older skills it replaces from that project.
3. Read [SKILL.md](SKILL.md). It is the only file loaded on every run; the references load on demand through its reference map.
4. Write one binding from [bindings/TEMPLATE.md](bindings/TEMPLATE.md), as built. [bindings/README.md](bindings/README.md) gives the steps.
5. Record your consent to automation per channel in the binding. A channel without it stays at L0.
6. Review headings 6 (authority matrix), 12 (known gaps) and 14 (owner decisions) yourself. They are yours to decide.
7. Have a session run the conformance checklist at the end of the template, and fix what fails.
8. Do not start a worker or a campaign as part of the install. Every channel stays where it was.
9. The four files in `scripts/` need no install. None is run by hand in an unattended run. See [scripts/README.md](scripts/README.md).

## 5. Proven and proposed

Runs today in at least one project:

- typed verbs behind a wrapper; kill switch, pauses, caps and an audit line per write;
- the context pack, the read record, the typed plan and its checks on chat;
- hash-bound approval, read-back at the source, the UNVERIFIED state;
- levels L1 and L2; board posts with read-back; decision cards; reviewed batches;
- proactive renewal, win-back and upsell mail; the partner link crawl; outreach mechanics as a pilot with no paid outcome yet.

Written or coded, not observed running:

- dispatch gates re-run at claim; the human-wrote window; the promotion rule;
- the receivables and supply-onboarding loops; the board `export` and `health` commands;
- the negotiation doctrine and exchange ladder as a whole.

Designed only:

- automatic sending by graduation; the gate order; plan version 2; coded breakers;
- the outcome record and attribution; the eval suite; lanes; deviation rows;
- binding headings 15 to 20; X and Discord.

Three facts, stated plainly:

- L3 has never been exercised. No graduation record exists. Automatic replies seen in the field run under an owner order and are recorded as deviation rows.
- The headline outcome metric has no data path yet. Until the outcome record and attribution exist it is reported as `unknown`.
- X and Discord have never run.

The full list is in [architecture-and-binding](references/architecture-and-binding.md), section "Status of every mechanism".

## 6. First week

Day 0. Every channel at L0 or L1. Kill switch, pauses, audit log and policy register in place and read. Autosend list empty. Nothing is sent without a person.

Days 1 to 2. Write the binding as built. Fill the status snapshot with proof grades. List the known gaps and the deviation rows.

Days 3 to 7:

1. Close the blocking gap classes first: body-screen parity across channels; suppression stops the read; the model never runs approve; bounded backoff; caps counted per message and reserved at claim; whole-body read-back; a verbs-only reader; an approver configured and tested; an outcome record per sent reply.
2. Run the forward tests with no external writes.
3. Start the daily owner brief.
4. Keep everything at L1.
5. Each morning read the selftest, heartbeat ages, UNVERIFIED sends, overdue promises, unqueued inbound and the zero-tolerance counters.

After week 1. Promote on evidence, one category per review, never two. The floor is at least 50 drafts over at least 5 days with at least 90 percent sent unedited, every known gap for the channel closed, and your recorded yes. Cold outreach, bulk sends and owner-only actions never graduate. Outreach comes after replies are steady. X and Discord come last.

## 7. Changing the skill

- An incident yields a catalogue row, a code control and a regression task, in one change.
- A change to the model, a prompt, a checker, the lint profile or the facts schema resets graduation evidence for the classes it touches.
- A rule with no failure behind it is a candidate for deletion.
- Only the owner changes a core ceiling, by a dated edit of this skill. A binding never does.
- A status label changes only on evidence. A mechanism becomes PROVEN when a status read shows it acting or refusing in your project.
- The four copied scripts stay as they are. Where a script and this skill differ, the stricter rule wins and the difference is reported.
