Owns: the card-network monitoring programmes and their bars as published by primary sources, how the report estimates the merchant's ratios, the weekly review, alerts and the post-mortem template.
Load when: SKILL.md step 7, reading section 11 of a report, or answering "are we near a network programme".
Does not own: actions on accounts (see [decision-ladder.md](decision-ladder.md)); the bars file the script reads (`monitoring-bars.json`, which carries the same sources).
Status: DOCUMENTED: every bar below was read from the source named on 2026-12-01. PROPOSED: the weekly review and cluster alert as a routine (the one real run was a single analysis).

Re-check every source before relying on a bar. Programmes change, and where this file and a source differ, the source wins. The processor's own monitoring report is the record; the script's ratios are estimates from your export.

## 1. Visa Acquirer Monitoring Program (VAMP)

From Visa's fact sheet "VAMP external fact sheet 2025 v2" (https://corporate.visa.com/content/dam/VCOM/corporate/visa-perspectives/security-and-trust/documents/visa-acquirer-monitoring-program-fact-sheet-2025.pdf):

- One global programme replacing Visa's earlier fraud and dispute monitoring programmes. Threshold updates effective 1 June 2025; advisory period to 30 September 2025. Visa's announcement page says VAMP became effective 1 April 2025 (https://corporate.visa.com/en/sites/visa-perspectives/security-trust/introducing-visa-acquirer-monitoring-program.html).
- Ratio, by count, card-not-present: (fraud reports TC40 + disputes TC15) / settled transactions TC05. Disputes resolved through pre-dispute products and fraud reports that qualified for Compelling Evidence 3.0 are excluded. Visa's 15 May 2025 update counts all disputes, fraud and non-fraud, and all TC40s (https://corporate.visa.com/en/sites/visa-perspectives/security-trust/security-program-takes-aim-payments-fraud.html).
- Acquirer portfolio: Above Standard at 50 bps or more, Excessive at 70 bps or more. The merchant bars apply "if acquirer is not Above Standard or Excessive", so a merchant under the merchant bar can still be acted on through its acquirer.
- Excessive merchant: AP, Canada, EU and US 220 bps with at least 1,500 fraud reports and disputes a month, footnoted as reduced to 150 bps on 1 April 2026; Latin America and Caribbean 150 bps and 1,500; CEMEA 220 bps, 150 and USD 75,000.
- Enumeration (card testing): 20% of authorizations and at least 300,000 enumerated transactions.

Stripe's guide (https://docs.stripe.com/disputes/monitoring-programs) shows 1.5% outside CEMEA today, plus a "Non-compliant" tier at a VAMP count of 5 and a ratio of 0.5% that does not appear in Visa's fact sheet: attribute that tier to Stripe. Stripe also states that a transaction with both a fraud report and a dispute counts twice, and that Visa compares against the same calendar month's sales. Visa fee amounts are in neither document: leave them out.

## 2. Mastercard

As stated by Stripe (same guide) and corroborated by Braintree (https://developer.paypal.com/braintree/articles/risk-and-security/card-brand-monitoring-programs/mastercard-programs/excessive-chargeback-program); Mastercard's own thresholds sit in a Data Integrity manual not read here, so no Mastercard effective date is given:

- Excessive Chargeback Merchant: 100 to 299 chargebacks and a ratio of 1.5% to 2.99%. High Excessive: 300 or more and 3%. Both count and ratio must be met. The ratio is a month's chargebacks over the previous month's transactions. Stripe states fines start in month 2 and that a chargeback counts even if it was refunded, liability-shifted or won.
- Excessive Fraud Merchant, all four required (Stripe): at least 1,000 e-commerce payments, fraud chargeback volume above USD 50,000, a fraud chargeback rate above 0.50%, and 3-D Secure on 10% or less of payments (50% in regulated countries).

From Mastercard's Security Rules and Procedures, Merchant Edition, 4 August 2026 (https://www.mastercard.com/content/dam/mccom/shared/business/support/rules-pdfs/SPME-Manual.pdf, read through the Internet Archive copy of 2026-11-16 because the direct link refused the request):

- Section 8.3.1 defines the chargeback ratio as a month's chargebacks over the preceding month's transactions, in basis points.
- Section 3.12.4: more than 100 basis points of fraudulent card-not-present transactions for two consecutive months obliges the merchant to send CVC 2 on all e-commerce transactions or enable Mastercard Identity Check (3-D Secure).
- Section 11.14.1 lists MATCH reasons including excessive chargebacks and excessive fraud.

## 3. Other bars

- Stripe calls dispute activity above 0.75% excessive by industry standard, and distinguishes dispute activity (by dispute date, what programmes use) from dispute rate (by charge date, which matures over 120 days) (https://docs.stripe.com/disputes/measuring).
- Visa Secure excessive fraud (US, 3-D Secure authenticated payments), as stated by Stripe: USD 75,000 and 0.9%; the penalty is losing liability shift (Stripe's monitoring guide).
- Visa's Merchant Elevated Risk Program for Asia Pacific starts October 2026 and publishes no thresholds, according to Stripe (same guide).

## 4. What the script computes

`evaluate.py`, section 11, per calendar month:

| Column | Formula |
|---|---|
| Visa-style ratio | (warnings + disputes on Visa charges received in the month) / Visa successful charges in the month |
| Mastercard-style ratio | disputes on Mastercard charges received in the month / Mastercard successful charges in the previous month |
| Dispute activity | all disputes received in the month / all successful charges in the month |

Disputes with status `prevented` are left out. Without a `network` column both network ratios use all charges and are marked as approximations. The first and last months are partial and are not compared with bars. Each bar in `monitoring-bars.json` needs both its ratio and its minimum count before a month counts as over it.

## 5. Weekly review

1. Rebuild features on the latest export with `--split-at` set to `fitted_on.split_at` from the frozen `weights.json`, score with `score.py --weights`, then run rings and evaluate. A different split puts accounts the weights were fitted on into the test cohort.
2. Read: new labels since last week, the open-charge refund list, new hold and step-up proposals, new or grown labelled rings, monthly ratios against bars.
3. Alert the risk owner the same day when: a new `labelled_ring` appears or an existing one gains a member; any month-to-date ratio passes half of a bar that applies to you; a trusted account starts cycling cards.
4. Refit only on new data (a later `--as-of`), and record the train and test periods with the weights.

## 6. Post-mortem template

```
Incident: <one line, no customer names>
Window: <first fraud charge> to <last dispute>, export as of <date>
Loss: gross <amount> (reversed + fees), cash <amount> (delivered cost + fees), disputes <n>, warnings <n>
Who: <n> accounts, <n> in ring R?, linked by <types>; label noise reviewed: <n>
How it got through: checkout path shares; risk-score band of fraud successes vs block line
What would have stopped it (replay, test period): <rule>, gated <x>% of loss, touched <y>% of good revenue
What we changed: <rule or flow>, shadow from <date>, enforced from <date>, approved by <role>
Money actions: refunds <n> (approved by), holds <n>, contests <n>, outcomes
Monitoring: month ratios vs bars, with sources and read dates
Open: <what is still unknown>
```

## Open points

- Mastercard's Data Integrity manual (the primary source for its chargeback and fraud bars) was not read.
- Visa's 2026 confirmation that the 150 bps merchant bar took effect was not found; this file states the 2025 fact sheet's schedule and Stripe's current figure side by side.
