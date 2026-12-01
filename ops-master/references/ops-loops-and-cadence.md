Owns: the generic loop contract, the stock, health and supply-onboarding loops, changes and incidents, the stall watch, the daily and weekly cadence, the daily owner brief, the weekly review and the shedding order.
Load when: mode `ops` or `digest` runs, a loop delta arrives, a production change or an incident is in hand, or the morning checks or the weekly review are due.
Does not own: renewal and failed payment (see [references/sales-loops.md](sales-loops.md), section "Loops"); controls (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Controls"); the receipt (see [references/board-of-record.md](board-of-record.md), section "Receipt and stand-up"); proof grades (see [references/outcomes-and-metrics.md](outcomes-and-metrics.md), section "Evidence and proof grades").
Status: the stock offer sheet and the health snapshot with delta alerts are PROVEN and read-only; supply onboarding is DOCUMENTED with no run observed; the cadence, the stall watch and the weekly review are DOCUMENTED; the daily owner brief in this merged form is PROPOSED.

## 1. Loop contract

A loop is five things: a trigger, its read operations, its allowed outputs, its stop conditions and one receipt. [DOCUMENTED]

1. It runs on a delta or an event. An idle tick makes no large-model call.
2. It is read-only unless the binding maps a write operation for that output.
3. A missing operation becomes a packet, never a workaround.
4. An unreadable list never yields "all clear". The result is `unknown`.
5. It alerts only on new keys, with at most one owner alert per cycle. A critical item also goes to the board and is read back.
6. It never restarts a service, edits a config or deploys.
7. Any message it causes goes through the guarded path.
8. On a pause it exits 4. On a failed required read or a missing binding key it exits 6.
9. Mode `ops` runs one loop per tick and writes one receipt.
10. A result is an outcome only when the system of record shows it. Loops scale with deltas, not with the size of what they watch.

The binding's loop map (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 4) names each concrete loop with its required operations, state and reason.

Hold if missing: a loop with no row, or with a required operation mapped to `none (packet)`, is on hold and the run writes one packet.
Verify: the receipt shows the trigger key, each read with its time, each output with its id, and the exit code.

## 2. Loop table

| Loop | Trigger | Reads | Allowed outputs | Stop conditions | Status |
|---|---|---|---|---|---|
| Stock | scheduled offer-sheet build, stock delta, supply-gap event | `stock-read`, `supply-gap-read` | offer sheet in the fact source, supply-gap signal, receipt | pause; unreadable catalogue (hold); facts write refused | PROVEN, read-only |
| Health | attention delta exits 10 | `snapshot`, `attention-delta` | card or packet, one alert on new keys, receipt | pause; no new keys; unreadable snapshot (hold) | PROVEN, read-only |
| Supply onboarding | a supply-gap signal, or a supplier writes in an existing thread | `supplier-thread-list`, `device-qualification-read`, `refusal-read` | batch draft stored for approval, then one send per recipient, receipt | pause; cap; any UNVERIFIED recipient; suppression hit; missing session | DOCUMENTED, no run observed |

Renewal and failed payment are sales loops. A binding adds its own loops as rows that meet section 1. Each name in the Reads column is a contract operation that the binding maps to a project verb or to `none (packet)`.

## 3. Stock loop

- Every stock statement matches the live source at send time.
- Never publish "no stock" from a failed read. That market is `unknown`.
- The offer sheet says yes or no per market, never a count, with its read time. A rebuild interval is not freshness.
- Two sources that disagree: the number stays out of every text and one task is opened.
- A market asked for and not in stock raises one supply-gap signal, keyed by market.
- Only the generator writes the sheet.

Verify: each row of the offer sheet has a read time from this run and the value yes, no or `unknown`.

## 4. Health loop

On new keys only:

1. Read the snapshot and the delta.
   Verify: exit 10 and the list of new keys.
2. Check fleet-wide before the single case: is the symptom shared?
   Verify: the count of affected accounts, from a read.
3. Run the structured analysis before any cause claim (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Decision procedure").
   Verify: the decision log line.
4. Verify at the deployed artifact. "Fixed" and "root cause" need grade `observed`.
   Verify: the release marker and a check on the customer path.
5. Output one card, one packet, or nothing with a receipt. One alert at most.
   Verify: the card id, read back.

- A heartbeat is not a working connection. A green run is not uptime.
- Watchdogs probe the customer outcome end to end, alert after two bad runs and once on recovery.
- Our own probe, credential or provider failures never count against a customer or a supplier.

## 5. Supply onboarding loop

[DOCUMENTED; no run observed]

1. Start on a supply-gap signal, or when a supplier writes in an existing thread. Existing supplier threads only.
   Verify: each thread's history shows the supplier wrote first.
2. Draft one batch: at most 10 recipients, at most 3 lines each. Lines ask for genuine supply and carry no rate, payout, price, buyer name or address.
   Verify: the lint result per recipient.
3. Store the batch for approval. The loop never approves. Class `supply` has ceiling L2. A batch we start from a signal is list-driven, so the stricter bulk row applies and the owner approves the batch hash.
   Verify: the approval record names that hash.
4. Send one recipient at a time through the guarded path. Stop at the first UNVERIFIED recipient.
   Verify: the read-back per message.
5. Count connected, qualified supply by the binding's qualification rule. Never count registrations or claimed size.
   Verify: the qualification read from the system of record.

- A new supplier is first contact: the outreach lane, by mail.
- Rates, payouts and terms are owner-gated. Buyers are never named to suppliers.
- Provenance and ownership are hard gates before any supply is listed.

## 6. Changes and incidents

An unattended run changes nothing in production. A change follows the project's protocol in an attended session, or becomes a packet. [pre-flight PROVEN in the operations board source]

Change pre-flight, all required:

1. Monitors are green.
   Verify: the snapshot time.
2. One change, one coordinator.
   Verify: the live-state note names no other change.
3. Know what runs on the target, and check the never-touch list.
   Verify: the list read in this session.
4. An owner yes for anything destructive.
   Verify: the register entry or decision id.
5. A backup and a written rollback exist.
   Verify: the backup read back.
6. Read the live release marker just before. Pushing source is not a release.
   Verify: the marker against the checkout.

Incident steps, in order: scope; one hypothesis; safe reproduction; the smallest isolated fix; guarded activation; verification on the customer path; a reply that says what was verified.

Fix ladder: answer, fix the instance, fix the root, make the state unreachable.

- A red gate means stop and report. Never re-run until green.
- Review is separate from building. Money, auth, deletion and customer-facing changes get an adversarial review. A review that failed for an infrastructure reason did not happen.
- State what was not verified end to end.

## 7. Stall watch

[DOCUMENTED; each line comes from a field failure]

- A held cycle is not a healthy cycle.
- Something other than the worker watches the heartbeat. The heartbeat is skipped on a pause, so the watcher reads control status to tell a paused loop from a dead one.
- Three failed or held cycles in a row raise one task: one, not one per cycle.
- The brief reports runs, holds and halts as three separate numbers, from the audit log.
- Read the selftest result every morning. An ignored red test hides the next one.
- A usage backoff and a second reviewer route are binding values.

Hold if missing: no watcher, or no usage backoff, is a known gap in the binding and stays in the brief until closed.
Verify: the heartbeat age against the interval for each worker, and the selftest result read today.

## 8. Cadence

[DOCUMENTED]

| Rhythm | What runs | Mode |
|---|---|---|
| Event-driven intake | one conversation per event [ingress PROPOSED] | `event` |
| Delta pass, every 5 to 15 minutes | new keys only; the owed queue | `attention`, `cycle` |
| Hourly review | open work under a work-in-progress limit | `cycle` |
| Periodic snapshot | one collector writes every KPI row | `ops` |
| Daily | the daily list, then the owner brief | `digest` |
| Weekly | the weekly list, then the weekly review | attended session |

Daily list: selftest, heartbeat ages, control status, UNVERIFIED list, overdue promises, unqueued inbound, zero-tolerance counters.

Weekly list: partner link recheck, policy-page re-read dates for public platforms, graduation evidence, lost reasons.

Intervals are binding values (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 10). A snapshot older than `snapshotStaleHours` is a finding, not a reading.

Hold if missing: an unset interval means that rhythm runs only when invoked, and the board says so.
Verify: runs due against runs completed, from the audit log.

## 9. Daily owner brief

One message a day, produced in mode `digest`. Nothing is sent to customers. [PROPOSED in this merged form; leading with what happened is PROVEN in one binding]

Seven sections, in this order. An empty section says "none".

| # | Section | Content | Verify |
|---|---|---|---|
| 1 | What happened | plain sentences; results moved by stage, each with its proof | each result has a proof grade, source and time |
| 2 | Cash | provider-confirmed and deduplicated, with completeness | read from the cash source in this run |
| 3 | Decisions waiting on the owner | at most `briefMaxDecisions` (default three), ranked by cost of delay, each in the decision record format; then a count of the rest | the decision log |
| 4 | Unknowns and stale metrics | every failed or stale read, by name | the snapshot age |
| 5 | Controls | pauses, halts, breakers; runs, holds and halts; deviation rows | control status and audit log |
| 6 | Promises | past due first, then due within 24 hours | the promise rows |
| 7 | Our own corrections | what we got wrong and how it was corrected | the correction notes |

- Unknown is never shown as zero. A read error marks that section `unknown`.
- Health findings feed the brief and block nothing.
- Showing a pending decision is not a new ask. A declined ask never returns.
- A day that analysed everything and shipped nothing is reported as that.

Hold if missing: with no brief destination in the binding (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 20), the brief goes to the local receipt and one packet.
Verify: the posted brief is read back.

## 10. Weekly review

Attended. It reads and proposes. It applies nothing. [DOCUMENTED; the weekly board digest is PROPOSED]

Reads, in this order: cohorts; unit economics; cost per verified stage move; breaker verdicts; ladder changes; top themes from signals; paid-step type against outcome rate; price points asked; coverage asked against stock; lost reasons; zero-tolerance counters.

1. Close earlier proposals whose check date has passed: prediction against result, in the decision log.
   Verify: the log line has its outcome field filled.
2. Run the weekly list from section 8.
   Verify: each item's read time is from this week.
3. Show every metric with its sample size and period. A small baseline is never shown as a rate.
   Verify: each number carries source and time.
4. Write proposals only, each with a prediction and a check date.
   Verify: each proposal is a card with its check date.

- No price, payout, stock or product change is applied here.
- At most one category is proposed for promotion per review.

## 11. Shedding order

Shed under load in this order: outreach, proactive touches, follow-ups, low-severity ops keys. Never shed inbound replies or new critical ops keys.

What was shed is named in the receipt. Human time stays bounded by graduation per class, sampled review, three owner asks per cycle and one signal per theme.

Verify: the receipt's `Open:` line.

## Open points

- Supply batch: one source gives ceiling L2 for class `supply`, and the ceilings table makes list-driven sends owner-only. Section 5 applies the stricter row to a batch we start.
- One owner alert per cycle can hide a second critical event. The board copy is the only fallback.
- A watcher other than the worker and a second reviewer route are not evidenced in every binding.
