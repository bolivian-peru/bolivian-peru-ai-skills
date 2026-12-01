Owns: the owner-facing summary built on top of the generated `report.md`, the evidence row per suspect, the action request with its approval line, and the wording rules.
Load when: SKILL.md step 8, after `evaluate.py` has written `report.md`.
Does not own: the numbers (they come from `report.md` and `evaluation.json` only); the ladder (see [decision-ladder.md](decision-ladder.md)).
Status: PROPOSED: a structure for the owner summary and the approval table; not yet used on a real run.

## 1. Rules

- Every number is copied from `report.md` or `evaluation.json`, with its numerator, denominator and interval. Nothing is computed by hand in the summary.
- Test-period figures only for "what would have worked"; say which period they cover.
- Below 30 positives, the first line after the title says "Hypotheses: <n> confirmed accounts; intervals are wide".
- Hashed account ids only. The summary stays inside the team; it is a record about customers.
- Name every external bar with its source and read date.

## 2. Template

```
# Fraud disputes: who, how, what to do (export as of <date>)

Hypotheses: <n> confirmed fraud accounts (train <a>, test <b>); intervals are wide.

## Answer
<3 lines: how much was lost (gross and cash), who caused most of it (n accounts, ring R?), the one change
that would have stopped most of it on the test period>

## Who
| account | state | ring | signals | paid | open undisputed | proposed step | expected value | risk of error |
<rows from section 6 of report.md, refund-and-lock first>
Ring graph: <mermaid block from section 9>
Leave alone: <review list from section 8: likely good accounts, households, takeovers to protect>

## How it got through
- checkout path: <fraud vs good shares from section 10>
- risk score: <band of fraud successes vs good charges>
- timing: <warning lead time and share of disputes after the first warning, section 5>

## What would have stopped it (test period <dates>)
| rule | fraud loss gated | good revenue touched | net saving |
<best step-up rule, best hold rule, and the rules not to deploy>

## Decisions requested (each needs a yes)
| # | action | accounts / rule | money | reversible | approver | yes / no |
| 1 | refund open charges as fraud and lock | <ids> | <total> | lock yes, refund no | | |
| 2 | step-up rule in shadow for <period> | <rule> | none | yes | | |
| 3 | hold pending identity check | <ids> | <held amount> | yes | | |
| 4 | contest | <dispute ids> | counter fee | no | | |

## Monitoring
<monthly table and bars from section 11, each bar with source and read date>

## Limits
<from section 12, plus anything missing from the export (no device data, no network column)>
```

## 3. Wording

- Say "fraud-labelled", "linked to", "looks like"; never "criminal", never a person's name.
- Put the expected value and the risk of error next to every proposed step, not in a footnote.
- When a rule gated most fraud but touched a large share of good revenue, say both in the same sentence.

## Open points

- A machine-readable approval log (who approved which step, when) is proposed, not shipped.
