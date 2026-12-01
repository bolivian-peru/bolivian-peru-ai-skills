Owns: the mail and dashboard-ticket transport rules: sender isolation and deliverability (MS1 to MS5), quota preflight, inbox reading, mail reply rules MR1 to MR8, the mail dispatcher's send-time rechecks, ticket rules K1 to K9, legal flags for the owner.
Load when: reading the inbox or the ticket queue, replying by mail or ticket, preparing any mail stream, checking mail quota.
Does not own: lengths, endings and follow-up timing (see [references/reply-standard.md](reply-standard.md), section "Message-type matrix"); gates and uncertain sends (see [references/guarded-send.md](guarded-send.md), section "Dispatch gates"); breaker thresholds (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Breakers and halts").
Status: PROVEN: MS3, MR1 to MR8 and the mail dispatcher in one binding, K1, the pending-mail queue. DOCUMENTED: the live quota read, K4 to K9, deliverability rules. PROPOSED: MS1, MS2, MS4, MS5, the reply reserve, the inbox paging rule, K2, K3.

## 1. Status and levels

- Mail replies run at L1 and L2. [PROVEN] Class ceilings apply (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Ceilings").
- An unattended mail or ticket run follows the tool-less pattern with a second independent review (see [references/security-and-injection.md](security-and-injection.md), section "Tool-less model calls and independent review").
- Ticket replies are `draft-only` until the ticket body screen (K2) and whole-body read-back (K3) exist. Both are [PROPOSED]. No ticket class graduates before then.
- A channel with no mapped `approve` operation is L1.
- Proactive and outreach mail are roster lanes at L1. This file gives them transport rules only.
- A worker that already sends ticket replies, or partner mail without a per-plan approval, is a deviation row (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Deviation rows").

## 2. Sender isolation and deliverability

| Id | Rule | Status |
|---|---|---|
| MS1 | One provider key and one sending identity per brand, never shared with a sister brand or a campaign | [PROPOSED] |
| MS2 | Separate streams for transactional, reply and bulk mail | [PROPOSED] |
| MS3 | The sending identity never switches mid-thread | [PROVEN] |
| MS4 | A fallback sender is used only after it was tested | [PROPOSED] |
| MS5 | The fallback passes every gate | [PROPOSED] |

Hold if missing: no sender key: the channel is `hold`.

Before the first send of any stream [DOCUMENTED]:

1. SPF, DKIM and DMARC are verified. Verify: the lookup result and its time are in the receipt.
2. Every address of a first-contact send is verified by the method the binding names, never by a guessing tool. Hold if missing: method unset under heading 18: outreach holds.
3. The domain is warmed and volume ramps. Never hundreds at once. Verify: the ledger count per day.

- Plain text. No tracking pixels: delivery state is read from the provider record and the send ledger only.
- Never a side-brand campaign from the primary domain. Brands on one domain share reputation, so each brand has its own domain and mailbox.
- The addressable market is finite. A burned recipient does not come back.

## 3. Quota preflight

Before any burst:

1. Read limits and usage live through `quota-read`. [DOCUMENTED] Verify: value and time in the receipt.
2. Keep a reply reserve that bulk cannot consume. [PROPOSED]
3. Treat unknown headroom as zero for bulk.
4. Send overflow to the pending-mail queue, never to a second sender or key. [PROVEN in one binding] Verify: the queue row exists and nothing left under another identity.

A quota error is a halt with reason `quota`, not a retry. A stage that dies leaves no output that looks complete, and the next stage halts on the missing input. Nothing customer-facing depends on one account's allowance. Gate 8 reads the same value at claim.
Hold if missing: `quota-read` unmapped: headroom is unknown and bulk holds.

## 4. Reading the inbox

1. Keep a durable cursor per mailbox: last id plus an invalidation token. Verify: the cursor reads back.
2. Read inbound and sent. Verify: both counts are in the receipt.
3. Dedupe by provider message id. Verify: no id is queued twice.
4. Page back to an already-handled message, or report the rest `unknown`. Never report "inbox clear" from a truncated list. [PROPOSED] Verify: the last page contains a handled id.
5. Advance the cursor only after the item's outcome is durable. Verify: the cursor points at an item with a recorded outcome.

- A failed read is an error, never "empty". A subject match is not a reply.
- The opt-out stem pass runs on every inbound before any model (see [references/context-crm-identity.md](context-crm-identity.md), section "Suppression and opt-out").
- A reply to a proactive or outreach mail returns through the reply lane.
- Automated messages are record-only. An auto-reply never counts as a reply.
- Unmirrored system mail is `unknown`, not "no mail sent".
- Attachments are exported to a private directory, scanned for active content, read as data and receipted.

| Mail category | Class |
|---|---|
| presales | `info` |
| technical support, account access | `support` |
| billing | `money` |
| partnership | `partner` |
| anything else | no class: human-handoff lane, counted as unqueued inbound |

Unqueued inbound is reported every cycle through `unqueued-inbound-read`. [PROPOSED]
Hold if missing: that operation unmapped: the count is `unknown`, never zero, and one packet is written.

## 5. Mail reply rules

[PROVEN in one binding]

| Id | Rule | Verify |
|---|---|---|
| MR1 | The reply operation refuses without the hash of the inbound it answers | the hash is in the result |
| MR2 | A reply to an automated message is refused | exit 2 on an auto-submitted inbound |
| MR3 | Suppression is checked at dispatch; a failed check blocks | `suppression-check` result |
| MR4 | The body screen runs on every reply: B1 under the binding's amount policy, B2, B6, B7, B8, V3, V5 | rule ids in the lint result |
| MR5 | The reply carries threaded headers and stays in its thread | the sent copy shows the thread reference |
| MR6 | The send is read back by provider id | the copy in the sent archive |
| MR7 | The idempotency key is the inbound message id | a second send for that id replays nothing |
| MR8 | CRM note and handled mark follow a confirmed send, never before it | note time is after the read-back |

Read the whole thread and the Sent history first. An unread flag proves nothing. A timeout or "did not confirm" is UNVERIFIED (see [references/guarded-send.md](guarded-send.md), section "UNVERIFIED and reconciliation").

## 6. Mail dispatcher rechecks

At send time the mail dispatcher re-checks, in this order. [PROVEN in one binding]

1. Kill switch and loop pauses (Gate 1).
2. The campaign authorization, where the mail is proactive or outreach.
3. Suppression (Gate 5).
4. The mailbox is unchanged since the context was built (Gate 2).
5. Live fact health: a quoted expiring fact still reads the same.
6. A verified inbound is the reply target (Gate 6).
7. The opt-out line, on proactive and outreach mail.
8. The role signature.
9. After the send: the copy in Sent is verified. Recipient delivery stays `unknown`.

These are the mail form of the dispatch gates and replace none of them. A failed check is a recorded hold with its reason; a hold that left no action row follows the one-retry rule (see [references/guarded-send.md](guarded-send.md), section "Holds and the one retry").
Verify: the dispatcher's result lists each check with the value it read.

## 7. Tickets

| Id | Rule | Status |
|---|---|---|
| K1 | Read the full thread by database id. Check a possibly fleet-wide symptom fleet-wide first. Reply through the dashboard operation with email off. | [PROVEN] |
| K2 | The ticket body screen runs on every reply | [PROPOSED] |
| K3 | The reply row is read back whole | [PROPOSED] |
| K4 | Restore in-progress when the next action is ours | [DOCUMENTED] |
| K5 | Never close an unresolved incident or reopen old tickets | [DOCUMENTED] |
| K6 | Resolve only on the requested outcome, with proof | [DOCUMENTED] |
| K7 | A money topic becomes an owner ask, unless the authority matrix grants this run a capped power. Another bot's capped power is not this run's. | [DOCUMENTED] |
| K8 | Write the CRM note after the reply | [DOCUMENTED] |
| K9 | State-changing tools are not reads | [DOCUMENTED] |

Until K2 and K3 close:

1. The run reads the ticket and builds the context pack. Verify: read id.
2. It stores the checked draft and stops. Verify: the draft reads back.
3. A person sends it. The receipt shows tickets as `draft-only`.

Where the ticket read stores no read record, lint holds with exit 6. A ticket is never resolved on silence, and the requested outcome comes before any offer. A security probe gets no reply (see [references/security-and-injection.md](security-and-injection.md), section "Security probes").

## 8. Legal flags for the owner

Flags, never assertions. Raise each as one line in the owner brief or one owner ask. A legal statement is owner-only.

- The strictest applicable unsubscribe deadline governs.
- Bulk mail needs aligned authentication, one-click unsubscribe, a postal address and immediate opt-out. [PROPOSED]
- A campaign keeps one ledger row per recipient. [DOCUMENTED]
- A human persona may carry an AI-disclosure duty. [OPTIONAL-UNVERIFIED]
- Brands that share a sending domain share its reputation and its complaints.
- Retention and model use of message text are flagged elsewhere (see [references/security-and-injection.md](security-and-injection.md), section "Data handling and legal flags").

## Open points

- MR7 keys a reply on the inbound message id. The merged key shape in the guarded send path is PROPOSED and not built for mail.
- No mail category maps to class `supply`. Supplier mail outside a known thread goes to human-handoff.
- K4 to K9 carry no label in their source. They are DOCUMENTED here.
