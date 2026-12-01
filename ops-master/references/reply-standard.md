Owns: the working notes, the reply standard, the one message-type matrix, the close rule, the follow-up rule, facts, prices and claims, and the self-check.
Load when: any message is drafted, checked or approved, in any lane, on any channel.
Does not own: plan fields and lint ids (see [references/guarded-send.md](guarded-send.md), section "Plan contract"); owner-gated topics (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Money rule"); bargaining moves (see [references/negotiation-doctrine.md](negotiation-doctrine.md), section "Truthful persuasion: the moves").
Status: reply standard, voice checks and the fact source with its amount check are PROVEN in one binding; working notes, follow-up conditions and self-check are DOCUMENTED; close rule, claims checks and public-platform rows are PROPOSED.

## 1. Before writing

No draft without this run's context pack and read record. Six working notes, in order, come before the plan. [DOCUMENTED]

1. WHO: role, account link, real account state.
   Verify: the read record's identity rank is `exact`.
2. WANTS: every question, per inbound id.
   Verify: the entries equal the read record's inbound ids.
3. TOLD: what we said, with dates and price conditions; anything to correct.
   Verify: each line cites a message id or CRM note.
4. OWE: open promises, owner-holds, invoices owed.
   Verify: the promise ids equal the read record's.
5. OUTCOME: their real state from billing or auth.
   Verify: read in this run; unreadable is `unknown`.
6. STEP: the one paid step this reply drives, or `none` with a reason.
   Verify: an offer list reference, or a reason from section 4.

Differential-reply gate: check the draft against TOLD. Never repeat, contradict or re-ask. Never re-introduce ourselves. If we were slow, say so in one line.
Verify: every changed statement has a corrections entry.



## 2. Reply standard

Rules for every message type; the numbers are in section 3. [PROVEN on mail and chat in one binding]

1. Answer first: the first sentence answers the first open question.
2. One ask, at the end, per section 4.
3. Sender's language. Formal register and plain text on mail and tickets. Bullets only for a real list, never on chat.
4. Signed by role, never by a personal name. The owner is "management".
5. No throat-clearing opener: no wish for their wellbeing, thanks for writing or praise of the question.
6. No machine tells: no contrast formula, rule of three or stock marketing vocabulary. The banned lists live in the lint profile (V5, V6).
7. Support first: a support case or complaint is resolved first, with no pitch.
8. After a wait over `staleWaitDays`, first ask whether it is still needed (P16).
9. Chat uses the owner's measured voice: one thought per line, each line its own message unless the plan joins them, no list, sign-off or mid-thread greeting. The profile is measured from messages the owner typed and refreshed quarterly.

Voice values and signature roles live in the binding (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 7), never here.

Hold if missing: no readable lint profile holds draft and send on its channels.
Verify: the stored lint result shows no refusal.

## 3. Message-type matrix

The one lookup for length, amounts, ending, follow-up and first contact. Channel files carry transport rules only.

| Message type | Lane | Channel | Length and shape | Amounts | Ends on | Follow-up | First contact |
|---|---|---|---|---|---|---|---|
| Mail reply | reply | mail | 30 to 90 words, answer in the first sentence, plain text | binding `amountPolicy`: `none` when unset, or `sheet` | the paid step, or one question that qualifies that step | one, 3 to 5 business days after ours, with one new item of value | no |
| First partner or B2B reply | reply | mail | up to 120 words; anything longer links the docs | list prices from the sheet only; never a figure we would pay | one ask | one, 3 to 5 business days | no |
| Ticket reply | reply | tickets | 30 to 90 words | as mail reply | the requested outcome first; a paid step only when no fault is open | none scheduled; the ticket state carries it | no |
| Private chat reply | reply | Telegram private chat | one thought per line; profile limits (defaults 8 lines, 220 characters a line, at most inbound addressed plus 3) | sheet entry with its conditions stated | the paid step, or one question that qualifies it | one, 24 hours after our last message on an open step, with new value | never |
| Group or community reply | reply at L1 | Telegram group, Discord channel | profile limits | sheet | the answer | none | never |
| Proactive touch | proactive | mail, or an existing chat where they wrote first | 30 to 90 words, one opt-out line on mail | sheet only; a coupon only under a recorded owner grant | one paid step | none; the next touch waits for the contact-frequency rule | existing customers only |
| Cold opener | outreach | mail only | subject at most 60 characters; body 60 to 110 words; plain text; no attachment; at most one link, on our own domain | none | one calibrated question, then the opt-out line | the nudge below | yes, only under a campaign authorization |
| Cold nudge | outreach | mail only | 2 to 3 sentences | none | one ask | it is the one follow-up: no earlier than 5 business days after the opener, never a second | n/a |
| Public post | none (authority row Public post) | our own group, timeline, server or site | binding profile; real news only | derived from live data | n/a | none | n/a |
| X reply (summoned) and X DM reply | reply at L1 | X | answers what was asked; one reply per interaction; the first DM reply carries the opt-out line and the privacy link | only when the person asked about price | the answer; an offer only when they asked about buying, plans or price | none after the interaction ends | never |
| Discord mention reply and DM reply | reply at L1 | Discord | as X | as X | as X | none | never |

All types: sender's language, no em dashes, no emoji, no decorative punctuation, signed by role, never a personal name.

Use: one row per message, picked by lane and channel. No fitting row means no draft.
Verify: the receipt line names the row.

[PROPOSED as one table; public-platform rows are on hold at install. No amount in cold mail changes field practice.]

## 4. Close rule

[PROPOSED, under test; P18 is not built, so the approver checks it.]

Every buyer reply carries exactly one paid step the person can take now, from the binding's offer list, or `none` with one reason:

| Reason | Use when |
|---|---|
| `fix-first` | a fault, support case or complaint is open |
| `owner-deferred` | the item waits on an owner decision |
| `stale-check` | the reply asks whether it is still needed |
| `opted-out` | the person opted out of offers |
| `payer-needs-fix` | undefined in the sources; unused until the binding defines it |
| `handoff` | the item goes to a person |

1. One candidate from account state, never a menu. [selector PROPOSED]
2. The final ask is the step, or one question that qualifies that step. A question that replaces it is a defect; W4 only warns.
3. The starter is the test. The anchor is stated before it.
4. A step may be a non-money type, such as supply or a partner link.
5. Not applied on public platforms: answer what was asked; offer only when asked about buying, plans or price.

Hold if missing: a paid-step type with no outcome source is not offered.
Verify: the paid step resolves to a live offer entry, or names one reason.

## 5. Follow-up rule

One follow-up per thread, never two. Silence after it is a no. Timing is in section 3. [PROVEN in code on chat in one binding; DOCUMENTED elsewhere]

All six conditions, in the reply lane:

1. The counterpart wrote first in this thread.
   Verify: the history read at dispatch.
2. It adds something new: stock they asked for, a test result, an answer, a confirmed fix.
   Verify: the plan names the item and its source.
3. It carries exactly one paid step, money or not. If none fits, nothing is sent and the reason is recorded.
   Verify: the paid step is not `none`.
4. The per-thread cap and window allow it.
   Verify: the follow-up count is zero and the matrix interval has passed.
5. The channel window allows it.
   Verify: Gate 6.
6. Every dispatch gate passes.
   Verify: Gate 1 to Gate 8 at claim.

Stop on: a reply, an opt-out, a bounce, an auto-reply, a complaint, a human takeover, an open UNVERIFIED send.

- Never bypassed, even for owner-approved content: queue it for the first allowed moment, or send it as a normal reply if they write first.
- Nothing new: skip it and record why.
- Tune caps on complaint rate, never on reply rate.
- The cold nudge is the outreach lane's one follow-up and passes the outreach gate instead (see [references/niche-b2b-outreach.md](niche-b2b-outreach.md), section "Outreach gate").

Hold if missing: caps unset in the binding mean no follow-up on that channel.

## 6. Facts, prices and claims

One generated fact source holds every price, discount, volume step and quotable fact any channel may state. [PROVEN in the chat tooling of one binding; not built in another]

- The generator is its only writer: edit the generator, never its output. It reads the billing price table, the live catalogue and dated owner decisions.
- A price the owner has not set is absent. Other documents point at the fact source and never copy a price.
- Each entry carries its conditions: minimum volume, markets, products, text that must appear beside it. A price without its condition is a wrong price.

Before a fact or an amount enters a draft:

1. Cite the entry.
   Verify: the facts version equals the read record's.
2. Meet its conditions. A conditioned price fails closed: the plan declares a price context that meets them and the reply states them. It never sits in a flat allow list or passes as a total.
   Verify: the price context against the entry.
3. Pass the amount check at draft and at send (B1). Every amount beside a currency mark and every number per unit must equal an entry with met conditions, or a unit price times a written quantity. Under `amountPolicy` `none`, any amount refuses.
   Verify: the lint result at store and at Gate 3.
4. Read expiring facts (stock, catalogue, features, availability, capacity) in this run, no older than `liveFactMaxAgeMin`, and record each live read. An interval is not freshness.
   Verify: the read times against now.
5. Source every claim: a fact key, this cycle's system-of-record read, or a test id from the tests index. With no test on record, "works", "passes" or "fixed" becomes an offer of a paid test. [C1, C2 PROPOSED; prompt and review today]
   Verify: each reference resolves.

A refusal is fixed through the generator or becomes an owner ask. It is never reworded, split or spelled out.

| Case | Rule |
|---|---|
| Stock | yes or no per market from a live read; never a count; never "no stock" from a failed read |
| Two sources disagree | leave the number out and open a task |
| Counterparty claim we cannot check | record it `claimed, unverified` |
| Sale at a sheet price | a paid purchase or paid invoice, never a credit |
| Vendor benchmark figures | never in outbound text |

Facts whitelist (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 15): the only claims we make about ourselves, as one constant block ending in a forbidden-claims clause: no portfolio, reference, certificate, testimonial or track record is invented. It is injected verbatim into every writer and QA prompt. An intention is labelled as one.

Send-time allow-list for every claim [PROPOSED]: a claim with no fitting fact row holds the draft as `fact-not-allowed`; the fix is a fact row.

Hold if missing: no fact source holds replies with facts. `liveFactMaxAgeMin` unset means no expiring fact is stated. No facts whitelist holds outreach and partner first contact.

## 7. Self-check

Eight questions before the draft is stored. Any no means rewrite or hold. [DOCUMENTED]

1. Is every fact true and checked today?
2. Is it free of any price we would pay, money commitment or owner decision?
3. Does their part come first, and is each concession traded for a named thing?
4. Is it free of everything on the never-reveal list?
5. Is the profile note written, and in a bargaining thread is the ask the largest we can defend inside the stance?
6. Are the length and format of its matrix row met, with no promise words outside a promise row?
7. Is it polite, with no threat and no pressure after a no?
8. Are prior agreements honoured?

Verify: each yes names its evidence. A yes without evidence is a no.

## Open points

- `payer-needs-fix` has no definition in any source; it is unused until a binding defines it.
- `opted-out` is unreachable today (a suppressed sender is record-only or goes to human-handoff); the plan schema keeps it.
- The cold opener's opt-out line is appended by the outreach gate; the stored body ends on the question.
- Unset follow-up caps: no source states the effect; the strict reading applies.
