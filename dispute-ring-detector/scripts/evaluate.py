#!/usr/bin/env python3
"""Evaluate signals, score and rules out of sample, list accounts to act on, and write the report.

Usage:
  python3 -I scripts/evaluate.py --data DATA_DIR --work WORK_DIR [--cost cost.json] [--bars bars.json]
                                 [--out WORK_DIR/report.md]

Reads the export, the build/score/rings outputs in WORK_DIR, the cost file and the monitoring bars (default
references/monitoring-bars.json), never calls a network and writes report.md and evaluation.json. All tuning happened
on split=train in score.py; this script reports split=test. Every rate is printed with its numerator, denominator and
a 95% Wilson interval. A report built from fixtures says SYNTHETIC DATA, NOT A FINDING in its title.
Exit codes: 0 done, 1 usage, 2 data contract, 3 too few labels (report written with the banner).
"""
import argparse
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("drd_common", os.path.join(HERE, "drd_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

DEFAULT_BARS = os.path.join(HERE, os.pardir, "references", "monitoring-bars.json")
FINAL_STATUSES = ("won", "lost", "prevented")


# ---------------------------------------------------------------- formatting

def money(value, cost):
    if value is None:
        return "n/a"
    unit = cost.get("currency") or ""
    return ("%s %s" % (unit, "{:,.0f}".format(value))).strip()


def rate(k, n):
    if not n:
        return "n/a (0/0)"
    lo, hi = C.wilson(k, n)
    return "%s (%d/%d, %s-%s)" % (C.pct(k / float(n)), k, n, C.pct(lo), C.pct(hi))


def lift_text(st):
    if not st or st["lift"] is None:
        return "n/a"
    return "%.1fx (%.1f-%.1f)" % (st["lift"], st["lift_lo"], st["lift_hi"])


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return out


def short(account):
    return account[-8:]


# ---------------------------------------------------------------- loading

def load(work):
    meta = C.read_json(os.path.join(work, "meta.json"))
    weights = C.read_json(os.path.join(work, "weights.json"))
    rings = C.read_json(os.path.join(work, "rings.json"))
    acc = {r["account_id"]: r for r in C.read_csv(os.path.join(work, "account_features.csv"), ("account_id",))[0]}
    cur = {r["account_id"]: r for r in C.read_csv(os.path.join(work, "current_features.csv"), ("account_id",))[0]}
    charges = C.read_csv(os.path.join(work, "charge_features.csv"), ("attempt_id",))[0]
    scores = {r["attempt_id"]: r for r in C.read_csv(os.path.join(work, "charge_scores.csv"), ("attempt_id",))[0]}
    for r in charges:
        r["score"] = float(scores[r["attempt_id"]]["score"]) if r["attempt_id"] in scores else 0.0
        r["fired"] = scores.get(r["attempt_id"], {}).get("fired", "")
    acc_scores = {r["account_id"]: r for r in C.read_csv(os.path.join(work, "account_scores.csv"), ("account_id",))[0]}
    cur_scores = {r["account_id"]: r for r in C.read_csv(os.path.join(work, "current_scores.csv"), ("account_id",))[0]}
    return meta, weights, rings, acc, cur, charges, acc_scores, cur_scores


def num(row, key, default=0.0):
    value = row.get(key, "")
    return default if value in ("", None) else float(value)


# ---------------------------------------------------------------- sections

def signal_section(acc, weights):
    """Lift of every candidate signal on train and test accounts (first window, before the label)."""
    sets = {}
    for split in ("train", "test"):
        rows = [dict(r, is_fraud=int(r["label"] == "fraud")) for r in acc.values()
                if r["split"] == split and r["label"] in ("fraud", "good")]
        pos = sum(r["is_fraud"] for r in rows)
        sets[split] = (rows, pos, pos / float(len(rows)) if rows else 0.0)
    good_scores = [num(r, "max_risk_score_success") for r in sets["train"][0]
                   if not r["is_fraud"] and r["max_risk_score_success"] != ""]
    signals = C.expand_signals(good_scores)
    stats = []
    for s in signals:
        tr = C.signal_stats(sets["train"][0], s, sets["train"][2], sets["train"][1]) if sets["train"][1] else None
        te = C.signal_stats(sets["test"][0], s, sets["test"][2], sets["test"][1]) if sets["test"][1] else None
        stats.append((s, tr, te))
    stats.sort(key=lambda x: (-(x[1]["lift_lo"] or 0) if x[1] else 0, x[0]["key"]))
    scored = {w["key"] for w in weights.get("signals", [])}
    lines = table(("signal", "family", "earns points", "train flagged (hits)", "train lift (95% CI)", "train recall",
                   "test lift (95% CI)", "test recall"),
                  [(s["key"], s["family"], "never (identity)" if not s["scorable"] else ("yes" if s["key"] in scored else "no"),
                    "%d (%d)" % (tr["flagged"], tr["hits"]) if tr else "n/a", lift_text(tr),
                    C.pct(tr["recall"]) if tr else "n/a", lift_text(te), C.pct(te["recall"]) if te else "n/a")
                   for s, tr, te in stats if tr and tr["flagged"]])
    return sets, lines, [{"key": s["key"], "train": tr, "test": te} for s, tr, te in stats]


def sweep_section(acc_scores, acc, weights):
    rows = [(float(acc_scores[a]["score"]), int(r["label"] == "fraud")) for a, r in acc.items()
            if r["split"] == "test" and r["label"] in ("fraud", "good") and a in acc_scores]
    pos = sum(y for _, y in rows)
    out, data = [], []
    for c in sorted({s for s, _ in rows if s > 0}):
        flagged = [y for s, y in rows if s >= c]
        k, n = sum(flagged), len(flagged)
        marks = [name for name, v in sorted(weights.get("thresholds", {}).items()) if v is not None and float(v) == c]
        out.append((C.fnum(c) + (" (%s)" % ", ".join(marks) if marks else ""), n, k, rate(k, n), rate(k, pos)))
        data.append({"threshold": c, "flagged": n, "hits": k, "positives": pos})
    return table(("score >=", "flagged", "fraud", "precision", "recall"), out), data, rows


def rule_set(weights, charges, meta, cost):
    t = weights.get("thresholds", {})
    trust = float(cost.get("trust_days", 30))
    win = C.fnum(meta["window_days"])
    rules = []
    if t.get("step_up") is not None:
        rules.append(("score >= step-up threshold %s" % C.fnum(t["step_up"]), "step_up",
                      lambda r, c=float(t["step_up"]): r["score"] >= c))
    if t.get("hold") is not None:
        rules.append(("score >= hold threshold %s" % C.fnum(t["hold"]), "hold",
                      lambda r, c=float(t["hold"]): r["score"] >= c))
    good = sorted(num(r, "charge_risk_score") for r in charges
                  if r["split"] == "train" and r["charge_class"] == "good" and r["charge_risk_score"] != "")
    for q in sorted({int(round(C.quantile(good, p))) for p in C.RISK_SCORE_QUANTILES} if good else []):
        rules.append(("processor risk score on this charge >= %d (above %s of good charges)"
                      % (q, C.pct(sum(1 for g in good if g < q) / float(len(good)))), "step_up",
                      lambda r, q=q: r["charge_risk_score"] != "" and float(r["charge_risk_score"]) >= q))
    rules += [
        ("processor high-risk decline on the account in the last %s days" % win, "hold",
         lambda r: num(r, "risk_blocks") >= 1),
        ("account not yet trusted (under %s days of paid history, no non-card history)" % C.fnum(trust), "step_up",
         lambda r: num(r, "paid_history_days") < trust and num(r, "has_noncard_history") < 1),
        ("off-session charge on an account never 3-D Secure authenticated", "step_up",
         lambda r: r["off_session"] == "1" and num(r, "prior_3ds_authenticated") < 1),
        ("early fraud warning already received on the account", "hold", lambda r: num(r, "efw_before") >= 1),
    ]
    return rules


def replay_section(rules, charges, cost):
    by_split = {s: [r for r in charges if r["split"] == s] for s in ("train", "test")}
    results = []
    for name, action, fn in rules:
        abandon = float(cost["stepup_abandon_rate" if action == "step_up" else "hold_abandon_rate"])
        tr = C.replay(by_split["train"], fn, cost, abandon)
        te = C.replay(by_split["test"], fn, cost, abandon)
        results.append({"rule": name, "action": action, "train": tr, "test": te})
    best = max(results, key=lambda x: x["train"]["net"]) if results else None
    rows = []
    for res in results:
        tr, te = res["train"], res["test"]
        rows.append((res["rule"] + (" **(best on train)**" if res is best and best["train"]["net"] > 0 else ""),
                     res["action"].replace("_", "-"), C.pct(te["fraud_gated_share"]), C.pct(te["good_touched_share"]),
                     money(te["net"], cost), "%s / %s / %s" % (C.pct(tr["fraud_gated_share"]),
                                                              C.pct(tr["good_touched_share"]), money(tr["net"], cost))))
    lines = table(("rule (features known before each charge)", "action", "test: fraud loss gated",
                   "test: good revenue touched", "test: net saving", "train: gated / touched / net"), rows)
    return lines, results, best


def efw_section(ds, info, meta, cost):
    """How often an account's other charges become disputes after its first label, and the refund break-even."""
    mature_cut = C.parse_time(meta["mature_cut"])
    k = n = 0
    after_first = total_fraud_disputes = with_efw_first = 0
    lag_efw, lag_dispute, efw_to_dispute = [], [], []
    for account, v in info.items():
        if v["label_at"] is None:
            continue
        first_efw = None
        for x in ds.by_account.get(account, []):
            if x["outcome"] != "succeeded":
                continue
            efws = ds.efw_by_att.get(x["id"], [])
            disputes = [d for d in ds.disputes_by_att.get(x["id"], []) if d["reason"] in meta["fraud_reasons"]]
            if efws:
                first_efw = efws[0]["t"] if first_efw is None else min(first_efw, efws[0]["t"])
                lag_efw.append((efws[0]["t"] - x["t"]) / C.DAY)
            for d in disputes:
                lag_dispute.append((d["t"] - x["t"]) / C.DAY)
                if efws and efws[0]["t"] < d["t"]:
                    with_efw_first += 1
                    efw_to_dispute.append((d["t"] - efws[0]["t"]) / C.DAY)
            L = v["label_at"]
            if x["t"] < L and x["t"] <= mature_cut:
                refunded = sum(r["amount"] for r in ds.refunds_by_att.get(x["id"], []) if r["t"] <= L)
                open_at_label = not any(d["t"] <= L for d in disputes) and refunded < x["amount"]
                if open_at_label and not any(r["t"] > L for r in ds.refunds_by_att.get(x["id"], [])):
                    n += 1
                    k += int(any(d["t"] > L for d in disputes))
        for x in ds.by_account.get(account, []):
            for d in ds.disputes_by_att.get(x["id"], []):
                if d["reason"] in meta["fraud_reasons"]:
                    total_fraud_disputes += 1
                    after_first += int(first_efw is not None and d["t"] > first_efw)
    p = k / float(n) if n else None
    fee = float(cost["dispute_fee"]) + float(cost.get("ratio_cost_per_report", 0.0))
    breakeven = p * fee / (1.0 - p) if p is not None and p < 1 else None
    lines = [
        "- Charges still undisputed and unrefunded when their account got its first label, later disputed as fraud: "
        "%s. This is p, the dispute probability used for refund decisions." % rate(k, n),
        "- Fraud disputes filed after the account's first early fraud warning: %s." % rate(after_first, total_fraud_disputes),
        "- Fraud disputes with an early fraud warning on the same charge first: %s." % rate(with_efw_first, total_fraud_disputes),
        "- Median days: charge to early fraud warning %s; charge to fraud dispute %s; warning to dispute %s." % (
            C.fnum(C.median(lag_efw), 1) or "n/a", C.fnum(C.median(lag_dispute), 1) or "n/a",
            C.fnum(C.median(efw_to_dispute), 1) or "n/a"),
        "- For one warned charge whose fraud is not confirmed, refunding pays on fees alone below p x (fee + report "
        "cost) / (1 - p) = %s at this p. For an account confirmed as fraud, refund its open charges regardless: they "
        "are the cardholder's money, and each refund removes a likely dispute (decision-ladder.md, section 4)."
        % money(breakeven, cost),
    ]
    return lines, {"p_dispute": p, "p_k": k, "p_n": n, "breakeven_amount": breakeven,
                   "disputes_after_first_efw": after_first, "fraud_disputes": total_fraud_disputes}


def account_money(ds, meta, cost):
    window = float(cost.get("dispute_window_days", 120)) * C.DAY
    out = {}
    for account in sorted(ds.accounts):
        succ = [x for x in ds.by_account.get(account, []) if x["outcome"] == "succeeded"]
        open_rows = []
        for x in succ:
            disputed = bool(ds.disputes_by_att.get(x["id"]))
            refunded = sum(r["amount"] for r in ds.refunds_by_att.get(x["id"], []))
            if not disputed and refunded < x["amount"] and x["t"] >= ds.data_end - window:
                open_rows.append((x, x["amount"] - refunded))
        fraud_charges = [x for x in succ if C.charge_outcome(ds, x, meta["fraud_reasons"])["fraud_charge"]]
        out[account] = {"paid": sum(x["amount"] for x in succ), "successes": len(succ), "open": open_rows,
                        "fraud_charges": len(fraud_charges),
                        "lifetime_days": (succ[-1]["t"] - succ[0]["t"]) / C.DAY if succ else 0.0}
    return out


MAX_ROWS = 30


def timelines(charges, cur, cur_scores):
    """Per account: its charge rows in time order, then the live row (end of data), each with score and signals."""
    by = {}
    for r in sorted(charges, key=lambda x: (x["account_id"], x["created_at"], x["attempt_id"])):
        by.setdefault(r["account_id"], []).append(r)
    for a in sorted(cur):
        live = dict(cur[a], created_at=cur[a]["cutoff_at"], score=float(cur_scores.get(a, {}).get("score", 0) or 0),
                    fired=cur_scores.get(a, {}).get("fired", ""))
        by.setdefault(a, []).append(live)
    return by


def first_crossing(rows, threshold, start, end, cost):
    """First row in [start, end) whose score reaches the threshold, and whether trust exempted it at that moment.
    Trust is read on that row, never at the end of the data, so an account cannot age into trust mid-burst."""
    for r in rows:
        t = C.parse_time(r["created_at"])
        if start <= t < end and float(r["score"]) >= threshold:
            return r, is_trusted(r, cost) and num(r, "risk_blocks") < 3
    return None, False


def crossing_precision(timeline, cur, info, threshold, cost):
    """Test accounts flagged by the same first-crossing rule the live list uses: charges in the first dispute
    window after the first success and, for fraud accounts, before the label. Returns (k, n)."""
    horizon = float(cost.get("dispute_window_days", 120)) * C.DAY
    k = n = 0
    for a, row in cur.items():
        if row["split"] != "test" or row["label"] not in ("fraud", "good"):
            continue
        v = info[a]
        end = v["first_success"] + horizon
        if v["label_at"] is not None:
            end = min(end, v["label_at"])
        hit, exempt = first_crossing([r for r in timeline.get(a, []) if "attempt_id" in r], threshold,
                                     v["first_success"], end, cost)
        if hit is not None and not exempt:
            n += 1
            k += int(row["label"] == "fraud")
    return k, n


def is_trusted(row, cost):
    return num(row, "paid_history_days") >= float(cost.get("trust_days", 30)) or num(row, "has_noncard_history") >= 1


def label_noise(v, m, cost):
    """Labelled, but looks like a genuine customer: long paid history before the label and a single fraud charge."""
    return (v["label_at"] is not None and v["first_success"] is not None and m["successes"] >= 5
            and (v["label_at"] - v["first_success"]) / C.DAY >= float(cost.get("trust_days", 30))
            and m["fraud_charges"] <= 1)


def act_section(ds, info, cost, cur, timeline, charges, weights, efw, rings, money_by):
    t = weights.get("thresholds", {})
    margin = 1.0 - float(cost["cogs_ratio"])
    per = float(cost["dispute_fee"]) + float(cost.get("ratio_cost_per_report", 0.0))
    window_start = ds.data_end - float(cost.get("dispute_window_days", 120)) * C.DAY
    ring_of = {m["account"]: c for c in rings["components"] for m in c["members"]}
    precision = {}
    for name in ("hold", "step_up"):
        if t.get(name) is not None:
            k, n = crossing_precision(timeline, cur, info, float(t[name]), cost)
            precision[name] = (k / float(n), C.wilson(k, n), k, n) if n else (None, None, k, n)

    fraud_cash = []
    for a in cur:
        if cur[a]["label"] == "fraud":
            rows = [r for r in charges if r["account_id"] == a and r["charge_class"] == "fraud"]
            fraud_cash.append(C.replay(rows, lambda r: True, cost, 0.0)["fraud_cash"])
    good_month = [money_by[a]["paid"] / max(30.0, money_by[a]["lifetime_days"]) * 30.0 * margin
                  for a in cur if cur[a]["label"] == "good"]
    loss_fraud, margin_good = C.median(fraud_cash) or 0.0, C.median(good_month) or 0.0
    p = efw["p_dispute"]
    found, exempted = [], []
    for a in sorted(cur):
        row, m, v = cur[a], money_by[a], info[a]
        ring = ring_of.get(a)
        rows = timeline.get(a, [])
        recent = [r for r in rows if C.parse_time(r["created_at"]) >= window_start]
        peak = max(recent, key=lambda r: float(r["score"])) if recent else None
        shown = (C.fnum(float(peak["score"])) + " peak" if peak else "0", (peak or {}).get("fired") or "-")
        state = row["label"] if row["label"] != "excluded" else row["exclude_reason"]
        step = value = risk = kind = None
        rank = 9
        if row["label"] == "fraud":
            if not m["open"]:
                continue
            total = sum(x for _, x in m["open"])
            fees = p * per * len(m["open"]) if p is not None else None
            if label_noise(v, m, cost):
                rank, kind, step = 2, "review first", "review first (possible genuine customer), then refund or contest"
                risk = "label may be wrong: long history, one fraud charge"
            else:
                rank, kind, risk = 0, "refund and lock", "labelled"
                step = "refund %d open charge(s) as fraud, lock the account" % len(m["open"])
            value = "refund %s; expected dispute fees avoided %s" % (money(total, cost), money(fees, cost))
        elif m["successes"]:
            if is_trusted(row, cost) and num(row, "risk_blocks") >= 3:
                rank, kind = 1, "protect"
                step = "protect: freeze card changes and balance spend, contact the owner through a known channel"
                risk = "trusted history now cycling cards: takeover or shared login"
            trusted_at_crossing = False
            for name, action, abandon in (("hold", "hold delivery and balance spend pending an identity check",
                                           cost["hold_abandon_rate"]),
                                          ("step_up", "step up: 3-D Secure on session, no off-session charges",
                                           cost["stepup_abandon_rate"])):
                if kind is not None or t.get(name) is None:
                    continue
                hit, exempt = first_crossing(rows, float(t[name]), window_start, ds.data_end + C.DAY, cost)
                if hit is None:
                    continue
                if exempt:  # the lower step-up threshold may still have crossed earlier, before trust
                    trusted_at_crossing = True
                    continue
                rank, kind, step = (1 if name == "hold" else 3), name.replace("_", "-"), action
                shown = ("%s on %s" % (C.fnum(float(hit["score"])), C.fmt_day(C.parse_time(hit["created_at"]))),
                         hit.get("fired") or "-")
                prec, ci, k, n = precision[name]
                if prec is not None:
                    value = money(prec * loss_fraud - (1 - prec) * margin_good * float(abandon), cost)
                    risk = "%s wrong (%d of %d test accounts, CI %s-%s)" % (
                        C.pct(1 - prec), n - k, n, C.pct(1 - ci[1]), C.pct(1 - ci[0]))
                break
            if kind is None and trusted_at_crossing:
                exempted.append(a)
            elif step is None and ring and ring["class"] == "labelled_ring":
                rank, kind, risk = 4, "ring review", "ring membership alone"
                step = "review: shares links with ring %s" % ring["id"]
        if step is None:
            continue
        found.append((rank, a, (short(a), state, shown[0], shown[1].replace(";", ", "), ring["id"] if ring else "-",
                                money(m["paid"], cost), money(sum(x for _, x in m["open"]), cost), step,
                                value or "n/a", risk or "-"),
                      {"account": a, "state": state, "score": shown[0], "kind": kind, "step": step, "value": value,
                       "risk": risk, "ring": ring["id"] if ring else None}))
    found.sort(key=lambda x: x[:2])
    counts = {}
    for f in found:
        counts[f[3]["kind"]] = counts.get(f[3]["kind"], 0) + 1
    lines = ["Proposed steps: %s." % ("; ".join("%s %d" % kv for kv in sorted(counts.items())) or "none"), ""]
    lines += table(("account", "state", "score (first crossing, or peak in the dispute window)", "signals then",
                    "ring", "paid", "open undisputed", "proposed step (needs a human yes)", "expected value",
                    "risk of error"), [f[2] for f in found[:MAX_ROWS]])
    if len(found) > MAX_ROWS:
        lines.append("%d more in evaluation.json." % (len(found) - MAX_ROWS))
    lines += ["", "Holds and step-ups fire on the first charge in the dispute window whose score reached the "
              "threshold; trust is read at that charge, so an account cannot age into trust during a burst. Risk "
              "of error is the share of test accounts flagged by the same first-crossing rule (charges in their "
              "first dispute window, before any label) that were not fraud. Expected value = that precision x "
              "median cash loss per fraud account (%s) minus the error share x median monthly good margin (%s) x "
              "abandon rate. Refunds: a confirmed-fraud account's open charges are the cardholder's money; refund "
              "them and lock the account; the fees line is p (section 5) x (dispute fee + report cost) per charge. "
              "Accounts already trusted when they first crossed go to the review list, unless they are cycling "
              "cards now." % (money(loss_fraud, cost), money(margin_good, cost))]
    return lines, [f[3] for f in found], exempted


def contest_section(ds, meta, info, money_by, cost):
    """Open fraud disputes on accounts that look like genuine customers: history before the charge, few fraud charges."""
    rows = []
    for x in ds.attempts:
        for d in ds.disputes_by_att.get(x["id"], []):
            if d["reason"] not in meta["fraud_reasons"] or d["status"] in FINAL_STATUSES:
                continue
            m = money_by[x["account"]]
            history = [y for y in ds.by_account.get(x["account"], []) if y["outcome"] == "succeeded"
                       and y["t"] <= x["t"] - float(cost.get("trust_days", 30)) * C.DAY
                       and not ds.disputes_by_att.get(y["id"])]
            prior = [y for y in history if y["card"] and y["card"] == x["card"]
                     and 120 * C.DAY <= d["t"] - y["t"] <= 365 * C.DAY
                     and ((y["ip"] and y["ip"] == x["ip"]) or (y["device"] and y["device"] == x["device"]))]
            ce3 = len(prior) >= 2 and x["network"] in ("visa", "")
            if not ce3 and not (len(history) >= 3 and m["fraud_charges"] <= 2):
                continue
            deliveries = [t for t in ds.deliveries_by_account.get(x["account"], []) if t >= x["t"]]
            rows.append((short(x["account"]), C.fmt_day(d["t"]), x["network"] or "?", d["reason_code"] or "?",
                         "%d undisputed payment(s) at least %s days earlier; %d match card and IP or device "
                         "120-365 days back%s" % (len(history), C.fnum(cost.get("trust_days", 30)), len(prior),
                                                   " (CE 3.0 pattern)" if ce3 else ""),
                         "%d delivery event(s) after the charge" % len(deliveries)))
    if not rows:
        return ["No open fraud dispute sits on an account with clean prior history."]
    return table(("account", "dispute date", "network", "reason code", "history", "usage"), rows) + [
        "", "Contest only where the cardholder clearly used the service. A CE 3.0 pattern is a lead, not eligibility: "
        "the processor applies the network rules, and only Visa reason code 10.4 qualifies (decision-ladder.md, "
        "section 5). Disputes on ring or burst accounts are not listed: contesting them spends the counter fee."]


def review_section(cur, exempted, info, money_by, rings, cost):
    rows, likely_good = [], [short(a) for a in exempted]
    for a in sorted(cur):
        row = cur[a]
        if row["label"] == "fraud":
            if label_noise(info[a], money_by[a], cost):
                rows.append((short(a), "labelled, but long paid history and one fraud charge", "label noise or "
                             "friendly fraud: check usage before refunding; consider contesting"))
            continue
        if not is_trusted(row, cost):
            continue
        if num(row, "risk_blocks") >= 3:
            rows.append((short(a), "trusted account now cycling cards (%d high-risk declines in the window)"
                         % num(row, "risk_blocks"), "account takeover or shared login: contact through a known "
                         "channel, reset credentials; do not refund its history"))
    if likely_good:
        rows.append((", ".join(likely_good[:12]) + (" and %d more" % (len(likely_good) - 12) if len(likely_good) > 12
                                                    else ""),
                     "%d account(s) crossed a threshold only after they were trusted" % len(likely_good),
                     "likely good: leave alone unless a second, independent signal appears"))
    households = [c for c in rings["components"] if c["class"] == "shared_instrument"]
    if households:
        rows.append(("; ".join(", ".join(short(m["account"]) for m in c["members"]) for c in households[:6])
                     + (" and %d more groups" % (len(households) - 6) if len(households) > 6 else ""),
                     "%d group(s) share a card with no declines and no labels" % len(households),
                     "household, team or agency card: not a ring unless other evidence appears"))
    return table(("account(s)", "why it is on this list", "suggested handling"), rows) if rows else \
        ["Nothing on the review list."]


def ring_section(rings, cost):
    comps = rings["components"]
    rows = [(c["id"], c["class"], c["size"], c["fraud_members"], c["attempt_only_members"],
             ", ".join("%s %d" % kv for kv in sorted(c["link_types"].items())),
             ", ".join(str(s) for s in c["card_only_piece_sizes"]) or "-", money(c["paid_total"], cost),
             money(c["fraud_gross"], cost)) for c in comps if c["class"] != "shared_instrument" or c["size"] > 2]
    lines = table(("ring", "class", "accounts", "fraud", "attempt-only", "links by type", "card-only pieces", "paid",
                   "fraud loss"), rows) if rows else ["No components."]
    lines += ["", "Hubs dropped (entities over their cap, linking nobody): %s." % ", ".join(
        "%s %d" % kv for kv in sorted(rings["hubs_dropped"].items()))]
    top = next((c for c in comps if c["class"] == "labelled_ring"), None)
    if top and top["size"] <= 80:
        lines += ["", "Ring %s. Each edge names the shared entity (type and the end of its hash). Attempt-only members "
                  "never got a charge through but hold the ring together." % top["id"], "", "```mermaid", "graph LR"]
        for m in top["members"]:
            tag = "FRAUD" if m["label"] == "fraud" else ("attempt-only" if not m["successes"] else
                                                         (m["exclude_reason"] or m["label"] or "unlabelled"))
            lines.append('  a%s["%s %s"]' % (short(m["account"]), short(m["account"]), tag))
        for link in top["links"]:
            for other in link["members"][1:]:
                lines.append("  a%s ---|%s %s| a%s" % (short(link["members"][0]), link["type"], link["entity"][-4:],
                                                      short(other)))
        lines.append("```")
    return lines


def checkout_section(charges):
    groups = {"fraud": [r for r in charges if r["charge_class"] == "fraud"],
              "good": [r for r in charges if r["charge_class"] == "good"]}

    def share(rows, fn):
        return rate(sum(1 for r in rows if fn(r)), len(rows))

    checks = (
        ("off-session, no 3-D Secure", lambda r: r["off_session"] == "1" and r["three_ds"] != "authenticated"),
        ("3-D Secure authenticated", lambda r: r["three_ds"] == "authenticated"),
        ("wallet that hides the card fingerprint", lambda r: num(r, "hidden_wallet_attempts") > 0),
        ("prepaid card in the window", lambda r: num(r, "prepaid") > 0),
    )
    rows = [(name, share(groups["fraud"], fn), share(groups["good"], fn)) for name, fn in checks]
    for q in (0.25, 0.5, 0.75, 0.9):
        f = sorted(num(r, "charge_risk_score") for r in groups["fraud"] if r["charge_risk_score"] != "")
        g = sorted(num(r, "charge_risk_score") for r in groups["good"] if r["charge_risk_score"] != "")
        rows.append(("processor risk score, %d%% quantile" % int(q * 100), C.fnum(C.quantile(f, q), 1) or "n/a",
                     C.fnum(C.quantile(g, q), 1) or "n/a"))
    return table(("successful charges", "fraud charges", "good charges"), rows)


def recommendations(rule_data, efw, cost):
    """Checkout changes derived from the replay: chosen on train, reported on test."""
    out = []
    for action, verb in (("step_up", "Step-up rule"), ("hold", "Hold rule")):
        cands = [r for r in rule_data if r["action"] == action and r["train"]["net"] > 0]
        if cands:
            r = max(cands, key=lambda x: x["train"]["net"])
            out.append("- %s (best on train): %s. Test: %s of fraud loss gated, %s of good revenue touched." % (
                verb, r["rule"], C.pct(r["test"]["fraud_gated_share"]), C.pct(r["test"]["good_touched_share"])))
    heavy = [r["rule"] for r in rule_data if (r["test"]["good_touched_share"] or 0) >= 0.3]
    if heavy:
        out.append("- Do not deploy as written (touch 30%% or more of good revenue on test): %s." % "; ".join(heavy))
    if efw["fraud_disputes"]:
        out.append("- At an account's first early fraud warning, refund its other open charges and hold it: %s of "
                   "fraud disputes were filed after that point." % C.pct(efw["disputes_after_first_efw"]
                                                                        / float(efw["fraud_disputes"])))
    out.append("- 3-D Secure cannot run on off-session payments or on most wallets. For a flagged off-session charge, "
               "ask the customer to pay on session instead of charging the saved card.")
    out.append("- Run every new rule in shadow first (log, do not act) and compare its hits with this replay.")
    return out


def monitoring_section(ds, bars):
    months = {}
    nets = {x["network"] for x in ds.attempts if x["network"]}

    def month(t):
        return C.fmt_day(t)[:7]

    def bucket(m):
        return months.setdefault(m, {k: 0 for k in ("settled", "visa", "mc", "efw_visa", "disp_visa", "disp_mc",
                                                    "disputes", "efw")})
    for x in ds.attempts:
        if x["outcome"] != "succeeded":
            continue
        b = bucket(month(x["t"]))
        b["settled"] += 1
        b["visa"] += int(x["network"] == "visa" or not nets)
        b["mc"] += int(x["network"] == "mastercard" or not nets)
        for e in ds.efw_by_att.get(x["id"], []):
            eb = bucket(month(e["t"]))
            eb["efw"] += 1
            eb["efw_visa"] += int(x["network"] == "visa" or not nets)
        for d in ds.disputes_by_att.get(x["id"], []):
            if d["status"] == "prevented":
                continue
            db = bucket(month(d["t"]))
            db["disputes"] += 1
            db["disp_visa"] += int(x["network"] == "visa" or not nets)
            db["disp_mc"] += int(x["network"] == "mastercard" or not nets)
    ordered = sorted(months)
    rows, series = [], {}
    for i, m in enumerate(ordered):
        b = months[m]
        prev_mc = months[ordered[i - 1]]["mc"] if i else 0
        vamp = (b["efw_visa"] + b["disp_visa"]) / float(b["visa"]) if b["visa"] else None
        mc = b["disp_mc"] / float(prev_mc) if prev_mc else None
        act = b["disputes"] / float(b["settled"]) if b["settled"] else None
        partial = i in (0, len(ordered) - 1)
        series[m] = {"vamp_ratio": (vamp, b["efw_visa"] + b["disp_visa"]), "mc_chargeback_ratio": (mc, b["disp_mc"]),
                     "dispute_activity": (act, b["disputes"]), "partial": partial}
        rows.append((m + (" (partial)" if partial else ""), b["settled"], b["efw"], b["disputes"], C.pct(vamp, 2),
                     C.pct(mc, 2), C.pct(act, 2)))
    lines = table(("month", "successful card charges", "early fraud warnings", "disputes (not prevented)",
                   "Visa-style ratio (EFW + disputes) / same-month Visa charges",
                   "Mastercard-style ratio disputes / previous-month MC charges", "dispute activity"), rows)
    if not nets:
        lines += ["", "No network column in the export: the Visa- and Mastercard-style ratios use all charges and are "
                  "only approximations."]
    lines += ["", "Bars (each from the source named; verify the current programme before relying on it):", ""]
    full = [m for m in ordered if not series[m]["partial"]]
    for bar in bars.get("bars", []):
        hits = [m for m in full if series[m][bar["metric"]][0] is not None
                and series[m][bar["metric"]][0] >= bar["ratio"] and series[m][bar["metric"]][1] >= bar.get("min_count", 0)]
        worst = max((series[m][bar["metric"]][0] for m in full if series[m][bar["metric"]][0] is not None),
                    default=None)
        lines.append("- %s: ratio %s with at least %s reports/month. Months over it: %s. Highest month: %s. Source: %s, "
                     "read %s." % (bar["id"], C.pct(bar["ratio"], 2), bar.get("min_count", 0),
                                   ", ".join(hits) or "none", C.pct(worst, 2), bar["source"], bar["read"]))
    lines += ["", "These are estimates from the export. The processor's monitoring report governs; the networks count "
              "refunded and won disputes too, and Visa counts a charge with both a warning and a dispute twice "
              "according to Stripe (see monitoring-thresholds.md)."]
    return lines, series


# ---------------------------------------------------------------- main

def build_report(data_dir, work, cost, bars):
    meta, weights, rings, acc, cur, charges, acc_scores, cur_scores = load(work)
    as_of = C.parse_time(meta["as_of"]) if meta.get("as_of") else None
    ds = C.Dataset(data_dir, as_of=as_of)
    info = C.account_labels(ds, meta["fraud_reasons"], meta["label_mode"])
    synthetic = meta.get("synthetic") or ds.synthetic
    sets, sig_lines, sig_data = signal_section(acc, weights)
    tr_pos, te_pos = sets["train"][1], sets["test"][1]
    insufficient = weights.get("status") != "fitted"
    title = "# Dispute ring report" + (" - SYNTHETIC DATA, NOT A FINDING" if synthetic else "")
    L = [title, ""]
    if synthetic:
        L += ["> Built from generated fixtures. Every number below describes the generator, not any merchant.", ""]
    if insufficient or min(tr_pos, te_pos) < C.HYPOTHESIS_POSITIVES:
        L += ["> **HYPOTHESES ONLY.** %d positive accounts in train and %d in test (under %d in at least one). Read every "
              "rate with its interval; do not deploy a rule on this evidence without a shadow run."
              % (tr_pos, te_pos, C.HYPOTHESIS_POSITIVES), ""]
    if insufficient:
        L += ["> Score not fitted: %s" % weights.get("reason", "too few labels"), ""]
    counts = meta["counts"]
    excluded = {}
    for r in cur.values():
        if r["label"] == "excluded":
            excluded[r["exclude_reason"]] = excluded.get(r["exclude_reason"], 0) + 1
    money_by = account_money(ds, meta, cost)
    fraud_rows = [r for r in charges if r["charge_class"] == "fraud"]
    loss = C.replay(fraud_rows, lambda r: True, cost, 0.0)
    per_account = sorted((sum(float(r["reversed"]) + float(cost["dispute_fee"]) * int(r["disputed"])
                              for r in fraud_rows if r["account_id"] == a)
                          for a in {r["account_id"] for r in fraud_rows}), reverse=True)
    top3 = sum(per_account[:3]) / loss["fraud_gross"] if loss["fraud_gross"] else None

    rules = rule_set(weights, charges, meta, cost)
    rule_lines, rule_data, best = replay_section(rules, charges, cost) if not insufficient else ([], [], None)
    sweep_lines, sweep_data, _ = sweep_section(acc_scores, acc, weights)
    efw_lines, efw = efw_section(ds, info, meta, cost)
    timeline = timelines(charges, cur, cur_scores)
    act_lines, act_data, exempted = act_section(ds, info, cost, cur, timeline, charges, weights, efw, rings, money_by)
    mon_lines, mon_series = monitoring_section(ds, bars)
    labelled_rings = [c for c in rings["components"] if c["class"] == "labelled_ring"]

    L += ["Data end %s, window %s days, label maturity %s days (%s), train/test split at %s on first successful charge."
          % (meta["data_end"], C.fnum(meta["window_days"]), C.fnum(meta["maturity_days"]), meta["maturity_basis"],
             meta["split_at"]), ""]
    L += ["## 1. Summary", ""]
    L += ["- Accounts %d; with a successful charge %d. Labelled fraud %d. Good (mature, unlabelled) %d. Excluded: %s."
          % (meta["accounts"], sum(1 for m in money_by.values() if m["successes"]),
             sum(1 for r in cur.values() if r["label"] == "fraud"), sum(1 for r in cur.values() if r["label"] == "good"),
             ", ".join("%s %d" % kv for kv in sorted(excluded.items())) or "none"),
          "- Base rate: train %s, test %s." % (rate(tr_pos, len(sets["train"][0])), rate(te_pos, len(sets["test"][0]))),
          "- Fraud charges %d. Gross fraud loss (reversed or refunded + dispute fees) %s; cash loss (delivered cost + "
          "fees) %s. The three largest fraud accounts: %s of gross loss." % (
              len(fraud_rows), money(loss["fraud_gross"], cost), money(loss["fraud_cash"], cost), C.pct(top3))]
    if best is not None:
        L.append("- Best rule chosen on train: %s. On test it gates %s of fraud loss and touches %s of good revenue "
                 "(net %s, an upper bound until a shadow run)." % (
                     best["rule"], C.pct(best["test"]["fraud_gated_share"]), C.pct(best["test"]["good_touched_share"]),
                     money(best["test"]["net"], cost)))
    L += ["- Accounts with a proposed step: %d (every step needs a human yes). Labelled rings: %d; largest holds %d "
          "accounts, %d of them labelled." % (len(act_data), len(labelled_rings),
                                              labelled_rings[0]["size"] if labelled_rings else 0,
                                              labelled_rings[0]["fraud_members"] if labelled_rings else 0),
          "- Refund probability p after an account's first label: %s." % (
              rate(efw["p_k"], efw["p_n"]) if efw["p_n"] else "n/a"), ""]
    L += ["## 2. Signals (first %s days of each account, before its label)" % C.fnum(meta["window_days"]), ""]
    L += sig_lines + ["", "Lift = precision / base rate of the same split; the interval is the Wilson interval of the "
                      "precision divided by the base rate. Identity signals are shown for context and never earn "
                      "points.", ""]
    L += ["## 3. Score (fitted on train only)", ""]
    if insufficient:
        L += ["Not fitted.", ""]
    else:
        L += table(("signal", "family", "points", "train lift (95% CI)", "train recall"),
                   [(w["key"], w["family"], C.fnum(w["points"]), lift_text(w["train"]), C.pct(w["train"]["recall"]))
                    for w in weights["signals"]])
        sel = weights.get("selection")
        if sel:
            L += ["", "Selected %d signal(s) from %d candidates; expect about %s false winner(s) by chance alone "
                  "(%d x %s). Selection used the earliest %d training accounts (%d labelled); the latest %d (%d "
                  "labelled) were held out and could veto a signal (vetoed: %s). Correlated signals add up, so the "
                  "score ranks accounts; it is not a probability." % (
                      len(weights["signals"]), sel["candidates_tested"], C.fnum(sel["expected_false_winners"], 1),
                      sel["candidates_tested"], C.fnum(sel["alpha"], 3), sel["selection_accounts"],
                      sel["selection_positives"], sel["validation_accounts"], sel["validation_positives"],
                      ", ".join(sel["contradicted"]) or "none")]
        th = weights["thresholds"]
        L += ["", "Thresholds: watch %s, step-up %s, hold %s. %s." % (
            C.fnum(th["watch"]) or "none", C.fnum(th["step_up"]) or "none", C.fnum(th["hold"]) or "none",
            weights["threshold_basis"]), "", "Test accounts:", ""] + sweep_lines + [""]
    L += ["## 4. Rules replayed charge by charge (test cohort)", ""]
    L += (rule_lines + ["", "Gated fraud loss assumes the friction stops the charge; good revenue touched is what would "
                        "have met the same friction. Net saving = avoided delivered cost and fees minus touched good "
                        "revenue x abandon rate x margin (cost file)."]) if rule_lines else ["Not evaluated."]
    L += ["", "## 5. Early fraud warnings and refunds", ""] + efw_lines + [""]
    L += ["## 6. Accounts to act on", ""] + act_lines + [""]
    L += ["## 7. Disputes worth contesting", ""] + contest_section(ds, meta, info, money_by, cost) + [""]
    L += ["## 8. Review list: likely false positives and hard cases", ""]
    L += review_section(cur, exempted, info, money_by, rings, cost) + [""]
    L += ["## 9. Rings (hindsight graph, review aid only)", ""] + ring_section(rings, cost) + [""]
    L += ["## 10. Checkout path and what to change", ""] + checkout_section(charges) + [""]
    L += recommendations(rule_data, efw, cost) + [""]
    L += ["## 11. Monitoring", ""] + mon_lines + [""]
    L += ["## 12. Method and limits", "",
          "- Features use only events strictly before each cutoff; another account's label counts only after it "
          "arrived. Weights and thresholds were fitted on accounts whose first success is on or before %s; the test "
          "cohort runs to %s; later accounts are immature and excluded from both." % (meta["split_at"],
                                                                                    meta["mature_cut"]),
          "- The ring graph uses the whole history and is never a score input.",
          "- Positives: %d train, %d test. Small samples make every interval wide; results are hypotheses until a "
          "shadow run on new traffic confirms them." % (tr_pos, te_pos),
          "- Not proven here: that friction stops a gated charge, that a held account was fraud, or that a refund "
          "prevented a specific dispute.", ""]
    evaluation = {"synthetic": bool(synthetic), "meta": meta, "signals": sig_data, "sweep": sweep_data,
                  "rules": rule_data, "efw": efw, "accounts_to_act": act_data, "monitoring": mon_series,
                  "insufficient_labels": insufficient}
    return "\n".join(L).rstrip() + "\n", evaluation, insufficient


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--data", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--cost")
    p.add_argument("--bars", default=DEFAULT_BARS)
    p.add_argument("--out")
    a = p.parse_args(argv)
    try:
        cost = C.load_cost(a.cost)
        bars = C.read_json(a.bars) if a.bars and os.path.exists(a.bars) else {"bars": []}
        report, evaluation, insufficient = build_report(a.data, a.work, cost, bars)
        out = a.out or os.path.join(a.work, "report.md")
        with open(out, "w", encoding="utf-8") as handle:
            handle.write(report)
        C.write_json(os.path.join(a.work, "evaluation.json"), evaluation)
    except C.ContractError as exc:
        print("data contract: %s" % exc, file=sys.stderr)
        return C.EXIT_CONTRACT
    except (OSError, ValueError, KeyError) as exc:
        print("io: %s" % exc, file=sys.stderr)
        return C.EXIT_USAGE
    print("report written: %s" % out)
    return C.EXIT_LABELS if insufficient else C.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
