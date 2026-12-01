import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import C  # noqa: E402


class WilsonTest(unittest.TestCase):
    def test_half(self):
        lo, hi = C.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=4)
        self.assertAlmostEqual(hi, 0.7634, places=4)

    def test_zero_hits_has_positive_upper_bound(self):
        lo, hi = C.wilson(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.2775, places=4)

    def test_all_hits_never_exceeds_one(self):
        lo, hi = C.wilson(10, 10)
        self.assertAlmostEqual(lo, 0.7225, places=4)
        self.assertEqual(hi, 1.0)

    def test_bounds_contain_estimate_and_shrink_with_n(self):
        for k, n in ((1, 3), (3, 30), (30, 300)):
            lo, hi = C.wilson(k, n)
            self.assertLessEqual(lo, k / n)
            self.assertGreaterEqual(hi, k / n)
        self.assertLess(C.wilson(30, 300)[1] - C.wilson(30, 300)[0], C.wilson(3, 30)[1] - C.wilson(3, 30)[0])

    def test_empty_is_uninformative(self):
        self.assertEqual(C.wilson(0, 0), (0.0, 1.0))


class SmallHelpersTest(unittest.TestCase):
    def test_m_estimate_shrinks_toward_base_rate(self):
        self.assertAlmostEqual(C.m_estimate(2, 2, 0.1, 5), (2 + 0.5) / 7)
        self.assertLess(C.m_estimate(2, 2, 0.1, 5), 1.0)

    def test_quantile(self):
        self.assertEqual(C.quantile([1, 2, 3, 4, 5], 0.5), 3)
        self.assertAlmostEqual(C.quantile([0, 10], 0.25), 2.5)

    def test_time_parsing_mixed_units(self):
        iso = C.parse_time("2025-01-01T00:00:00Z")
        self.assertEqual(C.parse_time(str(int(iso))), iso)
        self.assertEqual(C.parse_time(str(int(iso * 1000))), iso)
        self.assertIsNone(C.parse_time(""))
        with self.assertRaises(C.ContractError):
            C.parse_time("yesterday")

    def test_refund_value_break_even(self):
        cost = {"dispute_fee": 15.0}
        self.assertAlmostEqual(C.refund_value(15.0, 0.5, cost), 0.0)
        self.assertGreater(C.refund_value(10.0, 0.5, cost), 0.0)
        self.assertLess(C.refund_value(100.0, 0.5, cost), 0.0)

    def test_hmac_is_keyed(self):
        self.assertNotEqual(C.hmac_id("1.2.3.4", "key-one-1234567890"), C.hmac_id("1.2.3.4", "key-two-1234567890"))
        self.assertEqual(C.hmac_id("", "k"), "")


if __name__ == "__main__":
    unittest.main()
