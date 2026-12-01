Owns: the one guarded send path: plan contract, lint, approval binding, dispatch gates, keyed send, read-back (confirmed and handled per channel), send states, UNVERIFIED and reconciliation, the one retry of a hold, deliberate follow-up, lane profiles.
Load when: writing, checking, approving, sending or reconciling any outbound message or public post.
Does not own: ceilings (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Ceilings"); freshness (see [references/context-crm-identity.md](context-crm-identity.md), section "Read record and freshness"); lengths and timing (see [references/reply-standard.md](reply-standard.md), section "Message-type matrix").
Status: PROVEN: plan version 1 and its chat lint, mail body screen, hash-bound approval, key persisted first, read-back, UNVERIFIED as terminal, the state machine. PROPOSED: gate order, plan version 2 and its rules, whole-body read-back everywhere, ordered reconciliation, deliberate follow-up.

## 1. The one path

A message or public post leaves only by these steps, in this order.

1. Plan.
2. Lint.
3. Store the draft and read it back. L1 stops here.
4. Approval, or class on the autosend list.
5. Gate 1 to Gate 8 at claim.
6. Keyed send.
7. Read-back.
8. Records and receipt line.

One sender per channel. A sender that skips a gate is a binding gap, not a second path.
Verify: binding heading 1 names one dispatcher per channel.
Hold if missing: that channel is `hold`.

## 2. Plan contract

One typed JSON object per conversation per run, written before any reply.

| Status | Fields |
|---|---|
| Version 1 [PROVEN on chat] | conversation id; class (`info`, `support`, `money`, `supply`, `partner`); goal; addressed: every inbound id since our last reply, once, with status `answer`, `ack`, `deferred:owner` or `deferred:them` and the quoted reply line; promises: each earlier promise with disposition `kept`, `withdrawn` or `open`; corrections; partner vetting; next step and its due time; owner ask, empty or one; lines |
| [PROVEN in the chat tooling of one binding] | read id; new promises, each with a future due time; price context (volume, market, product); live reads (key, observed time, source) |
| Version 2 [PROPOSED] | read id as a schema field; paid step (type, reason, offer reference); claims (text, kind, evidence reference); `followUpOf`; `lang`; owner ask as an object |

- A `deferred:owner` item or an unvetted partner means no lines and one owner ask. No lines needs an owner ask. A holding line exists only where the lint profile lists it (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Money rule").
- At most 8 lines. A valid plan grants nothing. Plan names are unique per run, bound to run id and read id.
- Version 2 fields sit in a sidecar no operation reads until lint parity is recorded.
- The schema file is the contract of record. A field named here and absent there is PROPOSED and is a known gap in the binding.

Verify: the stored plan reads back equal.

## 3. Lint

The checker runs only inside the binding's `lint` or `store-draft` operation, with the profile pinned and the read record, head and facts taken from server stores. A pass is necessary and never sufficient: the dispatch gates decide. A refusal names rule id and position and never echoes the match. The script header is the catalogue of record.

| Family and status | Refuses when |
|---|---|
| V voice [PROVEN on chat] | V1 too many lines. V2 line too long. V3 em dash. V4 list. V5 AI phrasing. V6 sign-off. |
| P plan [P1 to P17 PROVEN on chat; P18, P19 PROPOSED] | P1 invalid plan. P2 no read record. P3 head changed. P4 read too old. P5 facts version changed. P6 group in send mode. P7 class outside enum. P8 inbound id unaddressed. P9 bad status or no quote. P10 `deferred:owner` with lines. P11 no lines, no owner ask. P12 promise without disposition. P13 unvetted partner with lines. P14 lines over min(8, addressed plus 3). P15 fewer lines than answers. P16 stale thread, no "still needed" question. P17 mid-thread greeting. P18 paid step missing, unlisted, or `none` without an allowed reason. P19 identity not exact, or send-blocked flag not exactly false. |
| B body [B1 to B11 PROVEN on chat, B3, B6, B7, B8 in narrow forms; B12, B13 PROPOSED] | B1 amount off the allow list, or any amount under policy `none`. B2 owner-gated topic, no owner note. B3 inventory count. B4 coverage count. B5 performance figure. B6 denylisted text. B7 IP address. B8 key or token. B9 third-person operator text. B10 duplicate URL. B11 URL-only reply. B12 link host not allowed. B13 language not covered. |
| C claims [PROPOSED] | C1 claim without resolving evidence. C2 "works", "passes" or "fixed" without a test or live read. |
| W warnings only | W1 script differs from conversation language. W2 market named, not in stock. W3 earlier claim touched, corrections empty. W4 question ending with a paid step set. W5 draft mode, head or facts version missing. |

Scope: V1, V2, V4, V6, P6, P14, P15, P17 chat only; V3, V5, P8, P9, P16 chat and mail; the rest every channel. On mail B1 under `none`, B2, B6, B7, B8, V3, V5 are [PROVEN]. The ticket body screen is [PROPOSED]. Public platforms have no lint matrix: drafts there are L1 and a person checks them.

Writer retry: one retry using the rule id, then a human with both drafts. Never split an amount, spell out digits or move a refused claim.
Hold if missing: a missing or malformed profile, denylist, read record or head holds with exit 6.
Verify: the result names the read id checked.

## 4. Draft store and approval binding

1. Store the checked draft through `store-draft` and read it back. L1 stops here. Verify: stored hash equals plan hash.
2. Send only when the plan hash equals an unconsumed human approval, or the class is on the autosend list for this channel and no send pause is set. Otherwise the item stops. Verify: the approval store shows that hash, unconsumed, in an open window.

Approval [PROVEN in one binding]: the hash of the stored plan, for that conversation only, valid only inside an approval window, consumed after the full send. Any later change to the plan refuses the send. The model never issues one. An unset approver list means nothing can be approved.

The send pause stops any send without a matching approval, never an approved one. To stop every send, a person sets the loop pause or the kill switch.

Autosend-list gate: [PROVEN as a gate; never populated]. Sending without a per-plan approval is L3 [PROPOSED].

Hold if missing: approval store or send pause unreadable: sends `hold`, drafts continue. No `approve` operation: L1. No approver configured: `draft-only`.

## 5. Dispatch gates

Every gate runs again at claim, in this order. An unreadable gate fails. [PROPOSED as an order; gates 1, 2, 4, 5, 6 PROVEN in an as-built order, recorded as a gap]

| Gate | Check | Fails with | Verify |
|---|---|---|---|
| Gate 1 | Kill switch and loop pause | exit 4 | guard read in this claim |
| Gate 2 | Fresh head equals the plan's read head | exit 2, P3 | head read now |
| Gate 3 | Lint again on the stored plan, fresh read record, P19 included | exit 2, rule id | lint result |
| Gate 4 | Unconsumed approval for the plan hash; or autosend list and no send pause | exit 2; send pause exit 4 | approval store |
| Gate 5 | Suppression; a failed check blocks | exit 2 | `suppression-check` |
| Gate 6 | Counterpart wrote first in this thread; channel window where one applies | exit 2 | history read |
| Gate 7 | Limiter and cap, reserved at claim, counted per message | exit 3 | counter after reservation |
| Gate 8 | Provider quota headroom, where relevant | exit 6 | `quota-read` |

Dispatch recheck, just before the effect: actor, destination, rights, suppression, message revision, policy version, payload hash, and the newest thread message re-read through the channel itself. Any change makes the draft stale.
Verify: each value is read in the claim, not carried from the draft.

## 6. Keyed send

Per message, in order:

1. Read history fresh; bind to the expected last message id and revision. Verify: both equal the plan's head.
2. Refuse if an earlier send on the conversation is unresolved. Verify: no attempted or UNVERIFIED row in the send ledger.
3. Persist the idempotency key and intent before the first attempt. Verify: the key row reads back.
4. Send one part; persist the provider id after the call. Verify: the id is in the ledger.
5. Read back (section 7).
6. After the last part: update the CRM, clear the draft, write the SENT note, consume the approval. Verify: the approval reads consumed.

Key [persisting first PROVEN; shape PROPOSED]: a hash of tenant, channel, conversation key, source inbound id or action id, and part index; the body hash is stored beside it. Same key and body replays and sends nothing. Same key and another body is refused. A retry never gets a fresh key.

One ordered queue per conversation, single-flight in durable storage. Retry a write only on an explicit rate limit, with the same key. On chat a flood wait is never retried (see [references/channel-telegram.md](channel-telegram.md), section "Send queue, flood waits and account limits").

## 7. Read-back, confirmed and handled

Every write is read back at the source by provider or message id, comparing the whole body, before it is reported. [PROVEN; whole-body comparison on every channel PROPOSED]

| Channel | Confirmed | Handled |
|---|---|---|
| Mail | Provider id and the exact copy in the sent archive. Recipient delivery stays `unknown` unless a provider event is read. | Confirmed, plus the original message id written once to the handled ledger |
| Private chat | Message id read from the destination history, body matches | Confirmed, plus the handled mark |
| Ticket | Reply row read by id, whole body [PROPOSED] | Confirmed, plus ticket state set |
| Board post | Helper read-back under the client message id | n/a |
| Public post | Served text fetched and compared; deleted on mismatch | Served text quoted in the receipt |
| X or Discord, by hand | The person records the message link | Closed by that person |

Acceptance is not delivery, reply or sale. Unread is not unanswered; a subject match is not a reply. Handling a message does not complete the obligation behind it.

## 8. Send states

One state machine for every side effect. [PROVEN]

| Group | States, each with its entry condition |
|---|---|
| Normal path, in order | planned (the plan exists); context_verified (pack fresh, identity resolved); ready (authority row allows it; no placeholder, zero or negative amount, or underivable claim); claimed (atomic claim, intent and key persisted); attempted (pauses re-checked, call made); accepted (provider returned an id); confirmed (read-back matched); recorded (CRM note and board line read back) |
| Exits | stale, from context_verified (revision, rights or payload changed); suppressed, from ready (opt-out, bounce, complaint, contact hold); held, from ready (per-item preflight found changed context); failed, from attempted (provider definitively rejected) |
| Uncertain | UNVERIFIED, from attempted (timeout, transport or server error, crash, lost response); reconciled-sent, from UNVERIFIED (a read shows the exact body); reconciled-not-sent, from UNVERIFIED (proven not sent) |

UNVERIFIED leaves only by reconciliation. No edge runs from UNVERIFIED back to attempted. Older names: intended is claimed; uncertain is UNVERIFIED.

## 9. UNVERIFIED and reconciliation

Anything other than a confirmed read-back is UNVERIFIED [PROVEN as terminal]: exit 5, thread blocked, cap reservation kept, batch stopped at the first uncertain recipient, listed in every stand-up with its age. No retry, no new key, no second sender.

Reconcile only by reading, in this order [PROPOSED]:

1. Provider record by id.
2. Destination history.
3. Sent log.
4. Local ledger.

Verify: the RECONCILE note names each read and what it showed.

| Finding | Action |
|---|---|
| Sent: a read shows the exact body | Mark reconciled-sent. Unblock. |
| Proven not sent, inside the provider's retention window | Mark reconciled-not-sent. Mail only: on a human reconcile action the send operation then replays the same key and body. |
| Proven not sent, window passed | Mark reconciled-not-sent. A new message needs section 11. |
| Still processing | Wait. Do not send. |
| Cannot be established | Stays UNVERIFIED. A person decides. |

On chat, reconciled-not-sent needs an explicit human "not sent". Reconcilers cannot send. Known gap: no reconcile operation exists, so the thread stays blocked until a person acts. Write one packet.

## 10. Holds and the one retry

A hold is not an uncertain send. A hold that left no action row in the send ledger may be retried once, after the refresh the hold names. A second hold goes to a person. [PROVEN in one binding]
Verify: the ledger holds no row for the key.

## 11. Deliberate follow-up

After a reconciled attempt, any new message other than the mail replay in section 9 is a deliberate follow-up: a new plan naming the reconciled attempt, with its own key, every gate again and a human approval. [PROPOSED]
Verify: the plan cites the reconciled key.

## 12. Lane profiles

- Reply lane: Gate 1 to Gate 8.
- Proactive lane: adds the per-item preflight; the roster approval replaces the approval of Gate 4; the existing-customer check replaces the check of Gate 6.
- Outreach lane: OG0 to OG7 (see [references/niche-b2b-outreach.md](niche-b2b-outreach.md), section "Outreach gate").

No lane removes Gate 1, Gate 5, Gate 7, the key or the read-back. [PROPOSED]

## Open points

- The compact status list calls "gates re-run at claim" DOCUMENTED. This file uses: order PROPOSED, gates 1, 2, 4, 5, 6 PROVEN as built.
- The read id is a version 2 field in one source and a running field in another; section 2 shows both.
- The model sets the class and P7 checks only the enum. Nothing checks the classification.
