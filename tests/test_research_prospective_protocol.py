import copy
import unittest

from app.research_prospective_protocol import (
    AUTHORIZATION_FIELDS,
    DATA_REQUIREMENTS,
    DEVELOPMENT_CATEGORIES,
    REQUIRED_REPORT_METRICS,
    protocol_fingerprint,
    validate_prospective_protocol,
)


class ProspectiveProtocolAcceptance(unittest.TestCase):

    def setUp(self):

        self.protocol = {
            "schema_version": "1.0",
            "experiment_id": "SYNTHETIC_PROTOCOL_FIXTURE",
            "prepared_at": "2026-11-26T12:00:00+00:00",
            "hypothesis": "Synthetic momentum hypothesis",
            "strategy": {
                "name": "FIXTURE_MOMENTUM",
                "universe": "Synthetic common-stock universe",
                "signal_formula": "Fixture momentum formula",
                "ranking_formula": "Fixture ranking formula",
                "tie_break_rule": "Symbol ascending",
                "signal_timing": "AFTER_SESSION_CLOSE",
                "direction": "LONG_ONLY",
                "model_usage": "MODEL_INDEPENDENT",
            },
            "evaluation": {
                "start": "2027-01-04",
                "end": "2027-07-30",
                "minimum_sessions": 60,
                "extended_sessions": 120,
                "window_policy": "Predeclared fixture windows",
            },
            "development_periods": {
                name: []
                for name in DEVELOPMENT_CATEGORIES
            },
            "data_contract": {
                name: "Synthetic fixture specification"
                for name in DATA_REQUIREMENTS
            },
            "execution": {
                "starting_capital": 7000,
                "max_positions": 5,
                "max_position_weight": 0.20,
                "max_total_exposure": 0.90,
                "minimum_cash_weight": 0.10,
                "minimum_price": 5,
                "minimum_average_dollar_volume": 1000000,
                "liquidity_lookback": 20,
                "entry_delay_sessions": 1,
                "holding_sessions": 5,
                "stop_pct": 5,
                "target_pct": 8,
                "commission_per_order": 1,
                "slippage_bps": 10,
                "cost_rationale": "Synthetic cost assumption",
                "allocation_rule": "Equal allocation subject to limits",
                "corporate_action_policy": "Apply fixture actions",
                "missing_execution_policy": "Reject missing entry",
                "max_trade_risk_weight": 0.02,
                "max_portfolio_risk_weight": 0.06,
                "max_sector_weight": 0.40,
                "leverage": False,
            },
            "benchmarks": {
                name: {
                    "method": "Synthetic comparison method",
                    "cost_policy": "Declared fixture costs",
                    "window_policy": "Matched fixture dates",
                }
                for name in (
                    "CASH",
                    "SPY",
                    "QQQ",
                    "LIQUIDITY_RANKING",
                    "RANDOM_SELECTION",
                )
            },
            "economic_thresholds": {
                "minimum_net_return": 0.01,
                "maximum_drawdown": 0.15,
                "minimum_profit_factor": 1.1,
                "minimum_trade_count": 30,
                "minimum_spy_excess_return": 0,
                "minimum_qqq_excess_return": 0,
                "maximum_profit_concentration": 0.40,
                "minimum_data_coverage": 0.95,
                "uncertainty_method": "Fixture uncertainty method",
                "decision_rule": "All fixture thresholds required",
            },
            "report_metrics": sorted(REQUIRED_REPORT_METRICS),
        }

        self.protocol["data_contract"][
            "execution_price_basis"
        ] = "AS_TRADED_UNADJUSTED"

        self.protocol["data_contract"][
            "signal_price_basis"
        ] = "POINT_IN_TIME_ADJUSTED_CLOSE"

        self.protocol["benchmarks"][
            "RANDOM_SELECTION"
        ]["seed"] = 42

    def validate(self):
        return validate_prospective_protocol(
            self.protocol,
            fixture_mode=True,
        )

    def rejected(self):
        with self.assertRaises(ValueError):
            self.validate()

    def test_01_valid_protocol(self):
        self.assertTrue(self.validate()["structurally_valid"])

    def test_02_fixture_scope(self):
        self.assertEqual(
            self.validate()["evidence_scope"],
            "SYNTHETIC_FIXTURE_ONLY",
        )

    def test_03_fixture_required(self):
        with self.assertRaises(ValueError):
            validate_prospective_protocol(self.protocol)

    def test_04_no_authorizations(self):
        result = self.validate()
        for name in AUTHORIZATION_FIELDS:
            self.assertIs(result[name], False)

    def test_05_all_gates_closed(self):
        self.assertEqual(
            self.validate()["authorization_gates"],
            {gate: False for gate in "ABCDEFG"},
        )

    def test_06_deterministic_fingerprint(self):
        self.assertEqual(
            self.validate()["protocol_fingerprint"],
            self.validate()["protocol_fingerprint"],
        )

    def test_07_mapping_order_independent(self):
        reordered = dict(reversed(list(self.protocol.items())))
        self.assertEqual(
            protocol_fingerprint(self.protocol),
            protocol_fingerprint(reordered),
        )

    def test_08_configuration_change_fingerprint(self):
        original = self.validate()["protocol_fingerprint"]
        self.protocol["execution"]["starting_capital"] = 8000
        self.assertNotEqual(
            original,
            self.validate()["protocol_fingerprint"],
        )

    def test_09_input_unchanged(self):
        original = copy.deepcopy(self.protocol)
        self.validate()
        self.assertEqual(original, self.protocol)

    def test_10_result_isolated(self):
        result = self.validate()
        result["canonical_protocol"]["execution"]["starting_capital"] = 1
        self.assertEqual(
            self.protocol["execution"]["starting_capital"],
            7000,
        )

    def test_11_missing_hypothesis(self):
        del self.protocol["hypothesis"]
        self.rejected()

    def test_12_blank_formula(self):
        self.protocol["strategy"]["signal_formula"] = ""
        self.rejected()

    def test_13_model_usage_rejected(self):
        self.protocol["strategy"]["model_usage"] = "CHAMPION"
        self.rejected()

    def test_14_invalid_signal_timing(self):
        self.protocol["strategy"]["signal_timing"] = "BEFORE_CLOSE"
        self.rejected()

    def test_15_reserved_october(self):
        self.protocol["evaluation"]["start"] = "2026-10-01"
        self.rejected()

    def test_16_preparation_boundary(self):
        self.protocol["prepared_at"] = "2027-01-04T00:00:00+00:00"
        self.rejected()

    def test_17_development_overlap(self):
        self.protocol["development_periods"][
            "strategy_development"
        ] = [{
            "start": "2026-12-01",
            "end": "2027-01-10",
        }]
        self.rejected()

    def test_18_inspected_outcome_overlap(self):
        self.protocol["development_periods"][
            "previously_inspected_outcomes"
        ] = [{
            "start": "2027-02-01",
            "end": "2027-02-10",
        }]
        self.rejected()

    def test_19_prior_development_allowed(self):
        self.protocol["development_periods"][
            "strategy_development"
        ] = [{
            "start": "2026-01-01",
            "end": "2026-09-30",
        }]
        self.assertTrue(self.validate()["structurally_valid"])

    def test_20_invalid_observation_duration(self):
        self.protocol["evaluation"]["extended_sessions"] = 30
        self.rejected()

    def test_21_missing_licensing(self):
        del self.protocol["data_contract"]["provider_licensing"]
        self.rejected()

    def test_22_invalid_execution_price_basis(self):
        self.protocol["data_contract"][
            "execution_price_basis"
        ] = "UNKNOWN"
        self.rejected()

    def test_23_invalid_signal_price_basis(self):
        self.protocol["data_contract"][
            "signal_price_basis"
        ] = "UNKNOWN"
        self.rejected()

    def test_24_same_session_entry_rejected(self):
        self.protocol["execution"]["entry_delay_sessions"] = 0
        self.rejected()

    def test_25_leverage_rejected(self):
        self.protocol["execution"]["leverage"] = True
        self.rejected()

    def test_26_invalid_capital(self):
        self.protocol["execution"]["starting_capital"] = 0
        self.rejected()

    def test_27_nonfinite_value(self):
        self.protocol["execution"]["starting_capital"] = float("nan")
        self.rejected()

    def test_28_boolean_numeric_rejected(self):
        self.protocol["execution"]["max_positions"] = True
        self.rejected()

    def test_29_cash_exposure_conflict(self):
        self.protocol["execution"]["minimum_cash_weight"] = 0.50
        self.rejected()

    def test_30_risk_budget_conflict(self):
        self.protocol["execution"]["max_trade_risk_weight"] = 0.20
        self.rejected()

    def test_31_negative_commission(self):
        self.protocol["execution"]["commission_per_order"] = -1
        self.rejected()

    def test_32_missing_benchmark(self):
        del self.protocol["benchmarks"]["QQQ"]
        self.rejected()

    def test_33_missing_random_seed(self):
        del self.protocol["benchmarks"]["RANDOM_SELECTION"]["seed"]
        self.rejected()

    def test_34_missing_economic_threshold(self):
        del self.protocol["economic_thresholds"]["maximum_drawdown"]
        self.rejected()

    def test_35_missing_report_metric(self):
        self.protocol["report_metrics"].remove("transaction_costs")
        self.rejected()

    def test_36_limitations_preserved(self):
        result = self.validate()

        self.assertFalse(result["configuration_frozen"])
        self.assertFalse(result["historical_data_certified"])
        self.assertFalse(result["economic_acceptance"])

        self.assertIn(
            "EXCHANGE_SESSION_COUNT_NOT_VERIFIED",
            result["limitations"],
        )

        self.assertIn(
            "FINGERPRINT_DOES_NOT_ESTABLISH_IMMUTABLE_STORAGE",
            result["limitations"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
