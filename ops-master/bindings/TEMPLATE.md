# Binding template

Copy this file once per worker, name it after the tenant and fill it. No brand binding ships with the skill. How to fill it: see [bindings/README.md](README.md).

1. Write what is built and deployed, and date it. Name the role that read each value.
2. A value that was not read is `unknown`. A value nobody set is `unset`, with a reason. A blank cell is a missing key.
3. Names and locations only. Never a secret, token, phone number, chat id, address or customer datum.
4. Code wins over this file.
5. Nothing is copied from another binding.
6. Keep the twenty headings in this order. Headings 1 to 14 are [PROVEN in two filled bindings]. Headings 15 to 20 are [PROPOSED].
7. "Grade or source" takes a proof grade (`observed`, `derived`, `reported`, `proposed`, `unknown`) or the name of the source.
8. "Hold if missing" gives the short effect of a missing, unreadable or `unset` key. The summary at the end is the rule. An effect the summary does not list is the fail-closed reading and is [PROPOSED].

## 1. Identity and scope

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `tenant` | | | no run |
| `dateRead`, `readByRole` | | | binding undated: no run |
| `sources` | | | |
| `productSummary` (one line) | | | |
| `systemOfRecord` | | | no account data, no outcome |
| `dispatcher` per channel (the one authoritative sender) | | | that channel |
| `nonAuthoritativeCopies` | | | |

## 2. Status snapshot

One row per control and per channel, read in this cycle.

| Control or channel | Value | Proof grade | Source | observedAt |
|---|---|---|---|---|
| Kill switch | | | | |
| Loop pauses | | | | |
| Campaign pauses and halts | | | | |
| Send pause | | | | |
| Approval window | | | | |
| Autosend list | | | | |
| Audit log | | | | |
| Selftest | | | | |
| Last cycle of each worker | | | | |
| Each campaign authorization | | | | |

Hold if missing: an unread control counts as paused.

## 3. Channel map

| Channel | Read operation | Write operation | Sending identity | Consent to automation (date, role) | As built | Level today | Ceiling | Session rule |
|---|---|---|---|---|---|---|---|---|
| Mail replies | | | | | | | | |
| Tickets | | | | | | | | |
| Proactive mail | | | | | | | | |
| Outreach mail | | | | | | | | |
| Telegram private | | | | | | | | |
| Telegram groups | | | | | | | | |
| Public posts | | | | | | | | |
| X | | | | | | | | |
| Discord | | | | | | | | |

Hold if missing: no write operation or no observed session, the channel is `hold`. No recorded consent, L0. A level as built above the core ceiling needs a deviation row.

## 4. Verb map

Every contract operation is a row. A missing verb is written `none (packet)` with the reason. Code wins over this table. Names are fixed; the last sixteen are [PROPOSED].

| Contract operation | Project verb | Cap and cap source | Notes |
|---|---|---|---|
| `guard` | | | May be a documented ordered list of pause reads. Any failed read counts as paused. |
| `control-status` | | | Read-only. |
| `heartbeat` | | | |
| `snapshot` | | | |
| `attention-delta` | | | |
| `channel-status` | | | |
| `list-owed` | | | |
| `read-conversation` | | | |
| `read-media` | | | |
| `lint` | | | If `none`, the binding's own checker inside `store-draft` is the control. |
| `store-draft` | | | |
| `approve` | | | Human only. |
| `send` | | | |
| `read-back` | | | |
| `delete-own` | | | |
| `crm-note` | | | Standalone. A note written inside another verb does not satisfy it. |
| `crm-triage` | | | |
| `signal` | | | |
| `board-read` | | | |
| `board-post` | | | |
| `standup` | | | |
| `owner-alert` | | | |
| `suppression-check` | | | |
| `quota-read` | | | |
| `release-marker` | | | |
| `live-state-note` | | | |
| `provider-record-read` | | | |
| `sent-log-read` | | | |
| `outcome-read` | | | Billing and auth events for one exact identity. |
| `stock-read` | | | |
| `supply-gap-read` | | | |
| `refusal-read` | | | |
| `receivables-read` | | | |
| `candidate-claim` | | | |
| `supplier-thread-list` | | | |
| `device-qualification-read` | | | |
| `supply-batch-draft` | | | |
| `supply-batch-run` | | | |
| `learn-fact` | | | |
| `register-read` | | | Policy register entries. |
| `decision-post` | | | Owner ask or decision card. |
| `promise-write` | | | |
| `promise-list` | | | Open and overdue rows. |
| `opt-out-add` | | | Add only. |
| `unqueued-inbound-read` | | | Inbound outside the queue's categories. |
| `link-verify` | | | |
| `roster-store` | | | |
| `roster-read` | | | Roster, hash and approval. |
| `campaign-status` | | | Authorization, pause and halt. |
| `outreach-register-write` | | | |
| `ledger-read` | | | Send ledger counts and history. |
| `public-post` | | | The one wrapper. |
| `brief-post` | | | |
| `selftest-read` | | | |
| `checkout-read` | | | Abandoned and failed checkouts. |

Loop map. Under each row add one line `Worst action:`.

| Loop | Required operations | State | Reason |
|---|---|---|---|
| | | | |

Hold if missing: a loop with an unmapped required operation is `hold` and writes one packet.

## 5. Stores and state files

| Store or file | Location (name only) | Grade or source | Hold if missing |
|---|---|---|---|
| Kill switch | | | everything |
| Loop pause | | | everything |
| Send pause | | | every send |
| Approval window | | | L1 at most |
| Autosend list | | | no L3 |
| Policy register | | | L0 everywhere |
| Suppression list | | | every send |
| Opt-out stems | | | inbound mail lanes, per language |
| Denylist | | | draft and send |
| Skip list | | | chat reads |
| Fact source and generator | | | replies with facts |
| Read records | | | no draft |
| Approvals | | | every send |
| Counters | | | every send |
| Audit log | | | every write |
| Heartbeat | | | record a gap |
| Pending-mail queue | | | mail overflow refused |
| Decision log | | | record a gap |
| Send ledger | | | proactive and outreach |
| Public-post wrapper | | | public posts |
| Outreach register | | | outreach |
| Journal | | | outreach |
| Dossiers | | | outreach |

## 6. Authority matrix

No empty cell. A blank level is L0. Prefilled ceilings are core values from [references/control-plane-and-authority.md](../references/control-plane-and-authority.md), section "Ceilings"; a binding may only lower them.

| Action category | Level today | Ceiling | Approver | Cap | Evidence required | Recheck at dispatch | Enforced where |
|---|---|---|---|---|---|---|---|
| Read | | | | | | | |
| Record | | | | | | | |
| Draft | | | | | | | |
| Send reply (one row per class) | | `info`, `support`: L3. `money`, `supply`, `partner`: L2 | | | | | |
| Follow-up | | | | | | | |
| Proactive | | L1 | | | | | |
| First contact | | L1 | | | | | |
| Bulk or campaign | | L1 | | | | | |
| Money action | | L1 | | | | | |
| Grant or trial | | L1 | | | | | |
| Partner vetting and listing change | | | | | | | |
| Production change | | | | | | | |
| Public post | | L1 | | | | | |
| Suspend or reinstate | | L1 | | | | | |
| Role or auth change | | L1 | | | | | |
| Delete data | | L1 | | | | | |
| Infrastructure power or destroy | | L1 | | | | | |
| Legal statement | | L1 | | | | | |
| Lift a named pause | | L1 | | | | | |

- Capped money powers of this run, or "none":
- Approver configured and tested, yes or no:

Hold if missing: approver not configured, the channels that need it are `draft-only`. "Enforced where" naming only a prompt, that row is L1 and a Known gaps row.

## 7. Voice and lint profile

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `voiceReference` (pointer) | | | |
| `planVersion` and fields as built | | | fewer fields than the schema: a gap |
| `lintProfile` (one JSON object) | | | draft and send |
| `amountPolicy` per message type | | | `none` applies |
| `holdingLines` for owner-gated topics | | | lines stay empty |
| `coveredLanguages` | | | sends in other languages |

## 8. Offers, paid steps and outcome sources

| Account state | Paid step | Type | Offer source | Outcome source |
|---|---|---|---|---|
| | | | | |

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `offerListSource` | | | no paid step is proposed |
| `starter`, `anchor` (names, live source) | | | |
| `cashSourceLedger` | | | renewal and failed-payment loops |
| `outcomeEvents` | | | that step type is not offered |

## 9. Follow-up caps and breaker thresholds

Each key takes a value or `unset`. The core invents no threshold.

| Key | Value | Source | Effect when unset |
|---|---|---|---|
| `humanWroteWindowHours` | | | sends on that channel hold; drafts continue |
| `perHourSendCeiling` | | | no promotion to L3 |
| `perChatPerDayCeiling` | | | no promotion to L3 |
| `staleWaitDays` | | | the checker's default |
| `greetingQuietHours` | | | record a gap |
| `readMaxAgeMin` | | | the checker's default |
| `liveFactMaxAgeMin` | | | expiring facts are not quoted |
| `proactiveQuietDays` | | | the proactive lane holds |
| `contactFloorHours` | | | the core floor of 48 hours |
| `boardMessageLimit` | | | only the four-line summary is posted |
| `sampledReviewRate` | | | no promotion to L3 |
| `classEditRateLimit` | | | no promotion to L3 |
| `classRefusalRateLimit` | | | no promotion to L3 |
| `graduationMinDrafts` | | | no promotion to L3 |
| `graduationMinUneditedRate` | | | no promotion to L3 |
| `graduationMinDays` | | | no promotion to L3 |
| `outcomeMinSample` | | | outcome rate printed, never a gate |
| `unverifiedBreakerCount` | | | no promotion to L3 |
| `mailBreakerThresholds`: bounce rate, window, minimum count, opt-outs per 24 hours, complaint hard stop | | | breaker not armed; bulk mail holds |
| `suppressionScope` | | | strict: every sender honours every opt-out |
| `attributionWindowDays` | | | outcomes are not attributed |
| `snapshotStaleHours` | | | no snapshot counts as fresh |
| `briefMaxDecisions` | | | three |

The graduation keys may only tighten the core floor.

## 10. Schedule and harness

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `launcher` | | | no unattended run |
| `intervals` | | | |
| `modePriority`, `modeMap` | | | |
| `modelAndEffort` | | | |
| `perCallBudget`, `perRunBudget`, `wallClock` | | | no unattended run |
| `usageBackoff` | | | record a gap |
| `secondReviewerRoute` | | | unattended sends hold |
| `heartbeatWatcher` | | | record a gap |
| `permissionAllowDeny` (summary) | | | no unattended run |

## 11. Rule precedence

The stricter rule wins. Then, in order, this binding's sources:

| Rank | Source | Location (name only) |
|---|---|---|
| 1 | Checks enforced in code | |
| 2 | Core Never list and ceilings | |
| 3 | Policy register | |
| 4 | Binding values | |
| 5 | Policy files and channel briefs | |

Hold if missing: any missing key fails preflight.

## 12. Known gaps

| Id (GAP-n) | Kind (gap or deviation) | What | Blocks | Closing condition |
|---|---|---|---|---|
| | | | | |

For a deviation add: level as built, core ceiling, register id and date, scope.

Hold if missing: no gaps table, every channel is `draft-only`.

## 13. Migration status

| Stage or cutover | State | Date |
|---|---|---|
| Stage 0 | | |
| Stage 1 | | |
| Stage 2 | | |
| Stage 3 | | |
| Stage 4 | | |
| Stage 5 | | |
| Cutover 1a, regression suite | | |
| Cutover 1b, lint parity | | |
| Cutover 1c, tick prompt | | |

Hold if missing: an undated cutover keeps the binding's own checker and prompts authoritative.

## 14. Owner decisions pending and declined

| Pending ask | Recommendation | Default if silent |
|---|---|---|
| | | nothing happens |

- Declined asks, never to re-ask:
- Incident index (catalogue id, this project's record):

## 15. Facts whitelist and standing commercial rules

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `factsWhitelist`: one constant block ending in a forbidden-claims clause | | | outreach, partner first contact |
| `standingRules`: what we pay for, what we trade, the list-price rule | | | bargaining threads go to an owner ask |
| `exchangeAssets` for G1 to G6, `exchangeAsks` A1 to A4 | | | no exchange is proposed |
| `neverRevealList` | | | |
| `declinedUses` | | | |
| `signatureRoles` | | | sends |
| `managementDecidesWording` | | | lines stay empty |

## 16. Sales loops

| Loop | Trigger source | Eligibility | Campaign authorization id | Cap | Quiet period | Offer | Coupon grant id or none | Outcome event | State |
|---|---|---|---|---|---|---|---|---|---|
| Renewal | | | | | | | | | |
| Failed payment | | | | | | | | | |
| Activation | | | | | | | | | |
| Win-back | | | | | | | | | |
| Upsell | | | | | | | | | |
| Abandoned checkout | | | | | | | | | |

Hold if missing: the proactive lane holds. A loop with any blank cell holds.

## 17. Partner program

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `partnersPageLocation` | | | listing changes |
| `linkCrawlOperation`, `linkCrawlSchedule` | | | no listing is called live |
| `vettingDeclineList` | | | listing changes |
| `listingRules` | | | listing changes |
| `contentExchangeAssets` | | | exchange proposals |
| `communityAdRule`, or none | | | |
| `standingPartnerEntries` (register ids) | | | every partner question is an owner ask |

Hold if missing: listing changes and exchange proposals hold. Partner replies stay `draft-only`.

## 18. Outreach campaigns

One block per campaign. Any `unset` key holds that campaign.

| Key | Value | Grade or source |
|---|---|---|
| `slug` | | |
| `niche` | | |
| `market`, `language` | | |
| `offer` | | |
| `campaignAuthorization`: register id, date, scope, window, maximum items, escalation contact | | |
| `sendingIdentity`, `sendingDomain` | | |
| `dataSources` | | |
| `addressVerificationMethod` | | |
| `dailyCap`, `ramp` | | |
| `minFitForFirstMail` | | |
| `footer`: opt-out line, legal entity and contact, legal basis, data-source disclosure | | |
| `optOutStems` per language | | |
| `breakerThresholds` | | |
| `registerLocation`, `ledgerLocation` | | |
| `milestoneThresholds` | | |
| `attributionWindowDays` | | |

Country rules table. A country with no row is out.

| Country | Rule | Allowed, yes or no | Date checked | Checked by (role) |
|---|---|---|---|---|
| | | | | |

## 19. Public platform channels

Any `unset` key keeps that platform on HOLD.

| Key | What to record | Value |
|---|---|---|
| `accountOwner` | Owner of each account by role; who holds login, second factor and recovery | |
| `tokenLocation` | Where each token lives, by name; who can read it; rotation | |
| `reviewer` | Who reviews drafts and sends by hand, in which hours; the escalation | |
| `optOutAndPrivacy` | Opt-out words, suppression location, privacy policy URL | |
| `storage` | What conversation content is stored, for how long; deletion procedure | |
| `handleLinkRule` | When a handle may be linked to a customer record | |
| `refusedTopics` | Topics the channel refuses | |
| `otherBrands` | Other brands of the owner on the platform; how content differs | |
| `nationalRules` | National rules on AI disclosure and commercial messages | |
| `policyPagesRead` | Date each policy page was last re-read, and by which role | |

| X key | What to record | Value |
|---|---|---|
| `x.handle` | Which handle; new or existing | |
| `x.readMode` | R0, R1 or R2; where it runs | |
| `x.tierAndSpend` | API tier and spending limit, as an owner decision | |
| `x.useCase` | The use-case description as submitted, and the answer | |
| `x.writtenApproval` | Written approval for AI replies and for brand auto-response; where it is kept | |
| `x.summonRule` | Whether a plain reply under our post counts as a summon | |
| `x.appOwnership` | App owned by the brand account; the only app for this use | |
| `x.labelAndBio` | Label state, bio wording, linked account | |
| `x.dmConsent` | Consent for storing DM text | |
| `x.linkPolicy` | When a draft may carry a link | |

| Discord key | What to record | Value |
|---|---|---|
| `discord.server` | Which server; who owns it and holds admin roles | |
| `discord.app` | Application and bot; who can reset the token | |
| `discord.statedFunction` | The app's stated function in one sentence | |
| `discord.allowlist` | Channel allowlist and exact permissions | |
| `discord.intents` | Confirmation that no privileged intent is enabled | |
| `discord.readMode` | Gateway, HTTP interactions only, or manual relay | |
| `discord.privacy` | Privacy policy, report path, deletion path, storage | |
| `discord.modelUse` | Whether sending content to a model is within the stated function | |
| `discord.announcements` | Who approves; what counts as real news | |
| `discord.partnerRoute` | The route for partner contact | |

## 20. Boards and reporting

| Key | Value | Grade or source | Hold if missing |
|---|---|---|---|
| `operationsBoard` (API pointer by name) | | | board posts |
| `cardStatuses` in order | | | health findings unclassified |
| `streamIndexLocation` | | | |
| `otherBoards`: separate systems this binding never writes to | | | |
| `briefDestination`, `briefTime` | | | the owner brief |
| `weeklyReviewDay` | | | |
| `standupLocation` | | | |

## Hold-if-missing summary

| Missing, unreadable or unset | Effect |
|---|---|
| Channel write operation, or session not observed | That channel is `hold`. |
| Suppression list, send pause, approval store, or no operation to read them | Every send on this binding is `hold`. Drafts continue. |
| Human-wrote window | Sends on that channel are `hold`. Drafts continue. |
| `approve` operation for a channel | That channel is L1 at most. |
| Lint profile, denylist, or a denylist with no term | Draft and send are `hold` on the channels that use them. |
| `lint` operation | The binding's own checker inside `store-draft` is the control. |
| `guard` operation and no documented ordered pause reads | Every channel and loop is `hold` for an unattended run. |
| Approver configuration | Channels needing that approver are `draft-only`. |
| Fact source | Replies with facts are `hold`. Record-only continues. |
| Outcome source for a paid-step type | That type is not offered. |
| Suppression scope | The strict default applies. |
| Cash-source ledger | The renewal and failed-payment loops are `hold`. |
| Any key under Rule precedence | The binding fails preflight. |
| Sampled review rate, class edit or refusal limits, chat send ceilings, UNVERIFIED breaker count, any graduation key | No promotion to L3. |
| Mail breaker thresholds | The breaker is not armed and bulk mail is `hold`. |
| Board message limit | Only the four-line receipt summary is posted. |
| Outcome minimum sample | The outcome rate is printed and never a gate. |
| Heading 15 facts whitelist | Outreach and partner first contact are `hold`. |
| Heading 16 | The proactive lane is `hold`. |
| `proactiveQuietDays` | The proactive lane is `hold`. |
| Heading 17 | Listing changes and exchange proposals are `hold`. Partner replies stay `draft-only`. |
| Any heading 18 key | That campaign is `hold`. |
| Any heading 19 key | That platform stays on HOLD. |
| Heading 20 board pointer | Board posts are `hold`. The run writes a local receipt and one packet. |
| Opt-out stems for a language | Every lane that reads inbound mail in that language is `hold`. |

## Conformance checklist

Preflight passes only when all fourteen hold.

1. One binding is loaded.
2. Twenty headings, in order.
3. Every key is present, or `unset` with a reason.
4. Every ceiling is within the core Ceilings table.
5. The autosend list is consistent with the levels.
6. Controls and status operations were read in this cycle.
7. Lint profile and denylist are readable.
8. Every contract operation is mapped.
9. Nothing is copied from another binding.
10. Every row above a ceiling has a deviation row.
11. Every campaign authorization is dated and scoped.
12. A country rules table exists for every campaign.
13. Public platforms are on HOLD unless heading 19 is complete.
14. Rule precedence is complete.

Verify: the preflight table in the receipt, with a proof grade per row.
