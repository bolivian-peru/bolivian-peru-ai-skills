import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import C, attempt, export, load  # noqa: E402

rings = load("rings")


def graph_export(folder):
    accounts, attempts = [], []

    def add(acct, *rows):
        accounts.append((acct, "2025-01-01T00:00:00Z"))
        attempts.extend(rows)

    add("R1", attempt("r1", "R1", "2025-01-02T00:00:00Z", ip="ipR", card="cR1"))
    add("R2", attempt("r2", "R2", "2025-01-03T00:00:00Z", ip="ipR", device="devR", card="cR2"))
    add("R3", attempt("r3", "R3", "2025-01-04T00:00:00Z", device="devR", outcome="blocked", risk_level="highest",
                      card="cR3"))
    for i in range(7):  # a VPN exit shared by seven unrelated customers
        add("V%d" % i, attempt("v%d" % i, "V%d" % i, "2025-01-05T00:00:00Z", ip="ipVPN", card="cV%d" % i))
    add("H1", attempt("h1", "H1", "2025-01-06T00:00:00Z", card="cardH", ip="ipH1"))
    add("H2", attempt("h2", "H2", "2025-01-07T00:00:00Z", card="cardH", ip="ipH2"))
    for i in range(3):
        add("T%d" % i, *[attempt("t%d%d" % (i, j), "T%d" % i, "2025-01-08T00:0%d:00Z" % j, outcome="blocked",
                                 risk_level="highest", card="cardT") for j in range(3)])
    export(folder, accounts, attempts, efws=[("e1", "r1", "2025-01-20T00:00:00Z")])


class RingTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        graph_export(self.tmp.name)
        ds = C.Dataset(self.tmp.name)
        info = C.account_labels(ds)
        labels = {a: ("fraud", "") if v["label_at"] else ("good", "") for a, v in info.items()}
        self.result = rings.find_rings(ds, labels, dict(C.DEFAULT_CAPS))
        self.by_member = {m["account"]: c for c in self.result["components"] for m in c["members"]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_ring_joined_by_rare_ip_and_device(self):
        ring = self.by_member["R1"]
        self.assertEqual(sorted(m["account"] for m in ring["members"]), ["R1", "R2", "R3"])
        self.assertEqual(ring["class"], "labelled_ring")
        self.assertEqual(ring["link_types"], {"device": 1, "ip": 1})
        self.assertEqual(ring["attempt_only_members"], 1)
        self.assertEqual(ring["card_only_piece_sizes"], [])

    def test_hub_ip_links_nobody(self):
        self.assertFalse(any(("V%d" % i) in self.by_member for i in range(7)))
        self.assertEqual(self.result["hubs_dropped"]["ip"], 1)

    def test_shared_family_card_is_not_a_ring(self):
        self.assertEqual(self.by_member["H1"]["class"], "shared_instrument")
        self.assertIs(self.by_member["H1"], self.by_member["H2"])

    def test_card_testing_cluster(self):
        self.assertEqual(self.by_member["T0"]["class"], "testing_cluster")
        self.assertEqual(self.by_member["T0"]["size"], 3)

    def test_union_find_is_order_independent(self):
        a = rings.UnionFind(["x", "y", "z", "w"])
        b = rings.UnionFind(["w", "z", "y", "x"])
        for uf, pairs in ((a, [("x", "y"), ("z", "y")]), (b, [("z", "y"), ("y", "x")])):
            for p, q in pairs:
                uf.union(p, q)
        self.assertEqual(a.groups(), b.groups())
        self.assertEqual(a.groups(), [["x", "y", "z"]])


if __name__ == "__main__":
    unittest.main()
