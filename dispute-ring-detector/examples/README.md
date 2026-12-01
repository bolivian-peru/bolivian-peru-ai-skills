# Examples (synthetic)

Everything in this folder is generated test data. It describes the generator, not any merchant, and every CSV starts with a `# SYNTHETIC` line. Run the skill on your own export; never present numbers from here as findings.

| File | What it is |
|---|---|
| `data/*.csv` | A synthetic export in the shape of [references/data-contract.md](../references/data-contract.md), from `make_synthetic.py --seed 7`. |
| `synthetic-truth.csv` | The generator's account kinds. Tests read it; the method never does. |
| `cost.json` | The cost model used for the sample. Replace every value with your own. |
| `sample-report.md` | `evaluate.py` output on `data/`. Its title says SYNTHETIC DATA, NOT A FINDING. |

The generator models about a thousand accounts over 300 days: repeat buyers (some with a declined card at their first payment, some buying again the same day), heavy buyers, households sharing a card, customers behind shared VPN exits, two friendly-fraud disputes, two account takeovers near the end, a fraud ring held together by rarely shared IPs, devices and a few cards (with attempt-only members, wallet-only members and a slow-burn account), lone fraudsters (two with a quiet first week) and a card-testing cluster. Sizes and rates are invented.

Regenerate after changing any script (the end-to-end test fails until you do):

```bash
cd dispute-ring-detector
W=$(mktemp -d)
python3 -I -B scripts/make_synthetic.py --out examples/data --truth examples/synthetic-truth.csv --seed 7
python3 -I -B scripts/build_features.py --data examples/data --out $W
python3 -I -B scripts/score.py --work $W --cost examples/cost.json
python3 -I -B scripts/rings.py --data examples/data --work $W
python3 -I -B scripts/evaluate.py --data examples/data --work $W --cost examples/cost.json --out examples/sample-report.md
```
