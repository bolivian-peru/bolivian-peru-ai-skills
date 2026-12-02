Owns: the action ladder (watch, step-up, hold, refund as fraud and lock, contest), who approves each step, the evidence each step needs, the processor and network facts that constrain them, and the never list.
Load when: SKILL.md step 6, or before proposing any action on an account, a rule or a dispute.
Does not own: how accounts are scored (see [method.md](method.md)); monitoring thresholds (see [monitoring-thresholds.md](monitoring-thresholds.md)).
Status: USED ONCE on one merchant (by replay, not yet by live use): refunding a confirmed account's open charges at its first warning as the lever (about 85-90% of fraud disputes on confirmed accounts were filed after that point), the step-up band below the block line, the recent-high-risk-decline hold. DOCUMENTED: the ladder and approvals. PROPOSED: the contest pre-check and the capture-later hold.

## 1. The ladder

Every step above watch changes what a customer can do or moves money. Each needs a named human's yes, recorded with the evidence row from the report. The agent proposes; it never executes a step on its own.

| Step | When (from the report) | Approves | Reversible | Evidence to attach |
|---|---|---|---|---|
| 0 Watch | score at or above watch, or a ring member | nobody (no customer impact); logged | yes | signals fired |
| 1 Step-up | score at or above step-up, untrusted account | risk owner, for the rule or the list | yes | signals, test precision at the threshold |
| 2 Hold | score at or above hold, or a recent high-risk decline on an untrusted account | named human, per account | yes | signals, ring, test precision, what is held |
| 2b Protect | trusted account suddenly cycling cards | named human, per account | yes | the decline burst, the account's history |
| 3 Refund as fraud and lock | account carries a fraud label (warning or fraud dispute) and has open undisputed charges | named human, per account (money) | the lock yes; the refund no | label, open charges, refund total, label-noise check |
| 4 Contest | open fraud dispute on an account that looks like a genuine customer | named human, per dispute (fee) | no | history, usage, eligibility check |

Never skip a rung because the score is high. Ring membership alone tops out at watch and review.

## 2. Step-up

- Ask for 3-D Secure on session for the account's next payment, and stop charging its saved card off session: Stripe states wallets and off-session payments do not support 3-D Secure (https://docs.stripe.com/payments/3d-secure/authentication-flow, read 2026-12-01), so a step-up on that path means asking the customer to pay on session.
- Stripe states a successful authentication does not guarantee liability shift, asks merchants never to describe it as guaranteed, and lists Visa exemptions that include "stored-value card purchase or load" (same page). A prepaid-balance top-up may therefore get no liability shift: check your own category with the processor.
- Stripe states a rule that requests 3-D Secure does not block by itself and that requesting it does not mean the issuer performs it (https://docs.stripe.com/radar/rules, read 2026-12-01). Shadow the rule first: Stripe states a rule at 0% traffic allocation is evaluated without acting (same page).

## 3. Hold and protect

- Hold delivery or balance spend, not the whole account, pending an identity check. Use neutral words ("we need to confirm a payment detail before we continue"), never "fraud". Set a deadline; release on a pass.
- Where the business allows it, authorize now and capture after the check: Stripe states an authorization can be captured up to 7 days later, that cardholders cannot dispute uncaptured authorizations (https://docs.stripe.com/disputes/prevention/best-practices, read 2026-12-01), and that issuers must report fraud on captured payments even if refunded but not on an uncaptured authorization (https://docs.stripe.com/disputes/monitoring-programs, read 2026-12-01).
- Protect (trusted account cycling cards): freeze card changes and balance spend, contact the owner through a channel you already had, reset credentials. Do not refund its history; it was probably the real customer.

## 4. Refund as fraud and lock

The strongest lever in the field notes: a warning came a median of about nine days before its dispute, about 85-90% of fraud disputes on confirmed accounts were filed after the account's first warning, and almost no new money was charged after it. Refunding the account's other open charges at that point prevents most of the disputes (and their fees and dispute counts); the amounts are lost either way.

Facts that shape this step (all Stripe, read 2026-12-01):

- While a dispute is open you cannot refund outside the dispute process (https://docs.stripe.com/disputes/how-disputes-work). Act before the dispute.
- A full refund prevents a dispute; a partially refunded payment can still be disputed for the full amount; refund only to the original payment method (https://docs.stripe.com/disputes/prevention/fraud-types).
- A refund does not remove a warning already issued. Only a refund processed as a reversal, which usually happens within about 2 hours of capture, can prevent the fraud report (https://docs.stripe.com/disputes/how-disputes-work).
- Monitoring programmes ignore refunds and dispute outcomes (https://docs.stripe.com/disputes/monitoring-programs): a refund saves the dispute and its fee, not a warning's count.
- About 40% of unrefunded Visa and Mastercard warnings become fraud disputes, and refunding warned charges pays at or below the dispute fee, likely not above fee plus 35%, unless dispute counts threaten the account (https://docs.stripe.com/disputes/how-disputes-work). Your measured `p` for a confirmed account's other charges can be far higher; the report prints it.
- A refund with reason `fraudulent` adds the email and card fingerprint to Radar's default block lists (https://docs.stripe.com/radar/risk-evaluation).

Rules:

1. A confirmed-fraud account's open charges are the cardholder's money: refund them as fraud and lock the account. The expected-value formula ([method.md](method.md), section 8) ranks ambiguous single warned charges; it is not a reason to keep money from a stolen card.
2. Run the label-noise check first: an account with a long paid history and one fraud charge may be a genuine customer (friendly fraud). Review it; consider contesting instead.
3. Check delivery: if delivery or balance spend has not happened yet, stop it before refunding.

## 5. Contest

Contest only where the customer clearly used the service and the account looks like a genuine customer. Disputes on ring and burst accounts are lost causes: contesting them spends the counter fee.

- Fees: Stripe charges a fee to receive a dispute (not refunded) and, for disputes countered after 17 June 2025, a counter fee returned if you win; in the US both are USD 15, in euro countries EUR 20, in the UK GBP 20 (https://support.stripe.com/questions/june-2025-pricing-updates-for-disputes, read 2026-12-01).
- Visa Compelling Evidence 3.0 can move liability for fraud disputes under reason code 10.4 (card absent) when there are two prior undisputed transactions on the same card 120 to 365 days before the dispute, with matching data elements: Stripe asks for two main elements (purchase IP, device fingerprint or id) or one main plus one secondary (shipping address, email, customer account id) (https://docs.stripe.com/disputes/api/visa-ce3, read 2026-12-01). Verifi, a Visa company, states it took effect in April 2023 and that only 10.4 card-absent disputes qualify (https://www.verifi.com/compelling-evidence-ce30.html, read 2026-12-01).
- `evaluate.py` lists open fraud disputes on accounts with clean prior history and flags a CE 3.0 pattern (two prior same-card payments 120 to 365 days back with a matching IP or device). That is a lead; the processor decides eligibility.

## 6. Never

- Never auto-punish. No step above watch runs without a recorded human yes.
- Never act on ring membership, country, email provider or any identity attribute alone.
- Never refund through a different method than the original payment, and never promise a refund on a disputed charge.
- Never tell a customer they are suspected of fraud; ask for the identity check.
- Never publish the rule set, thresholds or this report outside the team: in public they become an evasion guide.
- Never keep a confirmed-fraud charge because keeping it "pays" on expected value.

## 7. Record

For each step keep: the account (hashed id), the step, the evidence row, the approver, the time, the outcome, and a review date. Feed outcomes back as labels for the next fit (a held account that passed its identity check is a good account).

## Open points

- Mastercard first-party trust programmes and pre-dispute alert products are not covered.
- The contest pre-check does not read network reason codes from Mastercard or Amex disputes.
