Owns: the proactive lane to existing customers: the contact-frequency rule, the reviewed batch run, the per-item preflight and hold queue, and the six sales loops.
Load when: a sales loop is due, a roster is built, approved or run, a batch is reconciled, or a proactive touch is drafted.
Does not own: campaign authorization (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Campaign authorization"); lengths, amounts and timing (see [references/reply-standard.md](reply-standard.md), section "Message-type matrix"); UNVERIFIED sends (see [references/guarded-send.md](guarded-send.md), section "UNVERIFIED and reconciliation"); the generic loop contract (see [references/ops-loops-and-cadence.md](ops-loops-and-cadence.md), section "Loop contract").
Status: reviewed batches with roster-hash approval, per-item preflight, hold queue and provider reconciliation are PROVEN in the operations board source; renewal, win-back and upsell mail are PROVEN in one binding; failed payment and activation are DOCUMENTED; the lane itself, the merged contact-frequency rule and abandoned checkout are PROPOSED.

## 1. The proactive lane

[PROPOSED as a lane]

A proactive touch is a message we start to an existing customer with no pending question.

- Who qualifies: an account in the system of record with identity rank `exact`, named as a candidate by a loop in section 5, not suppressed, with no open ticket.
- Channels: mail, or an existing chat where they wrote first. Never a group, never a public platform. On chat a roster holds one item, because a personal session carries no bulk.
- Authority: the ceiling row for bulk, campaign and first contact applies: L1, owner only, never L3. The run prepares the roster and the drafts. The owner's approval bound to the roster hash is the application. The guarded sender executes that roster and nothing else.
- Every proactive send is a roster item under a campaign authorization, even in a roster of one. There is no send outside a roster.

Hold if missing: binding heading 16 missing, `proactiveQuietDays` unset, or no campaign authorization in force holds the lane.
Verify: the preflight row for the lane is `live` only when all three were read in this cycle.

## 2. Contact-frequency rule

[PROPOSED as one merged rule. One touch per quiet period is PROVEN in one binding; the contact slot and the floor are PROVEN in the operations board source.]

1. At most one proactive touch per customer per quiet period, counted across every loop and every channel. The period is `proactiveQuietDays`. The value run in the field is 7 days, and a binding sets no less.
   Verify: the last proactive touch in the send ledger for the canonical account id.
2. A floor of `contactFloorHours`, never under 48 hours, between any two contacts we start with one person. Follow-ups and proactive touches both count. An exception needs a named, hash-bound approval.
   Verify: the last message we started, read from the ledger on every channel.
3. The contact slot is one conditional write per person per quiet period, keyed by canonical account id. The item that wins the write may send. Any other item for that person is held with `quiet-period`.
   Verify: the slot row carries this item's id.
4. Claim order: the contact slot first, then the idempotency key.
5. A reply to their inbound is never blocked by this rule.
6. An unreadable slot store or ledger blocks the item.

## 3. Reviewed batch run

[PROVEN in the operations board source]

1. Build candidates from the loop's trigger in the system of record.
   Verify: read time and row count in the receipt. A failed read is `unknown`, never zero candidates.
2. Draft one message per candidate under section 6. Each passes lint and a content check: no unrendered placeholder, broken interpolation, zero or negative amount, or claim not derivable from live data. Fetch every link in the body.
   Verify: lint result and link status per item.
3. Store the roster: an immutable item list with a content hash per item.
   Verify: reading the roster back returns the same roster hash.
4. Stop for approval. The owner approves the roster hash with its window, maximum items and audience. The run never approves.
   Verify: the approval record names this hash, and its window is open.
5. Sender loop, per item, in this order: re-verify the item hash and the window; re-read the kill switch, pauses and halts; run the preflight in section 4; claim the contact slot, then the key; send through the channel's one guarded sender; read back.
   Verify: each sub-step leaves its line in the ledger.
6. A provider error stops the batch. An UNVERIFIED item stops the batch at that recipient.
   Verify: no later item is claimed.
7. Reconcile with the provider after every batch, even a failed one (section 7).
8. Close the roster. A finished, stopped or expired batch is never resumed or extended. What remains needs a new roster and a new approval.
   Verify: the roster state is closed, and the campaign card on the board carries the counts.

- An empty suppression set on a non-empty base is a bug: the batch refuses to start.
- Draft and roster files get per-run names.

Hold if missing: where `roster-store`, `roster-read` or `campaign-status` map to `none (packet)`, the lane holds and the run writes one packet. [these operations are PROPOSED]

## 4. Per-item preflight and hold queue

[PROVEN in the operations board source]

Run for each item just before its claim. A failed check moves the item to the hold queue with a reason code.

| Check | Reason code | Verify |
|---|---|---|
| Identity and account status unchanged since review | `identity-changed` | account re-read by canonical id |
| Not suppressed in any store; unsubscribe token valid on mail | `suppressed` | suppression check at dispatch; unreadable blocks |
| No contact inside the quiet period or the floor | `quiet-period` | contact slot and ledger |
| No open ticket | `ticket-open` | ticket read |
| No new inbound or activity on any channel since review | `channel-context-changed` | newest message read through the channel |
| No purchase or usage that makes the copy obsolete | `new-purchase` | orders and usage re-read |
| Consent basis and quiet hours allow the send | none in the sources; the binding names one | consent record and local time |

- A held item is never released in the same run. A later roster may carry it after a fresh review.
- The receipt lists held items by reason code.

## 5. Loops

Each loop follows the loop contract and the batch run above. Triggers come from the system of record, never from a conversation.

| Loop | Trigger | Eligibility | Message carries | Paid step | Outcome event | Status |
|---|---|---|---|---|---|---|
| Renewal | end date approaching | live plan; no open ticket | the end date and how to renew | renew the plan | renewal | PROVEN in one binding |
| Failed payment | failed or stuck payment | verified as stuck in the cash source | what failed and how to retry | retry the payment | paid order or renewal | DOCUMENTED |
| Activation | paid, no first use | paid account with no usage | setup help | first use | first use | DOCUMENTED |
| Win-back | lapsed customer | lapsed; no open ticket | what is new, from live facts | a new order at list | paid order | PROVEN in one binding |
| Upsell | top customers by grade | active; grade at the binding's threshold | one calibrated question on units or term | more units or a longer term | paid order | PROVEN in one binding |
| Abandoned checkout | abandoned or failed checkout | every value `unset` | the checkout left open; no discount | complete that checkout | paid order | PROPOSED |

Renewal. Sent a few days before the end date; the lead time is a binding value. One message per candidate per expiry. Each candidate is claimed once, as sent or as skipped with a reason. Candidates come from the named cash source (`receivables-read`, `candidate-claim`).

Failed payment. Verify the stuck payment in the cash source before any statement. Never replay it. Never invent urgency.

Activation. For a paid but inactive account the paid step is first use, so the message is setup help with no pitch.

Win-back. A coupon appears only under a recorded owner grant with an expiry, executed exactly and recorded with its limits. With no grant the message carries list prices only and hints at no discount.

Upsell. "Top" is the grade from system-of-record facts. Its thresholds are binding values, and `unset` holds the loop. The message ends on one calibrated question.

Abandoned checkout. No source procedure exists. Delay, eligibility, cap and quiet period are binding keys, all `unset`, so the loop is on hold at install. Once the owner fills them: one message per abandoned checkout, ever; no discount or coupon; existing customers with exact identity only. A checkout by someone who is not a customer is first contact and never enters this lane.

Hold if missing: a loop with no row in the binding (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 16), or no outcome source for its paid step, is on hold. No cash-source ledger holds renewal and failed payment.

## 6. Message rules

The numbers are in the matrix row "Proactive touch".

1. Send only with something useful for this recipient. "Cap not reached" is not a reason.
2. True dates and facts only, read live. Never invent urgency or scarcity.
3. Amounts come from the fact source. A coupon needs a recorded owner grant.
4. Exactly one paid step. No follow-up: the next touch waits for section 2.
5. Mail carries one opt-out line. The mail dispatcher refuses a proactive mail without it.
6. On chat: an existing thread where they wrote first, and no recent human writer on our side.
7. No pitch to an account with an open ticket.
8. Signed by role.

Verify: the lint result, the live read times, and the grant id wherever a coupon is named.

## 7. Reconciliation and outcomes

1. After every batch, read the provider's last event per item. A reconciler cannot send.
   Verify: one event per roster item, or `unknown`.
2. Acceptance is not delivery, reply or sale.
3. Bounces and complaints go into the suppression list at once.
   Verify: the new entries are read back.
4. An UNVERIFIED item is resolved only by reading, in the fixed order.
5. A loop result is an outcome only when the system of record shows the loop's outcome event. The run that sent never records it.
6. Report per loop: candidates, sent, skipped with reasons, held by reason code, bounces, complaints, opt-outs and outcome events, each with its sample size. Sends are activity.

## 8. Stop conditions

| Condition | Effect |
|---|---|
| Kill switch, loop pause, campaign pause, halt or open breaker | stop quietly with a receipt, exit 4 |
| Cap reached | stop sends on that operation, exit 3 |
| UNVERIFIED item or provider error | the batch stops at that recipient, exit 5 |
| Suppression list unreadable, or empty on a non-empty base | the batch does not start, exit 6 |
| Approval window closed, or a hash that does not match | no send, exit 2 |
| Opt-out from a recipient | that person is suppressed; other items continue |

## Open points

- Quiet period: the outline gives 7 days as a default, and the binding template says an unset `proactiveQuietDays` holds the lane. This file applies both strict readings: unset holds, and a set value is never under 7 days.
- The consent and quiet-hours check has no reason code in any source.
- One item per roster on chat is read from the chat rule against bulk through a personal session; no source states it for this lane.
- No source says which loop wins when two loops name one customer. The first claim of the contact slot wins.
- "A few days" before an end date and "top customers" have no test; both are binding values.
