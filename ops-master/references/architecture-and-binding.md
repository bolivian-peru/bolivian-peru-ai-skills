Owns: layers, tiers, the T0 prefilter order, lanes, modes and harness, binding rules, preflight, rule precedence, tenancy, migration stages, release truth, the status of every mechanism.
Load when: running preflight, routing an item, choosing a mode, or checking whether a mechanism is built.
Does not own: ceilings (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Ceilings").
Status: wrapper, typed verbs and launcher order are PROVEN in one binding; lanes, the ordered prefilter and the preflight table are PROPOSED.

## 1. Layers and what counts as a control

The model's only route to production [PROVEN in one binding] runs in this order: the model; the wrapper, which validates arguments and passes body files; the forced-command dispatcher with typed verbs and masked output; deterministic checkers.

The permission file denies shell network tools, deploy, push and key reads. Every layer below the model fails closed: an unreadable pause, list, counter or gate means blocked.

A control counts only if the wrapper, the dispatcher or a checker enforces it. A prompt-only rule is a known gap: the binding lists it, and it holds its row at the lowest level.

A missing capability becomes a packet with five parts: need, reason, evidence, proposed verb with arguments, guard. Never a workaround.

Executor capability is evidenced on six separate dimensions: discovered, configured, read verified, write supported, deployed, connected. "Enabled" does not prove a job ran; read each job's last result.

Verify: every prompt-only rule has a Known gaps row.

## 2. Tiers

| Tier | Is | May |
|---|---|---|
| T0 | Code | Block and hold, first. |
| T1 | Optional screen | Only lower authority. |
| T2 | Large model | Write plan and lines; never approve or skip a checker. |
| T3 | Human | Approve, decide money, reconcile chat sends. |

The T1 screen is [OPTIONAL-UNVERIFIED] and off by default.

1. It sits after the prefilter and before any context fetch.
2. It asks one yes or no question on the bare inbound text: is the sender waiting for a reply from us.
3. Clear yes continues; clear no is record-only with a CRM note; the unsure band goes to a human.
4. Thresholds are binding values, fitted on the brand's own labelled traffic.
5. It only lowers authority, fails closed and is not an injection defence.

Enabling it needs recorded data terms, owner authorization, a pinned model id and an owner yes after a log-only run.

Hold if missing: thresholds `unset`, the screen stays off.

## 3. T0 prefilter order

Code decides first, in this order, stops at the first hit and records a named reason. A blocked conversation is not packed. The checks are [PROVEN] inside verbs; one ordered prefilter is [PROPOSED].

| # | Check | Result on hit |
|---|---|---|
| 1 | Kill switch, loop pause | Stop the run. Exit 4. |
| 2 | Suppression and no-contact, after the opt-out stem pass | Record-only. Unreadable list: blocked. A suppressed sender who writes in also gets a handoff, with no pack. |
| 3 | Automated message | Record-only. Never counted as a reply. |
| 4 | Channel window, where the transport has one | Outside: record-only or owner-ask. |
| 5 | Counterpart has written | Never wrote first: no reply lane. |
| 6 | Group flag | Ceiling L1. Drafts only. |
| 7 | Identity rank | `probable`: L0, no account data, no draft. `suggestion`: human only. |
| 8 | Credential-line flag | Redact, flag, signal. The line never enters the pack. |

Verify: the named reason on the item's receipt line.

## 4. Lanes

| Lane | Enter when | Output | Status |
|---|---|---|---|
| record-only | Nobody waits for a reply, identity is probable, the sender is suppressed, or the message is automated | CRM note, optional signal. No draft. | PROPOSED as a routing result |
| reply | A person waits, identity is exact, class and level allow a draft | Plan through the per-item loop | PROPOSED as a routing result |
| owner-ask | Owner-gated topic, consequential decision outside authority, unvetted partner | One owner ask, no reply line that answers the topic | PROPOSED as a routing result |
| human-handoff | A handoff trigger fired, or the inbound fits no class | Handoff packet | PROPOSED as a routing result |
| ops-action | A loop delta | Card or packet. Never an improvised fix. | PROPOSED as a routing result |
| proactive | A sales loop names an existing customer as a candidate | Roster item under a campaign authorization. A roster may hold one item; there is no send outside a roster. | PROPOSED |
| outreach | A campaign authorization names a company that never wrote to us | Dossier, QA'd draft, roster item for approval. Mail only. Attended sessions only. | PROPOSED |

Handoff triggers, one list: request for a person; repeated question or loop; negative sentiment; bug report; security topic; legal topic; cancellation; unverifiable claim; unsure-band screen answer; open UNVERIFIED send on the thread; a suppressed sender who writes in; an inbound that fits no class. An unvetted partner goes to owner-ask, not to human-handoff.

The level, not the lane, sets what a reply item does.

## 5. Modes and harness

| Mode | Works on | Limit |
|---|---|---|
| `event` | One conversation | |
| `attention` | Only the new keys of the delta | |
| `cycle` | The owed queue by the work order | UNVERIFIED items first |
| `ops` | One named loop | One alert at most |
| `digest` | Stand-up and owner brief | Nothing sent to customers |

Launcher order [PROVEN in one binding]. Each failed check ends the tick quietly.

1. Workstation pause.
2. Usage backoff.
3. Single-flight lock.
4. Server guard.
5. Mode by priority.
6. Daily run cap.
7. Pinned read-only clone.
8. Run. The run still repeats the guard read.

Stop and write the receipt when: the budget cannot cover one full item plus the receipt; a pause is seen; a needed verb hits its cap; a breaker is open for the channel in work; a usage-limit signal appears; a change to a protected control was denied (report it).

Heartbeat: a write of the real result, once, last, never a liveness probe. Skip it when the run stopped on a pause.

Unattended runs work replies and loops. Attended sessions take outreach, first contact, decision cards, owner-topic replies, partner groups and releases.

Plans are unique per run, bound to run id and read id. If two hosts can run the loop, one heartbeat file decides which is active.

## 6. Binding rules

1. One worker loads exactly one binding. Nothing is borrowed from another.
2. Every binding has the same twenty headings in the same order; each key gets a value or `unset`. What a missing or unset key does: see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), section "Hold-if-missing summary".
3. Every contract operation maps to a project verb or `none (packet)`. Code wins over that table.
4. A binding may lower a ceiling and tighten lint values, never raise a core ceiling or drop a required rule group.
5. It names live sources, verbs and locations, never copied prices or secret values.
6. It is written as built and dated. Each gap names what it blocks and its closing condition.

## 7. Preflight

Preflight runs the conformance checklist of the template and writes one table to the receipt and the board. [PROPOSED as a table]

| State | Means |
|---|---|
| `live` | Session observed in this cycle, grade `observed`. Sends at the granted level. |
| `draft-only` | Reads and stored drafts. No send in this run. |
| `hold` | No send, with the reason recorded. Drafts continue only where the hold-if-missing row says so. |

1. A channel is `live` only when `channel-status` observes a session in this run, never from a log, a heartbeat or an old receipt.
2. "The login works", from anyone, is grade `reported`.
3. Unknown is `hold`. No status operation, no session or a lock: `hold`, exit 6.
4. `draft-only` describes the channel in this run. A level describes the grant.

Verify: `channel-status` output from this run, with its time.

## 8. Rule precedence

Above every rank: when two applicable rules differ, the stricter one wins and the difference is reported. Then, in order: checks enforced in code; the core Never list and ceilings; the policy register (it may narrow anything, and may widen only below a core ceiling and only by the owner naming the entry it supersedes); binding values; the project's policy files and channel briefs. When goals conflict: safety gates enforced in code, then verified paid outcomes, then latency and cost. A binding lists its own ordered sources under heading 11; any missing key there fails preflight.

## 9. Tenancy

A new brand is a new binding with its own worker, state, keys, quotas, board, control plane, audit log, policy register and graduation evidence. Only code is shared. Nothing crosses tenants, and a pack never mixes two. A tenant id on every row is [PROPOSED].

## 10. Migration stages

Stage 0 is [PROVEN]; stages 1 to 5 are [PROPOSED]. Start at Stage 1. Every stage rolls back by a pause, with no deploy.

| Stage | Change | Exit evidence | Rollback |
|---|---|---|---|
| 0 | Timer launchers | Status snapshot with proof grades; outcome baseline | Loop pause |
| 1 | Close the blocking gaps; add the outcome record | Each gap closed with a passing regression task; cutovers dated | Revert the fix |
| 2 | Event ingress, durable queue, one worker per conversation | Duplicates counted; replay passes with the gateway disabled | Pause the ingress |
| 3 | T1 screen, log-only first | Thresholds stored with fit date and sample size; a human reviewed the false no-reply rate | Screen off |
| 4 | First class to L3 on private chats, on an owner yes | Graduation record; sampled review; zero-tolerance counters at 0 | Empty the autosend list |
| 5 | Always-on host | Heartbeat watched by something other than the worker; restart test | Workstation launcher |

Stage 1 entry: gaps table complete, autosend list empty. Its gap classes, closed first: body-screen parity across channels; suppression stops the read; the model never runs approve; bounded backoff; caps counted per message and reserved at claim; whole-body read-back; a verbs-only reader; approver configured and tested; an outcome record per sent reply.

Cutovers [PROPOSED]: 1a the regression suite (all trials pass over three trials); 1b lint parity (shipped lint and the binding's checker agree on every task); 1c the tick prompt (one attended clean run per mode). Until they are dated, the binding's own checker and prompts stay authoritative. No regression suite, no cutover and no promotion to L3.

## 11. Release truth

Read the live release marker before changing or describing a surface. Pushed source is not a release. Say "deployed" only after reading the marker at the source.

## 12. Status of every mechanism

Nothing PROPOSED is presented as running. A mechanism seen in one binding is still a gap in every binding that has not built it.

- **PROVEN** (seen running in at least one binding, or tagged proven by its source): typed verbs behind a wrapper with masked output; launcher order, single-flight lock, run budget and run caps; usage backoff (one binding); context pack, read record with freshness refusal, credential redaction; plan version 1 with checks P1 to P17 and voice lint V1 to V6 (chat); mail body screen; hash-bound, time-boxed, single-use approval; wrote-first gate; suppression at read and at dispatch; idempotency key persisted first; read-back at the source; UNVERIFIED as terminal; the side-effect state machine; board post with a client message id and read-back; public-post wrapper (one binding); kill switch, pauses, send pause, approval window, daily caps; policy register and named pauses; guarded runner; audit line per write; levels L1 and L2; the autosend-list gate (list never populated); the unattended reply pattern with a second independent review and a deterministic check (one binding); the mail dispatcher with send-time rechecks (one binding); the fact source with conditions checked against every amount (chat tooling of one binding); promise dispositions and the merged owed queue (chat); identity rank chain (one binding); CRM note on every touch and keyed signal cards; decision cards and the three-ask limit; reviewed batches with roster-hash approval, per-item preflight and provider reconciliation; trust tiers and verification recipes; proactive renewal, win-back and upsell mail (one binding); stock offer sheet and health snapshot deltas; partner link crawl and their-side-first exchange (one binding); outreach mechanics as a pilot with no paid outcome yet; binding headings 1 to 14.
- **DOCUMENTED** (written or coded, not observed running): gates re-run at claim; backend money caps with owner alerts; the promotion rule; the human-wrote window (a code guard with the window unset in one toolset, prompt-only elsewhere); receivables and supply-onboarding loops; stream index, board `export` and `health` commands, `Promise:` lines and health findings; negotiation doctrine, exchange ladder and research profile; the pinned-commit runner.
- **PROPOSED** (designed and not built, or synthesized in this skill): L3 by graduation; the gate table order, identity gate, reserve-at-claim caps and quota gate; plan version 2 and rules P18, P19, B12, B13, C1, C2; the shipped lint and tick prompt before their cutovers; the ticket body screen; whole-body read-back on every channel; ordered reconciliation and the deliberate follow-up path; breakers as coded switches; class hold and evidence reset; L0 as a coded ceiling; reader and actor split; the owner-message stop; a send-time allow-list for every claim; a cross-channel promise ledger; lane claims and leases; outcome record, attribution job and metric registry; the eval suite and its runner; event ingress; lanes as a routing result, the proactive and outreach lanes among them; the outreach gate OG0 to OG7; deviation rows; binding headings 15 to 20 and the preflight table; grade and fit; the niche selection method; the abandoned-checkout loop; the X and Discord channels.
- **OPTIONAL-UNVERIFIED** (off by default): the T1 screen; a bot transport on chat; vendor thresholds as defaults; AI-disclosure handling pending legal review.

## Open points

- A suppressed sender is record-only in one source and a handoff trigger in another. Section 3, row 2 gives one rule: no pack, no reply, one handoff.
