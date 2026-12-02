import csv
import os
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import C, attempt, export, load  # noqa: E402

build_features = load("build_features")
T = C.parse_time
DAY = C.DAY


def scenario(folder, extra_after_label=False):
    attempts = [
        attempt("a1", "A", "2025-01-01T01:00:00Z", ip="ipX", card="c1"),
        attempt("b1", "B", "2025-01-05T01:00:00Z", ip="ipX", card="c2"),
        attempt("b2", "B", "2025-01-12T01:00:00Z", ip="ipX", card="c2"),
        attempt("g1", "G", "2025-01-02T01:00:00Z", ip="ipG", card="c3"),
    ]
    if extra_after_label:  # a burst of failures after A's label must not change A's labelled-time features
        attempts += [attempt("a%d" % i, "A", "2025-01-11T0%d:00:00Z" % i, outcome="blocked", risk_level="highest",
                             card="x%d" % i) for i in range(2, 8)]
    export(folder, [("A", "2025-01-01T00:00:00Z"), ("B", "2025-01-05T00:00:00Z"), ("G", "2025-01-02T00:00:00Z")],
           attempts, efws=[("e1", "a1", "2025-01-10T00:00:00Z")])


def features(folder, account, when, window_days=7):
    ds = C.Dataset(folder)
    info = C.account_labels(ds)
    links = C.LinkIndex(ds, {a: v["label_at"] for a, v in info.items()})
    return C.features_at(ds, account, T(when), window_days * DAY, links, info)


class LeakageGuardTest(unittest.TestCase):
    def test_events_after_cutoff_do_not_change_features(self):
        with tempfile.TemporaryDirectory() as clean, tempfile.TemporaryDirectory() as noisy:
            scenario(clean)
            scenario(noisy, extra_after_label=True)
            self.assertEqual(features(clean, "A", "2025-01-08T01:00:00Z"),
                             features(noisy, "A", "2025-01-08T01:00:00Z"))

    def test_charge_features_exclude_the_charge_itself(self):
        with tempfile.TemporaryDirectory() as d:
            scenario(d)
            f = features(d, "A", "2025-01-01T01:00:00Z")
            self.assertEqual((f["attempts"], f["successes"]), (0, 0))

    def test_link_to_labelled_account_counts_only_after_label_arrived(self):
        with tempfile.TemporaryDirectory() as d:
            scenario(d)
            before = features(d, "B", "2025-01-05T01:00:01Z")   # A's warning arrives on 2025-01-10
            after = features(d, "B", "2025-01-12T01:00:00Z")
            self.assertEqual(before["ip_linked_labelled"], 0)
            self.assertEqual(after["ip_linked_labelled"], 1)

    def test_guard_raises_on_late_event(self):
        with self.assertRaises(C.LeakageError):
            C.guard_before([T("2025-01-02T00:00:00Z")], T("2025-01-01T00:00:00Z"), "probe")

    def test_account_cutoff_never_after_label(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as out:
            scenario(d, extra_after_label=True)
            build_features.build(d, out, window_days=30, maturity=1)
            with open(os.path.join(out, "account_features.csv"), encoding="utf-8") as handle:
                rows = {r["account_id"]: r for r in csv.DictReader(handle)}
            self.assertEqual(rows["A"]["label"], "fraud")
            self.assertLessEqual(T(rows["A"]["cutoff_at"]), T(rows["A"]["label_at"]))
            self.assertEqual(rows["A"]["risk_blocks"], "0")  # the post-label burst is invisible

    def test_static_signup_speed_expires_after_the_window(self):
        with tempfile.TemporaryDirectory() as d:
            scenario(d)
            self.assertIsNotNone(features(d, "G", "2025-01-03T00:00:00Z")["minutes_signup_to_first_attempt"])
            self.assertIsNone(features(d, "G", "2025-03-01T00:00:00Z")["minutes_signup_to_first_attempt"])

    def test_guard_catches_an_injected_leaking_feature(self):
        def peeks_ahead(ds, account, t, window_s):  # deliberately reads every attempt, including future ones
            stamps = [x["t"] for x in ds.by_account.get(account, [])]
            return {"future_attempts": len(stamps)}, stamps

        with tempfile.TemporaryDirectory() as d:
            scenario(d, extra_after_label=True)
            C.EXTRA_FEATURES.append(peeks_ahead)
            try:
                with self.assertRaises(C.LeakageError):
                    features(d, "A", "2025-01-08T01:00:00Z")
            finally:
                C.EXTRA_FEATURES.remove(peeks_ahead)

    def test_honest_extra_feature_passes_the_guard(self):
        def past_only(ds, account, t, window_s):
            stamps = [x["t"] for x in ds.by_account.get(account, []) if x["t"] < t]
            return {"past_attempts": len(stamps)}, stamps

        with tempfile.TemporaryDirectory() as d:
            scenario(d, extra_after_label=True)
            C.EXTRA_FEATURES.append(past_only)
            try:
                self.assertEqual(features(d, "A", "2025-01-08T01:00:00Z")["past_attempts"], 1)
            finally:
                C.EXTRA_FEATURES.remove(past_only)

    def test_guard_catches_an_off_by_one_slice(self):
        import bisect
        with tempfile.TemporaryDirectory() as d:
            scenario(d)
            original = C.bisect_left
            C.bisect_left = bisect.bisect_right  # includes the charge at exactly t
            try:
                with self.assertRaises(C.LeakageError):
                    features(d, "A", "2025-01-01T01:00:00Z")
            finally:
                C.bisect_left = original


if __name__ == "__main__":
    unittest.main()
