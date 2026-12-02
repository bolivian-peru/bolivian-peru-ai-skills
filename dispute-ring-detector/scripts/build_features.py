#!/usr/bin/env python3
"""Build leakage-safe features from a merchant's card export.

Usage:
  python3 -I scripts/build_features.py --data DATA_DIR --out WORK_DIR [--window-days 7] [--as-of ISO]

Reads the CSV files described in references/data-contract.md, never calls a network and writes only into WORK_DIR:
  account_features.csv  one row per account, features from [first attempt, first attempt + window), cut at the label
  charge_features.csv   one row per successful charge, features from the trailing window strictly before the charge
  current_features.csv  one row per account, features from the trailing window ending at the end of the data
  meta.json             window, label-maturity lag, time split, counts
Every feature uses only events strictly before its cutoff; other accounts' labels count only once they were known.
Exit codes: 0 done, 1 usage, 2 data contract or leakage guard.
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

ACCOUNT_HEAD = ("account_id", "label", "exclude_reason", "split", "first_attempt_at", "first_success_at",
                "label_at", "cutoff_at")
CHARGE_HEAD = ("attempt_id", "account_id", "created_at", "split", "account_label", "charge_class", "amount",
               "disputed", "efw", "reversed", "delivered_cost", "reports", "charge_risk_score", "off_session",
               "three_ds")


def build(data_dir, out_dir, window_days=7.0, as_of=None, maturity=None, split_at=None, train_frac=2.0 / 3.0,
          fraud_reasons=("fraudulent",), label_mode="efw_or_dispute", caps=None):
    ds = C.Dataset(data_dir, as_of=as_of)
    info = C.account_labels(ds, fraud_reasons, label_mode)
    if maturity is None:
        maturity, maturity_basis = C.maturity_days(info, ds.data_end, train_frac)
    else:
        maturity_basis = "set by --maturity-days"
    mature_cut = ds.data_end - maturity * C.DAY
    mature = sorted(v["first_success"] for v in info.values()
                    if v["first_success"] is not None and v["first_success"] <= mature_cut)
    if split_at is None:
        split_at = C.quantile(mature, train_frac) if mature else mature_cut
    window = window_days * C.DAY
    label_at = {a: v["label_at"] for a, v in info.items()}
    links = C.LinkIndex(ds, label_at, caps)
    os.makedirs(out_dir, exist_ok=True)

    states = {a: C.label_state(v, mature_cut) for a, v in info.items()}
    splits = {a: C.split_of(v, split_at, mature_cut) for a, v in info.items()}

    account_rows, current_rows, charge_rows = [], [], []
    for account in sorted(ds.accounts):
        v = info[account]
        label, reason = states[account]
        base = {"account_id": account, "label": label, "exclude_reason": reason, "split": splits[account],
                "first_attempt_at": C.fmt_time(v["first_attempt"]), "first_success_at": C.fmt_time(v["first_success"]),
                "label_at": C.fmt_time(v["label_at"])}
        if v["first_attempt"] is not None:
            cutoff = v["first_attempt"] + window
            if v["label_at"] is not None:
                cutoff = min(cutoff, v["label_at"])
                if cutoff > v["label_at"]:
                    raise C.LeakageError("cutoff after label for %s" % account)
            row = dict(base, cutoff_at=C.fmt_time(cutoff))
            row.update(C.features_at(ds, account, cutoff, window, links, info))
            account_rows.append(row)
        now = ds.data_end + 1.0
        row = dict(base, cutoff_at=C.fmt_time(now))
        row.update(C.features_at(ds, account, now, window, links, info))
        current_rows.append(row)
        for x in ds.by_account.get(account, []):
            if x["outcome"] != "succeeded":
                continue
            money = C.charge_outcome(ds, x, fraud_reasons)
            if label == "fraud" and money["fraud_charge"]:
                klass = "fraud"
            elif label == "good":
                klass = "good"
            else:
                klass = "other"
            row = {"attempt_id": x["id"], "account_id": account, "created_at": C.fmt_time(x["t"]),
                   "split": splits[account], "account_label": label, "charge_class": klass, "amount": x["amount"],
                   "charge_risk_score": x["risk_score"], "off_session": int(x["off_session"]),
                   "three_ds": x["three_ds"]}
            row.update(money)
            row.update(C.features_at(ds, account, x["t"], window, links, info))
            charge_rows.append(row)

    feats = list(C.FEATURE_COLUMNS)
    C.write_csv(os.path.join(out_dir, "account_features.csv"), list(ACCOUNT_HEAD) + feats, account_rows, ds.synthetic)
    C.write_csv(os.path.join(out_dir, "current_features.csv"), list(ACCOUNT_HEAD) + feats, current_rows, ds.synthetic)
    C.write_csv(os.path.join(out_dir, "charge_features.csv"), list(CHARGE_HEAD) + feats, charge_rows, ds.synthetic)

    counts = {}
    for account in sorted(ds.accounts):
        key = "%s/%s" % (splits[account], states[account][0])
        counts[key] = counts.get(key, 0) + 1
    meta = {
        "synthetic": ds.synthetic, "window_days": window_days, "maturity_days": maturity,
        "maturity_basis": maturity_basis, "data_end": C.fmt_time(ds.data_end), "mature_cut": C.fmt_time(mature_cut),
        "split_at": C.fmt_time(split_at), "label_mode": label_mode, "fraud_reasons": sorted(fraud_reasons),
        "link_caps": links.caps, "counts": counts, "accounts": len(ds.accounts), "attempts": len(ds.attempts),
        "successful_charges": len(charge_rows), "has_balance": ds.has_balance, "has_deliveries": ds.has_deliveries,
        "as_of": C.fmt_time(as_of) if as_of is not None else "",
    }
    C.write_json(os.path.join(out_dir, "meta.json"), meta)
    return meta


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--data", required=True, help="folder with accounts.csv, attempts.csv and the optional tables")
    p.add_argument("--out", required=True, help="work folder for the feature files")
    p.add_argument("--window-days", type=float, default=7.0, help="trailing feature window (default 7)")
    p.add_argument("--as-of", help="ignore every event at or after this time (retro analysis)")
    p.add_argument("--maturity-days", type=float, help="override the measured label-maturity lag")
    p.add_argument("--split-at", help="train/test boundary on first-success time (default: 2/3 quantile)")
    p.add_argument("--train-frac", type=float, default=2.0 / 3.0)
    p.add_argument("--fraud-reasons", default="fraudulent", help="comma list of dispute reasons that count as fraud")
    p.add_argument("--label", choices=("efw_or_dispute", "dispute"), default="efw_or_dispute",
                   help="positive label; with 'dispute' an early fraud warning becomes a feature")
    p.add_argument("--cap-ip", type=int, default=C.DEFAULT_CAPS["ip"])
    p.add_argument("--cap-card", type=int, default=C.DEFAULT_CAPS["card"])
    p.add_argument("--cap-device", type=int, default=C.DEFAULT_CAPS["device"])
    a = p.parse_args(argv)
    try:
        meta = build(a.data, a.out, a.window_days, C.parse_time(a.as_of, "--as-of") if a.as_of else None,
                     a.maturity_days, C.parse_time(a.split_at, "--split-at") if a.split_at else None, a.train_frac,
                     tuple(r.strip().lower() for r in a.fraud_reasons.split(",") if r.strip()), a.label,
                     {"ip": a.cap_ip, "card": a.cap_card, "device": a.cap_device})
    except C.ContractError as exc:
        print("data contract: %s" % exc, file=sys.stderr)
        return C.EXIT_CONTRACT
    except OSError as exc:
        print("io: %s" % exc, file=sys.stderr)
        return C.EXIT_USAGE
    print("accounts %d, attempts %d, successful charges %d, window %s d, maturity %s d, split at %s"
          % (meta["accounts"], meta["attempts"], meta["successful_charges"], C.fnum(meta["window_days"]),
             C.fnum(meta["maturity_days"]), meta["split_at"]))
    print("counts: " + ", ".join("%s=%d" % kv for kv in sorted(meta["counts"].items())))
    return C.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
