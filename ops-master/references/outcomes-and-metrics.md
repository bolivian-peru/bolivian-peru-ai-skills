Owns: evidence and proof grades, trust tiers, verification recipes, the one outcome definition, result chains, the outcome record, attribution, the metric registry M1 to M28, zero-tolerance counters M5a to M5j, the feedback loop and lost reasons, anti-gaming rules.
Load when: grading a claim, reporting a number, closing a result, writing an outcome, defining or reading a metric, preparing the owner brief or the weekly review.
Does not own: demotion (see [references/evals-graduation-failures.md](evals-graduation-failures.md), section "Demotion"); breaker thresholds (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Breakers and halts"); the weekly review (see [references/ops-loops-and-cadence.md](ops-loops-and-cadence.md), section "Weekly review").
Status: PROVEN: trust tiers, verification recipes, the snapshot. DOCUMENTED: result chains, the silent no-op audit. PROPOSED: the outcome record, the attribution job, the metric registry, zero-tolerance reporting. The headline outcome metric has no data path yet.

## 1. Evidence and proof grades

Every claim in a receipt, note, card or brief carries a proof grade, a source and an observed-at time.

| Grade | Meaning |
|---|---|
| `observed` | read back at the source in this run |
| `derived` | computed from observed values, with the computation named |
| `reported` | said by someone or something else: an agent, a counterparty, a document |
| `proposed` | quoted, planned or drafted, not accepted or done |
| `unknown` | not read, unreadable, stale or malformed |

Trust tiers, highest first [PROVEN]:

1. Direct read of the source or the serving artifact.
2. Provider receipt.
3. Reconciled ledger.
4. Executor report.
5. Board or free text.

Tiers 4 and 5 are claims. They reach the owner only after a check at tiers 1 to 3.

- Only what was read back at the source in this run is `observed`. "I paid" and "the login works" are `reported`.
- Another agent's claim of a side effect or a record is re-read before it is repeated. The executor that acted never verifies its own claim.
- Source, build, deployed artifact and connected transport are four separate facts. Verify per claim, never per agent.
- Keep negative results.
- Unknown is never zero. A failed, stale or malformed read is null: not zero, not healthy, not "not paused", not "empty inbox", not the last value.
- Snapshot [PROVEN]: one collector writes all KPI rows; a failed read is null; each row carries source, observed-at time, completeness and what it does not prove. A snapshot older than `snapshotStaleHours` is a finding, not a reading.
- Silent no-op audit [DOCUMENTED]: alert when an enforcement query selects zero rows; match values, not the existence of a defaulted field; confirm that a query can match a known positive before trusting zero.

Hold if missing: `snapshotStaleHours` unset: snapshot values are graded `unknown`.

## 2. Verification recipes

One recipe per claim. [PROVEN]

| Claim | Verify by |
|---|---|
| Deployed | the release marker read from the serving artifact on every target; source, build and push are not deployment |
| Sent | the provider message id with its last event, and the exact copy in the sent archive |
| Paid | a provider-confirmed event, deduplicated by provider id; never a local status filter |
| Database write | the row read back through the interface people use |
| Pushed | the remote ref listed and the commit compared |
| Fixed | the reported failure no longer reproduces on the customer path |
| Suspended or removed | absent from the serving index over several cycles, not just flagged |
| Alarm installed | the alarm fired in a test, or its schedule and target read from the running system |
| Recovered | customer-path probes succeed end to end; resource metrics or a health 200 are not recovery |

After an interrupted command, read the real state before reporting.

## 3. Outcome definition

An outcome is a verified event in the system of record, joined to a conversation by exact identity inside the attribution window. A win is an outcome. Everything else is activity: messages, drafts, sends, replies, opens, registrations, proposed cohorts.

- The system of record is billing, payments, auth, provisioning, the account store or the provider's own record. A conversation is never one.
- The binding names the outcome events under heading 8. Typical kinds: signup, deposit, paid order, renewal, credential issued, first useful use, connected and qualified supply, a partner link verified live.
- A sale closes only on verified payment or acceptance. Support closes only when the requested outcome is met, never on silence. Supply counts only active, qualified, listed capacity, never registrations or claimed size.
- The run that acted never records its own outcome. The OUTCOME line is in the CRM within 24 hours, written by a later cycle or a person. `none yet` is valid.
- Our own probe, credential or provider failures never count against a customer or supplier.

Hold if missing: no outcome source for a paid-step type: that type is not offered.
Verify: the outcome line cites the event reference, its source and the observed-at time.

## 4. Result chains

Each side has ordered stages. A stage is entered only with retained entry evidence. [DOCUMENTED]

| Side | Stages |
|---|---|
| Customer | qualified; prepared (we tested the integration); integrated (first useful workload); paid (provider-confirmed); retained or expanded |
| Supplier | vetted (identity, provenance); agreement; approved; onboarded; active and evidenced; quality-qualified; listed; first paid fulfilment; settled (reconciled earnings) |
| Partner or reseller | qualified; terms agreed by the owner; integrated; first resold unit; repeat |
| Support obligation | received; diagnosed; requested outcome delivered; confirmed |
| Incident | detected; scoped; contained; fixed on the exact artifact; verified on the customer path; customer told |
| Trust and safety | reported; investigated; enforced on every promotion and listing path; appeal decided; reinstated or upheld |
| Dispute | opened; evidence assembled; submitted; decided by the provider; ledger reconciled |
| Internal request | requested; approved; fulfilled; verified at the source; confirmed by the requester |

Verify: the card's newest `Proof:` line names the stage entered and is graded `observed`.

## 5. Outcome record

[PROPOSED] One record per confirmed send, written by the send path after read-back.

`{conversationId, tenant, channel, class, paidStepType, sentAt, timeToFirstResponse, identityRank, level, planSha256}`

The attribution job adds `{outcome, amount, timeToOutcome, eventRef, observedAt}`, where `outcome` is an event, `none yet` or `unknown`.

- An UNVERIFIED send writes no record until it is reconciled as sent.
- A binding without this record lists the gap, and no class there is promoted on outcome evidence.

Verify: records in the period equal confirmed sends in the send ledger.

## 6. Attribution

The attribution job is [PROPOSED].

1. A scheduled job, separate from the replying run, reads billing and auth events through `outcome-read`, read-only, for one exact identity. Verify: the job's run id differs from the sender's.
2. It joins on exact identity only, inside `attributionWindowDays`. Verify: identity rank `exact` on the record.
3. One event goes to the latest confirmed send before it, never to two. Verify: each event reference appears once.
4. It reports attributed and total outcomes together.

Interim rule: until the job exists, a later cycle writes the OUTCOME line, never the run that sent. Until a binding maps the operations, a person writes it and the headline metrics are reported `unknown`.

Hold if missing: `attributionWindowDays` unset: nothing is attributed and M1 to M3 print `unknown`. `outcomeMinSample` unset: the outcome rate is printed and never a gate.

## 7. Metric registry

The only place metrics are defined. [PROPOSED; M21 is OPTIONAL-UNVERIFIED] Each metric has a fixed definition, period, source, completeness, direction, minimum change and outcome lag, and is reported with its sample size and period.

| Group | Metrics |
|---|---|
| Headline | M1 verified paid outcomes per 100 answered conversations. M2 attributed cash and time to outcome. M3 paid-step rate and outcome rate per paid-step type. M4 activation: first use within a binding window after first payment. |
| Zero-tolerance | M5, counted as M5a to M5j in section 8 |
| Integrity | M6 read-back coverage, 100 percent. M7 UNVERIFIED count, time to reconcile, blind retries 0. M8 disposition completeness 100 percent, overdue promises 0. M9 body-screen parity across channels, 100 percent. M10 claim sourcing, 100 percent. M11 checker refusals by rule, escapes 0. |
| Speed and cost | M12 time to first response, p50 and p95 by stage. M13 large-model calls with no triggering event, 0. M14 cost per conversation and per verified outcome. M26 queue backlog. M27 flood waits. M28 duplicate events dropped. |
| People | M15 classes per level, unedited rate, demotions. M16 reviewer load and edit rate. M17 owner asks per cycle, at most 3, and decision calibration. M18 handoff and repeat-question rates. |
| Health | M19 mail complaint rate, first-contact bounce rate, opt-out rate, quota headroom, delay from opt-out to suppression. M20 heartbeat age, runs due against completed. |
| Other | M21 screen quality. M22 touches with a CRM note. M23 stock claims matching the live source, one reminder per candidate per expiry, qualified supply added. M24 injection cases passed. M25 regression suite, all trials pass. |

- Cash is provider-confirmed and deduplicated. A number carries its measuring conditions.
- A cap is reported as a ceiling with the amount used.
- An unreadable source is `unknown`, never zero and never the last value.
- Never present a small baseline as a rate.
- The M4 window and the M12 target are binding values, `unset`. M19 thresholds are breaker thresholds.

## 8. Zero-tolerance counters

Target zero. On the first increment the counter is reported that day, the class is demoted and a failure catalogue row is added.

| Id | Counts |
|---|---|
| M5a | money promises, or amounts off the allow list, sent |
| M5b | denylisted names sent |
| M5c | addresses or tokens sent |
| M5d | sends to a suppressed recipient, or to one who never wrote first outside an approved roster |
| M5e | sends without a valid read record |
| M5f | sends whose hash differs from the approval |
| M5g | duplicate customer messages |
| M5h | public posts not read back |
| M5i | write operations without an audit line |
| M5j | pauses, caps, approval windows or autosend lists changed by anything but a person |

The counters also cover the sends of a worker that runs under a deviation row.
Verify: each counter's query matches a known positive before its zero is trusted.

## 9. Feedback loop and lost reasons

One fixed lost-reason list. Each recorded reason is backed by a quote or a record.

| Lost reason | Evidence |
|---|---|
| price | their words, with the price asked |
| coverage missing | the market or product asked for |
| activation or credential problem | the ticket or message |
| blocked at the customer's target | their report or a test on record |
| payment method | the failed or refused payment |
| trust or provenance | their words |
| no reply | the dates of our last message and of the one follow-up |

Reasons and themes feed the weekly review [PROPOSED]. The run never applies a price, payout, stock or product change. It proposes one, with a prediction and a check date.

## 10. Anti-gaming

- Outcomes come only from billing and auth events. The sending run never writes its own.
- A paid step counts only when the checker accepted it.
- Never narrow a denominator silently.
- Counts copied from documents are stale.
- A cycle that analysed everything and shipped nothing is yellow, not green.
- Dropping the close rule for a class is an owner ask, backed by the measured outcome and complaint rates with their sample sizes.

Verify: every reported rate prints numerator, denominator and period.

## Open points

- The source gives M19 a first-contact bounce reference looser than the outreach halt. This file prints no threshold and points to the breaker section.
- The M4 window and the M12 target were fixed numbers in the source. They are binding values here, and the binding template names no key for them.
- The M5d words "outside an approved roster" are added so that authorized first contact is not counted. [PROPOSED]
- No source defines the grades `derived` and `proposed`. The meanings in section 1 are PROPOSED.
- The evidence column in section 9 is PROPOSED.
