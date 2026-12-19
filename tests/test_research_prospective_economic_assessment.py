import unittest

from app.research_prospective_economic_assessment import (
    assess_economic_thresholds,
)
from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    protocol_fingerprint,
)


class EconomicAssessmentAcceptance(unittest.TestCase):

    def setUp(self):
        self.metrics = {
            "net_return": 0.05,
            "drawdown": 0.10,
            "profit_factor": 1.50,
            "trade_count": 40,
            "spy_excess_return": 0.03,
            "qqq_excess_return": 0.02,
            "profit_concentration": 0.20,
            "data_coverage": 0.98,
        }

        self.thresholds = {
            "minimum_net_return": 0.01,
            "maximum_drawdown": 0.15,
            "minimum_profit_factor": 1.20,
            "minimum_trade_count": 30,
            "minimum_spy_excess_return": 0.01,
            "minimum_qqq_excess_return": 0.01,
            "maximum_profit_concentration": 0.30,
            "minimum_data_coverage": 0.95,
        }

    def assess(self):
        return assess_economic_thresholds(
            metrics=self.metrics,
            thresholds=self.thresholds,
            fixture_mode=True,
        )

    def test_01_all_thresholds_met(self):
        self.assertEqual(
            self.assess()["status"],
            "NUMERICAL_THRESHOLDS_MET",
        )

    def test_02_negative_return(self):
        self.metrics["net_return"] = -0.05
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_03_excessive_drawdown(self):
        self.metrics["drawdown"] = 0.20
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_04_profit_factor(self):
        self.metrics["profit_factor"] = 1.0
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_05_insufficient_trades(self):
        self.metrics["trade_count"] = 10
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_06_spy_underperformance(self):
        self.metrics["spy_excess_return"] = -0.01
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_07_qqq_underperformance(self):
        self.metrics["qqq_excess_return"] = -0.01
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_08_profit_concentration(self):
        self.metrics["profit_concentration"] = 0.50
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_09_insufficient_coverage(self):
        self.metrics["data_coverage"] = 0.90
        self.assertEqual(self.assess()["status"], "FAIL")

    def test_10_missing_metric(self):
        del self.metrics["profit_factor"]
        result = self.assess()
        self.assertEqual(
            result["status"], "INSUFFICIENT_EVIDENCE"
        )
        self.assertEqual(
            result["checks"]["profit_factor"]["status"],
            "UNAVAILABLE",
        )

    def test_11_nonfinite_metric(self):
        self.metrics["net_return"] = float("nan")
        with self.assertRaises(ValueError):
            self.assess()

    def test_12_invalid_coverage(self):
        self.metrics["data_coverage"] = 1.01
        with self.assertRaises(ValueError):
            self.assess()

    def test_13_invalid_trade_count(self):
        self.metrics["trade_count"] = 30.5
        with self.assertRaises(ValueError):
            self.assess()

    def test_14_boolean_metric(self):
        self.metrics["trade_count"] = True
        with self.assertRaises(ValueError):
            self.assess()

    def test_15_boundary(self):
        self.metrics["drawdown"] = 0.15
        self.metrics["trade_count"] = 30
        self.assertEqual(
            self.assess()["status"],
            "NUMERICAL_THRESHOLDS_MET",
        )

    def test_16_fixture_required(self):
        with self.assertRaises(PermissionError):
            assess_economic_thresholds(
                metrics=self.metrics,
                thresholds=self.thresholds,
            )

    def test_17_authorization_closed(self):
        result = self.assess()
        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)
        self.assertFalse(any(
            result["authorization_gates"].values()
        ))
        self.assertFalse(result["economic_acceptance"])
        self.assertFalse(result["operationally_ready"])

    def test_18_deterministic_fingerprint(self):
        self.assertEqual(self.assess(), self.assess())

    def test_19_fingerprint_integrity(self):
        result = self.assess()
        expected = result.pop("assessment_fingerprint")
        self.assertEqual(
            expected, protocol_fingerprint(result)
        )

    def test_20_missing_threshold(self):
        del self.thresholds["minimum_net_return"]
        with self.assertRaises(KeyError):
            self.assess()


if __name__ == "__main__":
    unittest.main()
