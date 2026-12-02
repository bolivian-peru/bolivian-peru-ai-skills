Owns: every feature and signal: its exact definition, its family, candidate thresholds, what it catches, its known false positives, and whether it may earn points.
Load when: reading the signal table of a report, adding or changing a feature, or explaining why an account was flagged.
Does not own: how lift, points and thresholds are computed (see [method.md](method.md), sections "Statistics" and "Score"); what to do with a flagged account (see [decision-ladder.md](decision-ladder.md)).
Status: USED ONCE on one merchant: decline pressure, processor risk score band, linkage through rarely shared IPs, top-up count, instrument churn, and the negative results listed in section 13 (see [field-notes.md](field-notes.md)). DOCUMENTED: the exact definitions below, which are what `scripts/drd_common.py` computes and the tests check. PROPOSED: device linkage (the field notes report no device result). The checks family was measured there and did not separate (about 1.4x, interval spans 1).

## 1. Rules for every feature

- Computed by `features_at(account, t)` from events strictly before `t`. Counts use the trailing window `[t - window, t)` (default 7 days) so a long-tenured account is not compared with a new one on lifetime totals. The account-level row uses `t = min(first attempt + window, first label)`.
- A missing value (no risk score, no balance table) is `None` and never fires. Unknown is not zero.
- A signal is one feature with one operator and one threshold (`risk_blocks>=1`). Candidate thresholds are listed per feature; the fit keeps at most one signal per family.
- Behaviour earns points; identity never does (section 12). `fit_weights` raises an error if an identity feature is marked scorable.

## 2. Decline pressure (family `decline_pressure`)

| Feature | Definition | Candidates |
|---|---|---|
| `risk_blocks` | attempts with outcome `blocked`, or declined with risk level `highest` | 1, 3, 5 |
| `failures` | attempts that did not succeed | 3, 5, 10 |
| `fail_gt_success` | at least two failures and more failures than successes | 1 |

Catches card cycling before the first success and between bursts. In the field notes this was the most reliable family: one or more high-risk declines caught about four in five fraud accounts at roughly 8x lift. Mastercard treats a burst of authorization requests with a high decline share on one BIN range as a BIN attack (its example: 100 or more requests in an hour with at least half declined; Security Rules and Procedures, Merchant Edition, 4 August 2026, section 6.2.2.1, https://www.mastercard.com/content/dam/mccom/shared/business/support/rules-pdfs/SPME-Manual.pdf, read 2026-12-01 through the Internet Archive copy of 2026-11-16). Stripe lists spikes of failed or blocked payments among the symptoms of card testing (https://docs.stripe.com/disputes/prevention/card-testing, read 2026-12-01).

False positives: a new customer whose bank declines a card or two; dunning retries on a subscription (Stripe notes excessive retries can look like card testing, same page). That is why one decline followed by a retry does not count as `fail_gt_success`.

## 3. Instrument churn (`instrument_churn`)

| Feature | Definition | Candidates |
|---|---|---|
| `distinct_cards` | distinct non-empty card fingerprints in the window | 2, 3, 5 |
| `prepaid` | any attempt with a prepaid card | 1 |

Mastercard recommends that wallets cap how many cards can top up one account, for example three (same manual, section 7.2, a Europe-region recommendation). Blind spot: a wallet that tokenizes the card can report the token, not the card, as the fingerprint, and Link used as its own payment method reports no card at all (see [data-contract.md](data-contract.md), section 3). Several confirmed accounts in the field notes paid only that way and every churn feature read zero for them. False positives: repeat buyers who keep two cards.

## 4. Velocity (`velocity`)

| Feature | Definition | Candidates |
|---|---|---|
| `max_attempts_1h` | most attempts inside any one-hour span of the window | 3, 5, 10 |
| `minutes_signup_to_first_attempt` | minutes from account creation to the first attempt; only defined while `t` is within the window after that attempt | at most 10, at most 60 |

Signup speed was weak in the field notes: a third of good accounts also paid within 10 minutes.

## 5. Processor risk (`processor_risk`)

| Feature | Definition | Candidates |
|---|---|---|
| `max_risk_score_success` | highest processor risk score on a successful charge in the window | the 75th, 90th, 95th and 99th percentiles of good training accounts' values |
| `elevated_success` | any successful charge the processor labelled `elevated` or `highest` | 1 |

Cut points come from the merchant's own good accounts, never from a fixed number. In the field notes successful fraud clustered just under the merchant's own block line, and a band well below that line separated far better than the processor's coarse label. Stripe states its models score only the first payment of a Billing subscription while rules run on every payment, that the score depends on the Radar plan, and that it modifies the reported score for a small subset of payments (https://docs.stripe.com/radar/risk-evaluation, read 2026-12-01). Treat the score as one feature with missing values, never as the label.

## 6. Checkout path (`checkout_path`)

| Feature | Definition | Candidates |
|---|---|---|
| `offsession_no3ds_successes` | successful off-session charges without a 3-D Secure authentication | 1, 3, 5 |
| `hidden_wallet_attempts` | attempts through a wallet with no card fingerprint | 1 |

The off-session saved-card path carried most fraud money in the field notes, but most good charges used it too, so by itself it barely separates. What it does is remove the chance to step up: Stripe states wallets and off-session payments do not support 3-D Secure (https://docs.stripe.com/payments/3d-secure/authentication-flow, read 2026-12-01).

## 7. Balance (`balance`)

| Feature | Definition | Candidates |
|---|---|---|
| `topups` | successful charges with purpose `topup` | 2, 3, 5 |
| `fast_spend_topups` | top-ups followed by a balance spend within one hour (needs `balance_events.csv`) | 1 |

Mastercard recommends wallets detect many top-ups followed by rapid transfers or spend (same manual, section 7.2). In the field notes, three or more top-ups in the first week separated (about 15x, few flagged), but spending a top-up within the hour did not: that is how good customers of a prepaid-balance product behave. Measure it on your data before believing either way.

## 8. Amount shape (`amount_shape`)

`same_amount_max`: the largest number of successful charges with the same amount in the window; candidates 3, 5. Strong in a first week, weak over long windows because repeat buyers repeat amounts.

## 9. Linkage (`linkage`)

| Feature | Definition | Candidates |
|---|---|---|
| `ip_linked_labelled` | an IP used in the window was used before `t` by another account whose label arrived before `t`, and at most `--cap-ip` accounts (default 5) had used it | 1 |
| `card_linked_labelled` | the same through a card fingerprint (cap 10) | 1 |
| `device_linked_labelled` | the same through a device id (cap 10) | 1 |
| `shared_card` | a card in the window was used before `t` by 2 to 10 accounts | 1 |

These are the only graph facts the score may use: time-safe and degree-capped. The full ring graph ([method.md](method.md), section "Rings") is hindsight and never a score input. In the field notes a rarely shared IP linked to an already-labelled account was the strongest single signal (about 20x) when it fired, but where customers use VPNs or shared networks an IP link is weaker evidence than a card link. A card shared with another account was a negative result: households, teams and agencies share cards.

## 10. Checks and history (`checks`, `refunds`, `early_warning`)

- `cvc_or_zip_fail`: any CVC or postcode check failure in the window. Mastercard lists abnormally high CVC 2 and AVS failure responses among the acquirer alerts (same manual, section 6.2.2.2). Weak in the field notes (about 1.4x, interval spans 1).
- `prior_refunds`: refunds in the window not marked as fraud.
- `efw_before`: early fraud warnings received before `t` on the account. With the default label it is zero by construction for account rows; with `--label dispute` it becomes a leading feature. In the charge replay it drives the "warning already received" rule.

## 11. Protective facts (never points)

- `paid_history_days`: days since the account's first successful charge, at `t`.
- `has_noncard_history`: a non-card payment before `t`.
- `prior_3ds_authenticated`: a 3-D Secure authenticated success before `t`.

An account with `paid_history_days >= trust_days` (cost file, default 30) or non-card history is trusted: the report never proposes friction for it, unless it is cycling cards (3 or more high-risk declines in the window), which looks like account takeover or a shared login. In the field notes no confirmed fraud account had non-card history or paid history older than about a month before its first card charge, and the exemption removed a fifth to a third of simple rules' false positives; with this few positives the upper bound of that "never" is still about one in five. No protective signal earns points: proving that something lowers risk needs far more flagged accounts than proving that it raises it.

## 12. Identity (family `identity`, never scored)

`country_mismatch` (card country differs from billing country), `disposable_email`, `webmail_email`. Reported in the lift table for context only. Who a customer is does not earn points; what an account did does. Country is a weak signal at best, and card-versus-billing mismatch was below 1x in the field notes because travellers and expatriates are common. Never add age, gender, nationality, ethnicity, religion or a stand-in for them.

## 13. Negative results to expect

From the field notes, each with an interval spanning 1 or worse than random: billing country differing from card country, free webmail, custom-domain email as a protective sign, fast spend of a top-up, hosted checkout use, CVC or postcode failure, a card shared with another account, a support ticket before the label, and "card first seen on the account less than 24 hours ago" as a rule. Print your own negative results: they stop people from deploying rules that only feel right.

## 14. Adding a signal

1. Compute it inside `features_at` from events before `t`, add the column to `FEATURE_COLUMNS`, and add a row to `SIGNALS` with its family, operator, candidates and `scorable`.
2. Add a leakage test: events after the cutoff must not change it.
3. Rebuild, refit and read its train and test lift before trusting it.

## Open points

- The field notes report no device-linkage result; device linkage is PROPOSED.
- Email-domain age, IP reputation and BIN-level features are not implemented. Recommended additions: an ASN / datacenter-or-hosting-IP flag (from an IP-to-ASN lookup) and BIN features (issuer, issuing country, card product from the first six to eight digits). Enrich first, then hash or bucket the result before it enters the export, so no raw IP or card number is stored; both would be scorable behavioural-context signals only after the usual train/test check.
