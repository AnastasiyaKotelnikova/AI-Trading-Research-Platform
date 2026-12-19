"""Synthetic gateway authorization acceptance."""

from copy import deepcopy
from unittest.mock import patch

import unittest

from app.research_paper_gateway import (
    MODE,
    SyntheticPaperGateway,
    closed_policy,
)

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
)

from tests.test_research_paper_persistence import (
    PaperPersistenceAcceptance as PersistenceFixture,
)


class PaperGatewayAcceptance(unittest.TestCase):

    def setUp(self):

        self.fixture = PersistenceFixture()

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.fixture.setUp()

        self.journal = self.fixture.journal

        self.policy = closed_policy()

        self.gateway = self.create_gateway()

    def create_gateway(self, **changes):

        arguments = {
            "journal": self.journal,
            "authorization_policy": self.policy,
            "fixture_mode": True,
        }

        arguments.update(changes)

        return SyntheticPaperGateway(
            **arguments
        )

    def request(
        self,
        operation="recover",
        arguments=None,
        request_id="REQUEST1",
        **changes,
    ):

        result = {
            "request_id": request_id,
            "mode": MODE,
            "operation": operation,
            "arguments": (
                {} if arguments is None
                else arguments
            ),
        }

        result.update(changes)

        return result

    def dispatch(self, **changes):

        return self.gateway.dispatch(
            self.request(**changes)
        )

    def buy(self):

        return self.dispatch(
            operation="submit_order",
            arguments=self.fixture.buy_arguments(),
        )

    def execution_arguments(self):

        return {
            "order_id": "O1",
            "observation_id": "OBS1",
            "symbol": "FIXTURE",
            "reference_price": "100",
            "available_quantity": 10,
            "timestamp":
                "2027-01-04T14:32:00Z",
            "attempt_id": "ATT1",
            "fill_id": "FILL1",
            "event_id": "EXEC1",
        }

    def assert_blocked(self, request):

        before = self.journal.recover()

        with patch.object(
            self.journal,
            "apply",
            wraps=self.journal.apply,
        ) as apply:

            with self.assertRaises(
                (PermissionError, ValueError)
            ):

                self.gateway.dispatch(request)

            apply.assert_not_called()

        self.assertEqual(
            self.journal.recover(), before
        )

    def test_01_fixture_gate(self):

        with self.assertRaises(PermissionError):

            self.create_gateway(
                fixture_mode=False
            )

    def test_02_exact_fixture_boolean(self):

        with self.assertRaises(PermissionError):

            self.create_gateway(
                fixture_mode=1
            )

    def test_03_explicit_policy_required(self):

        with self.assertRaises(PermissionError):

            self.create_gateway(
                authorization_policy=None
            )

    def test_04_missing_policy_field(self):

        policy = closed_policy()
        policy.pop(next(iter(policy)))

        with self.assertRaises(PermissionError):

            self.create_gateway(
                authorization_policy=policy
            )

    def test_05_unknown_policy_field(self):

        policy = closed_policy()
        policy["unknown_authorization"] = False

        with self.assertRaises(PermissionError):

            self.create_gateway(
                authorization_policy=policy
            )

    def test_06_every_authorization_blocked(self):

        for field in self.policy:

            with self.subTest(field=field):

                policy = closed_policy()
                policy[field] = True

                with self.assertRaises(
                    PermissionError
                ):

                    self.create_gateway(
                        authorization_policy=policy
                    )

    def test_07_nonboolean_policy_rejected(self):

        policy = closed_policy()
        policy[next(iter(policy))] = 0

        with self.assertRaises(PermissionError):

            self.create_gateway(
                authorization_policy=policy
            )

    def test_08_foreign_backend_rejected(self):

        with self.assertRaises(TypeError):

            self.create_gateway(
                journal=object()
            )

    def test_09_recovery_allowed(self):

        result = self.dispatch()

        self.assertEqual(
            result["result"]["command_count"],
            0,
        )

    def test_10_buy_allowed(self):

        result = self.buy()

        self.assertEqual(
            result["result"]["status"],
            "COMMITTED",
        )

        self.assertEqual(
            self.journal.recover()[
                "snapshot"
            ]["reserved_cash"],
            "1001.1",
        )

    def test_11_execution_allowed(self):

        self.buy()

        result = self.dispatch(
            operation="execute",
            arguments=self.execution_arguments(),
            request_id="REQUEST2",
        )

        self.assertEqual(
            result["result"]["status"],
            "COMMITTED",
        )

        self.assertEqual(
            self.journal.recover()[
                "reconciliation"
            ]["holdings"],
            {"FIXTURE": 10},
        )

    def test_12_cancel_allowed(self):

        self.buy()

        self.dispatch(
            operation="cancel_order",
            request_id="REQUEST2",
            arguments={
                "order_id": "O1",
                "event_id": "CANCEL1",
                "timestamp":
                    "2027-01-04T14:33:00Z",
            },
        )

        self.assertEqual(
            self.journal.recover()[
                "snapshot"
            ]["reserved_cash"],
            "0",
        )

    def test_13_live_mode_blocked(self):

        self.assert_blocked(
            self.request(mode="LIVE")
        )

    def test_14_external_paper_mode_blocked(self):

        self.assert_blocked(
            self.request(mode="PAPER")
        )

    def test_15_production_mode_blocked(self):

        self.assert_blocked(
            self.request(mode="PRODUCTION")
        )

    def test_16_unknown_mode_blocked(self):

        self.assert_blocked(
            self.request(mode="UNKNOWN")
        )

    def test_17_broker_connection_blocked(self):

        self.assert_blocked(
            self.request(
                operation="connect_broker"
            )
        )

    def test_18_external_order_blocked(self):

        self.assert_blocked(
            self.request(
                operation="submit_external_order"
            )
        )

    def test_19_model_operations_blocked(self):

        for operation in (
            "train_model",
            "retrain_model",
            "promote_champion",
            "rollback_model",
        ):

            with self.subTest(
                operation=operation
            ):

                self.assert_blocked(
                    self.request(
                        operation=operation
                    )
                )

    def test_20_unknown_operation_blocked(self):

        self.assert_blocked(
            self.request(
                operation="__getattribute__"
            )
        )

    def test_21_request_schema_enforced(self):

        request = self.request()
        request["broker"] = "EXTERNAL"

        self.assert_blocked(request)

        request = self.request()
        request.pop("mode")

        self.assert_blocked(request)

    def test_22_credentials_argument_blocked(self):

        arguments = self.fixture.buy_arguments()

        arguments["api_key"] = "SYNTHETIC_TEST"

        self.assert_blocked(
            self.request(
                operation="submit_order",
                arguments=arguments,
            )
        )

    def test_23_authorization_override_blocked(self):

        arguments = self.fixture.buy_arguments()

        arguments[
            "live_trading_authorized"
        ] = True

        self.assert_blocked(
            self.request(
                operation="submit_order",
                arguments=arguments,
            )
        )

    def test_24_recovery_arguments_blocked(self):

        self.assert_blocked(
            self.request(
                arguments={"broker": "EXTERNAL"}
            )
        )

    def test_25_capital_rejection_preserved(self):

        before = self.journal.recover()

        with self.assertRaises(ValueError):

            self.dispatch(
                operation="submit_order",
                arguments=self.fixture.buy_arguments(
                    quantity=10000
                ),
            )

        self.assertEqual(
            self.journal.recover(), before
        )

    def test_26_duplicate_request_idempotent(self):

        self.buy()

        before = self.journal.recover()

        result = self.buy()

        self.assertEqual(
            result["result"]["status"],
            "ALREADY_COMMITTED",
        )

        self.assertEqual(
            self.journal.recover(), before
        )

    def test_27_policy_input_isolated(self):

        field = next(iter(self.policy))

        self.policy[field] = True

        result = self.dispatch()

        self.assertIs(
            result["authorization_policy"][field],
            False,
        )

    def test_28_recovery_authorization_violation(self):

        report = self.journal.recover()

        report[AUTHORIZATION_FIELDS[0]] = True

        report.pop("report_fingerprint")

        report["report_fingerprint"] = (
            _fingerprint(report)
        )

        with patch.object(
            self.journal,
            "recover",
            return_value=report,
        ):

            with patch.object(
                self.journal,
                "apply",
            ) as apply:

                with self.assertRaises(
                    PermissionError
                ):

                    self.buy()

                apply.assert_not_called()

    def test_29_recovery_fingerprint_violation(self):

        report = self.journal.recover()

        report["command_count"] = 999

        with patch.object(
            self.journal,
            "recover",
            return_value=report,
        ):

            with self.assertRaises(ValueError):

                self.dispatch()

    def test_30_request_unchanged(self):

        request = self.request(
            operation="submit_order",
            arguments=self.fixture.buy_arguments(),
        )

        before = deepcopy(request)

        self.gateway.dispatch(request)

        self.assertEqual(request, before)

    def test_31_response_fingerprint(self):

        result = self.dispatch()

        fingerprint = result.pop(
            "report_fingerprint"
        )

        self.assertEqual(
            fingerprint, _fingerprint(result)
        )

    def test_32_all_authorizations_closed(self):

        result = self.buy()

        for field in AUTHORIZATION_FIELDS:

            self.assertIs(
                result[field], False
            )

        for field in (
            "broker_connected",
            "external_orders_submitted",
            "production_data_accessed",
        ):

            self.assertIs(
                result[field], False
            )

        for value in result[
            "authorization_policy"
        ].values():

            self.assertIs(value, False)


if __name__ == "__main__":
    unittest.main()
