# Dispute ring report - SYNTHETIC DATA, NOT A FINDING

> Built from generated fixtures. Every number below describes the generator, not any merchant.

> **HYPOTHESES ONLY.** 7 positive accounts in train and 5 in test (under 30 in at least one). Read every rate with its interval; do not deploy a rule on this evidence without a shadow run.

Data end 2025-11-01T23:50:01Z, window 7 days, label maturity 111 days (90th percentile of first-success-to-label lag over 12 labelled training accounts whose first charge is at least 120 days before data end, clamped to 60-120 days), train/test split at 2025-05-10T02:01:54Z on first successful charge.

## 1. Summary

- Accounts 1056; with a successful charge 988. Labelled fraud 19. Good (mature, unlabelled) 624. Excluded: immature 333, no_success 68, service_dispute_only 12.
- Base rate: train 2% (7/424, 1%-3%), test 2% (5/212, 1%-5%).
- Fraud charges 118. Gross fraud loss (reversed or refunded + dispute fees) USD 12,968; cash loss (delivered cost + fees) USD 8,751. The three largest fraud accounts: 36% of gross loss.
- Best rule chosen on train: score >= step-up threshold 4.5. On test it gates 87% of fraud loss and touches 5% of good revenue (net USD 2,354, an upper bound until a shadow run).
- Accounts with a proposed step: 61 (every step needs a human yes). Labelled rings: 1; largest holds 42 accounts, 11 of them labelled.
- Refund probability p after an account's first label: 47% (35/74, 36%-59%).

## 2. Signals (first 7 days of each account, before its label)

| signal | family | earns points | train flagged (hits) | train lift (95% CI) | train recall | test lift (95% CI) | test recall |
|---|---|---|---|---|---|---|---|
| failures>=5 | decline_pressure | yes | 5 (5) | 60.6x (34.3-60.6) | 71% | 33.9x (15.9-40.9) | 80% |
| risk_blocks>=3 | decline_pressure | no | 4 (4) | 60.6x (30.9-60.6) | 57% | 33.9x (15.9-40.9) | 80% |
| failures>=10 | decline_pressure | no | 3 (3) | 60.6x (26.6-60.6) | 43% | 21.2x (4.0-38.4) | 20% |
| max_attempts_1h>=10 | velocity | no | 3 (3) | 60.6x (26.6-60.6) | 43% | 28.3x (8.8-39.8) | 40% |
| risk_blocks>=5 | decline_pressure | no | 3 (3) | 60.6x (26.6-60.6) | 43% | 31.8x (12.7-40.5) | 60% |
| ip_linked_labelled>=1 | linkage | no | 2 (2) | 60.6x (20.7-60.6) | 29% | n/a | 0% |
| max_attempts_1h>=5 | velocity | no | 8 (4) | 30.3x (13.0-47.5) | 57% | 21.2x (8.0-34.4) | 60% |
| topups>=5 | balance | no | 3 (2) | 40.4x (12.6-56.8) | 29% | 0.0x (0.0-23.8) | 0% |
| elevated_success>=1 | processor_risk | no | 1 (1) | 60.6x (12.5-60.6) | 14% | 0.0x (0.0-33.6) | 0% |
| max_risk_score_success>=55 | processor_risk | no | 9 (4) | 26.9x (11.4-44.4) | 57% | 21.2x (8.0-34.4) | 60% |
| cvc_or_zip_fail>=1 | checks | no | 7 (3) | 26.0x (9.6-45.4) | 43% | 8.5x (1.5-26.5) | 20% |
| distinct_cards>=5 | instrument_churn | no | 7 (3) | 26.0x (9.6-45.4) | 43% | 28.3x (8.8-39.8) | 40% |
| failures>=3 | decline_pressure | no | 19 (5) | 15.9x (7.2-29.6) | 71% | 12.1x (5.0-23.2) | 80% |
| fail_gt_success>=1 | decline_pressure | no | 23 (5) | 13.2x (5.9-25.4) | 71% | 10.6x (4.3-21.0) | 80% |
| max_risk_score_success>=42 | processor_risk | no | 27 (5) | 11.2x (5.0-22.2) | 71% | 6.7x (2.3-15.9) | 60% |
| risk_blocks>=1 | decline_pressure | no | 28 (5) | 10.8x (4.8-21.6) | 71% | 10.0x (4.1-20.0) | 80% |
| max_attempts_1h>=3 | velocity | yes | 29 (5) | 10.4x (4.6-20.9) | 71% | 8.9x (3.6-18.4) | 80% |
| distinct_cards>=3 | instrument_churn | yes | 27 (4) | 9.0x (3.6-19.7) | 57% | 11.3x (4.6-22.0) | 80% |
| prepaid>=1 | instrument_churn | no | 28 (4) | 8.7x (3.5-19.1) | 57% | 12.5x (5.6-22.5) | 100% |
| max_risk_score_success>=35 | processor_risk | yes | 51 (6) | 7.1x (3.3-14.2) | 86% | 6.3x (2.5-13.8) | 80% |
| distinct_cards>=2 | instrument_churn | no | 30 (4) | 8.1x (3.2-18.0) | 57% | 10.0x (4.1-20.0) | 80% |
| same_amount_max>=3 | amount_shape | yes | 39 (4) | 6.2x (2.5-14.3) | 57% | 1.9x (0.3-9.2) | 20% |
| topups>=2 | balance | yes | 54 (5) | 5.6x (2.4-12.1) | 71% | 3.5x (1.0-11.0) | 40% |
| topups>=3 | balance | no | 27 (3) | 6.7x (2.3-17.0) | 43% | 7.1x (2.0-19.0) | 40% |
| country_mismatch>=1 | identity | never (identity) | 91 (6) | 4.0x (1.9-8.3) | 86% | 3.9x (1.6-9.2) | 80% |
| offsession_no3ds_successes>=1 | checkout_path | yes | 91 (6) | 4.0x (1.9-8.3) | 86% | 2.4x (0.8-6.5) | 60% |
| max_risk_score_success>=24 | processor_risk | no | 120 (7) | 3.5x (1.7-7.0) | 100% | 2.9x (1.2-7.0) | 80% |
| fast_spend_topups>=1 | balance | no | 133 (5) | 2.3x (1.0-5.1) | 71% | 1.8x (0.6-5.0) | 60% |
| minutes_signup_to_first_attempt<=10 | velocity | no | 146 (5) | 2.1x (0.9-4.7) | 71% | 3.5x (1.5-7.5) | 100% |
| webmail_email>=1 | identity | never (identity) | 274 (6) | 1.3x (0.6-2.8) | 86% | 0.7x (0.2-2.5) | 40% |
| minutes_signup_to_first_attempt<=60 | velocity | no | 265 (5) | 1.1x (0.5-2.6) | 71% | 1.8x (0.8-4.0) | 100% |
| hidden_wallet_attempts>=1 | checkout_path | no | 28 (1) | 2.2x (0.4-10.7) | 14% | 0.0x (0.0-6.3) | 0% |
| shared_card>=1 | linkage | no | 11 (0) | 0.0x (0.0-15.7) | 0% | 0.0x (0.0-15.0) | 0% |
| disposable_email>=1 | identity | never (identity) | 6 (0) | 0.0x (0.0-23.6) | 0% | 4.7x (0.8-18.4) | 20% |
| offsession_no3ds_successes>=3 | checkout_path | no | 19 (0) | 0.0x (0.0-10.2) | 0% | 0.0x (0.0-12.7) | 0% |
| prior_refunds>=1 | refunds | no | 10 (0) | 0.0x (0.0-16.8) | 0% | 0.0x (0.0-27.9) | 0% |
| same_amount_max>=5 | amount_shape | no | 1 (0) | 0.0x (0.0-48.1) | 0% | 0.0x (0.0-27.9) | 0% |

Lift = precision / base rate of the same split; the interval is the Wilson interval of the precision divided by the base rate. Identity signals are shown for context and never earn points.

## 3. Score (fitted on train only)

| signal | family | points | train lift (95% CI) | train recall |
|---|---|---|---|---|
| same_amount_max>=3 | amount_shape | 2.5 | 6.2x (2.5-14.3) | 57% |
| topups>=2 | balance | 2.5 | 5.6x (2.4-12.1) | 71% |
| offsession_no3ds_successes>=1 | checkout_path | 2 | 4.0x (1.9-8.3) | 86% |
| failures>=5 | decline_pressure | 4 | 60.6x (34.3-60.6) | 71% |
| distinct_cards>=3 | instrument_churn | 3 | 9.0x (3.6-19.7) | 57% |
| max_risk_score_success>=35 | processor_risk | 2.5 | 7.1x (3.3-14.2) | 86% |
| max_attempts_1h>=3 | velocity | 3 | 10.4x (4.6-20.9) | 71% |

Selected 7 signal(s) from 38 candidates; expect about 1 false winner(s) by chance alone (38 x 0.025). Selection used the earliest 283 training accounts (5 labelled); the latest 141 (2 labelled) were held out and could veto a signal (vetoed: none). Correlated signals add up, so the score ranks accounts; it is not a probability.

Thresholds: watch 2, step-up 4.5, hold 12. step_up and hold maximise expected net saving on training charges under the cost file (abandon rates 0.1 and 0.5); hold also needs training-account precision of at least 50%; watch = any one scoring signal.

Test accounts:

| score >= | flagged | fraud | precision | recall |
|---|---|---|---|---|
| 2 (watch) | 78 | 5 | 6% (5/78, 3%-14%) | 100% (5/5, 57%-100%) |
| 2.5 | 66 | 5 | 8% (5/66, 3%-17%) | 100% (5/5, 57%-100%) |
| 3 | 54 | 4 | 7% (4/54, 3%-18%) | 80% (4/5, 38%-96%) |
| 4.5 (step_up) | 51 | 4 | 8% (4/51, 3%-19%) | 80% (4/5, 38%-96%) |
| 6 | 29 | 4 | 14% (4/29, 5%-31%) | 80% (4/5, 38%-96%) |
| 7 | 21 | 4 | 19% (4/21, 8%-40%) | 80% (4/5, 38%-96%) |
| 8 | 9 | 4 | 44% (4/9, 19%-73%) | 80% (4/5, 38%-96%) |
| 9.5 | 8 | 4 | 50% (4/8, 22%-78%) | 80% (4/5, 38%-96%) |
| 10 | 6 | 4 | 67% (4/6, 30%-90%) | 80% (4/5, 38%-96%) |
| 13 | 5 | 3 | 60% (3/5, 23%-88%) | 60% (3/5, 23%-88%) |
| 14.5 | 4 | 3 | 75% (3/4, 30%-95%) | 60% (3/5, 23%-88%) |
| 15.5 | 3 | 2 | 67% (2/3, 21%-94%) | 40% (2/5, 12%-77%) |
| 17 | 2 | 2 | 100% (2/2, 34%-100%) | 40% (2/5, 12%-77%) |
| 19.5 | 1 | 1 | 100% (1/1, 21%-100%) | 20% (1/5, 4%-62%) |

## 4. Rules replayed charge by charge (test cohort)

| rule (features known before each charge) | action | test: fraud loss gated | test: good revenue touched | test: net saving | train: gated / touched / net |
|---|---|---|---|---|---|
| score >= step-up threshold 4.5 **(best on train)** | step-up | 87% | 5% | USD 2,354 | 96% / 3% / USD 1,946 |
| score >= hold threshold 12 | hold | 15% | 0% | USD 418 | 36% / 0% / USD 703 |
| processor risk score on this charge >= 22 (above 73% of good charges) | step-up | 100% | 29% | USD 2,342 | 97% / 27% / USD 783 |
| processor risk score on this charge >= 30 (above 89% of good charges) | step-up | 100% | 13% | USD 2,748 | 97% / 11% / USD 1,570 |
| processor risk score on this charge >= 38 (above 94% of good charges) | step-up | 85% | 7% | USD 2,500 | 89% / 5% / USD 1,714 |
| processor risk score on this charge >= 52 (above 99% of good charges) | step-up | 50% | 1% | USD 1,443 | 40% / 1% / USD 979 |
| processor high-risk decline on the account in the last 7 days | hold | 58% | 3% | USD 1,252 | 56% / 3% / USD 698 |
| account not yet trusted (under 30 days of paid history, no non-card history) | step-up | 56% | 33% | USD 1,118 | 93% / 36% / USD 278 |
| off-session charge on an account never 3-D Secure authenticated | step-up | 96% | 46% | USD 1,629 | 86% / 44% / USD -407 |
| early fraud warning already received on the account | hold | 63% | 0% | USD 1,748 | 29% / 0% / USD 770 |

Gated fraud loss assumes the friction stops the charge; good revenue touched is what would have met the same friction. Net saving = avoided delivered cost and fees minus touched good revenue x abandon rate x margin (cost file).

## 5. Early fraud warnings and refunds

- Charges still undisputed and unrefunded when their account got its first label, later disputed as fraud: 47% (35/74, 36%-59%). This is p, the dispute probability used for refund decisions.
- Fraud disputes filed after the account's first early fraud warning: 98% (88/90, 92%-99%).
- Fraud disputes with an early fraud warning on the same charge first: 87% (78/90, 78%-92%).
- Median days: charge to early fraud warning 17.9; charge to fraud dispute 27.3; warning to dispute 9.
- For one warned charge whose fraud is not confirmed, refunding pays on fees alone below p x (fee + report cost) / (1 - p) = USD 13 at this p. For an account confirmed as fraud, refund its open charges regardless: they are the cardholder's money, and each refund removes a likely dispute (decision-ladder.md, section 4).

## 6. Accounts to act on

Proposed steps: hold 2; protect 2; refund and lock 7; review first 1; step-up 49.

| account | state | score (first crossing, or peak in the dispute window) | signals then | ring | paid | open undisputed | proposed step (needs a human yes) | expected value | risk of error |
|---|---|---|---|---|---|---|---|---|---|
| e6cd1aeb | fraud | 12.5 peak | failures>=5, distinct_cards>=3, max_risk_score_success>=35, max_attempts_1h>=3 | R1 | USD 1,312 | USD 218 | refund 2 open charge(s) as fraud, lock the account | refund USD 218; expected dispute fees avoided USD 14 | labelled |
| f0e562b9 | fraud | 9.5 peak | failures>=5, max_risk_score_success>=35, max_attempts_1h>=3 | R1 | USD 294 | USD 49 | refund 1 open charge(s) as fraud, lock the account | refund USD 49; expected dispute fees avoided USD 7 | labelled |
| 63061b5c | fraud | 17 peak | topups>=2, offsession_no3ds_successes>=1, failures>=5, distinct_cards>=3, max_risk_score_success>=35, max_attempts_1h>=3 | - | USD 1,213 | USD 398 | refund 2 open charge(s) as fraud, lock the account | refund USD 398; expected dispute fees avoided USD 14 | labelled |
| 0561c7cb | fraud | 12.5 peak | failures>=5, distinct_cards>=3, max_risk_score_success>=35, max_attempts_1h>=3 | - | USD 313 | USD 49 | refund 1 open charge(s) as fraud, lock the account | refund USD 49; expected dispute fees avoided USD 7 | labelled |
| 2cd8c986 | fraud | 4.5 peak | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 543 | USD 49 | refund 1 open charge(s) as fraud, lock the account | refund USD 49; expected dispute fees avoided USD 7 | labelled |
| 5a6b1376 | fraud | 12 peak | topups>=2, failures>=5, max_risk_score_success>=35, max_attempts_1h>=3 | - | USD 794 | USD 198 | refund 2 open charge(s) as fraud, lock the account | refund USD 198; expected dispute fees avoided USD 14 | labelled |
| 14986b42 | fraud | 12.5 peak | failures>=5, distinct_cards>=3, max_risk_score_success>=35, max_attempts_1h>=3 | R1 | USD 1,143 | USD 447 | refund 3 open charge(s) as fraud, lock the account | refund USD 447; expected dispute fees avoided USD 21 | labelled |
| d7fd2cc6 | good | 10 peak | failures>=5, distinct_cards>=3, max_attempts_1h>=3 | - | USD 310 | USD 0 | protect: freeze card changes and balance spend, contact the owner through a known channel | n/a | trusted history now cycling cards: takeover or shared login |
| b9349eff | immature | 12.5 on 2025-10-19 | failures>=5, distinct_cards>=3, max_risk_score_success>=35, max_attempts_1h>=3 | R1 | USD 565 | USD 565 | hold delivery and balance spend pending an identity check | USD 272 | 25% wrong (1 of 4 test accounts, CI 5%-70%) |
| 9ab14d30 | good | 10 peak | failures>=5, distinct_cards>=3, max_attempts_1h>=3 | - | USD 218 | USD 19 | protect: freeze card changes and balance spend, contact the owner through a known channel | n/a | trusted history now cycling cards: takeover or shared login |
| 3e94df06 | immature | 13 on 2025-08-09 | same_amount_max>=3, topups>=2, offsession_no3ds_successes>=1, distinct_cards>=3, max_attempts_1h>=3 | - | USD 162 | USD 162 | hold delivery and balance spend pending an identity check | USD 272 | 25% wrong (1 of 4 test accounts, CI 5%-70%) |
| c019b503 | fraud | 0 peak | - | - | USD 516 | USD 128 | review first (possible genuine customer), then refund or contest | refund USD 128; expected dispute fees avoided USD 14 | label may be wrong: long history, one fraud charge |
| 34518219 | immature | 4.5 on 2025-08-23 | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 502 | USD 502 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| beac0c67 | immature | 4.5 on 2025-11-01 | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 58 | USD 58 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 3bfd1993 | immature | 4.5 on 2025-09-08 | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 193 | USD 193 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 845c228e | immature | 4.5 on 2025-10-07 | topups>=2, offsession_no3ds_successes>=1 | - | USD 145 | USD 145 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| ef85db48 | immature | 4.5 on 2025-07-24 | topups>=2, offsession_no3ds_successes>=1 | - | USD 218 | USD 218 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| c343ba09 | immature | 6 on 2025-09-01 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 495 | USD 495 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 02829b57 | immature | 6 on 2025-10-10 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 127 | USD 127 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| a80c2a65 | immature | 4.5 on 2025-09-18 | same_amount_max>=3, offsession_no3ds_successes>=1 | - | USD 594 | USD 495 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 5ab1e9aa | immature | 6 on 2025-09-19 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 76 | USD 76 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 2978d7f4 | immature | 6 on 2025-10-11 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 38 | USD 38 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| e3df8888 | good | 6 on 2025-07-13 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 46 | USD 46 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 34382fe0 | immature | 7 on 2025-07-18 | topups>=2, offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 36 | USD 36 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| c69368b0 | immature | 4.5 on 2025-09-12 | topups>=2, offsession_no3ds_successes>=1 | - | USD 274 | USD 274 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 2ac1e9f0 | immature | 6 on 2025-08-10 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 147 | USD 147 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| f3d2df26 | immature | 4.5 on 2025-07-29 | same_amount_max>=3, offsession_no3ds_successes>=1 | - | USD 300 | USD 300 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| cf7b93f0 | immature | 4.5 on 2025-10-08 | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 63 | USD 63 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 347123bf | immature | 6 on 2025-09-22 | distinct_cards>=3, max_attempts_1h>=3 | - | USD 198 | USD 198 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
| 6faf74cc | immature | 4.5 on 2025-11-01 | offsession_no3ds_successes>=1, max_risk_score_success>=35 | - | USD 157 | USD 157 | step up: 3-D Secure on session, no off-session charges | USD 50 | 86% wrong (24 of 28 test accounts, CI 69%-94%) |
31 more in evaluation.json.

Holds and step-ups fire on the first charge in the dispute window whose score reached the threshold; trust is read at that charge, so an account cannot age into trust during a burst. Risk of error is the share of test accounts flagged by the same first-crossing rule (charges in their first dispute window, before any label) that were not fraud. Expected value = that precision x median cash loss per fraud account (USD 368) minus the error share x median monthly good margin (USD 33) x abandon rate. Refunds: a confirmed-fraud account's open charges are the cardholder's money; refund them and lock the account; the fees line is p (section 5) x (dispute fee + report cost) per charge. Accounts already trusted when they first crossed go to the review list, unless they are cycling cards now.

## 7. Disputes worth contesting

| account | dispute date | network | reason code | history | usage |
|---|---|---|---|---|---|
| 02d0e5b1 | 2025-07-07 | amex | ? | 11 undisputed payment(s) at least 30 days earlier; 7 match card and IP or device 120-365 days back | 3 delivery event(s) after the charge |
| c019b503 | 2025-07-28 | mastercard | ? | 9 undisputed payment(s) at least 30 days earlier; 5 match card and IP or device 120-365 days back | 3 delivery event(s) after the charge |

Contest only where the cardholder clearly used the service. A CE 3.0 pattern is a lead, not eligibility: the processor applies the network rules, and only Visa reason code 10.4 qualifies (decision-ladder.md, section 5). Disputes on ring or burst accounts are not listed: contesting them spends the counter fee.

## 8. Review list: likely false positives and hard cases

| account(s) | why it is on this list | suggested handling |
|---|---|---|
| d7fd2cc6 | trusted account now cycling cards (24 high-risk declines in the window) | account takeover or shared login: contact through a known channel, reset credentials; do not refund its history |
| c019b503 | labelled, but long paid history and one fraud charge | label noise or friendly fraud: check usage before refunding; consider contesting |
| 02d0e5b1 | labelled, but long paid history and one fraud charge | label noise or friendly fraud: check usage before refunding; consider contesting |
| 9ab14d30 | trusted account now cycling cards (16 high-risk declines in the window) | account takeover or shared login: contact through a known channel, reset credentials; do not refund its history |
| 548dac1d, c2b9561f, 6a15b4b0, 93098531, 065ee593, 05a201e8, ae1ba7ff, 028233ef, a908d994, 9694fc43, acd81220, 8551cc0e and 30 more | 42 account(s) crossed a threshold only after they were trusted | likely good: leave alone unless a second, independent signal appears |
| 2d0c0b1e, cea8b50f; a49c4252, 4301310a; 02587995, 53345b8b; fb77e7ce, 48189e5b; 7fcfce46, f38db8bb; 9f07a62a, 1e852b6b and 16 more groups | 22 group(s) share a card with no declines and no labels | household, team or agency card: not a ring unless other evidence appears |

## 9. Rings (hindsight graph, review aid only)

| ring | class | accounts | fraud | attempt-only | links by type | card-only pieces | paid | fraud loss |
|---|---|---|---|---|---|---|---|---|
| R1 | labelled_ring | 42 | 11 | 30 | card 7, device 3, ip 19 | 3, 3, 3, 2, 2, 2, 2 | USD 11,378 | USD 7,829 |
| R2 | testing_cluster | 24 | 0 | 23 | card 8 | 24 | USD 10 | USD 0 |
| R9 | unlabelled_cluster | 2 | 0 | 0 | card 1 | 2 | USD 445 | USD 0 |
| R14 | unlabelled_cluster | 2 | 0 | 0 | card 1 | 2 | USD 135 | USD 0 |
| R20 | unlabelled_cluster | 2 | 0 | 0 | card 1 | 2 | USD 279 | USD 0 |
| R28 | unlabelled_cluster | 2 | 0 | 0 | card 1 | 2 | USD 338 | USD 0 |

Hubs dropped (entities over their cap, linking nobody): card 0, device 0, ip 4.

Ring R1. Each edge names the shared entity (type and the end of its hash). Attempt-only members never got a charge through but hold the ring together.

```mermaid
graph LR
  ae70b0fd7["e70b0fd7 attempt-only"]
  acbac173c["cbac173c FRAUD"]
  ae6cd1aeb["e6cd1aeb FRAUD"]
  a1065cd6c["1065cd6c FRAUD"]
  ad0be9124["d0be9124 attempt-only"]
  af0e562b9["f0e562b9 FRAUD"]
  a7f1116d1["7f1116d1 FRAUD"]
  a00d34f06["00d34f06 attempt-only"]
  a06483918["06483918 attempt-only"]
  af8fed311["f8fed311 FRAUD"]
  a8d4e75bd["8d4e75bd attempt-only"]
  a834e9c01["834e9c01 attempt-only"]
  a7ff9883a["7ff9883a attempt-only"]
  ab9349eff["b9349eff immature"]
  a1ffe1e1f["1ffe1e1f attempt-only"]
  ae1f20f74["e1f20f74 attempt-only"]
  ae1d3f79b["e1d3f79b FRAUD"]
  a71d4a35f["71d4a35f attempt-only"]
  a0f6919df["0f6919df FRAUD"]
  a0a55b1d7["0a55b1d7 attempt-only"]
  a06fb43dc["06fb43dc attempt-only"]
  ab35bab4a["b35bab4a attempt-only"]
  a3d98f9f7["3d98f9f7 attempt-only"]
  a9b09cd70["9b09cd70 attempt-only"]
  a089cac74["089cac74 attempt-only"]
  afff9ab95["fff9ab95 attempt-only"]
  a516317e9["516317e9 attempt-only"]
  a8c738623["8c738623 attempt-only"]
  a938aa977["938aa977 attempt-only"]
  a3876e161["3876e161 attempt-only"]
  ab258f9fb["b258f9fb attempt-only"]
  a72287036["72287036 attempt-only"]
  a441b0824["441b0824 attempt-only"]
  a3ee294c6["3ee294c6 attempt-only"]
  a898b3562["898b3562 attempt-only"]
  a14986b42["14986b42 FRAUD"]
  a773ebc51["773ebc51 attempt-only"]
  a83633383["83633383 FRAUD"]
  a534c67f5["534c67f5 FRAUD"]
  a809a50d1["809a50d1 attempt-only"]
  ad099f410["d099f410 attempt-only"]
  a57173ff3["57173ff3 attempt-only"]
  ae6cd1aeb ---|card 1474| a1ffe1e1f
  a8d4e75bd ---|card 4a19| a71d4a35f
  a8d4e75bd ---|card 4a19| a9b09cd70
  acbac173c ---|card 0eb6| ad0be9124
  acbac173c ---|card 0eb6| a898b3562
  ae70b0fd7 ---|card 0cde| a0a55b1d7
  a516317e9 ---|card 0623| a14986b42
  a00d34f06 ---|card 61e9| a3ee294c6
  a06483918 ---|card f66b| a3876e161
  a06483918 ---|card f66b| ad099f410
  ae1f20f74 ---|device 05f7| a3ee294c6
  ae1f20f74 ---|device 05f7| a83633383
  a7ff9883a ---|device 4850| a0a55b1d7
  a7ff9883a ---|device 4850| a8c738623
  ae70b0fd7 ---|device 527c| acbac173c
  ae70b0fd7 ---|device 527c| a8c738623
  a516317e9 ---|ip 4a36| a938aa977
  a516317e9 ---|ip 4a36| a3ee294c6
  a71d4a35f ---|ip 53c5| a06fb43dc
  a089cac74 ---|ip 6bf5| a83633383
  a089cac74 ---|ip 6bf5| a57173ff3
  a9b09cd70 ---|ip 7c90| a14986b42
  a441b0824 ---|ip 4247| a809a50d1
  a06483918 ---|ip a071| a0a55b1d7
  a06483918 ---|ip a071| a3d98f9f7
  af0e562b9 ---|ip 8ad9| a1ffe1e1f
  af0e562b9 ---|ip 8ad9| a809a50d1
  a1065cd6c ---|ip 930e| a0f6919df
  a1065cd6c ---|ip 930e| a3ee294c6
  af8fed311 ---|ip 11b0| ab9349eff
  a834e9c01 ---|ip ceee| ab258f9fb
  a7f1116d1 ---|ip 08ea| a3d98f9f7
  a7f1116d1 ---|ip 08ea| a898b3562
  a834e9c01 ---|ip 759b| ab35bab4a
  ae1d3f79b ---|ip 6585| ab258f9fb
  a516317e9 ---|ip 6d14| a72287036
  a516317e9 ---|ip 6d14| a773ebc51
  af8fed311 ---|ip 87c9| a773ebc51
  af8fed311 ---|ip 87c9| a534c67f5
  a00d34f06 ---|ip b027| a834e9c01
  a00d34f06 ---|ip b027| a0a55b1d7
  a8d4e75bd ---|ip 4b19| a0a55b1d7
  a8d4e75bd ---|ip 4b19| a773ebc51
  ad0be9124 ---|ip 6c2b| a3876e161
  a0a55b1d7 ---|ip b8da| afff9ab95
  a0a55b1d7 ---|ip b8da| a809a50d1
```

## 10. Checkout path and what to change

| successful charges | fraud charges | good charges |
|---|---|---|
| off-session, no 3-D Secure | 80% (94/118, 72%-86%) | 74% (3349/4538, 72%-75%) |
| 3-D Secure authenticated | 0% (0/118, 0%-3%) | 6% (289/4538, 6%-7%) |
| wallet that hides the card fingerprint | 14% (17/118, 9%-22%) | 2% (99/4538, 2%-3%) |
| prepaid card in the window | 48% (57/118, 39%-57%) | 1% (47/4538, 1%-1%) |
| processor risk score, 25% quantile | 44.2 | 9 |
| processor risk score, 50% quantile | 53 | 15 |
| processor risk score, 75% quantile | 60 | 22 |
| processor risk score, 90% quantile | 64 | 31 |

- Step-up rule (best on train): score >= step-up threshold 4.5. Test: 87% of fraud loss gated, 5% of good revenue touched.
- Hold rule (best on train): early fraud warning already received on the account. Test: 63% of fraud loss gated, 0% of good revenue touched.
- Do not deploy as written (touch 30% or more of good revenue on test): account not yet trusted (under 30 days of paid history, no non-card history); off-session charge on an account never 3-D Secure authenticated.
- At an account's first early fraud warning, refund its other open charges and hold it: 98% of fraud disputes were filed after that point.
- 3-D Secure cannot run on off-session payments or on most wallets. For a flagged off-session charge, ask the customer to pay on session instead of charging the saved card.
- Run every new rule in shadow first (log, do not act) and compare its hits with this replay.

## 11. Monitoring

| month | successful card charges | early fraud warnings | disputes (not prevented) | Visa-style ratio (EFW + disputes) / same-month Visa charges | Mastercard-style ratio disputes / previous-month MC charges | dispute activity |
|---|---|---|---|---|---|---|
| 2025-01 (partial) | 131 | 0 | 0 | 0.00% | n/a | 0.00% |
| 2025-02 | 297 | 1 | 0 | 0.55% | 0.00% | 0.00% |
| 2025-03 | 523 | 13 | 8 | 5.86% | 3.06% | 1.53% |
| 2025-04 | 578 | 13 | 11 | 6.42% | 0.45% | 1.90% |
| 2025-05 | 653 | 7 | 11 | 2.55% | 2.73% | 1.68% |
| 2025-06 | 680 | 4 | 1 | 0.77% | 0.41% | 0.15% |
| 2025-07 | 808 | 22 | 16 | 3.33% | 3.40% | 1.98% |
| 2025-08 | 852 | 18 | 25 | 4.90% | 2.97% | 2.93% |
| 2025-09 | 874 | 23 | 16 | 1.71% | 3.63% | 1.83% |
| 2025-10 | 802 | 5 | 14 | 2.21% | 2.65% | 1.75% |
| 2025-11 (partial) | 28 | 0 | 0 | 0.00% | 0.00% | 0.00% |

Bars (each from the source named; verify the current programme before relying on it):

- Visa VAMP excessive merchant (AP, Canada, EU, US) as scheduled for 1 April 2026: ratio 1.50% with at least 1500 reports/month. Months over it: none. Highest month: 6.42%. Source: Visa VAMP fact sheet 2025 v2 footnote (150 bps scheduled for 1 April 2026; 220 bps before) https://corporate.visa.com/content/dam/VCOM/corporate/visa-perspectives/security-and-trust/documents/visa-acquirer-monitoring-program-fact-sheet-2025.pdf and Stripe's guide showing 1.5% https://docs.stripe.com/disputes/monitoring-programs, read 2026-12-01.
- Visa VAMP excessive merchant (CEMEA; also needs USD 75,000): ratio 2.20% with at least 150 reports/month. Months over it: none. Highest month: 6.42%. Source: Visa VAMP fact sheet 2025 v2 https://corporate.visa.com/content/dam/VCOM/corporate/visa-perspectives/security-and-trust/documents/visa-acquirer-monitoring-program-fact-sheet-2025.pdf, read 2026-12-01.
- VAMP non-compliant tier as listed by Stripe (not in Visa's fact sheet): ratio 0.50% with at least 5 reports/month. Months over it: 2025-03, 2025-04, 2025-05, 2025-07, 2025-08, 2025-09, 2025-10. Highest month: 6.42%. Source: Stripe, card network monitoring programs https://docs.stripe.com/disputes/monitoring-programs, read 2026-12-01.
- Dispute activity Stripe calls excessive by industry standard: ratio 0.75% with at least 0 reports/month. Months over it: 2025-03, 2025-04, 2025-05, 2025-07, 2025-08, 2025-09, 2025-10. Highest month: 2.93%. Source: Stripe, measuring disputes https://docs.stripe.com/disputes/measuring, read 2026-12-01.
- Mastercard Excessive Chargeback Merchant as stated by Stripe (count 100-299 and 1.5-2.99%): ratio 1.50% with at least 100 reports/month. Months over it: none. Highest month: 3.63%. Source: Stripe https://docs.stripe.com/disputes/monitoring-programs, corroborated by Braintree https://developer.paypal.com/braintree/articles/risk-and-security/card-brand-monitoring-programs/mastercard-programs/excessive-chargeback-program, read 2026-12-01.
- Mastercard High Excessive Chargeback Merchant as stated by Stripe (300+ and 3%): ratio 3.00% with at least 300 reports/month. Months over it: none. Highest month: 3.63%. Source: Stripe https://docs.stripe.com/disputes/monitoring-programs, corroborated by Braintree (same page as above), read 2026-12-01.

These are estimates from the export. The processor's monitoring report governs; the networks count refunded and won disputes too, and Visa counts a charge with both a warning and a dispute twice according to Stripe (see monitoring-thresholds.md).

## 12. Method and limits

- Features use only events strictly before each cutoff; another account's label counts only after it arrived. Weights and thresholds were fitted on accounts whose first success is on or before 2025-05-10T02:01:54Z; the test cohort runs to 2025-07-13T23:50:01Z; later accounts are immature and excluded from both.
- The ring graph uses the whole history and is never a score input.
- Positives: 7 train, 5 test. Small samples make every interval wide; results are hypotheses until a shadow run on new traffic confirms them.
- Not proven here: that friction stops a gated charge, that a held account was fraud, or that a refund prevented a specific dispute.
