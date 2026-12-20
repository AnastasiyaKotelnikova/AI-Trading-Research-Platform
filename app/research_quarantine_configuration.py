"""Runtime verification of the approved O7-A quarantine amendment."""

import json
from hashlib import sha256
from pathlib import Path

from app.research_prospective_protocol import protocol_fingerprint

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_AMENDMENT = (
    "34295f11ff7f6616048d67ac935bed54c"
    "4ba28e95d10dc012ab0d37fc70907aa"
)

EXPECTED_PARENT = (
    "86269fa742e4e6a5855ba30fdef7bcbc5"
    "a30e4c3cdba2e43b54bbd1e2bbde2c6"
)


def _unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate configuration field: " + key)
        result[key] = value
    return result


def verify_quarantine_configuration(
    *,
    expected_amendment_fingerprint,
    fixture_mode=False,
):
    if fixture_mode is not True:
        raise PermissionError("Offline fixture mode required")

    if expected_amendment_fingerprint != EXPECTED_AMENDMENT:
        raise ValueError("Unapproved amendment fingerprint")

    amendment_path = (
        ROOT / "docs/O7_A_QUARANTINE_CONFIGURATION_V1.json"
    )

    parent_path = (
        ROOT / "docs/O6_RESEARCH_CONFIGURATION_FREEZE.json"
    )

    amendment = json.loads(
        amendment_path.read_text(encoding="utf-8-sig"),
        object_pairs_hook=_unique_fields,
    )

    payload = dict(amendment)
    embedded = payload.pop("record_fingerprint", None)

    if (
        embedded != EXPECTED_AMENDMENT
        or protocol_fingerprint(payload) != EXPECTED_AMENDMENT
    ):
        raise ValueError("Amendment integrity mismatch")

    parent_bytes = parent_path.read_bytes()

    if (
        sha256(parent_bytes).hexdigest()
        != amendment["parent_file_sha256"]
    ):
        raise ValueError("Frozen parent file mismatch")

    parent = json.loads(
        parent_bytes.decode("utf-8-sig"),
        object_pairs_hook=_unique_fields,
    )

    parent_payload = dict(parent)
    parent_record = parent_payload.pop("record_fingerprint")

    if (
        protocol_fingerprint(parent_payload) != parent_record
        or parent_record != amendment["parent_record_fingerprint"]
        or parent["configuration_fingerprint"] != EXPECTED_PARENT
        or amendment["parent_configuration_fingerprint"] != EXPECTED_PARENT
    ):
        raise ValueError("Frozen parent configuration mismatch")

    if amendment["evaluation_calendar"] != parent["evaluation_calendar"]:
        raise ValueError("Evaluation calendar mismatch")

    for field in (
        "collection_authorized",
        "execution_authorized",
        "training_authorized",
        "promotion_authorized",
        "historical_backtesting_authorized",
        "paper_trading_authorized",
        "live_trading_authorized",
        "operational_authorization",
        "economic_acceptance",
        "observation_clock_started",
    ):
        if amendment.get(field) is not False:
            raise PermissionError("Unexpected authorization: " + field)

    return {
        "status": "O7_A_QUARANTINE_CONFIGURATION_VERIFIED",
        "amendment_fingerprint": EXPECTED_AMENDMENT,
        "parent_configuration_fingerprint": EXPECTED_PARENT,
        "amendment": amendment,
        "operational_authorization": False,
        "observation_clock_started": False,
    }
