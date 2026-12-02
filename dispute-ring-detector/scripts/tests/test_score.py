import math
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import C  # noqa: E402


def signal(feature, family, threshold, scorable=True, op=">="):
    return {"key": "%s%s%s" % (feature, op, threshold), "feature": feature, "family": family, "op": op,
            "threshold": threshold, "scorable": scorable}


def population():
    """100 accounts, 10 fraud. risk_blocks: 8/10 fraud vs 4/90 good. cards: 6/10 vs 20/90."""
    rows = []
    for i in range(100):
        fraud = i < 10
        rows.append({
            "is_fraud": int(fraud),
            "risk_blocks": str(int((fraud and i < 8) or (not fraud and i < 14))),
            "risk_blocks_many": str(int(fraud and i < 3)),
            "distinct_cards": str(2 if (fraud and i < 6) or (not fraud and i < 30) else 1),
            "country_mismatch": str(int((fraud and i < 9) or (not fraud and i < 20))),
            "max_risk_score_success": "" if i % 2 else "40",
        })
    return rows


SIGNALS = [signal("risk_blocks", "decline_pressure", 1), signal("risk_blocks_many", "decline_pressure", 1),
           signal("distinct_cards", "instrument_churn", 2), signal("country_mismatch", "identity", 1, scorable=False)]


class FitTest(unittest.TestCase):
    def test_points_are_capped_log2_of_smoothed_lift(self):
        w = C.fit_weights(population(), SIGNALS, strength=5.0)
        chosen = {s["key"]: s for s in w["signals"]}
        self.assertIn("risk_blocks>=1", chosen)
        lift = C.m_estimate(8, 12, 0.1, 5.0) / 0.1
        self.assertEqual(chosen["risk_blocks>=1"]["points"], round(2 * min(4.0, math.log2(lift))) / 2)

    def test_one_signal_per_family(self):
        w = C.fit_weights(population(), SIGNALS)
        families = [s["family"] for s in w["signals"]]
        self.assertEqual(len(families), len(set(families)))

    def test_identity_signals_never_earn_points(self):
        w = C.fit_weights(population(), SIGNALS)
        self.assertNotIn("identity", [s["family"] for s in w["signals"]])
        with self.assertRaises(C.ContractError):
            C.fit_weights(population(), SIGNALS + [signal("country_mismatch", "identity", 1, scorable=True)])

    def test_signal_at_base_rate_earns_nothing(self):
        rows = population()
        for i, r in enumerate(rows):  # fires on 2 of 10 fraud and 18 of 90 good: precision equals the base rate
            r["webhook_retries"] = str(int(i < 2 or 10 <= i < 28))
        w = C.fit_weights(rows, SIGNALS + [signal("webhook_retries", "noise", 1)])
        self.assertNotIn("noise", [s["family"] for s in w["signals"]])
        stats = {s["key"]: s for s in w["candidates"]}
        self.assertLessEqual(stats["webhook_retries>=1"]["precision_lo"], w["base_rate"])

    def test_too_few_positives(self):
        rows = population()[7:]  # three positives left
        with self.assertRaises(C.InsufficientLabels):
            C.fit_weights(rows, SIGNALS)

    def test_score_sums_points_and_missing_never_fires(self):
        weights = {"signals": [dict(signal("risk_blocks", "decline_pressure", 1), points=2.5),
                               dict(signal("max_risk_score_success", "processor_risk", 30), points=1.5)]}
        self.assertEqual(C.score_row({"risk_blocks": "1", "max_risk_score_success": "40"}, weights)[0], 4.0)
        self.assertEqual(C.score_row({"risk_blocks": "1", "max_risk_score_success": ""}, weights)[0], 2.5)
        self.assertEqual(C.score_row({"risk_blocks": "0", "max_risk_score_success": ""}, weights)[0], 0)


class ThresholdTest(unittest.TestCase):
    COST = {"dispute_fee": 15.0, "cogs_ratio": 0.5}

    def rows(self):
        def r(score, klass, amount=100.0, disputed=1):
            return {"score": score, "charge_class": klass, "amount": amount, "disputed": disputed, "reversed": amount,
                    "delivered_cost": "", "reports": 1}
        return [r(9, "fraud"), r(9, "fraud"), r(5, "good"), r(5, "fraud"), r(1, "good"), r(1, "good")]

    def test_net_saving_picks_threshold_and_respects_veto(self):
        rows = self.rows()
        self.assertEqual(C.choose_threshold(rows, self.COST, 0.1), 5.0)
        self.assertEqual(C.choose_threshold(rows, self.COST, 0.1, allowed=lambda c: c >= 9), 9.0)
        self.assertIsNone(C.choose_threshold([r for r in rows if r["charge_class"] == "good"], self.COST, 0.1))

    def test_replay_money(self):
        res = C.replay(self.rows(), lambda r: r["score"] >= 9, self.COST, 0.1)
        self.assertEqual(res["fraud_gated_n"], 2)
        self.assertAlmostEqual(res["cash_saved"], 2 * (50 + 15))
        self.assertAlmostEqual(res["fraud_gated_share"], 2.0 / 3.0)
        self.assertEqual(res["good_touched_n"], 0)

    def test_heldout_contradiction_vetoes_a_signal(self):
        rows = []
        for i in range(300):  # selection = first 200 by time, validation = last 100
            fraud = i % 10 == 0
            early = i < 200
            fired = fraud if early else (not fraud and i % 2 == 1)  # late: fires on 45 good, 0 fraud
            rows.append({"is_fraud": int(fraud), "first_success_at": C.fmt_time(i * 3600.0),
                         "risk_blocks": str(int(fired)), "risk_blocks_many": "0", "distinct_cards": "1",
                         "country_mismatch": "0", "max_risk_score_success": ""})
        w = C.fit_weights(rows, SIGNALS, strength=5.0)
        self.assertNotIn("risk_blocks>=1", {s["key"] for s in w["signals"]})
        self.assertIn("risk_blocks>=1", w["selection"]["contradicted"])

    def test_selection_reports_expected_false_winners(self):
        w = C.fit_weights(population(), SIGNALS, strength=5.0)
        self.assertEqual(w["selection"]["candidates_tested"], 3)
        self.assertAlmostEqual(w["selection"]["expected_false_winners"], 3 * C.SELECTION_ALPHA)


if __name__ == "__main__":
    unittest.main()
