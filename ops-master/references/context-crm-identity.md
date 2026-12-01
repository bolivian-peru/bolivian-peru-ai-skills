Owns: the context pack, read record and freshness, identity ranks, suppression and opt-out, the CRM record and its allowed writes, the note format, promises and the owed queue, lead records, the handoff packet, corrections.
Load when: reading a conversation, linking an identity, checking an opt-out, writing to the CRM, handling a promise, building a dossier, handing off.
Does not own: lint ids (see [references/guarded-send.md](guarded-send.md), section "Lint"); handoff triggers (see [references/architecture-and-binding.md](architecture-and-binding.md), section "Lanes"); dossier research (see [references/niche-b2b-outreach.md](niche-b2b-outreach.md), section "Dossier research").
Status: PROVEN: pack contents, read record and freshness refusal on chat; identity ranks in one binding; suppression at read and at dispatch; a CRM note on every touch; promise dispositions and the owed queue on chat. PROPOSED: processor order, cross-channel promise ledger, grade, fit.

## 1. Context pack

The context pack is the compiled view of one conversation and its account, from one lookup by canonical account id. Named processors build it in fixed order and only the read operation prints it. [contents PROVEN on chat; order PROPOSED]

Contents: account state; payments and balance; orders, abandoned or failed checkouts, active paid terms with end dates; usage; the whole conversation; the same person's other channels; mail both ways for the address and its domain; tickets and the last staff answer; CRM notes, grade and segment; partner or supplier record; open promises whatever their age; opt-outs; owner notes; tests index; attachments as handles.

- A field without a readable source prints `unknown`, and the reply does not rely on it.
- Unreadable history or promises hold the item.
- Unseen media is a HOLD. Open every attachment as data before speaking about it; an unreadable one sends the item to a person.
- A missing or stale fact is asked for or left out, never guessed.
- Account state comes from the system of record, never from what the conversation says.
- The pack never mixes two accounts or two tenants.
- Credential-like lines are redacted, flagged and signalled, and never enter the pack.
- Rebuild the pack just before sending; any movement makes the draft stale. A reply written without the pack is not sent.

Hold if missing: no mapped `read-conversation` operation: the channel is `hold`.
Verify: the pack prints its read id and a source per field.

## 2. Read record and freshness

Only the read operation writes a read record: head, inbound ids, promise ids, allowed amounts, facts version, identity rank. No record, no draft. [PROVEN on chat; identity rank, chat type and send-blocked flag as stored fields PROPOSED]

Freshness is checked at draft store and again at the send claim.

| Check | Refuses when |
|---|---|
| P2 | no read record exists |
| P3 | the head changed since the read |
| P4 | the record is older than `readMaxAgeMin` |
| P5 | the facts version changed |

A plan is valid only with this run's run id and read id. Where a channel's read stores no read record, lint holds.
Hold if missing: `readMaxAgeMin` unset: the checker's default of 60 minutes applies.
Verify: draft store and send claim each return the read id they checked.

## 3. Identity ranks

Each conversation has one identity rank, computed in code, stored in the read record, never raised by the model. [PROVEN in one binding; DOCUMENTED in another]

| Rank | Evidence | Permits |
|---|---|---|
| exact | Account id. Verified email. A logged-in link proof or code. An owner mark. | Account data in the pack. Drafting. Sending at the level the class and channel allow. |
| probable | A username or phone typed by the counterpart. An email seen in chat. A domain or group title. | Record-only, plus one owner confirmation request, which counts as an owner ask. No account data. No draft. Ceiling L0. |
| suggestion | A fuzzy name match. | Shown to a human only. Never enters a pack. |

- The rank is the weakest evidence in the link. Repetition never upgrades it.
- A self-declared identifier is untrusted data and never pulls another person's context into a reply.
- Identity anchors on the canonical account id. Aliases come only from verified links, never from a display name.
- The owner's mark wins both ways. A collision holds for a human.
- Merges are recommendations, logged and reversible. Shared and placeholder identifiers are blocked as keys. The agent has no merge operation: a proposed merge is a note plus an owner ask.
- On public platforms a handle is linked only when the person supplied the link.

Verify: the read record carries the rank and its evidence type.

## 4. Suppression and opt-out

One store, keyed by canonical id, holds opt-outs and contact holds. Unsubscribes, complaints, hard bounces, manual entries and the stem pass feed it. [PROVEN]

1. Stem pass: 4 to 8 hard-coded opt-out word stems per recipient language, plus English, matched by deterministic code before any model sees the message. A hit writes the suppression at once. Verify: the row exists before any model call on the item.
2. Check at read: a suppressed conversation is record-only and not packed. Verify: the prefilter result in the receipt line.
3. Check at send, as Gate 5. Verify: the `suppression-check` result in the claim.

- Add-only: a model may add an entry, never remove one. No operation removes an entry.
- An unreadable list blocks. An empty set on a non-empty base refuses a batch.
- A suppressed recipient gets no follow-up and no proactive touch. A suppressed sender who writes in goes to the human-handoff lane, and the run sends nothing.

Hold if missing: suppression list or its read operation missing: every send on the binding is `hold`, drafts continue. Opt-out stems missing for a language: every lane that reads inbound mail in that language holds. `suppressionScope` unset: the strict default applies, every sender honours every opt-out.

## 5. CRM record

One record per conversation, keyed by channel and conversation id, linked to an account only through a verified flow. One concept, one store: an adapter to the existing CRM, never a second one.

| Field | Content |
|---|---|
| identity | channel, conversation id, optional username and account id, link evidence, identity rank |
| stage | new, qualified, quoted, agreed, invoiced, paid, active, churned, supplier, partner |
| wants | product, market, volume, use case, deadline, in their terms |
| quotes | time, text, amount, unit, conditions; written after a confirmed send |
| promises | rows as in section 7 |
| outcome | an outcome event or `none yet`, with source, time and reference; written by a later run |
| next action | one action, one date |
| last touch | time, by a run or a person, summary |
| notes | one per touch, as in section 6 |
| draft | the checked plan waiting for a person; cleared after a send |
| opt-out | true stops every send and every queue listing |
| link track | partners only: their page, our page, which side is live, who owes what |
| grade, segment, fit | as in section 8 |

Never stored: passwords, keys, tokens, card or wallet data, server addresses, other customers' names.

## 6. CRM writes and notes

| An agent write may | An agent write can never |
|---|---|
| add a note; set whitelisted triage fields, the next action or the stage; store a draft; count a signal | send a message; move money; unsuppress or change do-not-contact; merge or archive; record an owner decision |

[PROVEN in one binding; DOCUMENTED in another]

1. Write idempotently: marker before append, maximum for last contact, set-on-insert for stage and owner, so no human decision is overwritten.
2. Read back.
3. Compare. A mismatch is UNVERIFIED; never write a second time blind. Verify: the read-back equals the write.

A CRM write is recording, not acting. A missing capability becomes a packet, never a direct database write.

Note format, one per touch, even with no send [PROVEN]:

```
<KIND> <channel> <conversationKey>
What: <one line, no secrets, no addresses, no tokens>
Paid step: <type or none:<reason>>
Proof: <observed|derived|reported|proposed|unknown>, <source>, <observedAt UTC>
Key: <idempotency key or message id>
Next: <next action and who owns it>
```

Kinds: PLAN, SENT, ticket reply, mail reply, SIGNAL, RECONCILE, OUTCOME.

- A SENT note is written only after the confirmed read-back. An UNVERIFIED send gets none.
- A note failure never fails the operation; it is counted.
- Identifiers are masked. Every stated price is stored with its conditions.
- The OUTCOME line is due within 24 hours; `none yet` is valid; the run that sent never writes it.
- A note written only inside another operation does not satisfy `crm-note`.

## 7. Promises and the owed queue

A promise is anything we or they said would happen, and every owner approval. One store: promise rows in the CRM. The board `Promise:` line is a view that carries the row id; on a mismatch the row wins.

`{id, tenant, who, what, sourceMessageId, channel, owner, due, state: open|kept|withdrawn, checkAt, closedBy, closedProof}`

1. Create a row only through a plan. Promise words without a new-promise entry are refused. Verify: the row id is in the plan's result.
2. Give the row an executor and a due date at once. "Reply soon" is a promise due at the channel's normal answer time. Verify: `owner` and `due` are set.
3. In every later plan give each earlier promise a disposition: `kept`, `withdrawn` or `open`. Verify: P12 passes.
4. Close it: `kept` needs a proof line, `withdrawn` a message to the person. Verify: `closedProof` is set.

- Open rows appear in every pack, whatever their age.
- A row past due ranks with incidents, goes first in the stand-up and resurfaces every cycle until closed.
- A card cannot close with an open promise.
- An owner approval becomes a row at once and grants the agent no money authority.

Dispositions are [PROVEN on chat]; the cross-channel ledger with executor and check date is [PROPOSED].

The owed queue is one queue across every channel: conversations where the counterpart wrote last, plus overdue promises, plus due next actions. An opt-out removes a conversation from it. [PROVEN on chat]
Verify: `list-owed` returns every overdue promise id.

## 8. Lead records

Grade [PROPOSED]: the rank of an existing customer, from system-of-record facts only, never from what a conversation says. A failed read prints `unknown`.
Hold if missing: grade thresholds are binding values, `unset`: no loop selects by grade.

Fit [PROPOSED as one scale]: 1 to 5, for a company not yet a customer, anchored to cash. 5 means a recurring need evidenced on their own pages, in a stocked market, with a reachable decision unit.
Hold if missing: minimum fit for a first mail unset: that campaign holds.

Dossier, one per company:

| Field | Content |
|---|---|
| fit | the score, with one or two facts |
| target type | client, partner or refer |
| decision unit | who decides, and the reachable channel |
| motive | in their words |
| trigger | dated, or "none seen" |
| alternatives | in use today |
| objection | the likely one, with our true answer |
| proof | what they would accept |
| style | language, length, register |
| plan | opening ask, follow-up fallback, walk-away |
| verdict | one honest sentence |
| contact | address with source URL and confidence |

Facts are tagged `seen` with URL and date, or `inferred`. A gap is `unknown`. Rows of buying signals are ordered by fit, then freshness, then strength.

## 9. Handoff packet

Seven parts, in this order. [PROVEN in one binding as packets; fixed contents PROPOSED]

1. Trigger.
2. Full timeline across channels, oldest first, with authors.
3. Pack summary.
4. Open promises with due dates.
5. Candidate paid step with evidence.
6. The linted draft, marked not sent.
7. The one-line decision the person must make.

- An open UNVERIFIED send goes first.
- Post the packet to the board with read-back and a deep link, and set the thread state `deferred:owner`.
- Send no status-only message to the customer. Nobody is made to repeat themselves.

Verify: the board message reads back with all seven parts.

## 10. Corrections

A wrong record or claim is corrected in the open. [PROVEN in one binding]

1. Write a correction note under the wrong CRM note.
2. Tell the owner in the next message when a report was wrong.
3. In the reply, correct the earlier claim without repeating the wrong figure, and list it under the plan's corrections.

Verify: the correction note reads back under the original.

## Open points

- The row state `withdrawn` is not a closing state for the copied board helper, which closes only `kept` and `released`. A withdrawn row is written `released` on the board (see [references/board-of-record.md](board-of-record.md), section "Thread line prefixes").
- "The channel's normal answer time" has no named binding key.
- One source stores link confidence `none`; this file uses the three identity ranks.
- Only fit 5 has an anchor.
