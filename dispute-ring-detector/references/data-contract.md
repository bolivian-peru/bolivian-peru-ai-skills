Owns: the input tables and columns, normalised values, the Stripe field mapping, the read-only export recipe, identifier hashing and the export checks.
Load when: SKILL.md step 1 (export), or any time a script exits 2 (data contract).
Does not own: what each feature means (see [signals.md](signals.md)); labels and leakage rules (see [method.md](method.md), section "Labels").
Status: the method was used once on one merchant's data; the packaged scripts were written afterwards and are tested on synthetic data only. USED ONCE: the kinds of data (charges with declines and risk outcome, disputes, warnings, refunds, account creation, balance top-ups, login IPs, non-card payments) were all used in the one real run. DOCUMENTED: this CSV contract and the Stripe field mapping, checked against Stripe's API reference on 2026-12-01. PROPOSED: mappings for other processors.

## 1. Tables

One folder, one CSV per table, UTF-8, a header row. Lines at the top that start with `#` are comments (`# SYNTHETIC` marks a fixture). Times are ISO 8601 (UTC when no offset is given) or epoch seconds or milliseconds; the loader normalises all three. Amounts are in major units (`49.00`, not cents), one currency per export.

| File | Required | One row per |
|---|---|---|
| `accounts.csv` | yes | account (customer login, or a pseudo-account for guest checkout) |
| `attempts.csv` | yes | card payment attempt: succeeded, declined by the issuer, or blocked by a risk engine |
| `disputes.csv` | for labels | dispute (chargeback), any reason |
| `early_fraud_warnings.csv` | for labels | early fraud warning (issuer fraud report) |
| `refunds.csv` | recommended | refund |
| `balance_events.csv` | optional | balance top-up, spend or cash-out (prepaid-balance products) |
| `deliveries.csv` | optional | delivery or usage event, with its cost (supplier payout, cost of goods) |

Hold if missing: without declined and blocked attempts the whole decline-pressure family is blind; without disputes and warnings there is no label and the skill stops at descriptive statistics.

## 2. Columns

`accounts.csv`

| Column | Required | Values |
|---|---|---|
| `account_id` | yes | hashed id |
| `created_at` | yes | time the account was created |
| `email_kind` | no | `webmail`, `custom`, `relay`, `disposable`, `unknown`. Derive it before hashing; never export the address. Context only: it never earns points. |
| `first_noncard_payment_at` | no | first payment by any non-card method (bank transfer, wallet balance, crypto). A protective fact. |
| `locked_at` | no | when the merchant closed the account for suspected fraud. Excludes an unlabelled account from the negatives; never a label. |

`attempts.csv`

| Column | Required | Values |
|---|---|---|
| `attempt_id`, `account_id`, `created_at`, `amount` | yes | |
| `outcome` | yes | `succeeded`, `declined` (issuer said no), `blocked` (your or the processor's risk engine said no) |
| `currency`, `decline_code` | no | free text |
| `risk_level` | no | `normal`, `elevated`, `highest`, `not_assessed`, `unknown` |
| `risk_score` | no | the processor's numeric score; empty when not provided (never 0) |
| `card_fingerprint` | no | hashed fingerprint; empty when the wallet hides it |
| `wallet` | no | `none`, `apple_pay`, `google_pay`, `link`, ... |
| `funding` | no | `credit`, `debit`, `prepaid`, `unknown` |
| `three_ds` | no | `authenticated`, `attempt_acknowledged`, `failed`, `not_supported`, `exempted`, ... ; empty when 3-D Secure did not run |
| `off_session` | no | `true` when you charged a saved card without the customer present |
| `purpose` | no | `topup`, `purchase`, `subscription`, `other` |
| `ip_hash`, `device_hash` | no | hashed IP and device id from your own login or checkout logs |
| `card_country`, `billing_country` | no | ISO 3166 alpha-2. Context only. |
| `cvc_check`, `postal_check` | no | `pass`, `fail`, `unavailable`, `unchecked` |
| `network` | no | `visa`, `mastercard`, `amex`, ... (needed for the per-network monitoring ratios) |

`disputes.csv`: `dispute_id`, `attempt_id`, `created_at`, `reason` (required); `amount`, `status`, `network_reason_code` (optional). `status` is normalised by the exporter to `open`, `won`, `lost` or `prevented` (resolved by a pre-dispute product). Verify: map your processor's own status values to these four; the scripts treat anything else as open.

`early_fraud_warnings.csv`: `efw_id`, `attempt_id`, `created_at` (required); `fraud_type` (optional).

`refunds.csv`: `refund_id`, `attempt_id`, `created_at`, `amount` (required); `reason` (optional; `fraudulent` marks a refund-as-fraud).

`balance_events.csv`: `account_id`, `created_at`, `kind` (`topup`, `spend`, `cashout`), `amount`.

`deliveries.csv`: `account_id`, `created_at`, `cost` (required); `attempt_id` (optional; links a cost to the charge that paid for it).

Every `attempt_id` in disputes, warnings and refunds must exist in `attempts.csv`, and every `account_id` in attempts must exist in `accounts.csv`; the loader exits 2 otherwise.

## 3. Stripe mapping [DOCUMENTED]

Field paths from Stripe's API reference, read 2026-12-01: the Charge object (https://docs.stripe.com/api/charges/object), the Dispute object (https://docs.stripe.com/api/disputes/object), the Early Fraud Warning object (https://docs.stripe.com/api/radar/early_fraud_warnings/object) and the PaymentMethod card hash (https://docs.stripe.com/api/payment_methods/object). Verify each path against the API version your account uses before exporting.

| Contract column | Stripe source |
|---|---|
| `attempt_id`, `created_at`, `amount` | charge `id`, `created` (epoch seconds), `amount` (minor units: divide by 100 for two-decimal currencies) |
| `account_id` | charge `customer`; for guest checkouts use your own order or session key |
| `outcome` | charge `outcome.type`: `authorized` to `succeeded`, `issuer_declined` to `declined`, `blocked` to `blocked`; `manual_review` and `invalid` need a decision (keep them out, or map review outcomes from your own records) |
| `decline_code` | charge `outcome.reason` (for example `highest_risk_level`, `elevated_risk_level`, `rule`) or `failure_code` |
| `risk_level`, `risk_score` | charge `outcome.risk_level`, `outcome.risk_score`. Stripe states the score is available only with Radar for Fraud Teams, and gives its range as 0 to 100 on the Charge object page but 0 to 99 on its risk-evaluation page (https://docs.stripe.com/radar/risk-evaluation); never hard-code the range. |
| `card_fingerprint`, `funding`, `network`, `card_country` | charge `payment_method_details.card.fingerprint`, `.funding`, `.brand`, `.country` |
| `wallet` | `payment_method_details.card.wallet.type` (`apple_pay`, `google_pay`, `link`, ...). Stripe states a tokenizing wallet may give the token's number, not the card's, as the fingerprint; Link used as its own payment method exposes no card details at all (https://docs.stripe.com/payments/link/link-payment-integrations). |
| `three_ds` | `payment_method_details.card.three_d_secure.result` |
| `cvc_check`, `postal_check` | `payment_method_details.card.checks.cvc_check`, `.address_postal_code_check` |
| `billing_country` | `billing_details.address.country` |
| `off_session`, `ip_hash`, `device_hash`, `purpose` | your own integration and logs: Stripe does not return them on the charge in this mapping |
| dispute `reason`, `created_at`, `amount` | dispute `reason` (values include `fraudulent`, `unrecognized`, `subscription_canceled`, `product_not_received`, `general`), `created`, `amount`; join on dispute `charge` |
| warning `created_at`, `fraud_type` | early fraud warning `created`, `fraud_type`; join on its `charge` |

`--fraud-reasons` (default `fraudulent`) decides which dispute reasons are fraud labels. Add `unrecognized` only after reading a sample of those disputes.

## 4. Read-only export recipe

1. Use a restricted key with read permissions only (Stripe recommends restricted keys: https://docs.stripe.com/keys). Keep it in the environment, never in a file in the work folder, never in output.
2. Prefer Stripe's own analytics exports: Stripe recommends Sigma or Data Pipeline for analysis and lists the tables `charges`, `disputes`, `early_fraud_warnings`, `payment_method_details`, `radar_rule_attributes` and `rule_decisions` (https://docs.stripe.com/data/query-disputes-and-fraud-data). Verify: column names in the Sigma schema browser before writing the query.
3. Otherwise page through the list endpoints `GET /v1/charges`, `GET /v1/disputes`, `GET /v1/radar/early_fraud_warnings` and `GET /v1/refunds` with `limit=100`, the `starting_after` cursor and a `created[gte]` / `created[lt]` window (https://docs.stripe.com/api/charges/list, https://docs.stripe.com/api/disputes/list, https://docs.stripe.com/api/radar/early_fraud_warnings/list, https://docs.stripe.com/api/refunds/list, all read 2026-12-01). Stripe states read requests must average at most 500 per transaction over 30 days (https://docs.stripe.com/rate-limits): page by time window, never per customer.
4. Export at least 6 months, and at least 120 days beyond the newest charge you want labelled; Stripe states the dispute window is typically 120 days (https://docs.stripe.com/disputes/how-disputes-work).
5. Join your own logs for IP, device, off-session and purpose; join non-card payments for `first_noncard_payment_at`.
6. Hash identifiers (section 5), then delete the raw files.

## 5. Hashing and storage

```bash
umask 077 && mkdir -p ~/dispute-work/data
export DRD_HASH_KEY="$(openssl rand -hex 24)"          # in the shell only, never on disk
H="python3 -I scripts/hash_ids.py"; D=~/dispute-work/data
$H --in raw/accounts.csv --out $D/accounts.csv --columns account_id
$H --in raw/attempts.csv --out $D/attempts.csv --columns attempt_id,account_id,card_fingerprint,ip_hash,device_hash
$H --in raw/disputes.csv --out $D/disputes.csv --columns dispute_id,attempt_id
$H --in raw/early_fraud_warnings.csv --out $D/early_fraud_warnings.csv --columns efw_id,attempt_id
$H --in raw/refunds.csv --out $D/refunds.csv --columns refund_id,attempt_id
```

Hash `balance_events.csv` (`account_id`) and `deliveries.csv` (`account_id,attempt_id`) the same way when you have them.

- One key per export, the same key for every table, so joins survive. An unkeyed hash of an IP or a card number can be reversed by enumeration; a keyed one cannot without the key.
- Work folder mode 0700, files 0600. Exports and reports are internal records about customers: never commit them, never paste them into public tools.

## 6. Checks before step 2

- Row counts per table for one month match the processor dashboard.
- `outcome` holds only the three allowed values; declined plus blocked attempts are present.
- Every dispute and warning joins to a succeeded attempt.
- At least 5 accounts carry a fraud label, ideally 30 or more.
- The newest data is recent enough that the label-maturity lag still leaves a test cohort (build_features prints the split and the mature cut).

## Open points

- Processors other than Stripe need their own mapping table; the contract itself is processor-neutral.
- `manual_review` outcomes are dropped by the mapping above; merchants who review by hand should map final review decisions from their own records.
