import unittest

from copy import deepcopy

from app.research_prospective_evaluation_report import (
    _portfolio_metrics,
    _benchmark_metrics,
    _normalized_metrics,
    run_prospective_evaluation_report,
)


class EvaluationReportAcceptance(unittest.TestCase):

    def setUp(self):

        self.report = {
            "status": "RESEARCH_WORKFLOW_REPORT_COMPLETE",
            "performance": {
                "Initial_Capital": 10000.0,
                "Final_Equity": 10100.0,
                "Total_Return_Pct": 1.0,
                "Max_Drawdown_Pct": -2.0,
            },
            "engine_result": {
                "completed": [
                    {
                        "profit_loss": 200.0,
                        "total_cost": 4.0,
                    },
                    {
                        "profit_loss": -100.0,
                        "total_cost": 3.0,
                    },
                ],
                "equity_curve": [
                    {
                        "Equity": 10000.0,
                        "Exposure_Pct": 20.0,
                    },
                    {
                        "Equity": 10100.0,
                        "Exposure_Pct": 0.0,
                    },
                ],
            },
            "cash_baseline": {
                "Return_Pct": 0.0,
            },
            "benchmarks": {
                "SPY": {
                    "Benchmark_Return_Pct": 0.5,
                },
                "QQQ": {
                    "Benchmark_Return_Pct": 1.5,
                },
            },
        }

    def metrics(self):
        return _portfolio_metrics(self.report)

    def comparison(self):
        return {
            "executions": {
                "MOMENTUM": {
                    "workflow_report": self.report,
                },
            },
        }

    def portfolios(self):
        return {
            "MOMENTUM": self.metrics(),
            "LIQUIDITY_RANKING": {
                "net_return_pct": 0.25,
            },
            "RANDOM_SELECTION": {
                "net_return_pct": -0.5,
            },
        }

    def test_01_dollar_profit(self):
        self.assertEqual(
            self.metrics()["net_profit_loss_usd"],
            100.0,
        )

    def test_02_dollar_profit_factor(self):
        self.assertEqual(
            self.metrics()["dollar_profit_factor"],
            2.0,
        )

    def test_03_completed_trade_count(self):
        self.assertEqual(
            self.metrics()["completed_trade_count"],
            2,
        )

    def test_04_transaction_costs(self):
        self.assertEqual(
            self.metrics()["completed_trade_costs_usd"],
            7.0,
        )

    def test_05_exposure(self):
        result = self.metrics()

        self.assertEqual(
            result["average_session_end_exposure_pct"],
            10.0,
        )

        self.assertEqual(
            result["maximum_session_end_exposure_pct"],
            20.0,
        )

    def test_06_drawdown(self):
        self.assertEqual(
            self.metrics()["maximum_drawdown_pct"],
            2.0,
        )

    def test_07_concentration(self):
        self.assertEqual(
            self.metrics()["largest_winner_concentration"],
            1.0,
        )

    def test_08_no_losses(self):

        self.report["engine_result"]["completed"] = [
            {
                "profit_loss": 100.0,
                "total_cost": 2.0,
            },
        ]

        self.assertIsNone(
            self.metrics()["dollar_profit_factor"]
        )

    def test_09_no_trades(self):

        self.report["engine_result"]["completed"] = []

        self.report["performance"]["Final_Equity"] = 10000.0
        self.report["performance"]["Total_Return_Pct"] = 0.0

        self.report["engine_result"][
            "equity_curve"
        ][-1]["Equity"] = 10000.0

        result = self.metrics()

        self.assertEqual(result["completed_trade_count"], 0)
        self.assertIsNone(result["dollar_profit_factor"])
        self.assertIsNone(result["largest_winner_concentration"])

    def test_10_nonfinite_profit_rejected(self):

        self.report["engine_result"][
            "completed"
        ][0]["profit_loss"] = float("nan")

        with self.assertRaises(ValueError):
            self.metrics()

    def test_11_accounting_mismatch_rejected(self):

        self.report["engine_result"][
            "completed"
        ][0]["profit_loss"] = 999.0

        with self.assertRaises(ValueError):
            self.metrics()

    def test_12_incomplete_report_rejected(self):

        self.report["status"] = "BLOCKED_EXECUTION"

        with self.assertRaises(ValueError):
            self.metrics()

    def test_13_five_benchmarks(self):

        result = _benchmark_metrics(
            self.comparison(),
            self.portfolios(),
        )

        self.assertEqual(
            set(result),
            {
                "CASH",
                "SPY",
                "QQQ",
                "LIQUIDITY_RANKING",
                "RANDOM_SELECTION",
            },
        )

        self.assertEqual(
            result["SPY"]["momentum_excess_return_pp"],
            0.5,
        )

        self.assertEqual(
            result["QQQ"]["momentum_excess_return_pp"],
            -0.5,
        )

        self.assertFalse(result["SPY"]["cost_matched"])

        self.assertTrue(
            result["RANDOM_SELECTION"]["cost_matched"]
        )

    def test_14_normalized_units(self):

        benchmarks = _benchmark_metrics(
            self.comparison(),
            self.portfolios(),
        )

        result = _normalized_metrics(
            self.metrics(),
            benchmarks,
            0.05,
        )

        self.assertAlmostEqual(result["net_return"], 0.01)
        self.assertAlmostEqual(result["drawdown"], 0.02)
        self.assertAlmostEqual(result["spy_excess_return"], 0.005)
        self.assertAlmostEqual(result["qqq_excess_return"], -0.005)
        self.assertEqual(result["data_coverage"], 0.05)

    def test_15_fixture_gate(self):

        with self.assertRaises(PermissionError):
            run_prospective_evaluation_report(
                path=None,
                expected_snapshot_fingerprint=None,
                expected_head_fingerprint=None,
                candidate_sectors={},
            )

    def test_16_input_not_modified(self):

        original = deepcopy(self.report)

        self.metrics()

        self.assertEqual(self.report, original)


if __name__ == "__main__":
    unittest.main()
