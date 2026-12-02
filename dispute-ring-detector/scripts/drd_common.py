"""Shared helpers for the dispute-ring-detector scripts.

Reads CSV and JSON, never calls a network and writes only the files a caller names. The sibling scripts load this
file by explicit path, because `python3 -I` drops the script folder from sys.path. Python 3.9+, standard library only.
"""
import csv
import hashlib
import hmac
import json
import math
import os
import sys
from bisect import bisect_left
from collections import Counter
from datetime import datetime, timezone

sys.dont_write_bytecode = True

EXIT_OK, EXIT_USAGE, EXIT_CONTRACT, EXIT_LABELS = 0, 1, 2, 3
SYNTHETIC_MARKER = "# SYNTHETIC"
DAY = 86400.0
HOUR = 3600.0
MIN_POSITIVES = 5        # below this, no weights are fitted (exit 3)
MIN_NEGATIVES = 20
HYPOTHESIS_POSITIVES = 30  # below this, every report carries the "hypotheses only" banner


class ContractError(Exception):
    """The input breaks the data contract (missing file or column, bad value). Exit code 2."""
    exit_code = EXIT_CONTRACT


class LeakageError(ContractError):
    """A feature would read an event at or after its cutoff. Exit code 2."""


class InsufficientLabels(Exception):
    """Too few labelled accounts to fit or evaluate. Exit code 3."""
    exit_code = EXIT_LABELS


# ---------------------------------------------------------------- values

def parse_time(value, field="time"):
    """ISO 8601 (UTC assumed when no offset) or epoch seconds/milliseconds -> epoch seconds. Empty -> None."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        number = float(text)
    except ValueError:
        pass
    else:
        return number / 1000.0 if number > 1e12 else number
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        raise ContractError("unparseable %s: %r" % (field, value))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.timestamp()


def fmt_time(epoch):
    if epoch is None:
        return ""
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def fmt_day(epoch):
    return "" if epoch is None else datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%d")


def parse_float(value, field="number"):
    text = "" if value is None else str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        raise ContractError("not a number in %s: %r" % (field, value))


def parse_bool(value):
    return str(value).strip().lower() in ("1", "true", "yes", "y", "t")


def fnum(value, places=4):
    """Stable text for CSV and reports: '' for None, integers without a decimal point."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int) or (isinstance(value, float) and value.is_integer() and abs(value) < 1e15):
        return str(int(value))
    return ("%.*f" % (places, value)).rstrip("0").rstrip(".")


def pct(value, places=0):
    return "n/a" if value is None else "%.*f%%" % (places, 100.0 * value)


def quantile(sorted_values, q):
    """Linear-interpolation quantile of an already sorted list."""
    if not sorted_values:
        return None
    pos = (len(sorted_values) - 1) * q
    lo = int(math.floor(pos))
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def median(values):
    return quantile(sorted(values), 0.5)


# ---------------------------------------------------------------- statistics

def wilson(k, n, z=1.96):
    """Wilson score interval for k successes in n trials (Wilson 1927; NIST e-Handbook 7.2.4.1)."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / float(n)
    z2 = z * z
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def m_estimate(k, n, p0, strength):
    """Precision shrunk toward the base rate p0 by `strength` pseudo-observations."""
    return (k + strength * p0) / (n + strength)


# ---------------------------------------------------------------- privacy

def hmac_id(value, key):
    """Keyed hash of an identifier. Without the key an attacker cannot rebuild the table of hashed IPs or cards."""
    if not value:
        return ""
    return hmac.new(key.encode("utf-8"), str(value).encode("utf-8"), hashlib.sha256).hexdigest()[:24]


# ---------------------------------------------------------------- files

def read_csv(path, required=(), optional_file=False):
    """Rows as dicts with stripped values. Leading lines starting with '#' are comments; '# SYNTHETIC' marks fixtures."""
    if not os.path.exists(path):
        if optional_file:
            return [], False, False
        raise ContractError("missing file: %s" % path)
    synthetic = False
    with open(path, newline="", encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    start = 0
    while start < len(lines) and lines[start].startswith("#"):
        synthetic = synthetic or lines[start].startswith(SYNTHETIC_MARKER)
        start += 1
    reader = csv.DictReader(lines[start:])
    fields = reader.fieldnames or []
    missing = [c for c in required if c not in fields]
    if missing:
        raise ContractError("%s lacks required column(s): %s" % (os.path.basename(path), ", ".join(missing)))
    rows = [{k: (v or "").strip() for k, v in row.items() if k is not None} for row in reader]
    return rows, synthetic, True


def write_csv(path, fieldnames, rows, synthetic=False):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        if synthetic:
            handle.write("%s DATA. Generated test fixture, not a finding.\n" % SYNTHETIC_MARKER)
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: (fnum(v) if isinstance(v, (int, float)) else ("" if v is None else v))
                             for k, v in row.items()})


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
        handle.write("\n")


# ---------------------------------------------------------------- dataset

ACCOUNT_COLS = ("account_id", "created_at")
ATTEMPT_COLS = ("attempt_id", "account_id", "created_at", "amount", "outcome")
DISPUTE_COLS = ("dispute_id", "attempt_id", "created_at", "reason")
EFW_COLS = ("efw_id", "attempt_id", "created_at")
REFUND_COLS = ("refund_id", "attempt_id", "created_at", "amount")
BALANCE_COLS = ("account_id", "created_at", "kind", "amount")
DELIVERY_COLS = ("account_id", "created_at", "cost")
OUTCOMES = ("succeeded", "declined", "blocked")


class Dataset(object):
    """The merchant export, normalised and indexed by account and attempt."""

    def __init__(self, data_dir, as_of=None):
        self.synthetic = False
        acc_rows = self._read(data_dir, "accounts.csv", ACCOUNT_COLS)
        att_rows = self._read(data_dir, "attempts.csv", ATTEMPT_COLS)
        dis_rows = self._read(data_dir, "disputes.csv", DISPUTE_COLS, optional=True)
        efw_rows = self._read(data_dir, "early_fraud_warnings.csv", EFW_COLS, optional=True)
        ref_rows = self._read(data_dir, "refunds.csv", REFUND_COLS, optional=True)
        bal_rows = self._read(data_dir, "balance_events.csv", BALANCE_COLS, optional=True)
        del_rows = self._read(data_dir, "deliveries.csv", DELIVERY_COLS, optional=True)
        self.has_balance = os.path.exists(os.path.join(data_dir, "balance_events.csv"))
        self.has_deliveries = os.path.exists(os.path.join(data_dir, "deliveries.csv"))
        keep = (lambda t: t is not None and t < as_of) if as_of is not None else (lambda t: t is not None)

        self.accounts = {}
        for row in acc_rows:
            created = parse_time(row["created_at"], "accounts.created_at")
            if not keep(created):
                continue
            self.accounts[row["account_id"]] = {
                "created_at": created,
                "email_kind": row.get("email_kind", "").lower() or "unknown",
                "first_noncard_at": parse_time(row.get("first_noncard_payment_at"), "first_noncard_payment_at"),
                "locked_at": parse_time(row.get("locked_at"), "locked_at"),
            }
            for key in ("first_noncard_at", "locked_at"):
                if self.accounts[row["account_id"]][key] is not None and not keep(self.accounts[row["account_id"]][key]):
                    self.accounts[row["account_id"]][key] = None

        self.attempts, unknown = [], 0
        for row in att_rows:
            t = parse_time(row["created_at"], "attempts.created_at")
            if not keep(t):
                continue
            if row["account_id"] not in self.accounts:
                unknown += 1
                continue
            outcome = row["outcome"].lower()
            if outcome not in OUTCOMES:
                raise ContractError("attempts.outcome must be one of %s, got %r" % ("/".join(OUTCOMES), row["outcome"]))
            self.attempts.append({
                "id": row["attempt_id"], "account": row["account_id"], "t": t,
                "amount": parse_float(row["amount"], "attempts.amount") or 0.0, "outcome": outcome,
                "risk_level": row.get("risk_level", "").lower(),
                "risk_score": parse_float(row.get("risk_score"), "attempts.risk_score"),
                "card": row.get("card_fingerprint", ""), "wallet": row.get("wallet", "").lower(),
                "funding": row.get("funding", "").lower(), "three_ds": row.get("three_ds", "").lower(),
                "off_session": parse_bool(row.get("off_session", "")), "purpose": row.get("purpose", "").lower(),
                "ip": row.get("ip_hash", ""), "device": row.get("device_hash", ""),
                "card_country": row.get("card_country", "").upper(),
                "billing_country": row.get("billing_country", "").upper(),
                "cvc": row.get("cvc_check", "").lower(), "postal": row.get("postal_check", "").lower(),
                "network": row.get("network", "").lower(),
            })
        if unknown:
            raise ContractError("%d attempt(s) name an account_id missing from accounts.csv; map guest checkouts "
                                "to a pseudo-account in the export" % unknown)
        self.attempts.sort(key=lambda x: (x["t"], x["id"]))
        self.att_by_id = {x["id"]: x for x in self.attempts}
        self.by_account = {}
        for x in self.attempts:
            self.by_account.setdefault(x["account"], []).append(x)
        self.times_by_account = {a: [x["t"] for x in xs] for a, xs in self.by_account.items()}

        self.disputes_by_att = self._events(dis_rows, "disputes", keep, lambda r: {
            "reason": r["reason"].lower(), "amount": parse_float(r.get("amount"), "disputes.amount"),
            "status": r.get("status", "").lower(), "reason_code": r.get("network_reason_code", "")})
        self.efw_by_att = self._events(efw_rows, "early_fraud_warnings", keep, lambda r: {
            "fraud_type": r.get("fraud_type", "")})
        self.refunds_by_att = self._events(ref_rows, "refunds", keep, lambda r: {
            "amount": parse_float(r["amount"], "refunds.amount") or 0.0, "reason": r.get("reason", "").lower()})

        self.balance_by_account = {}
        for row in bal_rows:
            t = parse_time(row["created_at"], "balance_events.created_at")
            if keep(t) and row["account_id"] in self.accounts:
                self.balance_by_account.setdefault(row["account_id"], []).append(
                    (t, row["kind"].lower(), parse_float(row["amount"], "balance_events.amount") or 0.0))
        for events in self.balance_by_account.values():
            events.sort()

        self.delivery_cost_by_att, self.deliveries_by_account = {}, {}
        for row in del_rows:
            t = parse_time(row["created_at"], "deliveries.created_at")
            if not keep(t) or row["account_id"] not in self.accounts:
                continue
            cost = parse_float(row["cost"], "deliveries.cost") or 0.0
            self.deliveries_by_account.setdefault(row["account_id"], []).append(t)
            if row.get("attempt_id"):
                self.delivery_cost_by_att[row["attempt_id"]] = self.delivery_cost_by_att.get(row["attempt_id"], 0.0) + cost
        for times in self.deliveries_by_account.values():
            times.sort()

        stamps = [x["t"] for x in self.attempts] + [a["created_at"] for a in self.accounts.values()]
        for table in (self.disputes_by_att, self.efw_by_att, self.refunds_by_att):
            stamps += [e["t"] for events in table.values() for e in events]
        if not stamps:
            raise ContractError("no rows in the export")
        self.data_end = as_of if as_of is not None else max(stamps)

    def _read(self, data_dir, name, cols, optional=False):
        rows, synthetic, _ = read_csv(os.path.join(data_dir, name), cols, optional_file=optional)
        self.synthetic = self.synthetic or synthetic
        return rows

    def _events(self, rows, table, keep, extra):
        out = {}
        for row in rows:
            t = parse_time(row["created_at"], table + ".created_at")
            if not keep(t):
                continue
            if row["attempt_id"] not in self.att_by_id:
                raise ContractError("%s row %s names an attempt_id that is not in attempts.csv"
                                    % (table, row.get(table.rstrip("s") + "_id", "?")))
            event = {"t": t}
            event.update(extra(row))
            out.setdefault(row["attempt_id"], []).append(event)
        for events in out.values():
            events.sort(key=lambda e: e["t"])
        return out


# ---------------------------------------------------------------- labels

def account_labels(ds, fraud_reasons=("fraudulent",), label_mode="efw_or_dispute"):
    """Per account: first attempt, first success, label time (first fraud dispute or EFW) and exclusion facts."""
    fraud_reasons = set(fraud_reasons)
    info = {}
    for account in sorted(ds.accounts):
        attempts = ds.by_account.get(account, [])
        successes = [x for x in attempts if x["outcome"] == "succeeded"]
        label_times, service, fraud_refund = [], False, False
        for x in successes:
            for d in ds.disputes_by_att.get(x["id"], []):
                if d["reason"] in fraud_reasons:
                    label_times.append(d["t"])
                else:
                    service = True
            if label_mode == "efw_or_dispute":
                label_times += [e["t"] for e in ds.efw_by_att.get(x["id"], [])]
            fraud_refund = fraud_refund or any(r["reason"] == "fraudulent" for r in ds.refunds_by_att.get(x["id"], []))
        info[account] = {
            "first_attempt": attempts[0]["t"] if attempts else None,
            "first_success": successes[0]["t"] if successes else None,
            "label_at": min(label_times) if label_times else None,
            "service": service, "fraud_refund": fraud_refund,
            "locked": ds.accounts[account]["locked_at"] is not None,
        }
    return info


DISPUTE_WINDOW_DAYS = 120.0
MATURITY_FLOOR_DAYS = 60.0


def maturity_days(info, data_end, train_frac=2.0 / 3.0, window=DISPUTE_WINDOW_DAYS, floor=MATURITY_FLOOR_DAYS,
                  q=0.9):
    """Days a new paying account needs before 'no label yet' may be read as 'good'.

    Measured on training-period accounts only (the earliest `train_frac` of first successful charges) and only on
    those whose first success is at least the dispute window before the end of the data, so every label they could
    get has had time to arrive (no right-censoring). Labels later than the window are capped at it. With fewer than
    MIN_POSITIVES such labelled accounts the full window is used. Never below `floor` or above `window`.
    """
    firsts = sorted(v["first_success"] for v in info.values() if v["first_success"] is not None)
    if not firsts:
        return window, "default %d days (no successful charges)" % window
    train_end = quantile(firsts, train_frac)
    observable = data_end - window * DAY
    lags = sorted(min(window, (v["label_at"] - v["first_success"]) / DAY) for v in info.values()
                  if v["first_success"] is not None and v["first_success"] <= min(train_end, observable)
                  and v["label_at"] is not None and v["label_at"] >= v["first_success"])
    if len(lags) < MIN_POSITIVES:
        return window, ("default %d days (%d labelled training accounts with a full %d-day dispute window; need %d)"
                        % (window, len(lags), window, MIN_POSITIVES))
    value = min(window, max(floor, math.ceil(quantile(lags, q))))
    return value, ("%dth percentile of first-success-to-label lag over %d labelled training accounts whose first "
                   "charge is at least %d days before data end, clamped to %d-%d days"
                   % (round(q * 100), len(lags), window, floor, window))


def label_state(v, mature_cut):
    """('fraud' | 'good' | 'excluded', reason)."""
    if v["label_at"] is not None:
        return "fraud", ""
    if v["first_success"] is None:
        return "excluded", "no_success"
    if v["service"]:
        return "excluded", "service_dispute_only"
    if v["fraud_refund"]:
        return "excluded", "refunded_as_fraud_without_label"
    if v["locked"]:
        return "excluded", "locked_without_label"
    if v["first_success"] > mature_cut:
        return "excluded", "immature"
    return "good", ""


def split_of(v, split_at, mature_cut):
    if v["first_success"] is None:
        return "none"
    if v["first_success"] > mature_cut:
        return "immature"
    return "train" if v["first_success"] <= split_at else "test"


# ---------------------------------------------------------------- linkage

ENTITY_TYPES = ("card", "ip", "device")
DEFAULT_CAPS = {"card": 10, "ip": 5, "device": 10}


class LinkIndex(object):
    """Who used which card, IP and device, and when each link to a labelled account became knowable."""

    def __init__(self, ds, label_at, caps=None):
        self.caps = dict(DEFAULT_CAPS, **(caps or {}))
        first_use = {}
        for x in ds.attempts:  # sorted by time, so the first sighting per account is the earliest
            for kind in ENTITY_TYPES:
                value = x[kind]
                if value:
                    first_use.setdefault((kind, value), {}).setdefault(x["account"], x["t"])
        self.first_use = first_use
        self.first_times = {e: sorted(d.values()) for e, d in first_use.items()}
        self.labelled_known = {}
        for entity, users in first_use.items():
            known = sorted((max(t, label_at[a]), a) for a, t in users.items() if label_at.get(a) is not None)
            if known:
                self.labelled_known[entity] = known

    def degree_before(self, entity, t):
        return bisect_left(self.first_times.get(entity, []), t)

    def within_cap(self, entity, t):
        return self.degree_before(entity, t) <= self.caps[entity[0]]

    def linked_to_labelled(self, entity, account, t):
        """Time the link became knowable if another account that used this entity before t was already labelled
        before t, else None. The time is returned so the leakage guard can check it."""
        if not self.within_cap(entity, t):
            return None
        for known, other in self.labelled_known.get(entity, ()):
            if known >= t:
                return None
            if other != account:
                return known
        return None

    def shared_before(self, entity, t):
        """First-seen time of the second account on this entity if it was shared before t (within cap), else None."""
        degree = self.degree_before(entity, t)
        if 2 <= degree <= self.caps[entity[0]]:
            return self.first_times[entity][degree - 1]
        return None


# ---------------------------------------------------------------- features

FEATURE_COLUMNS = (
    "attempts", "successes", "failures", "risk_blocks", "fail_gt_success", "distinct_cards",
    "hidden_wallet_attempts", "max_attempts_1h", "max_risk_score_success", "elevated_success", "same_amount_max",
    "prepaid", "offsession_no3ds_successes", "topups", "fast_spend_topups", "cvc_or_zip_fail", "country_mismatch",
    "prior_refunds", "efw_before", "ip_linked_labelled", "card_linked_labelled", "device_linked_labelled",
    "shared_card", "minutes_signup_to_first_attempt", "account_age_days", "paid_history_days",
    "has_noncard_history", "prior_3ds_authenticated", "disposable_email", "webmail_email",
)


def _max_in_window(times, span):
    best, lo = 0, 0
    for hi in range(len(times)):
        while times[hi] - times[lo] >= span:
            lo += 1
        best = max(best, hi - lo + 1)
    return best


def guard_before(events, t, what):
    late = [e for e in events if e is not None and e >= t]
    if late:
        raise LeakageError("%s: %d event(s) at or after the cutoff %s" % (what, len(late), fmt_time(t)))


# Extra feature families: callables (ds, account, t, window_s) -> (features dict, source event times used).
# Their source times go through the same guard as the built-in families.
EXTRA_FEATURES = []


def features_at(ds, account, t, window_s, links, info):
    """Features of `account` from events strictly before `t`, counts over the trailing window [t - window, t).

    Every family records the times of the raw source events it read in `used`; after all features are computed
    each family is checked against the cutoff, so a slicing or filtering mistake raises LeakageError instead of
    silently reading the future.
    """
    attempts = ds.by_account.get(account, [])
    times = ds.times_by_account.get(account, [])
    lo_i, hi_i = bisect_left(times, t - window_s), bisect_left(times, t)
    window = attempts[lo_i:hi_i]
    before = attempts[:hi_i]
    acc = ds.accounts[account]
    v = info[account]
    used = {"attempts": [x["t"] for x in before]}
    successes = [x for x in window if x["outcome"] == "succeeded"]
    failures = [x for x in window if x["outcome"] != "succeeded"]
    scores = [x["risk_score"] for x in successes if x["risk_score"] is not None]
    amounts = Counter(round(x["amount"], 2) for x in successes)
    refunds = [r for x in before for r in ds.refunds_by_att.get(x["id"], [])
               if t - window_s <= r["t"] < t and r["reason"] != "fraudulent"]
    efws = [e for x in before for e in ds.efw_by_att.get(x["id"], []) if e["t"] < t]
    used["refunds"] = [r["t"] for r in refunds]
    used["warnings"] = [e["t"] for e in efws]
    noncard = acc["first_noncard_at"] is not None and acc["first_noncard_at"] < t
    used["account"] = [acc["first_noncard_at"]] if noncard else []  # created_at may equal t (signup = first attempt)
    f = {
        "attempts": len(window), "successes": len(successes), "failures": len(failures),
        "risk_blocks": sum(1 for x in failures if x["outcome"] == "blocked" or x["risk_level"] == "highest"),
        # one decline followed by a retry is ordinary; ask for two failures before calling it pressure
        "fail_gt_success": int(len(failures) >= 2 and len(failures) > len(successes)),
        "distinct_cards": len({x["card"] for x in window if x["card"]}),
        "hidden_wallet_attempts": sum(1 for x in window if not x["card"] and x["wallet"] not in ("", "none")),
        "max_attempts_1h": _max_in_window([x["t"] for x in window], HOUR),
        "max_risk_score_success": max(scores) if scores else None,
        "elevated_success": int(any(x["risk_level"] in ("elevated", "highest") for x in successes)),
        "same_amount_max": max(amounts.values()) if amounts else 0,
        "prepaid": int(any(x["funding"] == "prepaid" for x in window)),
        "offsession_no3ds_successes": sum(1 for x in successes if x["off_session"] and x["three_ds"] != "authenticated"),
        "topups": sum(1 for x in successes if x["purpose"] == "topup"),
        "cvc_or_zip_fail": int(any(x["cvc"] == "fail" or x["postal"] == "fail" for x in window)),
        "country_mismatch": int(any(x["card_country"] and x["billing_country"]
                                    and x["card_country"] != x["billing_country"] for x in window)),
        "prior_refunds": len(refunds),
        "efw_before": len(efws),
        "prior_3ds_authenticated": int(any(x["three_ds"] == "authenticated" and x["outcome"] == "succeeded"
                                           for x in before)),
        "account_age_days": (t - acc["created_at"]) / DAY,
        "has_noncard_history": int(noncard),
        "disposable_email": int(acc["email_kind"] in ("disposable",)),
        "webmail_email": int(acc["email_kind"] == "webmail"),
    }
    first_success = next((x["t"] for x in before if x["outcome"] == "succeeded"), None)
    f["paid_history_days"] = (t - first_success) / DAY if first_success is not None else 0.0
    first = v["first_attempt"]
    f["minutes_signup_to_first_attempt"] = ((first - acc["created_at"]) / 60.0
                                            if first is not None and first < t and t - first <= window_s else None)
    if f["minutes_signup_to_first_attempt"] is not None:
        used["attempts"].append(first)
    if ds.has_balance:
        spends = [e[0] for e in ds.balance_by_account.get(account, []) if e[1] == "spend" and e[0] < t]
        hits = [s for x in successes if x["purpose"] == "topup"
                for s in [next((s for s in spends if x["t"] <= s < min(x["t"] + HOUR, t)), None)] if s is not None]
        f["fast_spend_topups"] = len(hits)
        used["balance"] = hits
    else:
        f["fast_spend_topups"] = None
    flags = {"ip": 0, "card": 0, "device": 0}
    shared = 0
    used["links"] = []
    for x in window:
        for kind in ENTITY_TYPES:
            if x[kind] and not flags[kind]:
                known = links.linked_to_labelled((kind, x[kind]), account, t)
                if known is not None:
                    flags[kind] = 1
                    used["links"].append(known)
        if x["card"]:
            seen = links.shared_before(("card", x["card"]), t)
            if seen is not None:
                shared = 1
                used["links"].append(seen)
    f["ip_linked_labelled"], f["card_linked_labelled"], f["device_linked_labelled"] = flags["ip"], flags["card"], flags["device"]
    f["shared_card"] = shared
    for extra in EXTRA_FEATURES:
        values, sources = extra(ds, account, t, window_s)
        f.update(values)
        used["extra:%s" % getattr(extra, "__name__", "feature")] = list(sources)
    for family, stamps in used.items():
        guard_before(stamps, t, "%s of %s" % (family, account))
    return f


def charge_outcome(ds, attempt, fraud_reasons=("fraudulent",)):
    """Money facts of one successful charge: fraud flag, disputed, EFW, reversed amount, delivered cost, reports."""
    disputes = ds.disputes_by_att.get(attempt["id"], [])
    fraud_disputes = [d for d in disputes if d["reason"] in set(fraud_reasons)]
    efws = ds.efw_by_att.get(attempt["id"], [])
    refunded = sum(r["amount"] for r in ds.refunds_by_att.get(attempt["id"], []))
    disputed_amount = sum((d["amount"] if d["amount"] is not None else attempt["amount"]) for d in fraud_disputes
                          if d["status"] != "won")
    return {
        "fraud_charge": int(bool(fraud_disputes or efws)),
        "disputed": int(bool(fraud_disputes)),
        "efw": int(bool(efws)),
        "reversed": min(attempt["amount"], disputed_amount + refunded),
        "delivered_cost": ds.delivery_cost_by_att.get(attempt["id"]) if ds.has_deliveries else None,
        "reports": len(fraud_disputes) + len(efws),
    }


# ---------------------------------------------------------------- signals and score

# name, family, operator, candidate thresholds ("quantiles" = derived from good accounts), scorable
SIGNALS = (
    ("risk_blocks", "decline_pressure", ">=", (1, 3, 5), True),
    ("failures", "decline_pressure", ">=", (3, 5, 10), True),
    ("fail_gt_success", "decline_pressure", ">=", (1,), True),
    ("distinct_cards", "instrument_churn", ">=", (2, 3, 5), True),
    ("prepaid", "instrument_churn", ">=", (1,), True),
    ("max_attempts_1h", "velocity", ">=", (3, 5, 10), True),
    ("minutes_signup_to_first_attempt", "velocity", "<=", (10, 60), True),
    ("max_risk_score_success", "processor_risk", ">=", "quantiles", True),
    ("elevated_success", "processor_risk", ">=", (1,), True),
    ("offsession_no3ds_successes", "checkout_path", ">=", (1, 3, 5), True),
    ("hidden_wallet_attempts", "checkout_path", ">=", (1,), True),
    ("topups", "balance", ">=", (2, 3, 5), True),
    ("fast_spend_topups", "balance", ">=", (1,), True),
    ("same_amount_max", "amount_shape", ">=", (3, 5), True),
    ("ip_linked_labelled", "linkage", ">=", (1,), True),
    ("card_linked_labelled", "linkage", ">=", (1,), True),
    ("device_linked_labelled", "linkage", ">=", (1,), True),
    ("shared_card", "linkage", ">=", (1,), True),
    ("cvc_or_zip_fail", "checks", ">=", (1,), True),
    ("prior_refunds", "refunds", ">=", (1,), True),
    ("efw_before", "early_warning", ">=", (1,), True),
    ("country_mismatch", "identity", ">=", (1,), False),
    ("disposable_email", "identity", ">=", (1,), False),
    ("webmail_email", "identity", ">=", (1,), False),
)

# Who the customer is never earns points; only what the account did. Enforced in fit_weights.
IDENTITY_FEATURES = frozenset({"country_mismatch", "disposable_email", "webmail_email", "email_kind",
                               "card_country", "billing_country", "ip_country"})
RISK_SCORE_QUANTILES = (0.75, 0.9, 0.95, 0.99)


def expand_signals(good_risk_scores):
    """Concrete (feature, op, threshold) signals; risk-score cut points come from good accounts' own scores."""
    scores = sorted(good_risk_scores)
    out = []
    for feature, family, op, candidates, scorable in SIGNALS:
        if candidates == "quantiles":
            candidates = sorted({int(round(quantile(scores, q))) for q in RISK_SCORE_QUANTILES}) if scores else []
        for threshold in candidates:
            out.append({"key": "%s%s%s" % (feature, op, fnum(threshold)), "feature": feature, "family": family,
                        "op": op, "threshold": threshold, "scorable": scorable})
    return out


def fires(signal, row):
    value = row.get(signal["feature"])
    if value is None or value == "":
        return False  # a missing value never fires: unknown is not zero and not a hit
    value = float(value)
    return value >= signal["threshold"] if signal["op"] == ">=" else value <= signal["threshold"]


def signal_stats(rows, signal, p0, positives, strength=5.0):
    flagged = [r for r in rows if fires(signal, r)]
    n, k = len(flagged), sum(r["is_fraud"] for r in flagged)
    lo, hi = wilson(k, n)
    rlo, rhi = wilson(k, positives)
    return {
        "key": signal["key"], "family": signal["family"], "scorable": signal["scorable"],
        "flagged": n, "hits": k, "precision": (k / n) if n else None, "precision_lo": lo, "precision_hi": hi,
        "lift": ((k / n) / p0) if n and p0 else None, "lift_lo": lo / p0 if p0 else None,
        "lift_hi": hi / p0 if p0 else None, "lift_smoothed": m_estimate(k, n, p0, strength) / p0 if p0 else None,
        "recall": (k / positives) if positives else None, "recall_lo": rlo, "recall_hi": rhi,
        "excess_hits": n * (lo - p0),
    }


SELECTION_ALPHA = 0.025   # one-sided error of the 95% Wilson lower bound
VALIDATION_FRAC = 1.0 / 3.0


def _split_validation(rows, frac=VALIDATION_FRAC):
    """Latest `frac` of training rows by first successful charge, when rows carry that time; else no validation."""
    if not rows or not all(r.get("first_success_at") for r in rows):
        return rows, []
    ordered = sorted(rows, key=lambda r: parse_time(r["first_success_at"]))
    cut = int(round(len(ordered) * (1.0 - frac)))
    return ordered[:cut], ordered[cut:]


def contradicted(st, p0):
    """Held-out evidence against a signal: it fired, and even the Wilson upper bound of its precision is at or below
    the held-out base rate (lift upper bound <= 1)."""
    return bool(st["flagged"]) and st["precision_hi"] <= p0


def fit_weights(rows, signals, strength=5.0, min_hits=2, max_points=4.0):
    """Transparent additive score: one signal per family, points = log2(smoothed lift) capped, in half points.

    Multiple-testing guard: the training cohort is split by time into a selection part (earliest two thirds) and a
    held-out validation part (latest third). A signal earns points only when it is behavioural, has at least
    `min_hits` positives in the selection part, the Wilson lower bound of its lift there is above 1, and the
    validation part does not contradict it. Points come from the whole training cohort. Within a family the signal
    with the most conservative excess hits wins. Correlated signals add up, so the score ranks; it is not a
    probability.
    """
    for s in signals:
        if s["scorable"] and s["feature"] in IDENTITY_FEATURES:
            raise ContractError("identity feature %r may not earn points" % s["feature"])
    positives = sum(r["is_fraud"] for r in rows)
    if positives < MIN_POSITIVES or len(rows) - positives < MIN_NEGATIVES:
        raise InsufficientLabels("%d positive and %d negative training accounts; need at least %d and %d"
                                 % (positives, len(rows) - positives, MIN_POSITIVES, MIN_NEGATIVES))
    p0 = positives / float(len(rows))
    stats = [signal_stats(rows, s, p0, positives, strength) for s in signals]
    select, valid = _split_validation(rows)
    sel_pos = sum(r["is_fraud"] for r in select)
    sel_p0 = sel_pos / float(len(select)) if select else 0.0
    val_pos = sum(r["is_fraud"] for r in valid)
    val_p0 = val_pos / float(len(valid)) if valid else 0.0
    by_key = {s["key"]: s for s in signals}
    sel_stats = {s["key"]: signal_stats(select, s, sel_p0, sel_pos, strength) for s in signals}
    val_stats = {s["key"]: signal_stats(valid, s, val_p0, val_pos, strength) for s in signals} if valid else {}
    tested = [s for s in signals if s["scorable"]]
    chosen, rejected = {}, []
    for st in sorted(stats, key=lambda x: (-x["excess_hits"], -x["hits"], x["key"])):
        if not st["scorable"] or st["family"] in chosen:
            continue
        sel = sel_stats[st["key"]]
        if sel["hits"] < min_hits or not sel_p0 or sel["precision_lo"] <= sel_p0:
            continue
        val = val_stats.get(st["key"])
        if val is not None and val_p0 and contradicted(val, val_p0):
            rejected.append(st["key"])
            continue
        points = round(2.0 * min(max_points, math.log2(st["lift_smoothed"]))) / 2.0
        if points <= 0:
            continue
        chosen[st["family"]] = dict(by_key[st["key"]], points=points, train=st, selection=sel, validation=val)
    weights = [chosen[f] for f in sorted(chosen)]
    return {"base_rate": p0, "positives": positives, "accounts": len(rows), "signals": weights, "candidates": stats,
            "selection": {"candidates_tested": len(tested), "expected_false_winners": len(tested) * SELECTION_ALPHA,
                          "alpha": SELECTION_ALPHA, "selection_accounts": len(select), "selection_positives": sel_pos,
                          "validation_accounts": len(valid), "validation_positives": val_pos,
                          "contradicted": rejected}}


def score_row(row, weights):
    fired = [w for w in weights["signals"] if fires(w, row)]
    return sum(w["points"] for w in fired), [w["key"] for w in fired]


# ---------------------------------------------------------------- money replay

def replay(rows, rule, cost, abandon):
    """Apply `rule` to each successful charge (features known before it). Fraud saving is an upper bound:
    it assumes friction stops every gated fraud charge, which only a shadow run can confirm."""
    fee = float(cost["dispute_fee"])
    cogs = float(cost["cogs_ratio"])
    per_report = float(cost.get("ratio_cost_per_report", 0.0))
    margin = 1.0 - cogs
    out = {k: 0.0 for k in ("fraud_n", "fraud_gated_n", "fraud_gross", "fraud_gross_gated", "fraud_cash",
                            "cash_saved", "good_n", "good_touched_n", "good_rev", "good_rev_touched", "friction_cost")}
    for r in rows:
        amount = float(r["amount"])
        if r["charge_class"] == "fraud":
            disputed = int(r["disputed"])
            delivered = float(r["delivered_cost"]) if r["delivered_cost"] not in ("", None) else cogs * amount
            gross = float(r["reversed"]) + fee * disputed
            cash = delivered + fee * disputed + per_report * float(r["reports"])
            out["fraud_n"] += 1
            out["fraud_gross"] += gross
            out["fraud_cash"] += cash
            if rule(r):
                out["fraud_gated_n"] += 1
                out["fraud_gross_gated"] += gross
                out["cash_saved"] += cash
        elif r["charge_class"] == "good":
            out["good_n"] += 1
            out["good_rev"] += amount
            if rule(r):
                out["good_touched_n"] += 1
                out["good_rev_touched"] += amount
                out["friction_cost"] += amount * abandon * margin
    out["net"] = out["cash_saved"] - out["friction_cost"]
    out["fraud_gated_share"] = out["fraud_gross_gated"] / out["fraud_gross"] if out["fraud_gross"] else None
    out["good_touched_share"] = out["good_rev_touched"] / out["good_rev"] if out["good_rev"] else None
    return out


def choose_threshold(rows, cost, abandon, allowed=None):
    """Score threshold with the largest positive net saving on these rows; ties go to the higher threshold.
    `allowed(c)` can veto a threshold, for example one whose account-level precision is under a policy floor."""
    best, best_net = None, 0.0
    for c in sorted({float(r["score"]) for r in rows if float(r["score"]) > 0}, reverse=True):
        if allowed is not None and not allowed(c):
            continue
        net = replay(rows, lambda r, c=c: float(r["score"]) >= c, cost, abandon)["net"]
        if net > best_net + 1e-9:
            best, best_net = c, net
    return best


def refund_value(amount, p_dispute, cost):
    """Expected value of refunding one undisputed charge now versus waiting: p*(fee + report cost) - (1-p)*amount.
    Delivered cost is sunk either way. Positive means refund."""
    per = float(cost["dispute_fee"]) + float(cost.get("ratio_cost_per_report", 0.0))
    return p_dispute * per - (1.0 - p_dispute) * amount


# ---------------------------------------------------------------- loader for sibling scripts

def load_cost(path):
    cost = {"dispute_fee": 15.0, "cogs_ratio": 0.0, "stepup_abandon_rate": 0.1, "hold_abandon_rate": 0.5,
            "hold_min_precision": 0.5, "ratio_cost_per_report": 0.0, "currency": "", "trust_days": 30,
            "dispute_window_days": 120}
    if path:
        cost.update({k: v for k, v in read_json(path).items() if not k.startswith("_")})
    return cost
