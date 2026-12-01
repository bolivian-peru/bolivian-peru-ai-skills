#!/usr/bin/env python3
"""Find rings: connected components of accounts that share cards, devices or rarely shared IPs.

Usage:
  python3 -I scripts/rings.py --data DATA_DIR --work WORK_DIR [--cap-ip 5] [--cap-card 10] [--cap-device 10]

Reads the export and WORK_DIR/current_features.csv (for label states), never calls a network and writes
WORK_DIR/rings.json. The graph uses the whole history, so it is hindsight: use it to review and explain, never as a
score input (the score uses the time-safe *_linked_labelled features). An entity used by more accounts than its cap
(a VPN exit, a shared office network, a test card) is a hub and links nobody. Membership alone never justifies more
than a review.
Exit codes: 0 done, 1 usage, 2 data contract.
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


class UnionFind(object):
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, i):
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            if rb < ra:
                ra, rb = rb, ra
            self.parent[rb] = ra

    def groups(self):
        out = {}
        for i in sorted(self.parent):
            out.setdefault(self.find(i), []).append(i)
        return [g for g in out.values() if len(g) > 1]


def entity_users(attempts):
    users = {}
    for x in attempts:
        for kind in C.ENTITY_TYPES:
            if x[kind]:
                users.setdefault((kind, x[kind]), set()).add(x["account"])
    return users


def components(accounts, users, caps, kinds=C.ENTITY_TYPES):
    """Components over entities with 2 <= degree <= cap; returns (groups, eligible entities, hub counts)."""
    eligible, hubs = {}, {k: 0 for k in C.ENTITY_TYPES}
    for entity in sorted(users):
        n = len(users[entity])
        if n > caps[entity[0]]:
            hubs[entity[0]] += 1
        elif n >= 2 and entity[0] in kinds:
            eligible[entity] = sorted(users[entity])
    uf = UnionFind(accounts)
    for members in eligible.values():
        for other in members[1:]:
            uf.union(members[0], other)
    return uf.groups(), eligible, hubs


def classify(members, link_kinds):
    fraud = sum(1 for m in members if m["label"] == "fraud")
    attempt_only = sum(1 for m in members if m["successes"] == 0)
    blocks = sum(m["risk_blocks"] for m in members)
    if fraud:
        return "labelled_ring"
    if attempt_only * 2 >= len(members) and blocks >= len(members):
        return "testing_cluster"
    if set(link_kinds) == {"card"} and blocks == 0 and len(members) <= 4:
        return "shared_instrument"
    return "unlabelled_cluster"


def find_rings(ds, labels, caps, fraud_reasons=("fraudulent",)):
    totals = {a: {"successes": 0, "failures": 0, "risk_blocks": 0, "paid": 0.0, "fraud_gross": 0.0}
              for a in ds.accounts}
    for x in ds.attempts:
        t = totals[x["account"]]
        if x["outcome"] == "succeeded":
            t["successes"] += 1
            t["paid"] += x["amount"]
            money = C.charge_outcome(ds, x, fraud_reasons)
            t["fraud_gross"] += money["reversed"] if money["fraud_charge"] else 0.0
        else:
            t["failures"] += 1
            t["risk_blocks"] += int(x["outcome"] == "blocked" or x["risk_level"] == "highest")
    users = entity_users(ds.attempts)
    groups, eligible, hubs = components(sorted(ds.accounts), users, caps)
    out = []
    for group in groups:
        gset = set(group)
        links = [{"type": e[0], "entity": e[1][:8], "members": m} for e, m in sorted(eligible.items())
                 if m[0] in gset]
        kinds = {}
        for link in links:
            kinds[link["type"]] = kinds.get(link["type"], 0) + 1
        members = [dict(account=a, label=labels.get(a, ("", ""))[0], exclude_reason=labels.get(a, ("", ""))[1],
                        **totals[a]) for a in group]
        cards_only = UnionFind(group)
        for link in links:
            if link["type"] == "card":
                for other in link["members"][1:]:
                    cards_only.union(link["members"][0], other)
        card_groups = cards_only.groups()
        out.append({
            "class": classify(members, kinds), "size": len(group), "members": members, "links": links,
            "link_types": kinds, "fraud_members": sum(1 for m in members if m["label"] == "fraud"),
            "attempt_only_members": sum(1 for m in members if m["successes"] == 0),
            "paid_total": round(sum(m["paid"] for m in members), 2),
            "fraud_gross": round(sum(m["fraud_gross"] for m in members), 2),
            "card_only_piece_sizes": sorted((len(g) for g in card_groups), reverse=True),
        })
    out.sort(key=lambda c: (-c["fraud_members"], -c["size"], c["members"][0]["account"]))
    for i, comp in enumerate(out, 1):
        comp["id"] = "R%d" % i
    return {"caps": caps, "hubs_dropped": hubs, "components": out,
            "note": "hindsight graph over the whole export; review aid, never a score input"}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--data", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--cap-ip", type=int)
    p.add_argument("--cap-card", type=int)
    p.add_argument("--cap-device", type=int)
    a = p.parse_args(argv)
    try:
        meta = C.read_json(os.path.join(a.work, "meta.json"))
        caps = dict(C.DEFAULT_CAPS, **meta.get("link_caps", {}))
        for kind in C.ENTITY_TYPES:
            if getattr(a, "cap_" + kind) is not None:
                caps[kind] = getattr(a, "cap_" + kind)
        as_of = C.parse_time(meta["as_of"]) if meta.get("as_of") else None
        ds = C.Dataset(a.data, as_of=as_of)
        rows, _, _ = C.read_csv(os.path.join(a.work, "current_features.csv"), ("account_id", "label"))
        labels = {r["account_id"]: (r["label"], r["exclude_reason"]) for r in rows}
        result = find_rings(ds, labels, caps, tuple(meta.get("fraud_reasons", ["fraudulent"])))
        result["synthetic"] = ds.synthetic
        C.write_json(os.path.join(a.work, "rings.json"), result)
    except C.ContractError as exc:
        print("data contract: %s" % exc, file=sys.stderr)
        return C.EXIT_CONTRACT
    except (OSError, ValueError, KeyError) as exc:
        print("io: %s" % exc, file=sys.stderr)
        return C.EXIT_USAGE
    comps = result["components"]
    print("%d component(s); hubs dropped %s" % (len(comps), result["hubs_dropped"]))
    for c in comps[:5]:
        print("%s %s size=%d fraud=%d attempt_only=%d links=%s" % (c["id"], c["class"], c["size"], c["fraud_members"],
              c["attempt_only_members"], c["link_types"]))
    return C.EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
