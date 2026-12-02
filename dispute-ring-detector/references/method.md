Owns: the research design: framing, labels, label maturity, windows, the leakage guard, the time split, the statistics (Wilson intervals, lift, smoothing), score construction, cost-based thresholds, the money replay, the refund value, ring discovery and small-sample rules.
Load when: SKILL.md steps 0, 2, 3, 4 and 5, or whenever a number in a report needs defending.
Does not own: feature definitions (see [signals.md](signals.md)); actions (see [decision-ladder.md](decision-ladder.md)); network thresholds (see [monitoring-thresholds.md](monitoring-thresholds.md)).
Status: the method was used once on one merchant's data; the packaged scripts were written afterwards and are tested on synthetic data only. USED ONCE in that analysis: the fraud label and the service-dispute exclusion, the leakage guard, the time split, Wilson lift tables, the log2-lift additive score, the per-charge replay, multi-link ring components. DOCUMENTED: as implemented in the scripts and tested on synthetic fixtures. PROPOSED: the other exclusion states, the measured maturity lag, the trailing window everywhere, the excess-hits selection, cost-chosen thresholds, the hold precision floor and the ring classes (designed after the one real run).

## 1. Frame

Write these five lines before reading any data, and put them at the top of the report:

1. Question: which accounts, cards and rings produced the fraud disputes, what would have stopped them, and what to do now.
2. Unit: the account. Cards, devices and IPs are linkage, not units.
3. Positive: an account with a fraud-reason dispute or an early fraud warning on any charge (`--label efw_or_dispute`), or disputes only (`--label dispute`, which turns warnings into a leading feature).
4. Negative: a mature account with no label, no service dispute, no fraud refund and no fraud lock.
5. Cost: what a missed fraud charge costs and what friction on a good customer costs (section 8), in the merchant's own numbers.

## 2. Labels [USED ONCE: fraud label, service-dispute exclusion; PROPOSED: the other exclusions]

Three states, never two:

| State | Rule |
|---|---|
| `fraud` | first fraud dispute or warning at `label_at` |
| `good` | mature and none of the exclusions below |
| `excluded` | `no_success` (never paid), `service_dispute_only`, `refunded_as_fraud_without_label`, `locked_without_label`, `immature` |

Service disputes (subscription cancelled, product not received) are a different problem; keeping them as negatives or positives both bias the score. Accounts the merchant already judged as fraud without an external label are neither.

Label noise is real: expect a few labelled accounts that look like genuine customers (long paid history, one fraud charge), which is first-party misuse. Visa defines friendly fraud as a cardholder disputing a legitimate purchase they or their household made, as opposed to third-party fraud with stolen credentials (https://corporate.visa.com/en/solutions/visa-protect/insights/friendly-fraud.html, read 2026-12-01). The report lists these accounts for review instead of refunding them automatically.

## 3. Label maturity [PROPOSED]

A new account with no label yet is unknown, not good: warnings and disputes arrive weeks after the charge. `maturity_days` is the 90th percentile of first-success-to-label lag, measured only on training-period accounts (the earliest two thirds by first successful charge) whose first charge is at least the 120-day dispute window before the end of the data, so every label they could get has had time to arrive. It is clamped to a floor of 60 days (`floor`, configurable) and a ceiling of 120, and is 120 days when fewer than 5 such labelled accounts exist. Changed after review: the earlier version took the percentile over every already-labelled account, including the test period and recent accounts whose slow labels had not arrived yet; that right-censoring biased the lag short (on the synthetic sample 56 days before, 111 after) and let immature accounts in as `good` (Stripe states the dispute window is typically 120 days: https://docs.stripe.com/disputes/how-disputes-work, read 2026-12-01). Accounts whose first success is later than `data_end - maturity_days` are `immature`: kept out of fitting and testing, still scored for the live list.

## 4. Windows and the leakage guard [USED ONCE: the guard; PROPOSED: one trailing window everywhere]

- Every feature reads only events strictly before its cutoff. `features_at` records the times of the raw source events each family actually used (attempts, refunds, early warnings, balance spends, the first non-card payment, the moment each IP, card or device link became knowable, and any `EXTRA_FEATURES` family) and, after all features are computed, `guard_before` raises `LeakageError` if any of them is at or after the cutoff. Changed after review: the guard used to run on events already sliced to before the cutoff, so it could never fire; a test now injects a leaking feature and an off-by-one slice and expects the error.
- Account rows: cutoff `min(first attempt + window, label_at)`. Charge rows: the charge's own time (the charge itself is excluded). Live rows: the end of the data.
- Counts use the same trailing window everywhere, so weights fitted on first-week rows mean the same thing on a long-tenured account's charge.
- Another account's label counts as linkage only after it arrived (`LinkIndex.linked_to_labelled`).
- `--as-of` drops every event at or after a date: rerun the whole pipeline as of last month and compare with what actually happened.

## 5. Time split [USED ONCE]

Order mature accounts by first successful charge. The first two thirds (`--train-frac`) are train, the rest test. Signals, points and thresholds are chosen on train only; the report's precision, recall and money figures are test figures. Never tune on the accounts you report: if you change a feature after reading test results, the next test needs new data (a later `--as-of` window).

## 6. Statistics [USED ONCE]

- Base rate `p0` = positives / accounts in the split. Every rate prints numerator, denominator and a 95% interval.
- Precision of a signal: Wilson score interval (Wilson 1927, https://doi.org/10.1080/01621459.1927.10502953). NIST describes it as recommended by Brown, Cai and DasGupta (2001) and Agresti and Coull (1998); its lower limit cannot be negative (NIST/SEMATECH e-Handbook 7.2.4.1, https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm, read 2026-12-01). Agresti and Coull: https://doi.org/10.1080/00031305.1998.10480550. Brown, Cai and DasGupta: https://doi.org/10.1214/ss/1009213286.
- Lift = precision / `p0`; its interval is the precision interval divided by `p0` (`p0` treated as fixed, which understates width a little).
- Recall gets its own Wilson interval over the positives.
- Use precision and recall, not ROC curves: on rare positives the precision-recall view is the informative one (Saito and Rehmsmeier 2015, https://doi.org/10.1371/journal.pone.0118432; Davis and Goadrich 2006, https://doi.org/10.1145/1143844.1143874).

## 7. Score [USED ONCE: steps 2, 4 (log2, cap 4), one per family; PROPOSED: smoothing strength, half points, excess-hits choice]

1. Expand candidate signals (thresholds per feature; risk-score cut points from good training accounts).
2. Multiple-testing guard. About 40 candidates are tried against about ten positives, so some will look good by chance. The training cohort is split by time: the earliest two thirds select, the latest third is held out. A signal is eligible when it is behavioural, has at least `--min-hits` positives (default 2) in the selection part, its Wilson lower bound on lift there is above 1, and the held-out part does not contradict it (it fires and even its Wilson upper bound on lift is at or below 1). The report says "selected k from N candidates, expect about N x 0.025 false winners by chance". The held-out veto is weak with few positives; it removes only clear reversals.
3. Smoothed lift = `((k + m p0) / (n + m)) / p0` with `m = --prior-strength` (default 5): a signal seen on 2 of 2 accounts does not get the same weight as one seen on 20 of 20.
4. Points = `log2(smoothed lift)`, capped at 4, rounded to half points. Doubling the odds is one point.
5. One signal per family, the one with the most conservative excess hits `n (lower bound - p0)`, so recall counts as well as precision.
6. Score = the sum of points of the signals that fire. Every point traces to a lift on train. Signals are correlated (a ring that cycles cards also fails more and shares IPs), so their points add up more than independent evidence would: the score ranks accounts, it is not a probability, and a high score is a reason to review, not a measured fraud rate.

Fit nothing below 5 positives or 20 negatives (exit 3). Below 30 positives in either split, every report carries "HYPOTHESES ONLY".

## 8. Money [DOCUMENTED]

Per successful charge, from the cost file:

- Gross fraud loss of a fraud charge = amount reversed or refunded + dispute fee if disputed. This is what the P&L shows lost.
- Cash loss = delivered cost (from `deliveries.csv`, else `cogs_ratio x amount`) + dispute fee if disputed + `ratio_cost_per_report x reports`. Gating a fraud charge avoids this cash loss; the amount itself would never have been received.
- Friction cost of gating a good charge = amount x abandon rate x margin (`1 - cogs_ratio`). Step-up and hold have separate abandon rates; measure them on your traffic (for example 3-D Secure completion).
- Net saving of a rule = cash loss avoided on gated fraud charges - friction cost on gated good charges. It is an upper bound: it assumes friction stops every gated fraud charge, which only a shadow run shows.

Thresholds (`score.py`): step-up and hold are the score values with the largest positive net saving on training charges under their abandon rates; ties go to the higher threshold. Hold also needs training-account precision of at least `hold_min_precision` (default 0.5: never hold more good customers than fraudsters). Watch is any one scoring signal.

Refund value of one undisputed charge, now versus waiting: `p (fee + report cost) - (1 - p) amount`, where `p` is the merchant's measured rate at which charges still open at an account's first label later become fraud disputes. Delivered cost is sunk either way. Use it to rank ambiguous warned charges; a charge on a confirmed-fraud account is refunded regardless ([decision-ladder.md](decision-ladder.md), section 4). Stripe's own analysis says refunding warned charges pays at or below the dispute fee and likely not above fee plus 35% (https://docs.stripe.com/disputes/how-disputes-work, read 2026-12-01); the formula reproduces that order of magnitude for `p` around one half, and moves with your measured `p`.

## 9. Replay [USED ONCE]

Each candidate rule is applied to each successful charge using the charge's features (known before it). Rules: score at step-up and hold, the processor risk score on the charge at data-derived cut points, a high-risk decline on the account in the window, an untrusted account, an off-session charge on an account never 3-D Secure authenticated, and a warning already received. The best rule is picked on train and reported on test with gated fraud loss, touched good revenue and net saving.

## 10. Rings [USED ONCE: components over several link types with a rare-IP discount; PROPOSED: card and device caps, the classes]

`rings.py` builds an account graph over shared cards, devices and IPs from the whole history:

- An entity used by more accounts than its cap (IP 5, card 10, device 10) is a hub (a VPN exit, an office network, a test card) and links nobody. Print the hub count.
- Components of two or more accounts are classed: `labelled_ring` (has a fraud label), `testing_cluster` (mostly attempt-only, with blocks), `shared_instrument` (card links only, no blocks, at most 4 accounts: a household or team), `unlabelled_cluster`.
- `card_only_piece_sizes` shows what card links alone would give: in the field notes, card links split the main ring into pieces of two to six accounts, and rarely shared IPs held it together.
- Components are unweighted: one shared card, device or rare IP is enough to join two accounts, so a component can chain unrelated people through a single link each (A-B by a card, B-C by an IP). Membership means "review this account", never "this account is in the ring".
- The graph is hindsight. It explains and prioritises review; it never feeds the score, and membership alone never justifies more than a review.

## 11. Small samples

- With a handful of positives, call results hypotheses, print intervals, and never present a single month as a rate.
- Prefer signals with recall over perfect-precision signals seen on two accounts.
- Run new rules in shadow (log, do not act) for a period and compare with the replay before enforcing.
- Re-fit only on new data; refitting on the same accounts after reading the report is tuning on the test set.

## Open points

- Lift intervals treat the base rate as fixed.
- Accounts are treated as independent; ring members are not. A ring with many members can inflate a linkage signal's apparent precision; read linkage lift with that in mind.
- Thresholds chosen by money depend on the cost file; a wrong abandon rate moves them.
