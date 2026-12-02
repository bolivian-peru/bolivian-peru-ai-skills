<img src="assets/og.png" alt="Dispute Ring Detector — Find the accounts and card rings behind fraud disputes in your own payment data: leakage-safe features, measured lift, ring graphs and a human-approved action ladder." width="820" />

# dispute-ring-detector

A skill for working out **who is behind a card merchant's fraud disputes**, the way a careful analyst
would. It answers four questions from the merchant's own payment export: which accounts and rings did it,
which signals separated them (measured, with intervals), which rule would have stopped them (replayed
charge by charge on a held-out period, in money), and what to do with each account now. A human approves
every step that touches money or a customer.

It was built and run on one prepaid-balance subscription merchant's private data. That data stays private;
the anonymised field notes are in [references/field-notes.md](references/field-notes.md).

## The one idea

Fraud rings leave the same trail in any card export: declined attempts and card cycling before the first
success, charges just under the risk engine's block line, and links (rare IPs, devices, cards) to accounts
already labelled. You do not need a model to find them. You need labels you can trust, features that never
read the future, intervals on every number, and a replay that prices each rule in the merchant's money
before anyone deploys it.

```
 export ──> features (before each cutoff) ──> score (fit on train) ──> replay (test, in money)
                     │                                                        │
                     └──> rings (graph, review aid) ──> accounts to act on ──> human yes ──> action
```

## Files

| File | What it is |
|---|---|
| `SKILL.md` | The executable skill: frame, export, features, score, rings, evaluation, action ladder, monitoring, facts table, gotchas |
| `references/data-contract.md` | Input tables and columns, Stripe field mapping, read-only export recipe, keyed hashing |
| `references/signals.md` | Every feature: definition, family, thresholds, false positives, negative results |
| `references/method.md` | Labels, maturity lag, leakage guard, time split, Wilson intervals, score, money replay, rings |
| `references/decision-ladder.md` | Watch, step-up, hold, protect, refund as fraud and lock, contest: approvals, facts, never list |
| `references/monitoring-thresholds.md` | Visa and Mastercard programmes from primary sources, monthly ratios, weekly review, post-mortem |
| `references/monitoring-bars.json` | The bars `evaluate.py` compares against, each with its source and read date |
| `references/output-template.md` | The owner-facing summary with an approval column |
| `references/field-notes.md` | Anonymised results from the one real run |
| `scripts/` | Standard-library Python 3.9+: `hash_ids.py`, `build_features.py`, `score.py`, `rings.py`, `evaluate.py`, `make_synthetic.py`, tests ([scripts/README.md](scripts/README.md)) |
| `examples/` | Synthetic export, cost file and the sample report generated from them ([examples/README.md](examples/README.md)) |

## Quick start

On the synthetic fixtures (about ten seconds):

```bash
cd dispute-ring-detector
W=$(mktemp -d)
python3 -I scripts/build_features.py --data examples/data --out $W
python3 -I scripts/score.py --work $W --cost examples/cost.json
python3 -I scripts/rings.py --data examples/data --work $W
python3 -I scripts/evaluate.py --data examples/data --work $W --cost examples/cost.json
less $W/report.md                      # same as examples/sample-report.md
(cd scripts && python3 -I -B -m unittest discover -s tests -p 'test_*.py')
```

On your data: export and hash as in [references/data-contract.md](references/data-contract.md), fill a
copy of `examples/cost.json` with your own numbers, run the same four commands on your folder, then follow
`SKILL.md` steps 5 to 8. With Claude Code, drop the folder into `.claude/skills/` and ask "find who is
behind our fraud disputes".

## Status: used once, not proven

- The method was used once on one merchant's data; the packaged scripts were written afterwards and are
  tested on synthetic data only. USED ONCE in that analysis: the fraud label, leakage guard, time split, lift
  tables with Wilson intervals, the log2-lift additive score, charge-by-charge replay and multi-link ring
  components. Suggested by replay on that data, not by live use: refunding a confirmed account's open charges
  at its first early fraud warning prevents most of its disputes.
- Before trusting the output, backtest as of one to two months ago and compare with what happened since,
  then run any rule in log-only (shadow) mode first. See `SKILL.md`.
- DOCUMENTED: the packaged scripts (a generalisation of that analysis, tested on synthetic fixtures) and
  the Stripe field mapping.
- PROPOSED: the extra exclusion states, the measured maturity lag, money-chosen thresholds, the hold
  precision floor, the first-crossing trust rule, the ring classes, the contest pre-check and the weekly
  routine.

## Security

The export and every output describe real customers. Hash identifiers with a keyed HMAC before analysis
(`scripts/hash_ids.py`), keep the key out of the work folder, keep the work folder at mode 0700 outside any
git clone, and never commit or publish exports, reports or the merchant's fitted rules. The scripts read
local files only and never call a network. Nothing in this skill changes a processor account; every action
is a proposal for a human to approve.

MIT.
