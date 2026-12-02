import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import C  # noqa: E402

DAY = C.DAY


def acct(first_success_day, lag_days=None):
    fs = first_success_day * DAY
    return {"first_attempt": fs, "first_success": fs, "label_at": None if lag_days is None else fs + lag_days * DAY,
            "service": False, "fraud_refund": False, "locked": False}


class MaturityTest(unittest.TestCase):
    def test_censored_recent_accounts_do_not_shorten_the_lag(self):
        info = {}
        for i in range(300):  # good accounts spread over 600 days
            info["g%d" % i] = acct(i * 2)
        for i in range(6):    # early fraud labelled after ~100 days
            info["f%d" % i] = acct(10 + i * 20, 95 + i)
        for i in range(20):   # recent fraud: only fast labels have arrived yet
            info["r%d" % i] = acct(560 + i, 5)
        value, basis = C.maturity_days(info, data_end=600 * DAY)
        self.assertGreaterEqual(value, 95)
        self.assertIn("training accounts", basis)

    def test_floor_applies(self):
        info = {"g%d" % i: acct(i * 2) for i in range(300)}
        info.update({"f%d" % i: acct(10 + i * 20, 3) for i in range(6)})
        value, _ = C.maturity_days(info, data_end=600 * DAY)
        self.assertEqual(value, C.MATURITY_FLOOR_DAYS)
        value, _ = C.maturity_days(info, data_end=600 * DAY, floor=30)
        self.assertEqual(value, 30)

    def test_falls_back_to_window_with_too_few_observable_positives(self):
        info = {"g%d" % i: acct(i * 2) for i in range(300)}
        info.update({"f%d" % i: acct(500 + i, 10) for i in range(10)})  # all in the censored tail
        value, basis = C.maturity_days(info, data_end=600 * DAY)
        self.assertEqual(value, C.DISPUTE_WINDOW_DAYS)
        self.assertIn("default", basis)

    def test_test_period_labels_are_ignored(self):
        info = {"g%d" % i: acct(i * 2) for i in range(300)}
        info.update({"f%d" % i: acct(10 + i * 20, 70) for i in range(6)})
        base, _ = C.maturity_days(info, data_end=600 * DAY)
        info.update({"t%d" % i: acct(420 + i, 1) for i in range(30)})  # test period (after 2/3), quick labels
        self.assertEqual(C.maturity_days(info, data_end=600 * DAY)[0], base)


if __name__ == "__main__":
    unittest.main()
