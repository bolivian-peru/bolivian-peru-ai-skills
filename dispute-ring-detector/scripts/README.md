# Scripts

Python 3.9 or newer, standard library only. Every script reads CSV or JSON, never calls a network, and writes only into the folder it is given. Run them with `python3 -I` (isolated mode); each loads `drd_common.py` by explicit path, so isolated mode does not break imports.

## 1. Files

| File | What it is | Status | Who may run it |
|---|---|---|---|
| `drd_common.py` | Shared code: loader and data contract, labels, maturity, leakage guard, features, signals, score, money replay, refund value, Wilson intervals, keyed hashing. | Tested on fixtures. | Imported only. |
| `hash_ids.py` | Replaces identifier columns with HMAC-SHA256 hashes; the key comes from the environment. | Tested. | Whoever holds the raw export, before anyone else sees it. |
| `build_features.py` | Labels, maturity lag, time split, and account, charge and live features. | Method USED ONCE on one merchant; script tested on fixtures. | Any analyst, on hashed data. |
| `score.py` | Fits the additive score on train and picks thresholds by money; scores accounts and charges. `--weights` applies frozen weights. | As above. | Any analyst. |
| `rings.py` | Account graph over shared cards, devices and rarely shared IPs; components and classes. | As above. | Any analyst. |
| `evaluate.py` | Out-of-sample signal, score and rule evaluation, the accounts to act on, contest leads, review list, rings, checkout, monitoring; writes `report.md` and `evaluation.json`. | As above. | Any analyst. Its output proposes; it never acts. |
| `make_synthetic.py` | Deterministic synthetic export for tests and the sample. | Tested. | Anyone. Never mix its output with real data. |
| `tests/` | `python3 -I -B -m unittest discover -s tests -p 'test_*.py'` from this folder. Wilson intervals, leakage guard, scoring, rings, end to end, examples in sync. | 40 tests. | Anyone. |

## 2. Run order

```bash
cd dispute-ring-detector
W=~/dispute-work/run-$(date +%Y%m%d)            # outside any git clone; mode 0700
python3 -I scripts/build_features.py --data ~/dispute-work/data --out $W
python3 -I scripts/score.py --work $W --cost ~/dispute-work/cost.json
python3 -I scripts/rings.py --data ~/dispute-work/data --work $W
python3 -I scripts/evaluate.py --data ~/dispute-work/data --work $W --cost ~/dispute-work/cost.json
```

Weekly rerun with frozen weights: `build_features.py ... --split-at <fitted_on.split_at from weights.json>`, then `score.py --work $W --weights <frozen weights.json>` (it copies them into `$W` and refuses a different window or label mode), rings, evaluate.

Useful flags: `--window-days`, `--as-of` (retro run), `--maturity-days`, `--split-at`, `--label dispute`, `--fraud-reasons fraudulent,unrecognized`, `--cap-ip/--cap-card/--cap-device` (build and rings), `--prior-strength` and `--min-hits` (score), `--bars` (evaluate).

## 3. Exit codes

| Code | Meaning |
|---|---|
| 0 | Done. |
| 1 | Usage or I/O error (missing argument, unreadable file, missing hash key). |
| 2 | Data contract or leakage guard: a missing file or column, a bad value, a join that fails, an event at or after a cutoff. Fix the export; never bypass. |
| 3 | Too few labels: fewer than 5 positive or 20 negative training accounts. `score.py` writes weights with status `insufficient_labels` and zero scores; `evaluate.py` still writes the descriptive sections with a banner. |

## 4. Known limits

- Accounts are treated as independent in the statistics; ring members are not.
- Money figures assume friction stops a gated fraud charge; shadow-test before trusting them.
- One currency per export; amounts in major units.
- The ring graph is hindsight and caps hubs by degree only.
- The scripts generalise the analysis behind the field notes and are tested on synthetic fixtures; validate on your own data with `--as-of` retro runs before relying on them.
- The fixture-sync test compares regenerated fixtures byte for byte. It was run on Python 3.9; if another Python version's `random` module ever generates different fixtures, regenerate `examples/` (see examples/README.md) rather than loosening the test.
