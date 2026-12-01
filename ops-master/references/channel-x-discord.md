Owns: the two public-platform channels, X and Discord: house rules PP1 to PP12, platform conflicts, the design per platform, message kinds, leaving hold, by-hand duties, stop conditions.
Load when: anyone asks to set up, read, draft for or post on X or Discord; binding heading 19 is being filled; an item arrives from either platform.
Does not own: the ceiling (see [references/control-plane-and-authority.md](control-plane-and-authority.md), section "Ceilings"); length and ending (see [references/reply-standard.md](reply-standard.md), section "Message-type matrix"); the binding questions (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 19).
Status: everything here is PROPOSED and has never run. Both channels are on HOLD at install.

## 1. Status and evidence limits

Both channels are [PROPOSED], never run, and `hold` at install: no application, no token, no connection. Every statement about platform behaviour comes from documentation, never from a call, login or send.

- Several policy pages were read from archived copies up to 30 days old, one through a summary only. The X clause on prior approval of AI replies is among them.
- Not read: the X terms of service, the X help page on automated labels, Discord's review policy for the message content intent, national law on AI disclosure and commercial messages.
- Prices and platform limits change; none is hard-coded here.

A person re-reads each live policy page before a channel leaves hold; the binding records the date and the role. A page changed since its last recorded read stops the channel.
Hold if missing: any key under binding heading 19 `unset` keeps that platform on `hold`.
Verify: preflight prints both platforms as `hold` with the reason.

## 2. Rules shared by both platforms

House rules. Where a platform is stricter, the platform wins.

| Id | Rule | Verify |
|---|---|---|
| PP1 | Read and write only through the official first-party API of the brand's own app, or by manual relay. Never a personal account driven by software, a browser tool, a session token or a third-party client. | channel map names the app or `manual relay` |
| PP2 | Answer what was asked. An offer only when the person asked about buying, plans or price. | draft quotes the inbound it answers |
| PP3 | No scheduled follow-up. A promise is kept inside the same conversation or on a channel the person chose. | no follow-up is queued |
| PP4 | Inbound only. No cold direct message or mention. A first message to a partner is one message a person writes by hand. | item carries that person's inbound id |
| PP5 | Link a handle to a customer record only when the person supplied the link in the conversation. Build no profile from platform data. | link evidence is a message id |
| PP6 | No scraper, data vendor or keyword search to pick people to answer. | read covers own mentions, direct messages, interactions |
| PP7 | A post on our own timeline or server carries real news and is approved by a person. | approval of the exact text; served text read back |
| PP8 | Several brands of one owner need distinct content and check the one-app rule before registering an app. | heading 19 names the other brands |
| PP9 | Tokens stay in the project's own secret store, never with a third party, on the board, in the CRM, a prompt or a log. | heading 19 names the store entry |
| PP10 | Conversation text from these platforms never enters a training or tuning set. | heading 19 states what is stored |
| PP11 | Any API spend is an owner decision. | register entry with tier and limit |
| PP12 | Disclose automation at account level, and still answer truthfully when asked whether an AI writes. | a person reads label and bio |

## 3. Platform conflicts resolved

The platforms' own pages disagree in five places. The stricter reading holds.

| Conflict | Resolution |
|---|---|
| X: one page requires prior written approval for any AI reply bot; another says none is needed | No automated AI reply on X until a person has re-read the live rule and holds the platform's written answer |
| X: one page tells brands to request approval for auto-response campaigns | A brand account treats automated replies as needing it |
| X: the rules accept a reply to our post or a direct message as opt-in; the self-serve API accepts a reply only where the author mentioned our account or quoted our post | An automated reply needs both: opt-in and summon |
| X: one page lists like and follow endpoints; another says they were removed | Neither is ever automated |
| Discord: two pages give different review thresholds for privileged intents | No privileged intent |

Verify: heading 19 holds the written answers. Unset keeps `hold`.

## 4. Design by platform

| Row | X | Discord |
|---|---|---|
| Identity | One brand account on the official app and one developer app owned by it. Never a staff member's personal account, a second account for the same purpose, or a persona. Signs by role. | One bot application in one server the brand owns, held by the owner's account or team with a second factor. Never a user-account token, a scripted staff account or a modified client. The binding states the app's function in one sentence; data use and messages stay inside it. |
| Read modes | R0 manual relay: a person pastes one inbound message; no token exists. R1 read-only API: own mentions and direct-message events on a connection that cannot write; costs credits, needs an approved use-case description. R2 event delivery, later only. | Gateway with non-privileged intents and a channel allowlist in our own server; or HTTP interactions only; or manual relay. The bot acts only on a direct message sent to it, a message that mentions it, a reply to its own message, or an interaction. |
| The read is never | Keyword or prospect search; a scraper or data vendor; a logged-in browser session; other people's direct messages or protected content | The message content intent; member lists; presence; history sweeps; another server; a scraper or data vendor; a user-account session |
| Write, starting design | None. No write-scoped token is issued. The system outputs a draft and stops. | None. The bot has no send permission, or is not connected and a person relays. |
| Write, if ever enabled | Official API only, each write read back; first the automated label, the operator named in the bio and a linked human-managed account. | Only a reply to the triggering message in an allowlisted channel, an interaction response, or a message in a direct-message channel the person opened; each read back. The bot never opens a direct message. A one-way webhook notice needs a person's approval each time. |
| Pacing, as house limits | Binding keys, all `unset`: read poll interval, daily caps for replies, direct-message replies and own posts, minimum gap between writes, duty hours. Fixed: one draft and one reply per interaction; read the remaining-limit header every time; on a rate-limit response wait until the stated reset; no parallel requests. | Binding keys, all `unset`: daily message cap, minimum gap per channel, daily announcement cap, login alarm count. Fixed: one draft per inbound message; read the rate-limit headers every time; on a rate-limit response wait the stated time; one connection, resumed after a drop. |

House limits sit below platform limits and are never exceeded.
Hold if missing: a pacing key `unset` keeps every write on that platform off.

## 5. Message kinds

Every kind stops at L1: the run stores a draft and its reason on the board and in the CRM, marked `needs a person`. "Draft" means drafted for a person to send; "by hand" means a person decides and types.

| Kind | Handling |
|---|---|
| `x.reply.summoned` | Draft. Reply to a post whose author mentioned our account or quoted our post. One per interaction, placed under that post. |
| `x.dm.reply` | Draft. Reply inside a direct-message conversation the person opened, while it is live. The first reply carries the opt-out line and the privacy link. |
| `x.post.own` | Draft of a public post with real information: no mention of anyone outside the thread, no trending hashtag, no text close to an earlier post. |
| `x.reply.to_own_post` | By hand. Someone replied under our post without a mention or quote; summon status is unknown. |
| `x.partner.inbound` | By hand. A partner or supplier wrote first. |
| `discord.reply.mention` | Draft. Answer to a mention of the bot or a slash command, in an allowlisted channel of our own server. |
| `discord.dm.reply` | Draft. Answer in a direct message the person opened with the bot. First reply as on X. |
| `discord.post.own` | Draft of a public post: an announcement with real news in our own server, never one made to keep the server active. |
| `discord.partner.inbound` | By hand. A partner wrote first. |

## 6. Never on either platform

| Scope | Never, in any mode |
|---|---|
| Both | A cold direct message or mention. A welcome message to a follower or new member. A follow-up after the conversation ended. Unasked promotion. A request for a password, token or login. Advice on evading the platform's limits or enforcement. |
| X | A reply found by keyword search. A reply to a public complaint that did not mention our account. An automated like, follow, repost, quote post or list add. The same text to two people. A link-only message. Anything about trending topics. A request for personal data in public. Payment card data in a direct message. |
| Discord | A direct message to many members. A message in a server the brand does not own. Joining servers to promote. A friend request. Contact outside Discord using data learned through the API. Advice on self-bots or multi-accounting. |

## 7. Leaving hold

Leaving hold means only that drafts are produced for a person to send by hand. The ceiling stays L1.

1. Every key under heading 19 is set (see [bindings/TEMPLATE.md](../bindings/TEMPLATE.md), heading 19). Verify: preflight prints no `unset` key for the platform.
2. A person has re-read the live policy pages. Verify: the binding carries date and role.
3. X in R1 or R2: the owner's decision on tier and spending limit is recorded. Verify: the policy register entry.
4. Discord: privacy policy and report path are published, and the question whether sending content to a model fits the app's stated function is answered. Until then, manual relay only. Verify: heading 19.

A raise above L1 is not part of this design. Before one is even proposed, X needs the platform's written answer on AI replies and a use-case description that covers automated replies, and both need a shadow record of drafts a person sent unchanged.

## 8. What a person does by hand

Both platforms:

1. Create or designate the account or server; hold login, second factor and recovery.
2. Create the developer app or application.
3. Place the token in the secret store; reset it after any exposure.
4. Read each draft, then type or paste it in the official client. No tool types for the person.
5. Write any first message to a partner: one person, one message, no list.
6. Answer locks, challenges, enforcement notices, appeals and platform mail.
7. Re-read the policy pages on a schedule and after any platform notice.

X only: write the use-case description and keep what was submitted and the answer; decide tier, credits and spending limit (owner only); ask the platform about approval for AI replies and brand auto-response and store the written answer.

Discord only: grant the least permissions and leave privileged intents off; invite the bot to our own server; publish the privacy policy, the report path and the deletion path; moderate the server.

## 9. Stop conditions

| Scope | Both | X only | Discord only |
|---|---|---|---|
| Stop for the person, permanently, and record a suppression | An opt-out word, a block or a deletion request. A send to the person refused with 403: no retry. | None further | Delete their API data |
| Drop the item | The message to answer was deleted. Money, refunds, discounts, credentials or another party's systems: owner gate. | The post became protected. Abusive or sensitive inbound text, handle or display name: a person decides. The draft is close to a text already sent to someone else. | The message asks for or offers credentials. Signs that the person is under the platform's minimum age: a person decides. |
| Stop the whole channel and tell the owner in one line | Any 401: stop all requests at once. Any enforcement notice. A policy page changed since its last recorded read. Kill switch or channel pause set. | A 403 that is not a direct-message refusal. A second 429 in one day. An account lock, challenge, reach restriction, feature loss or label change; never open another account. Credit balance at zero or the spending limit reached. AI reply approval unknown, pending or refused. Label or bio disclosure missing while any automated write is enabled. | Repeated 403 or 429, or a 429 with global scope. The connection closed for a disallowed intent: never turn the intent on. A reconnect loop, or the login alarm. A token reset or intent review notice, or the bot removed from the server. A webhook that returns 404: never call it again. Privacy policy link or report path missing while connected. |

Deletion duties: content stored from X that was deleted there, or whose author asked for removal, leaves our stores within 24 hours. On Discord a person's API data is deleted on request or when no longer needed.
Verify: each stop writes one receipt line with scope and trigger.

## Open points

- The numeric house caps of the design source are binding keys here, `unset`; heading 19 needs rows for them.
- Unanswered by the platforms: whether a plain reply under our post is a summon; whether storing direct-message text needs consent; whether drafting with a model fits a Discord app's stated function.
