#!/usr/bin/env python3
"""Fit the transparent additive score on the training cohort and score every account and charge.

Usage:
  python3 -I scripts/score.py --work WORK_DIR [--cost cost.json] [--weights frozen.json]

Reads WORK_DIR/{account,charge,current}_features.csv and meta.json from build_features.py and an optional cost file,
never calls a network and writes WORK_DIR/weights.json (with --weights, a copy of the frozen file) plus
account_scores.csv, charge_scores.csv and current_scores.csv. For a weekly rerun with frozen weights, build with
--split-at set to the weights' fitted_on.split_at so the test cohort stays out of sample. Weights and thresholds are fitted on split=train only; test accounts are never used for tuning.
Exit codes: 0 done, 1 usage, 2 data contract, 3 too few labels (weights.json says so and every score is 0).
"""
import argparse
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location(
    "drd_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "drd_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)


def load_rows(work, name):
    rows, synthetic, _ = C.read_csv(os.path.join(work, name), ("account_id", "split"))
    return rows, synthetic


def fit(account_rows, charge_rows, cost, strength=5.0, min_hits=2, meta=None):
    train = [dict(r, is_fraud=int(r["label"] == "fraud")) for r in account_rows
             if r["split"] == "train" and r["label"] in ("fraud", "good")]
    good_scores = [float(r["max_risk_score_success"]) for r in train
                   if not r["is_fraud"] and r["max_risk_score_success"] != ""]
    signals = C.expand_signals(good_scores)
    weights = C.fit_weights(train, signals, strength=strength, min_hits=min_hits)
    weights["status"] = "fitted"
    train_charges = [r for r in charge_rows if r["split"] == "train"]
    for r in train_charges:
        r["score"] = C.score_row(r, weights)[0]
    scored = [(C.score_row(r, weights)[0], r["is_fraud"]) for r in train]
    floor = float(cost.get("hold_min_precision", 0.5))

    def precise_enough(c):
        flagged = [y for s, y in scored if s >= c]
        return bool(flagged) and sum(flagged) / float(len(flagged)) >= floor

    step_up = C.choose_threshold(train_charges, cost, float(cost["stepup_abandon_rate"]))
    hold = C.choose_threshold(train_charges, cost, float(cost["hold_abandon_rate"]), allowed=precise_enough)
    if hold is not None and step_up is not None and hold < step_up:
        hold = step_up
    points = [w["points"] for w in weights["signals"]]
    weights["thresholds"] = {"watch": min(points) if points else None, "step_up": step_up, "hold": hold}
    weights["threshold_basis"] = ("step_up and hold maximise expected net saving on training charges under the cost "
                                  "file (abandon rates %s and %s); hold also needs training-account precision of at "
                                  "least %s; watch = any one scoring signal"
                                  % (C.fnum(cost["stepup_abandon_rate"]), C.fnum(cost["hold_abandon_rate"]),
                                     C.pct(floor)))
    weights["prior_strength"], weights["min_hits"] = strength, min_hits
    weights["cost"] = cost
    meta = meta or {}
    weights["fitted_on"] = {k: meta.get(k) for k in ("split_at", "mature_cut", "data_end", "window_days",
                                                     "label_mode", "fraud_reasons")}
    return weights


def check_frozen(weights, meta):
    """Frozen weights only mean something on features built the same way; warn when the test cohort moved."""
    fitted = weights.get("fitted_on") or {}
    for key in ("window_days", "label_mode"):
        if fitted.get(key) is not None and fitted.get(key) != meta.get(key):
            raise C.ContractError("frozen weights were fitted with %s=%s, this build uses %s; rebuild with the same "
                                  "setting" % (key, fitted.get(key), meta.get(key)))
    if fitted.get("split_at") and fitted["split_at"] != meta.get("split_at"):
        print("warning: these weights were fitted before %s but this build splits at %s; rebuild with --split-at %s "
              "or the test cohort is not out of sample" % (fitted["split_at"], meta.get("split_at"),
                                                          fitted["split_at"]), file=sys.stderr)


def apply(rows, weights, id_field, extra):
    out = []
    for r in rows:
        score, fired = C.score_row(r, weights)
        row = {id_field: r[id_field]}
        row.update({k: r.get(k, "") for k in extra})
        row.update({"score": score, "fired": ";".join(fired)})
        out.append(row)
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--work", required=True)
    p.add_argument("--cost", help="cost.json (see examples/cost.json); defaults are placeholders")
    p.add_argument("--weights", help="apply these frozen weights instead of fitting")
    p.add_argument("--prior-strength", type=float, default=5.0, help="pseudo-observations shrinking lift to 1")
    p.add_argument("--min-hits", type=int, default=2, help="positives a signal needs before it can earn points")
    a = p.parse_args(argv)
    code = C.EXIT_OK
    try:
        cost = C.load_cost(a.cost)
        account_rows, synthetic = load_rows(a.work, "account_features.csv")
        charge_rows, _ = C.read_csv(os.path.join(a.work, "charge_features.csv"), ("attempt_id", "split"))[:2]
        current_rows, _ = load_rows(a.work, "current_features.csv")
        meta = C.read_json(os.path.join(a.work, "meta.json"))
        if a.weights:
            weights = C.read_json(a.weights)
            check_frozen(weights, meta)
            if os.path.abspath(a.weights) != os.path.abspath(os.path.join(a.work, "weights.json")):
                C.write_json(os.path.join(a.work, "weights.json"), weights)  # evaluate.py reads the work copy
        else:
            try:
                weights = fit(account_rows, charge_rows, cost, a.prior_strength, a.min_hits, meta)
            except C.InsufficientLabels as exc:
                print("insufficient labels: %s" % exc, file=sys.stderr)
                weights = {"status": "insufficient_labels", "reason": str(exc), "signals": [], "candidates": [],
                           "thresholds": {"watch": None, "step_up": None, "hold": None}, "cost": cost}
                code = C.EXIT_LABELS
            weights["synthetic"] = synthetic
            C.write_json(os.path.join(a.work, "weights.json"), weights)
        C.write_csv(os.path.join(a.work, "account_scores.csv"), ["account_id", "split", "label", "score", "fired"],
                    apply(account_rows, weights, "account_id", ("split", "label")), synthetic)
        C.write_csv(os.path.join(a.work, "current_scores.csv"), ["account_id", "split", "label", "score", "fired"],
                    apply(current_rows, weights, "account_id", ("split", "label")), synthetic)
        C.write_csv(os.path.join(a.work, "charge_scores.csv"),
                    ["attempt_id", "account_id", "split", "charge_class", "score", "fired"],
                    apply(charge_rows, weights, "attempt_id", ("account_id", "split", "charge_class")), synthetic)
    except C.ContractError as exc:
        print("data contract: %s" % exc, file=sys.stderr)
        return C.EXIT_CONTRACT
    except (OSError, ValueError) as exc:
        print("io: %s" % exc, file=sys.stderr)
        return C.EXIT_USAGE
    t = weights["thresholds"]
    print("status %s; %d scoring signal(s): %s" % (weights["status"], len(weights["signals"]),
          ", ".join("%s=%s" % (w["key"], C.fnum(w["points"])) for w in weights["signals"]) or "none"))
    print("thresholds watch=%s step_up=%s hold=%s" % tuple(C.fnum(t[k]) or "none" for k in ("watch", "step_up", "hold")))
    return code


if __name__ == "__main__":
    sys.exit(main())
