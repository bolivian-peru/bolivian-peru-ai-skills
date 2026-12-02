---
name: dispute-ring-detector
description: >
  Find the accounts, cards and rings behind fraud disputes and early fraud warnings in a card merchant's
  own payment export, the way a careful analyst would: leakage-safe features, measured lift with Wilson
  intervals, a transparent additive score fitted on a time split, every candidate rule replayed charge by
  charge in money, graph-based ring discovery, and a human-approved action ladder (watch, 3-D Secure
  step-up, hold, refund as fraud before the dispute, contest with evidence) plus network monitoring
  ratios. Stripe-first, processor-agnostic, standard-library Python. Use for "who is behind our
  chargebacks", "find the dispute ring", "fraud disputes spiked", "early fraud warnings", "card testing",
  "VAMP / dispute ratio too high", "score accounts for fraud risk", "which accounts to refund or lock",
  "prepaid balance top-up fraud", "chargeback post-mortem".
---

# Dispute ring detector: who is behind the fraud disputes, what would have stopped them, what to do now

## What this skill does

Takes a card merchant from "fraud disputes spiked and we lost money" to an evidence-backed answer: which
accounts and rings did it, which signals separated them (measured, with intervals), which rule would have
stopped them (replayed charge by charge on a held-out period, in money), what to do with each account now
(a ladder where every money step needs a human yes), and where the merchant stands against the card
networks' monitoring programmes. It is for subscription, prepaid-balance and digital-goods sellers on a
card processor, and runs on the merchant's own export with the scripts in this folder.

It was built and run on one prepaid-balance subscription merchant's private payment data. That data and its
results stay private, so there is no public link; the anonymised outcome is in
[references/field-notes.md](references/field-notes.md). The files in `examples/` are synthetic test fixtures.

Status: The method was used once on one merchant's data; the packaged scripts were written afterwards and
are tested on synthetic data only. Nothing here is proven. USED ONCE below means a step was part of that one
analysis (fraud label, leakage guard, time split, Wilson lift tables, log2-lift additive score,
charge-by-charge replay, multi-link rings); the code that now implements it is newer than that run. The extra
exclusion states, the measured maturity lag, the money-chosen thresholds, the hold precision floor, the
first-crossing trust rule, the ring classes and the contest pre-check are PROPOSED. One dataset says nothing
reliable about yours: treat every weight and threshold as a hypothesis.

## Before trusting the output

1. Backtest: run the whole pipeline with `--as-of` set one to two months ago, then compare its lists,
   signals and replayed money with what actually happened since (who got a warning or dispute, which
   flagged accounts stayed good). If the backtest would not have helped, stop there.
2. Shadow: run every proposed rule in log-only mode for a few weeks. Log what it would have done, act on
   nothing, and compare the log with real outcomes before any rule blocks, holds or refunds.

## Rules for the agent, throughout

- **Read-only.** The analysis changes nothing in the processor, the shop or any account. Refunds, locks,
  holds, rules and contests are proposals. Each needs a named human's yes, recorded with its evidence row.
- **Every number from the export or a primary source.** Print numerator, denominator and a 95% interval
  with every rate. Unknown is unknown: a missing risk score is not zero, an unlabelled new account is not good.
- **No hindsight.** Features use only events before their cutoff; weights and thresholds are fitted on the
  training period; results are reported on the test period. Never tune on the accounts you report.
- **Behaviour, not identity.** Country, email provider and anything demographic never earn points (the
  code refuses). Country is weak context at most.
- **Small samples are hypotheses.** Under 30 positives the report says so on line one. Say "hypothesis",
  not "finding".
- **Privacy.** Hash identifiers with a keyed HMAC before analysis; work folder 0700, files 0600, outside any
  git clone. Never paste exports or reports into public tools.
- **Defensive only.** Keep the merchant's rules and thresholds inside the team; published, they are an
  evasion guide.
- **Primary sources win.** Re-check the facts table (section 9) before acting on it.

## 0. Frame the question (before reading data)

Write five lines and keep them at the top of the final output ([references/method.md](references/method.md), section "Frame"):

1. Question: who produced the fraud disputes, what would have stopped them, what to do now.
2. Unit: the account. Cards, devices and IPs are links between accounts.
3. Positive: a fraud-reason dispute or an early fraud warning on any charge (default), or disputes only
   (`--label dispute`, which makes warnings a leading feature).
4. Negative: a mature account with no label, no service dispute, no fraud refund and no fraud lock.
5. Cost: copy `examples/cost.json` to the work folder and fill it with the merchant's numbers: the dispute
   fee from the processor's fee table, the share of revenue already paid out as delivered cost
   (`cogs_ratio`), measured abandon rates for a 3-D Secure step-up and for a hold, the hold precision floor,
   and the days of paid history that make an account trusted.

Stop if the merchant has no dispute or warning data, or cannot say which dispute reasons mean fraud: there
is no label. Report descriptive statistics only.

## 1. Export the data (read-only)

Follow [references/data-contract.md](references/data-contract.md). In short:

1. A restricted, read-only processor key, kept in the environment, never printed or written.
2. Tables: `accounts.csv`, `attempts.csv` (succeeded, declined and blocked), `disputes.csv`,
   `early_fraud_warnings.csv`, `refunds.csv`, and when available `balance_events.csv` and `deliveries.csv`.
   At least six months, plus 120 days after the newest charge you want labelled.
3. Prefer the processor's analytics export (Stripe: Sigma or Data Pipeline) over API paging; if paging,
   use `created` windows and `limit=100`, never per-customer loops.
4. IP, device, off-session and purpose come from the merchant's own logs.
5. Hash identifiers: `python3 -I scripts/hash_ids.py --in raw/attempts.csv --out data/attempts.csv
   --columns attempt_id,account_id,card_fingerprint,ip_hash,device_hash` (key in `DRD_HASH_KEY`), then
   delete the raw files.

Verify: one month's row counts match the processor dashboard; every dispute and warning joins to a
succeeded attempt; `outcome` holds only `succeeded`, `declined`, `blocked`.
Hold if missing: no declined or blocked attempts means the decline-pressure family is blind. Say so in
the output instead of reporting its signals as absent.

## 2. Build leakage-safe features

```bash
umask 077; W=~/dispute-work/run-$(date +%Y%m%d); D=~/dispute-work/data
python3 -I scripts/build_features.py --data $D --out $W      # --window-days 7 --as-of <ISO> --label ...
```

Output: `account_features.csv` (first week of each account, cut at its label), `charge_features.csv`
(trailing week before each successful charge), `current_features.csv` (trailing week to the end of the
data), `meta.json`. The label-maturity lag is measured from the merchant's own label delays; accounts
newer than it are `immature` and sit out of fitting and testing. The first two thirds of mature accounts
(by first successful charge) are train, the rest test.

Verify: `meta.json` counts show positives in both train and test; `maturity_basis` names how the lag was
set; the split date makes sense for the business.
Stop condition: exit 2 means the export breaks the contract or a feature would read the future. Fix the
export; never bypass the guard.

## 3. Measure signals and fit the score

```bash
python3 -I scripts/score.py --work $W --cost ~/dispute-work/cost.json
```

What happens ([references/method.md](references/method.md), section "Score"; signals in [references/signals.md](references/signals.md)):

- Every candidate signal gets precision, lift and recall with Wilson intervals on train.
- A signal earns points only if it is behavioural, has at least 2 positive hits and the lower bound of its
  precision beats the base rate. Points are log2 of the smoothed lift, capped at 4. One signal per family.
- Step-up and hold thresholds maximise net saving on training charges under the cost file; hold also needs
  training precision of at least `hold_min_precision`. Watch is any one scoring signal.

Exit 3 means fewer than 5 positive or 20 negative training accounts: no score. Continue to steps 4 and 5,
which still describe the rings, warnings, checkout and monitoring, and say "too few labels to score".

## 4. Find the rings

```bash
python3 -I scripts/rings.py --data $D --work $W            # caps: --cap-ip 5 --cap-card 10 --cap-device 10
```

Accounts are linked by shared cards, devices and IPs. An entity used by more accounts than its cap (a VPN
exit, an office network, a test card) is a hub and links nobody. Components are classed `labelled_ring`,
`testing_cluster` (attempt-only accounts with blocks), `shared_instrument` (card links only, no declines,
at most 4 accounts: a household, team or agency) or `unlabelled_cluster`. The graph uses the whole
history: it explains and prioritises review, it never feeds the score, and membership alone never
justifies more than a review.

Verify: read `card_only_piece_sizes` for the largest ring. If card links alone split it, the ring rests on
IP or device links; check that those IPs are not a shared network the merchant's customers use.

## 5. Evaluate out of sample and write the report

```bash
python3 -I scripts/evaluate.py --data $D --work $W --cost ~/dispute-work/cost.json   # writes report.md
```

`report.md` sections: 1 summary; 2 every signal's train and test lift; 3 the score, its thresholds and the
test precision-recall sweep; 4 every candidate rule replayed charge by charge (test, with train beside it);
5 warnings and refunds, including `p`, the merchant's measured rate at which charges still open at an
account's first label later become fraud disputes; 6 accounts to act on, each with a proposed step,
expected value and risk of error (holds and step-ups fire on the first charge in the dispute window that
crossed the threshold, with trust read at that charge; risk of error is measured on test accounts by the
same rule); 7 disputes worth contesting; 8 review list (likely good accounts,
households, takeovers, label noise); 9 rings with a mermaid graph; 10 checkout path and what to change;
11 monthly ratios against network bars; 12 method and limits. A report built from fixtures says
SYNTHETIC DATA, NOT A FINDING in its title.

Read it as an analyst:

- Trust test figures, not train figures. A rule that is best on train and holds up on test is a candidate;
  one that only shines on test was found by looking.
- Money figures are upper bounds: they assume friction stops each gated fraud charge.
- Check every proposed step's risk of error. A hold at a threshold where most flagged test accounts were
  good is a cost, not a saving.
- Read the negative results (signals at or below 1x). They stop rules that only feel right.
- Rerun with `--as-of` set a month or two back and compare its proposals with what happened since. That
  retro run is the cheapest validation available.

## 6. Decide: the action ladder

Full rules, facts and sources in [references/decision-ladder.md](references/decision-ladder.md).

| Step | When | Approval |
|---|---|---|
| Watch | any scoring signal, or a ring member | none; logged |
| Step-up | score at or above step-up on an untrusted account: 3-D Secure on session, stop off-session charges | risk owner, for the rule or list |
| Hold | score at or above hold: hold delivery or balance spend pending an identity check | named human, per account |
| Protect | trusted account suddenly cycling cards: freeze card changes, contact the owner on a known channel | named human, per account |
| Refund as fraud and lock | fraud-labelled account with open undisputed charges | named human, per account |
| Contest | open fraud dispute on an account that looks like a genuine customer | named human, per dispute |

Decision rules:

- Act at an account's first early fraud warning: refund its other open charges as fraud and lock it. A
  disputed charge can no longer be refunded, and the warning itself is already counted.
- A confirmed-fraud account's open charges are the cardholder's money: refund them even where expected
  value says waiting is cheaper. Expected value only ranks ambiguous single warned charges.
- Run the label-noise check before refunding: long paid history plus one fraud charge may be a genuine
  customer (friendly fraud). Review it; consider contesting.
- Trusted accounts (paid history or non-card history) are never proposed for friction, unless they are
  cycling cards.
- Never auto-punish, never act on ring membership, country or any identity attribute alone, never tell a
  customer they are suspected of fraud.

## 7. Change the checkout, then monitor

- Deploy the best step-up and hold rules from section 4 of the report in shadow first (log, do not act),
  compare their hits with the replay, then enforce with the risk owner's yes.
- For a flagged off-session charge, ask for an on-session payment: 3-D Secure cannot run off session.
- Weekly: rebuild with `--split-at` set to `fitted_on.split_at` from the frozen `weights.json` (so the test
  cohort stays out of sample), rerun with `score.py --weights <weights.json>`, then rings and evaluate. Read
  new labels, new refund candidates, new or grown rings and the monthly ratios. Alert the same day on a new labelled ring, a ring
  gaining a member, or a month-to-date ratio past half of an applicable bar.
- Refit only on new data. Record the train and test periods with each set of weights.
- After an incident, fill the post-mortem template in
  [references/monitoring-thresholds.md](references/monitoring-thresholds.md), section "Post-mortem template".

## 8. Write the output for the owner

Use [references/output-template.md](references/output-template.md): the answer in three lines, who
(evidence rows and ring graph), how it got through, what would have stopped it (test period), decisions
requested with an approval column, monitoring, limits. Copy every number from `report.md`; compute nothing
by hand.

## 9. Facts that constrain the method (primary sources, read 2026-12-01)

| Fact | Value | Primary source |
|---|---|---|
| Visa VAMP ratio | (fraud reports + disputes) / settled card-not-present transactions, by count; pre-dispute resolutions and CE 3.0-qualified fraud reports excluded | Visa VAMP fact sheet 2025 v2: https://corporate.visa.com/content/dam/VCOM/corporate/visa-perspectives/security-and-trust/documents/visa-acquirer-monitoring-program-fact-sheet-2025.pdf |
| Visa excessive merchant (AP, Canada, EU, US) | 220 bps and 1,500 a month in the 2025 fact sheet, which footnoted a cut to 150 bps on 1 April 2026; that date has passed and a 2026 confirmation was not found, while Stripe shows 1.5%; applies when the acquirer itself is not above standard | same fact sheet; Stripe shows 1.5%: https://docs.stripe.com/disputes/monitoring-programs |
| Stripe's lower VAMP tier | "Non-compliant" at count 5 and 0.5% (Stripe only; not in Visa's sheet) | https://docs.stripe.com/disputes/monitoring-programs |
| Mastercard chargeback programme | 100-299 chargebacks and 1.5-2.99%, or 300+ and 3%; ratio over the previous month's sales (as stated by Stripe, corroborated by Braintree) | Stripe page above; https://developer.paypal.com/braintree/articles/risk-and-security/card-brand-monitoring-programs/mastercard-programs/excessive-chargeback-program |
| Programmes and refunds | programmes ignore refunds and dispute outcomes | https://docs.stripe.com/disputes/monitoring-programs |
| Disputed charge | cannot be refunded outside the dispute process | https://docs.stripe.com/disputes/how-disputes-work |
| Refund and fraud report | only a refund processed as a reversal (usually within about 2 hours of capture) can prevent the fraud report | same page |
| Warning to dispute | about 40% of unrefunded Visa and Mastercard warnings become fraud disputes; refunding warned charges pays at or below the dispute fee, likely not above fee plus 35% | same page |
| Dispute fees | US: USD 15 to receive, USD 15 to counter (returned on a win), for disputes countered after 17 June 2025 | https://support.stripe.com/questions/june-2025-pricing-updates-for-disputes |
| 3-D Secure | no guaranteed liability shift; wallets and off-session payments do not support it; Visa exemptions include stored-value card purchase or load | https://docs.stripe.com/payments/3d-secure/authentication-flow |
| Wallet fingerprints | a tokenizing wallet may report the token's number; Link as its own payment method exposes no card details | https://docs.stripe.com/api/payment_methods/object, https://docs.stripe.com/payments/link/link-payment-integrations |
| Risk score coverage | models score only the first payment of a Billing subscription; score depends on the Radar plan | https://docs.stripe.com/radar/risk-evaluation |
| CE 3.0 | Visa reason code 10.4 only; two prior undisputed transactions on the same card 120-365 days earlier, matching on two data elements of which at least one is the IP or the device; effective April 2023 | https://www.verifi.com/compelling-evidence-ce30.html, https://docs.stripe.com/disputes/api/visa-ce3 |
| Wilson interval | recommended for binomial proportions; lower limit cannot be negative | NIST e-Handbook 7.2.4.1: https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm |

Re-check the sources before acting; if anything differs from this table, the source wins. More detail
and attributions: [references/monitoring-thresholds.md](references/monitoring-thresholds.md).

## 10. Gotchas

Origin in brackets: [field] seen in the one real run, [source] from processor documentation, [fixture]
found while testing the scripts, [method] standard analytic discipline.

- **Label leakage** [method]. Using early fraud warnings as a feature while they are also the label; counting
  events after the label; picking thresholds after reading test results. The guard and the time split stop
  the first two; only discipline stops the third.
- **Immature negatives** [method]. Warnings and disputes arrive weeks later. Last month's quiet accounts are not
  good yet; the maturity lag keeps them out.
- **Small samples** [field]. Between ten and twenty confirmed accounts made every interval wide. Prefer a signal
  with recall over a perfect one seen twice; say "hypothesis".
- **Wallets hide fingerprints** [field, source]. Accounts paying through a tokenizing wallet or Link read zero on every
  card-churn feature. Decline pressure, warnings and IP links still catch them.
- **Refunds versus disputes** [field, source]. Refund before the dispute: afterwards the refund fails. A refund does not
  take back a warning already sent, and partial refunds can still be disputed in full.
- **Acting only on future charges** [field]. Fraud bursts were over before the first warning arrived. Blocking new
  charges at that point saved little; refunding the open ones prevented the disputes.
- **Top-up laundering is not speed** [field]. Spending a top-up within the hour is how good prepaid-balance
  customers behave. The number of card top-ups separated; the speed did not.
- **False rings** [field]. Families, teams and agencies share cards; VPN exits and offices share IPs. Hubs are
  capped, card-only groups without declines are `shared_instrument`, and IP links are weaker evidence than
  card links where customers use VPNs.
- **Tenure inflates counts** [field, fixture]. Lifetime totals make loyal customers look like card cyclers. All counts use
  the same trailing window.
- **One decline is not pressure** [fixture]. A declined card followed by a retry is ordinary; `fail_gt_success`
  needs two failures.
- **The path is not the signal** [field]. The off-session saved-card path carried most fraud money and most good
  money. It removes the chance to step up; it does not identify fraud.
- **Fraud sits just under the block line** [field]. Successful fraud clustered just below the merchant's own block
  threshold; a step-up band well below it worked better than the processor's coarse label.
- **A quiet first week does not clear an account** [field]. The largest loss started after a month of failures.
- **Old accounts that suddenly cycle cards** [field] look like takeover or a shared login: protect and contact,
  do not refund their history.
- **Dunning retries look like card testing** [source]. Exclude your own subscription retries from decline features
  if they inflate them.

## 11. Exit codes

| Code | Meaning |
|---|---|
| 0 | done |
| 1 | usage or I/O error |
| 2 | data contract or leakage guard: fix the export |
| 3 | too few labels to fit: descriptive output only, with a banner |

## 12. Output template

```
Fraud disputes: <merchant>, export as of <date>
Hypotheses: <n> confirmed accounts (train <a>, test <b>); intervals are wide.

Answer: lost <gross> (cash <cash>); <n> accounts did <x>% of it, <n> of them in ring <R>;
on the test period <rule> would have gated <x>% of fraud loss touching <y>% of good revenue.

Decisions requested (each needs a yes):
1. Refund as fraud and lock: <ids>, <total>, expected fees avoided <amount>.
2. Step-up rule in shadow: <rule>, from <date>.
3. Holds pending identity check: <ids>, risk of error <x>% (CI <a>-<b>%).
4. Contest: <dispute ids>, evidence: <history, usage, CE 3.0 lead>.

Leave alone: <likely good accounts, households>. Protect: <trusted accounts cycling cards>.
Monitoring: <month> Visa-style <x>% (<n>), Mastercard-style <y>% (<n>), vs <bar> (<source>, read <date>).
Limits: <missing data, small sample, upper-bound money>.
```

## 13. Reference map

| File | Load when |
|---|---|
| [references/data-contract.md](references/data-contract.md) | step 1, or any exit 2 |
| [references/signals.md](references/signals.md) | reading the signal table, adding a feature, explaining a flag |
| [references/method.md](references/method.md) | steps 0, 2-5, defending any number |
| [references/decision-ladder.md](references/decision-ladder.md) | step 6, before proposing any action |
| [references/monitoring-thresholds.md](references/monitoring-thresholds.md) | step 7, network programmes, post-mortem |
| [references/output-template.md](references/output-template.md) | step 8 |
| [references/field-notes.md](references/field-notes.md) | calibrating expectations; why a default exists |
| [references/monitoring-bars.json](references/monitoring-bars.json) | bars `evaluate.py` compares against; update with sources |
| [scripts/README.md](scripts/README.md) | running, flags, exit codes, limits |
| [examples/README.md](examples/README.md) | the synthetic fixtures and how to regenerate them |
