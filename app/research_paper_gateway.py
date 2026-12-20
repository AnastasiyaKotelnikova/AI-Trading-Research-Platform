"""Fail-closed synthetic paper trading gateway.

This interface has no external broker implementation.
It delegates only explicitly permitted synthetic commands
to the accepted persistent journal.
"""

from copy import deepcopy

from app.research_paper_orders import (
    AUTHORIZATION_FIELDS,
    _fingerprint,
    _identifier,
)

from app.research_paper_persistence import (
    SyntheticPaperJournal,
)


MODE = "SYNTHETIC_FIXTURE"

OPERATIONS = frozenset({
    "submit_order",
    "execute",
    "cancel_order",
    "recover",
})

EXTERNAL_FIELDS = (
    "broker_connected",
    "external_orders_submitted",
    "production_data_accessed",
)

POLICY_FIELDS = frozenset(
    AUTHORIZATION_FIELDS
) | frozenset({
    "broker_connection_authorized",
    "external_execution_authorized",
    "production_authorized",
    "execution_authorized",
    "broker_credentials_authorized",
})

COMMAND_FIELDS = {
    "submit_order": frozenset({
        "order_id",
        "client_order_id",
        "symbol",
        "side",
        "quantity",
        "order_type",
        "event_id",
        "acceptance_event_id",
        "timestamp",
        "approved",
        "sector",
        "entry_ceiling",
        "stop",
        "limit_price",
        "marks",
    }),
    "execute": frozenset({
        "order_id",
        "observation_id",
        "symbol",
        "reference_price",
        "available_quantity",
        "timestamp",
        "attempt_id",
        "fill_id",
        "event_id",
        "marks",
    }),
    "cancel_order": frozenset({
        "order_id",
        "event_id",
        "timestamp",
        "marks",
    }),
}


def validate_policy(policy):

    if type(policy) is not dict:
        raise PermissionError(
            "Explicit closed authorization policy required"
        )

    if set(policy) != POLICY_FIELDS:
        raise PermissionError(
            "Authorization policy coverage mismatch"
        )

    for field in POLICY_FIELDS:

        if policy[field] is not False:
            raise PermissionError(
                "Authorization must remain closed: "
                + field
            )


def closed_policy():

    return {
        field: False
        for field in sorted(POLICY_FIELDS)
    }


def validate_recovery(report):

    if type(report) is not dict:
        raise ValueError("Invalid recovery report")

    payload = deepcopy(report)

    fingerprint = payload.pop(
        "report_fingerprint", None
    )

    if fingerprint != _fingerprint(payload):
        raise ValueError(
            "Recovery fingerprint mismatch"
        )

    if report.get("status") != (
        "SYNTHETIC_PAPER_RECOVERY_COMPLETE"
    ):
        raise ValueError(
            "Unexpected recovery status"
        )

    components = (
        report,
        report["snapshot"],
        report["snapshot"]["order_book"],
        report["snapshot"]["execution"],
        report["snapshot"]["ledger"],
        report["reconciliation"],
    )

    for component in components:

        if (
            component.get("research_only") is not True
            or component.get("fixture_mode") is not True
        ):
            raise PermissionError(
                "Synthetic boundary violation"
            )

        for field in AUTHORIZATION_FIELDS:

            if component.get(field) is not False:
                raise PermissionError(
                    "Nested authorization violation: "
                    + field
                )

        for field in EXTERNAL_FIELDS:

            if (
                field in component
                and component[field] is not False
            ):
                raise PermissionError(
                    "External activity violation: "
                    + field
                )

    if report["reconciliation"].get(
        "reconciled"
    ) is not True:

        raise ValueError(
            "Reconciled recovery required"
        )

    return fingerprint


class SyntheticPaperGateway:

    def __init__(
        self,
        *,
        journal,
        authorization_policy,
        fixture_mode=False,
    ):

        if fixture_mode is not True:
            raise PermissionError(
                "Synthetic fixture mode required"
            )

        validate_policy(authorization_policy)

        if type(journal) is not SyntheticPaperJournal:
            raise TypeError(
                "Accepted synthetic journal required"
            )

        self._journal = journal

        self._policy = deepcopy(
            authorization_policy
        )

        validate_recovery(
            self._journal.recover()
        )

    def dispatch(self, request, *, expected_head=None):

        validate_policy(self._policy)

        if type(request) is not dict:
            raise ValueError(
                "Request must be a dictionary"
            )

        if set(request) != {
            "request_id",
            "mode",
            "operation",
            "arguments",
        }:
            raise ValueError(
                "Request schema mismatch"
            )

        request_id = _identifier(
            request["request_id"],
            "request_id",
        )

        if request["mode"] != MODE:
            raise PermissionError(
                "Only synthetic fixture mode is permitted"
            )

        operation = request["operation"]

        if (
            type(operation) is not str
            or (operation not in OPERATIONS and operation != "halt_new_exposure")
        ):
            raise PermissionError(
                "Operation is not authorized"
            )

        arguments = request["arguments"]

        if type(arguments) is not dict:
            raise ValueError(
                "Arguments must be a dictionary"
            )

        arguments = deepcopy(arguments)

        if operation == "recover":

            if arguments:
                raise ValueError(
                    "Recovery accepts no arguments"
                )

            result = self._journal.recover()

            validate_recovery(result)
            if expected_head is not None and (
                type(expected_head) is not str or expected_head != result["journal_head"]
            ):
                raise ValueError("Unexpected recovery head")

        else:

            if not set(arguments).issubset(
                {"timestamp", "reason"} if operation == "halt_new_exposure"
                else COMMAND_FIELDS[operation]
            ):
                raise ValueError(
                    "Unsupported command arguments"
                )

            # Check recovered state before dispatch.
            validate_recovery(
                self._journal.recover()
            )

            result = self._journal.apply(
                command_id=request_id,
                command=operation,
                arguments=arguments,
                **({} if expected_head is None else {"expected_head": expected_head}),
            )

        response = {
            "status":
                "SYNTHETIC_GATEWAY_COMPLETE",
            "schema_version": "1.0",
            "request_id": request_id,
            "mode": MODE,
            "operation": operation,
            "result": deepcopy(result),
            "research_only": True,
            "fixture_mode": True,
            "broker_connected": False,
            "external_orders_submitted": False,
            "production_data_accessed": False,
            "authorization_policy":
                deepcopy(self._policy),
            "limitations": [
                "LOCAL_SYNTHETIC_INTERFACE_ONLY",
                "NO_EXTERNAL_BROKER_IMPLEMENTATION",
                "NO_CREDENTIAL_HANDLING",
                "NO_EXTERNAL_TRADING_AUTHORIZATION",
                "NO_PROCESS_LEVEL_SANDBOX",
                "NO_CALLER_AUTHENTICATION",
                "NO_ECONOMIC_CERTIFICATION",
            ],
        }

        response.update({
            field: False
            for field in AUTHORIZATION_FIELDS
        })

        response["report_fingerprint"] = (
            _fingerprint(response)
        )

        return response
