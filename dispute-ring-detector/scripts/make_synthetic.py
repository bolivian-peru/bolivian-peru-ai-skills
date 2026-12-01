#!/usr/bin/env python3
"""Generate a SYNTHETIC card-merchant export for tests and the sample report. Never a finding.

Usage:
  python3 -I scripts/make_synthetic.py --out examples/data [--truth examples/synthetic-truth.csv] [--seed 7]

Writes the CSV tables of references/data-contract.md, each starting with a '# SYNTHETIC' line, plus an optional
truth file (the generator's account kinds, for tests only; the method never reads it). Deterministic for a seed.
Reads nothing, never calls a network. The population is invented: repeat buyers, heavy buyers, households that share
a card, VPN users behind shared exits, friendly-fraud disputes, account takeovers, a fraud ring with attempt-only
members, a slow-burn account, lone fraudsters and a card-testing cluster.
Exit codes: 0 done, 1 usage.
"""
import argparse
import importlib.util
import math
import os
import random
import sys

sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location(
    "drd_common", os.path.join(os.path.dirname(os.path.abspath(__file__)), "drd_common.py"))
C = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(C)

START = C.parse_time("2025-01-06T00:00:00Z")
DAYS = 300
END = START + DAYS * C.DAY
MENU = (9.0, 19.0, 29.0, 49.0, 99.0)
COGS = 0.5
COUNTRIES = ("US", "US", "US", "GB", "DE", "FR", "CA", "BR", "ES", "NL")
FRAUD_TYPES = ("unauthorized_use_of_card",) * 6 + ("made_with_stolen_card",)

ATTEMPT_HEAD = ("attempt_id", "account_id", "created_at", "amount", "currency", "outcome", "decline_code",
                "risk_level", "risk_score", "card_fingerprint", "wallet", "funding", "three_ds", "off_session",
                "purpose", "ip_hash", "device_hash", "card_country", "billing_country", "cvc_check", "postal_check",
                "network")


class World(object):
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.accounts, self.attempts, self.disputes, self.efws = [], [], [], []
        self.refunds, self.balance, self.deliveries, self.truth = [], [], [], []
        self.vpn_ips = [self.rid("ip") for _ in range(4)]

    # ---- primitives
    def rid(self, prefix):
        return "%s-%012x" % (prefix, self.rng.getrandbits(48))

    def pick(self, items, weights=None):
        return self.rng.choices(items, weights=weights)[0] if weights else self.rng.choice(items)

    def card(self, prepaid_p=0.02, wallet="none"):
        funding = "prepaid" if self.rng.random() < prepaid_p else self.pick(("credit", "debit"), (60, 38))
        return {"fp": "" if wallet == "link" else self.rid("fp"), "funding": "unknown" if wallet == "link" else funding,
                "network": self.pick(("visa", "mastercard", "amex"), (60, 35, 5)), "country": self.pick(COUNTRIES),
                "wallet": wallet}

    def account(self, kind, created, email_kind=None, noncard_at=None):
        aid = self.rid("acc")
        email = email_kind or self.pick(("webmail", "custom", "relay", "disposable"), (62, 32, 4, 2))
        self.accounts.append({"account_id": aid, "created_at": C.fmt_time(created), "email_kind": email,
                              "first_noncard_payment_at": C.fmt_time(noncard_at), "locked_at": ""})
        self.truth.append({"account_id": aid, "kind": kind})
        return aid

    def lock(self, aid, t):
        if t < END:
            for row in self.accounts:
                if row["account_id"] == aid:
                    row["locked_at"] = C.fmt_time(t)

    def attempt(self, aid, t, amount, outcome, card, ip, device, billing, risk, off_session=False, three_ds="",
                purpose="purchase", decline_code="", cvc="pass"):
        if t >= END:
            return None
        score, level = risk
        row = {"attempt_id": self.rid("att"), "account_id": aid, "created_at": C.fmt_time(t),
               "amount": "%.2f" % amount, "currency": "USD", "outcome": outcome, "decline_code": decline_code,
               "risk_level": level, "risk_score": "" if score is None else str(score), "card_fingerprint": card["fp"],
               "wallet": card["wallet"], "funding": card["funding"], "three_ds": three_ds,
               "off_session": "true" if off_session else "false", "purpose": purpose, "ip_hash": ip,
               "device_hash": device, "card_country": card["country"], "billing_country": billing,
               "cvc_check": cvc, "postal_check": "pass" if cvc == "pass" else self.pick(("pass", "fail")),
               "network": card["network"]}
        self.attempts.append(row)
        return row

    # ---- risk shapes
    def good_risk(self):
        mean, sd = (35, 12) if self.rng.random() < 0.15 else (14, 8)  # some good traffic looks risky (VPN, travel)
        s = int(min(70, max(1, self.rng.gauss(mean, sd))))
        return s, ("elevated" if s >= 65 else "normal")

    def block_risk(self):
        return self.rng.randint(75, 99), "highest"

    def fraud_success_risk(self):
        s = int(self.rng.triangular(28, 74, 58))
        return s, ("elevated" if s >= 65 else "normal")

    # ---- money after a success
    def after_success(self, aid, row, fraud=False, efw_p=0.85):
        if row is None or row["outcome"] != "succeeded":
            return
        t, amount = C.parse_time(row["created_at"]), float(row["amount"])
        self.deliveries.append({"account_id": aid, "attempt_id": row["attempt_id"],
                                "created_at": C.fmt_time(t + 60), "cost": "%.2f" % (COGS * amount)})
        if row["purpose"] == "topup":
            self.balance.append({"account_id": aid, "created_at": C.fmt_time(t + 1), "kind": "topup",
                                 "amount": row["amount"]})
            lag = self.rng.uniform(60, 3000) if self.rng.random() < 0.65 else self.rng.uniform(1, 10) * C.DAY
            if t + lag < END:
                self.balance.append({"account_id": aid, "created_at": C.fmt_time(t + lag), "kind": "spend",
                                     "amount": row["amount"]})
        if not fraud:
            return
        efw_t = None
        if self.rng.random() < efw_p:
            efw_t = t + min(40, max(5, self.rng.gauss(18, 5))) * C.DAY
            if efw_t < END:
                self.efws.append({"efw_id": self.rid("efw"), "attempt_id": row["attempt_id"],
                                  "created_at": C.fmt_time(efw_t), "fraud_type": self.pick(FRAUD_TYPES)})
        if efw_t is not None and self.rng.random() < 0.75:
            dis_t = efw_t + min(20, max(2, self.rng.gauss(9, 3))) * C.DAY
        elif efw_t is None and self.rng.random() < 0.5:
            dis_t = t + min(60, max(7, self.rng.gauss(25, 6))) * C.DAY
        else:
            dis_t = None
        if dis_t is not None and dis_t < END:
            self.disputes.append({"dispute_id": self.rid("dis"), "attempt_id": row["attempt_id"],
                                  "created_at": C.fmt_time(dis_t), "reason": "fraudulent", "amount": row["amount"],
                                  "status": self.pick(("lost", "open", "won"), (70, 20, 10)),
                                  "network_reason_code": "10.4" if row["network"] == "visa" else ""})

    # ---- populations
    def good(self, kind="good_repeat", created=None, cards=None, n_charges=None, gap=(14, 6), declines=0.05,
             noncard=False, ip=None):
        rng = self.rng
        created = START + rng.uniform(0, DAYS - 20) * C.DAY if created is None else created
        noncard_at = None
        if noncard:
            noncard_at = created + rng.uniform(0.1, 2) * C.DAY
        aid = self.account(kind, created, noncard_at=noncard_at)
        wallet = self.pick(("none", "apple_pay", "google_pay", "link"), (80, 7, 6, 7))
        cards = cards or [self.card(prepaid_p=0.04, wallet=wallet) for _ in range(self.pick((1, 2, 3), (70, 25, 5)))]
        billing = cards[0]["country"] if rng.random() > 0.15 else self.pick(COUNTRIES)
        ips = [ip or self.rid("ip")] + [self.rid("ip") for _ in range(rng.randint(0, 2))]
        if rng.random() < 0.15:
            ips.append(self.pick(self.vpn_ips))
        devices = [self.rid("dev") for _ in range(rng.randint(1, 2))]
        favourite = self.pick(MENU, (25, 30, 20, 15, 10))
        purpose = self.pick(("topup", "subscription", "purchase"), (45, 30, 25))
        start = noncard_at + rng.uniform(20, 120) * C.DAY if noncard else created
        t = start + min(20 * C.DAY, math.exp(rng.gauss(math.log(30), 2.5)) * 60)
        n = n_charges if n_charges is not None else min(40, 1 + int(rng.expovariate(1 / 7.0)))
        for i in range(n):
            if t >= END:
                break
            card = cards[0] if rng.random() < 0.8 else self.pick(cards)
            amount = favourite if rng.random() < 0.7 else self.pick(MENU)
            off = i > 0 and rng.random() < 0.85
            three = "" if off else self.pick(("authenticated", "attempt_acknowledged", ""), (25, 5, 70))
            ip_now, dev = self.pick(ips), self.pick(devices)
            if i == 0 and rng.random() < 0.08:  # a new customer whose bank declines a card or two first
                for k in range(rng.randint(2, 4)):
                    bad = self.card(prepaid_p=0.1, wallet=wallet)
                    risky = rng.random() < 0.25
                    self.attempt(aid, t - (k + 1) * 300, amount, "blocked" if risky else "declined", bad, ip_now, dev,
                                 billing, self.block_risk() if risky else self.good_risk(), False, "", purpose,
                                 "highest_risk_level" if risky else self.pick(("insufficient_funds", "do_not_honor")))
            if rng.random() < 0.015:
                self.attempt(aid, t - 120, amount, "blocked", card, ip_now, dev, billing, self.block_risk(),
                             off, "", purpose, "highest_risk_level")
            if rng.random() < declines:
                self.attempt(aid, t - 60, amount, "declined", card, ip_now, dev, billing, self.good_risk(), off, "",
                             purpose, self.pick(("insufficient_funds", "generic_decline", "expired_card")),
                             "fail" if rng.random() < 0.3 else "pass")
            row = self.attempt(aid, t, amount, "succeeded", card, ip_now, dev, billing, self.good_risk(), off, three,
                               purpose)
            self.after_success(aid, row)
            if i == 0 and rng.random() < 0.12:  # buys again the same day with the saved card
                for k in range(rng.randint(1, 3)):
                    extra = self.attempt(aid, t + rng.uniform(0.2, 6) * C.HOUR * (k + 1), amount, "succeeded", card,
                                         ip_now, dev, billing, self.good_risk(), True, "", purpose)
                    self.after_success(aid, extra)
            if row is not None and rng.random() < 0.02:
                self.refunds.append({"refund_id": self.rid("ref"), "attempt_id": row["attempt_id"],
                                     "created_at": C.fmt_time(t + rng.uniform(1, 5) * C.DAY), "amount": row["amount"],
                                     "reason": "requested_by_customer"})
            t += max(1.0, rng.gauss(*gap)) * C.DAY
        return aid, cards

    def service_dispute(self, aid):
        rows = [r for r in self.attempts if r["account_id"] == aid and r["outcome"] == "succeeded"]
        if rows:
            row = self.pick(rows)
            t = C.parse_time(row["created_at"]) + self.rng.uniform(10, 40) * C.DAY
            if t < END:
                self.disputes.append({"dispute_id": self.rid("dis"), "attempt_id": row["attempt_id"],
                                      "created_at": C.fmt_time(t),
                                      "reason": self.pick(("subscription_canceled", "product_not_received")),
                                      "amount": row["amount"], "status": self.pick(("lost", "won")),
                                      "network_reason_code": ""})

    def friendly_fraud(self, single_card_subscriber):
        aid, cards = self.good("friendly_fraud", created=START + self.rng.uniform(0, 40) * C.DAY,
                               cards=[self.card()] if single_card_subscriber else None, n_charges=14, gap=(12, 2))
        rows = [r for r in self.attempts if r["account_id"] == aid and r["outcome"] == "succeeded"]
        row = rows[-3]
        t = C.parse_time(row["created_at"]) + 30 * C.DAY
        if t < END:
            self.disputes.append({"dispute_id": self.rid("dis"), "attempt_id": row["attempt_id"],
                                  "created_at": C.fmt_time(t), "reason": "fraudulent", "amount": row["amount"],
                                  "status": "open", "network_reason_code": "10.4" if row["network"] == "visa" else ""})

    def takeover(self):
        aid, cards = self.good("takeover", created=START + self.rng.uniform(0, 30) * C.DAY, n_charges=10,
                               gap=(20, 4))
        t = END - self.rng.uniform(1, 4) * C.DAY
        ip, dev = self.rid("ip"), self.rid("dev")
        for i in range(self.rng.randint(15, 25)):
            card = self.card(prepaid_p=0.3)
            self.attempt(aid, t + i * 240, 49.0, "blocked", card, ip, dev, "US", self.block_risk(), False, "", "topup",
                         "highest_risk_level")

    def fraud_actor(self, aid, created, links, kind, pool):
        """Card cycling on day one, then an off-session burst on the cards that went through."""
        rng = self.rng
        link_only = kind == "ring_link_wallet"
        ip = links.get("ip") or self.rid("ip")
        dev = links.get("device") or self.rid("dev")
        t = created + rng.uniform(1, 8) * 60
        cards = [self.card(prepaid_p=0.35, wallet="link" if link_only else "none")
                 for _ in range(rng.randint(2, 6))]
        if links.get("card") and not link_only:
            cards.append(links["card"])
        if pool and not link_only and rng.random() < 0.3:
            cards.append(self.pick(pool))
        through = []
        tries = 1 if kind == "lone_quiet" else rng.randint(2, 18)
        for i in range(tries):
            card = self.pick(cards)
            amount = self.pick((19.0, 49.0, 99.0))
            roll = rng.random()
            if roll < 0.15 or (i == tries - 1 and not through):
                row = self.attempt(aid, t, amount, "succeeded", card, ip, dev, "US", self.fraud_success_risk(), False,
                                   "", "topup")
                if row is not None:
                    through.append(card)
                    self.after_success(aid, row, fraud=True)
            elif roll < 0.75:
                self.attempt(aid, t, amount, "blocked", card, ip, dev, "US", self.block_risk(), False, "", "topup",
                             "highest_risk_level")
            else:
                self.attempt(aid, t, amount, "declined", card, ip, dev, "US", (rng.randint(40, 90), "normal"), False,
                             "", "topup", self.pick(("stolen_card", "do_not_honor", "generic_decline")),
                             "fail" if rng.random() < 0.3 else "pass")
            t += rng.uniform(1, 6) * 60
        if kind == "lone_quiet":
            t += rng.uniform(8, 20) * C.DAY  # a quiet first week, then the burst
        self.burst(aid, t, through or cards[:1], ip, dev, days=rng.randint(7, 35), menu=(49.0, 99.0, 199.0))

    def burst(self, aid, t, cards, ip, dev, days, menu, per_week=(1, 3)):
        rng = self.rng
        amount = self.pick(menu)
        end = t + days * C.DAY
        first_dispute = None
        rows = []
        while t < end and t < END:
            t += rng.uniform(7.0 / per_week[1], 7.0 / per_week[0]) * C.DAY
            card = self.pick(cards)
            if rng.random() < 0.25:
                self.attempt(aid, t - 300, amount, "blocked", self.card(prepaid_p=0.35), ip, dev, "US",
                             self.block_risk(), True, "", "topup", "highest_risk_level")
            row = self.attempt(aid, t, amount if rng.random() < 0.8 else self.pick(menu), "succeeded", card, ip, dev,
                               "US", self.fraud_success_risk(), True, "", self.pick(("topup", "purchase"), (70, 30)))
            if row is not None:
                rows.append(row)
                self.after_success(aid, row, fraud=True)
        disputed = {d["attempt_id"]: C.parse_time(d["created_at"]) for d in self.disputes}
        times = sorted(disputed[r["attempt_id"]] for r in rows if r["attempt_id"] in disputed)
        if times and rng.random() < 0.6:
            first_dispute = times[0]
            lock_t = first_dispute + rng.uniform(1, 3) * C.DAY
            self.lock(aid, lock_t)
            for r in rows:
                if r["attempt_id"] not in disputed and lock_t < END and rng.random() < 0.5:
                    self.refunds.append({"refund_id": self.rid("ref"), "attempt_id": r["attempt_id"],
                                         "created_at": C.fmt_time(lock_t), "amount": r["amount"],
                                         "reason": "fraudulent"})

    def attempt_only(self, aid, created, links, pool):
        rng = self.rng
        ip = links.get("ip") or self.rid("ip")
        dev = links.get("device") or self.rid("dev")
        cards = [self.card(prepaid_p=0.35) for _ in range(rng.randint(1, 4))]
        if rng.random() < 0.3:
            cards.append(self.pick(pool))
        if links.get("card"):
            cards.append(links["card"])
        t = created + rng.uniform(1, 30) * 60
        for _ in range(rng.randint(3, 25)):
            blocked = rng.random() < 0.8
            self.attempt(aid, t, self.pick((19.0, 49.0)), "blocked" if blocked else "declined", self.pick(cards), ip,
                         dev, "US", self.block_risk() if blocked else (rng.randint(40, 90), "normal"), False, "",
                         "topup", "highest_risk_level" if blocked else "do_not_honor")
            t += rng.uniform(1, 10) * 60
        if rng.random() < 0.3:
            self.lock(aid, t + C.DAY)

    def ring(self, n_fraud, n_link_wallet, n_attempt_only):
        """A ring held together by rarely shared IPs, a few devices and a few cards, grown as a random tree."""
        rng = self.rng
        pool = [self.card(prepaid_p=0.35) for _ in range(12)]
        kinds = (["ring_fraud"] * n_fraud + ["ring_link_wallet"] * n_link_wallet + ["ring_slow_burn"]
                 + ["ring_attempt_only"] * n_attempt_only)
        rng.shuffle(kinds)
        created = sorted(START + rng.uniform(10, DAYS - 50) * C.DAY for _ in kinds)
        members, entities = [], []
        for kind, c in zip(kinds, created):
            links = {}
            if members:
                usable = [e for e in entities if e["degree"] < 3]
                if usable and rng.random() < 0.35:
                    e = self.pick(usable)
                else:
                    kind_e = self.pick(("ip", "card", "device"), (70, 18, 12))
                    value = {"ip": self.rid("ip"), "device": self.rid("dev"), "card": self.card(prepaid_p=0.35)}[kind_e]
                    e = {"kind": kind_e, "value": value, "degree": 1}
                    entities.append(e)
                    links[e["kind"]] = e["value"]  # the earlier member it joins is re-used below
                    self.relink(self.pick(members), e)
                e["degree"] += 1
                links[e["kind"]] = e["value"]
            aid = self.account(kind, c, email_kind=self.pick(("webmail", "custom", "relay", "disposable"), (55, 30, 8, 7)))
            members.append({"aid": aid, "created": c, "kind": kind})
            if kind == "ring_attempt_only":
                self.attempt_only(aid, c, links, pool)
            elif kind == "ring_slow_burn":
                self.slow_burn(aid, c, links, pool)
            else:
                self.fraud_actor(aid, c, links, kind, pool)
        # a late member whose warnings have not arrived by the end of the data: unlabelled, still to be caught
        late = END - rng.uniform(10, 16) * C.DAY
        ip = self.rid("ip")
        self.relink(self.pick([m for m in members if m["kind"] in ("ring_fraud", "ring_link_wallet")]),
                    {"kind": "ip", "value": ip})
        aid = self.account("ring_late", late, email_kind="webmail")
        self.fraud_actor(aid, late, {"ip": ip}, "ring_fraud", pool)

    def relink(self, member, entity):
        """Make an earlier ring member use the new shared entity once, shortly after it was created."""
        t = member["created"] + self.rng.uniform(0.5, 3) * C.HOUR
        card = entity["value"] if entity["kind"] == "card" else self.card(prepaid_p=0.35)
        ip = entity["value"] if entity["kind"] == "ip" else self.rid("ip")
        dev = entity["value"] if entity["kind"] == "device" else self.rid("dev")
        self.attempt(member["aid"], t, 49.0, "blocked", card, ip, dev, "US", self.block_risk(), False, "", "topup",
                     "highest_risk_level")

    def slow_burn(self, aid, created, links, pool):
        """Weeks of failures before the first success, then a long, large burst."""
        rng = self.rng
        ip = links.get("ip") or self.rid("ip")
        dev = links.get("device") or self.rid("dev")
        cards = [self.card(prepaid_p=0.35) for _ in range(rng.randint(4, 8))] + [self.pick(pool)]
        t = created + rng.uniform(1, 8) * 60
        quiet_until = t + rng.uniform(26, 34) * C.DAY
        while t < quiet_until:
            for _ in range(rng.randint(1, 3)):
                blocked = rng.random() < 0.7
                self.attempt(aid, t, 99.0, "blocked" if blocked else "declined", self.pick(cards), ip, dev, "US",
                             self.block_risk() if blocked else (rng.randint(40, 90), "normal"), False, "", "topup",
                             "highest_risk_level" if blocked else "generic_decline")
                t += rng.uniform(2, 20) * 60
            t += rng.uniform(1, 4) * C.DAY
        good_card = self.pick(cards)
        row = self.attempt(aid, t, 199.0, "succeeded", good_card, ip, dev, "US", self.fraud_success_risk(), False, "",
                           "topup")
        self.after_success(aid, row, fraud=True)
        self.burst(aid, t, [good_card], ip, dev, days=rng.randint(50, 70), menu=(199.0, 299.0), per_week=(1, 3))

    def lone_fraud(self, quiet=False):
        rng = self.rng
        c = START + rng.uniform(10, DAYS - 40) * C.DAY
        kind = "lone_quiet" if quiet else "lone_fraud"
        aid = self.account(kind, c)
        self.fraud_actor(aid, c, {}, kind, [])

    def testing_cluster(self, n):
        rng = self.rng
        cards = [self.card(prepaid_p=0.2) for _ in range(8)]
        base = START + rng.uniform(150, 220) * C.DAY
        successes = 0
        for i in range(n):
            c = base + rng.uniform(0, 10) * C.DAY
            aid = self.account("testing_cluster", c, email_kind="custom")
            ip, dev = self.rid("ip"), self.rid("dev")
            mine = rng.sample(cards, 2)
            t = c + rng.uniform(1, 20) * 60
            for _ in range(rng.randint(10, 40)):
                card = self.pick(mine)
                amount = float(rng.randint(1, 5))
                if successes < 2 and rng.random() < 0.01:
                    successes += 1
                    row = self.attempt(aid, t, amount, "succeeded", card, ip, dev, "US", self.fraud_success_risk())
                    self.after_success(aid, row)
                elif rng.random() < 0.85:
                    self.attempt(aid, t, amount, "blocked", card, ip, dev, "US", self.block_risk(), False, "",
                                 "purchase", "highest_risk_level")
                else:
                    self.attempt(aid, t, amount, "declined", card, ip, dev, "US", (rng.randint(50, 90), "normal"),
                                 False, "", "purchase", "card_declined", "fail")
                t += rng.uniform(5, 90)


def generate(seed=7):
    w = World(seed)
    for _ in range(900):
        aid, _ = w.good(noncard=w.rng.random() < 0.1)
        if w.rng.random() < 0.012:
            w.service_dispute(aid)
    for _ in range(20):
        w.good("good_heavy", n_charges=w.rng.randint(30, 60), gap=(5, 2), declines=0.1)
    for _ in range(30):
        aid, cards = w.good("good_household")
        shared = [cards[0]] + ([w.card()] if w.rng.random() < 0.5 else [])
        created = C.parse_time(next(r["created_at"] for r in w.accounts if r["account_id"] == aid))
        w.good("good_household", created=created + w.rng.uniform(1, 30) * C.DAY, cards=shared)
    w.friendly_fraud(single_card_subscriber=True)
    w.friendly_fraud(single_card_subscriber=False)
    w.takeover()
    w.takeover()
    w.ring(n_fraud=8, n_link_wallet=3, n_attempt_only=30)
    for i in range(5):
        w.lone_fraud(quiet=i < 2)
    w.testing_cluster(24)
    return w


def write(world, out_dir, truth_path=None):
    os.makedirs(out_dir, exist_ok=True)
    key = lambda r: (r["created_at"], sorted(r.items()))
    tables = (
        ("accounts.csv", ("account_id", "created_at", "email_kind", "first_noncard_payment_at", "locked_at"),
         world.accounts),
        ("attempts.csv", ATTEMPT_HEAD, world.attempts),
        ("disputes.csv", ("dispute_id", "attempt_id", "created_at", "reason", "amount", "status",
                          "network_reason_code"), world.disputes),
        ("early_fraud_warnings.csv", ("efw_id", "attempt_id", "created_at", "fraud_type"), world.efws),
        ("refunds.csv", ("refund_id", "attempt_id", "created_at", "amount", "reason"), world.refunds),
        ("balance_events.csv", ("account_id", "created_at", "kind", "amount"), world.balance),
        ("deliveries.csv", ("account_id", "attempt_id", "created_at", "cost"), world.deliveries),
    )
    for name, head, rows in tables:
        C.write_csv(os.path.join(out_dir, name), list(head), sorted(rows, key=key), synthetic=True)
    if truth_path:
        C.write_csv(truth_path, ["account_id", "kind"], sorted(world.truth, key=lambda r: r["account_id"]),
                    synthetic=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", required=True)
    p.add_argument("--truth", help="write the generator's account kinds here (tests only)")
    p.add_argument("--seed", type=int, default=7)
    a = p.parse_args(argv)
    world = generate(a.seed)
    write(world, a.out, a.truth)
    print("synthetic: %d accounts, %d attempts, %d disputes, %d early fraud warnings (seed %d)"
          % (len(world.accounts), len(world.attempts), len(world.disputes), len(world.efws), a.seed))
    return C.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
