Owns: the anonymised results from the one real run this skill was built on.
Load when: calibrating expectations before a first run, or explaining why a default exists.
Does not own: definitions (see [signals.md](signals.md)), method (see [method.md](method.md)) and any external fact (none are stated here).
Status: the method was used once on one merchant's data; the packaged scripts were written afterwards and are tested on synthetic data only. Observed once, on one dataset; nothing here is proven. These are hypotheses for your data, never benchmarks.

# Field notes from one prepaid-balance subscription merchant

A digital service sold through a prepaid balance and subscriptions, on a card processor. Six months of the merchant's own card history, analysed read-only. To keep the merchant private there are no identifiers, dates, money totals, dispute counts or dispute ratios here; proportions are rounded to the nearest 5 points or a plain fraction, lifts and intervals to whole numbers.

## 1. Setup

- Unit: an account with at least one successful card charge in the window.
- Positive label: a fraud-reason dispute or an early fraud warning on any of its charges. Between ten and twenty confirmed fraud accounts, a small minority of paying accounts. A handful of accounts with only service disputes were kept out of the positive class.
- Leakage guard: features only from events strictly before the account's first label; the main view also stops 7 days after the first card attempt.
- Validation: weights learned on accounts that started paying in the first four months, tested on those that started in the last two.
- With this few positives every interval is wide.

## 2. What the data showed

1. Fraud was concentrated: the three largest fraud accounts were about 70% of six months of fraud loss; in the worst month three accounts were all of it.
2. The checkout path enabled it but did not identify it. More than four in five fraudulent charges, about nine in ten by money, came through the saved-card off-session path, which never offers 3-D Secure; about 1 in 100 were 3-D Secure authenticated. About three quarters of good charges used the same path, so the path has no lift by itself. It removes the chance to step up.
3. Successful fraud clustered just below the block line. The processor blocked most card-cycling attempts; the fraudulent charges that got through all scored below the merchant's own block threshold, many just under it, while good charges scored near the bottom of the scale. A step-up band well below the block line separated far better than the processor's coarse "elevated" label, which covered only about 15% of fraud charges (about 2% of good ones).
4. Early fraud warnings came too late to stop charges but in time to stop disputes. About 85% of fraud disputes had a warning first, a median of about nine days earlier, and about 85-90% of fraud disputes on confirmed accounts were filed after the account's first warning. Almost no money was charged after that first warning. The lever is refunding the account's other open charges at the first warning.
5. Decline pressure was the most reliable family: one or more processor high-risk declines before the label caught about four in five fraud accounts at roughly 8x lift.
6. A quiet first week does not clear an account. The largest loss came from an account that failed card attempts for about a month before its first success and then ran its burst over two to three months.
7. Wallets that hide the card fingerprint blind instrument features. Several confirmed accounts paid only that way; every card-churn feature read zero for them, and decline pressure, warnings and IP linkage caught them instead.
8. Rings show up in a multi-link graph. One component held more than half of the confirmed fraud accounts, most of the accounts the merchant had already locked by hand, and a couple of dozen attempt-only accounts. Rarely shared login IPs and a few shared cards held it together; card links alone split it into pieces of two to six accounts.

## 3. Signals that separated (first 7 days, before the label)

| Signal | Family | Lift | 95% interval | Recall |
|---|---|---|---|---|
| IP seen by 5 or fewer accounts, shared with an already-labelled account | linkage | ~20x | 9-28x | ~30% |
| 3+ card top-ups to the balance | balance | ~15x | 5-26x | ~15% |
| 5+ processor high-risk declines | decline pressure | ~10x | 5-16x | ~50% |
| 5+ failed card attempts | decline pressure | ~9x | 5-15x | ~55% |
| 5+ distinct card fingerprints | instrument churn | ~9x | 3-19x | ~20% |
| 1+ processor high-risk decline | decline pressure | ~8x | 5-13x | ~80% |
| processor risk score in the lower-middle band or above on a success | processor risk | ~8x | 5-12x | ~80% |
| 5+ card attempts within one hour | velocity | ~8x | 4-14x | ~45% |
| the same amount charged 3+ times | amount shape | ~7x | 3-13x | ~35% |
| more failed than successful attempts | decline pressure | ~6x | 4-11x | ~70% |
| a prepaid card | instrument churn | ~5x | 2-11x | ~30% |
| 3+ successful off-session charges without 3-D Secure | checkout path | ~5x | 2-10x | ~45% |
| any attempt through a fingerprint-hiding wallet | checkout path | ~4x | 2-8x | ~45% |
| 2+ distinct cards | instrument churn | ~4x | 2-7x | ~45% |

Over longer windows "same amount repeated" loses its power because repeat buyers repeat amounts.

## 4. Signals that did not separate

- Billing country differs from card country: about 0.5x, interval spans 1.
- Free webmail: about 0.8x; a custom-domain address was not protective either (about 1.2x).
- A top-up spent from the balance within an hour: about 1.2x. Good customers of a prepaid-balance product do exactly that.
- Hosted checkout use: about 1.1x.
- First card attempt soon after signup: within 60 minutes about 1.6x while flagging more than half of good accounts; within 10 minutes about 2x while flagging a third.
- CVC or postcode check failure: about 1.4x, interval spans 1.
- A card shared with another account in the first week: about a dozen accounts flagged, none confirmed.
- A support ticket before the label: about 0.6x, interval spans 1.
- A 3-D Secure or Apple Pay / Google Pay charge as a protective sign: below 1x, intervals span 1.
- A disposable or relay email domain: about 8x from one confirmed case (interval 1-21x): inconclusive.

## 5. Protective signs and their trap

No confirmed fraud account had paid with a non-card method, or had paid history older than about a month before its first card charge; with this few positives the upper 95% bound is still about one in five. Exempting such accounts removed roughly a fifth to a third of simple rules' false positives without losing a confirmed case. The same exemption covers old accounts that suddenly cycle dozens of cards (takeover or shared login), so cap it by decline pressure. No protective signal earned points.

## 6. Rules replayed charge by charge

Each rule applied to each successful charge using only what was known before it. "Fraud loss gated" is the share of fraud loss (reversed amount plus dispute fee) on charges the rule would have stepped up or refused; "good revenue touched" is the share of good revenue that would have met the same friction. Thresholds are what this sweep found, not defaults.

| Rule | Fraud loss gated | Good revenue touched |
|---|---|---|
| step up when the processor risk score on the charge is in the lower third of the scale or above | ~90% | ~5% |
| the account had a processor high-risk decline in the last 7 days | ~85% | ~3% |
| transparent additive score, high threshold | ~85% | ~2% |
| step up at the lower-middle score band | ~70% | ~3% |
| step up at the middle score band | ~45% | ~1% |
| transparent additive score, middle threshold | ~90% | ~15% |
| 3-D Secure for every account not yet trusted | ~95% | ~60% |
| off-session saved card never 3-D Secure verified on this account | ~90% | ~55% |
| velocity caps for untrusted accounts | ~50% | ~20% |
| card first seen on the account under 24 hours ago | ~20% | ~30% |

In the worst month, holding an account once its score crossed the middle threshold would have avoided about 95% of that month's loss, and holding an untrusted account after its first high-risk decline about 90% (firing on the largest account's first day). Blocking further charges at the first warning would have saved only about 2%; refunding the account's open charges at that point would most likely have prevented that month's fraud disputes (fees and dispute count avoided; the amounts still lost as refunds).

## 7. Score, false positives, timing, economics

- Score: points = log2 of the smoothed lift, capped at 4, one signal per family, only signals whose lower 95% precision bound beat the base rate. On the later period, at the middle threshold, it flagged a handful of accounts at roughly even-odds precision (interval about 25-85%) and caught most new fraud accounts. A hypothesis, not a validated model.
- False positives: older paying accounts, about half with support history; repeat buyers keep two cards and repeat amounts. "Any successful off-session charge without 3-D Secure" flagged about three quarters of good accounts. At least two confirmed accounts looked like possible genuine customers (one subscription payer with a single card, one with a single fraud dispute among many charges).
- Timing: signup to first card attempt, a median of a few minutes for fraud (good accounts about half an hour, a third within 10 minutes); first attempt to first label, a median of about five weeks (a few days to about three months); charge to warning about two to three weeks; charge to fraud dispute about three to four weeks; about three in four warnings were followed by a dispute.
- Economics: dispute fees added roughly 40% on top of the reversed amounts; about half of the disputed charges were smaller than the fixed dispute fee; part of the reversed revenue had already been paid out to suppliers; several attempted refunds failed because the charge was already disputed.

## Open points

- One merchant, one six-month window, between ten and twenty positives.
- The packaged scripts in this folder generalise that analysis and are tested on synthetic fixtures; they were not the code of the original run.
