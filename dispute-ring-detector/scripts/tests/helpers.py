"""Test helpers: import the scripts by path and write tiny exports. Standard library only."""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.dirname(SCRIPTS)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = load("drd_common")

ATT_HEAD = ("attempt_id", "account_id", "created_at", "amount", "outcome", "risk_level", "risk_score",
            "card_fingerprint", "wallet", "funding", "three_ds", "off_session", "purpose", "ip_hash", "device_hash")


def write_table(folder, name, head, rows):
    with open(os.path.join(folder, name), "w", encoding="utf-8") as handle:
        handle.write(",".join(head) + "\n")
        for row in rows:
            handle.write(",".join(str(row.get(h, "")) for h in head) + "\n")


def attempt(aid, acct, when, outcome="succeeded", amount=10, card="", ip="", device="", risk_level="normal",
            risk_score=10, off_session="false", purpose="purchase"):
    return {"attempt_id": aid, "account_id": acct, "created_at": when, "amount": amount, "outcome": outcome,
            "risk_level": risk_level, "risk_score": risk_score, "card_fingerprint": card, "wallet": "none",
            "funding": "credit", "three_ds": "", "off_session": off_session, "purpose": purpose, "ip_hash": ip,
            "device_hash": device}


def export(folder, accounts, attempts, disputes=(), efws=()):
    """accounts: [(id, created_at)]; attempts: attempt() dicts; disputes: [(id, attempt, at, reason)];
    efws: [(id, attempt, at)]."""
    write_table(folder, "accounts.csv", ("account_id", "created_at"),
                [{"account_id": a, "created_at": t} for a, t in accounts])
    write_table(folder, "attempts.csv", ATT_HEAD, attempts)
    write_table(folder, "disputes.csv", ("dispute_id", "attempt_id", "created_at", "reason", "status"),
                [{"dispute_id": d, "attempt_id": x, "created_at": t, "reason": r, "status": "open"}
                 for d, x, t, r in disputes])
    write_table(folder, "early_fraud_warnings.csv", ("efw_id", "attempt_id", "created_at"),
                [{"efw_id": e, "attempt_id": x, "created_at": t} for e, x, t in efws])
