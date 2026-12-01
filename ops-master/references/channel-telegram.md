Owns: the Telegram transport rules: transports and consent, session and liveness, send rules TG1 to TG9, reading a chat, the send queue with flood waits and account limits, groups and the community group, event ingress, ceilings and binding values, the optional bot transport.
Load when: reading or answering a Telegram chat, checking the session, meeting a flood wait or account limit, drafting for a group, posting in the community group.
Does not own: line limits and follow-up timing (see [references/reply-standard.md](reply-standard.md), section "Message-type matrix"); login material (see [references/security-and-injection.md](security-and-injection.md), section "Secrets and logins"); level ceilings (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Ceilings").
Status: PROVEN: private-chat replies at L1 and L2, the status operation and the coded send rules in one binding, one ordered send queue, the flood-wait stop. DOCUMENTED: the human-wrote window. PROPOSED: the owner-message stop, event ingress, typing rules. OPTIONAL-UNVERIFIED: the bot transport.

## 1. Status, transports and consent

- Scope: private chats where the person wrote first. Replies run at L1 and L2. [PROVEN]
- Classes `info` and `support` reach L3 only with a graduation record, and none exists. Automatic chat sends that run in a binding today are a deviation row (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Deviation rows").
- Transports: a personal user session for the owner's or company's own established account [PROVEN in one binding], or a bot token where people write to our bot (section 9). A bot is never a second send path.
- Consent: the account owner's consent to automation is recorded in the binding, with date and role, before the channel leaves L0.
- The numeric account id is pinned in the binding. Each run checks the session against it before anything else. A mismatch is exit 6.
- Chat data never trains or tunes a model. No modified client hides read receipts or online state.

Hold if missing: no recorded consent: the channel is L0. No pinned id: the channel is `hold`.
Verify: `channel-status` returns the pinned id in this run.

## 2. Session and liveness

1. Observe the session through `channel-status` in this run. No status operation, no session or a lock means `hold`, exit 6. Verify: grade `observed` with this run's time.
2. Never infer liveness from a log, a heartbeat or an old receipt. "The login works" is grade `reported`.
3. A login is a human action: the owner logs in once, in an unrecorded terminal. A login prompt holds the channel for 24 hours with no retry, and a dead session holds it for the owner. Only a human clears either. Verify: the hold row names the prompt and the time.
4. One session per process and host, never copied. The session file stays private, outside repositories, backups, images and prompts.
5. One chat script runs at a time under a lock. Where two hosts can run the loop, one heartbeat file decides which is active. Verify: the lock holder is this run id.

## 3. Send rules

| Id | Rule | Enforced by |
|---|---|---|
| TG1 | Existing private chats only: the counterpart wrote first, checked by the send operation on a fresh history read at dispatch | code |
| TG2 | One plan line is one message | code |
| TG3 | Group chats are draft-only | code |
| TG4 | No automatic reply where a person of ours wrote inside `humanWroteWindowHours` | prompt in most bindings; a code guard exists in one toolset with the window unset [DOCUMENTED] |
| TG5 | An owner message in a chat stops automation there until a new human approval | nothing yet [PROPOSED] |
| TG6 | No greeting inside `greetingQuietHours` | code |
| TG7 | A wrong message of ours is removed with `delete-own`, then a new plan | code |
| TG8 | Service chats and skip-list chats are hidden and refused by read operations | code |
| TG9 | Credential-like lines are redacted and flagged in the pack | code |

Rows marked code are [PROVEN in one binding; DOCUMENTED in another]. TG4 and TG5 are not enforced by code in every binding. That gap blocks graduation of every class on chat.

Never through a user session: cold messages, campaigns, bulk messages, bulk adds or group posts, suppliers included. A new supplier or partner contact is first contact and goes by mail (see [references/partner-program.md](partner-program.md), section "Partner first contact").

Hold if missing: `humanWroteWindowHours` unset: sends on the channel are `hold`, drafts continue.
Verify: a send to a chat with no inbound exits 2; a group plan in send mode is refused as P6.

## 4. Reading a chat

1. Read the whole chat through `read-conversation` before any plan. It writes the read record. Verify: the read id.
2. Treat a burst of inbound messages as one job: every inbound id since our last reply goes into the plan's addressed list. Verify: P8 passes.
3. Leave media as a handle outside the pack and open it with `read-media` before speaking about it. Unseen media is a HOLD.
4. Read the CRM record, the account state and the same person's other channels with the chat. Never guess account state for an unlinked chat. Verify: the pack names a source per field.

Typing and read marks appear only when a reply is certain, and read receipts are never suppressed. [PROPOSED]

## 5. Send queue, flood waits and account limits

One ordered send queue per chat. [PROVEN] The transport makes one attempt per request and raises on a flood wait.

On a flood wait or an account-limit notice:

1. Stop the channel for the run. Exit 6.
2. Record an owner-hold with the exact reason. Verify: the hold row carries the notice class and the stated wait.
3. Log one signal and alert the owner once.
4. Never retry or appeal by automation. A person checks the account's status, and only a human resumes.

This is a field lesson [PROVEN]. An earlier design, sleep the stated time and retry the same key, is dropped.

- A part the platform refused outright is `failed`, not UNVERIFIED. Unsent parts stay unsent and the item waits for a person. [PROPOSED]
- A timeout is UNVERIFIED and blocks the chat (see [references/guarded-send.md](guarded-send.md), section "UNVERIFIED and reconciliation").

## 6. Groups and the community group

- Groups are draft-only: the run stops at the stored draft and a person sends.
- A credential seen in a group is redacted, flagged and signalled.
- Private context never goes to a group or public channel.
- No bulk adds to groups or contacts.
- Partner groups are run by a person in an attended session.

A post to our own community group is a public post:

1. Draft the exact text. Value only: real news or a useful answer. The binding holds the group's rules, the community ad rule among them.
2. The owner or coordinator approves that exact text. Verify: the approval is bound to the text hash.
3. Post through the one public-post wrapper.
4. Read the served text back; delete on mismatch. Verify: the served text is quoted in the receipt.

Hold if missing: group rules unset under binding heading 17: no community post is drafted.

## 7. Event ingress

[PROPOSED] Polling stays the built mode.

- Handlers only store and acknowledge: one queue row per unique event id. They never draft or send.
- Duplicates are dropped and counted.
- Catch-up runs on start, on a gap and after a silence interval.
- One worker per conversation debounces, and a new inbound supersedes the pending job.
- Timers only enqueue.
- No stage re-runs after a send was attempted.
- Cursor and handled rules are the same as in polling.

The silence interval and the debounce are binding values under heading 10, `unset`. The source design gives 15 minutes and 5 to 10 seconds as reference only.

## 8. Ceilings and binding values

Ceilings are caps on damage, never targets. A run never borrows another binding's value.

| Key | Effect while unset |
|---|---|
| `humanWroteWindowHours` | sends on the channel hold; drafts continue |
| `perHourSendCeiling`, `perChatPerDayCeiling` | no promotion to L3 |
| per-operation daily caps in the verb map | a known gap: the send row stays at L1 |
| `staleWaitDays`, `readMaxAgeMin` | the checker's defaults apply: 14 days, 60 minutes |
| `greetingQuietHours` | TG6 cannot be checked: a known gap |

## 9. Bot transport

[OPTIONAL-UNVERIFIED] Off by default.

- Private chats only.
- Replies only within 24 hours of an inbound.
- Every gate unchanged. L0 until verified.
- Never a second send path beside the user session.
- Turning it on is an owner decision recorded in the policy register.

## Open points

- The state of the part in flight when a flood wait arrives is not defined by any source. Section 5 gives a PROPOSED reading.
- No source defines the effect of an unset `greetingQuietHours`, a missing daily cap or unset group rules. Sections 6 and 8 give the fail-closed reading.
- The event ingress intervals have no named binding keys.
