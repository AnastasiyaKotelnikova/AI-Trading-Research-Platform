"""Read-only assessment of the accepted model governance checkpoint.

Historical registration records are preserved.

Repeated archived identities with distinct registration timestamps
are permitted. Conflicting non-archived identities are blocked.

Registry identity does not establish economic acceptance.

This module cannot train models, deserialize model artifacts,
publish recommendations, modify registry records or authorize
production execution.
"""

import csv
import io
import json

from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from pathlib import Path


EXPECTED_CHAMPION = "model_v33"

RETIRED_MODELS = frozenset({"model_v27"})

VALID_STATUSES = frozenset({
    "Archived",
    "Candidate",
    "Champion",
    "Rejected",
})

EXPECTED_DISPOSITION = (
    "RESEARCH_EXPERIMENT_CLOSED_ECONOMIC_ACCEPTANCE_NOT_GRANTED"
)

CHECKPOINT_HASHES = {
    "registry":
        "24b86d0478e25c9c0d739a8fb7417fd0389abe78739c8d50e954ce25a0c5a2d8",

    "champion":
        "85ce7c1d09b856cef35d014094e4be1af1354ed371d2d124fce52117f28250ce",

    "disposition":
        "90396a011209aacc806c53f0fd45df468c6eec27efba008f8306827e644e0848",
}

AUTHORIZATION_FIELDS = (
    "recommendation_authorized",
    "promotion_authorized",
    "training_authorized",
    "paper_trading_authorized",
    "live_trading_authorized",
    "production_pipeline_authorized",
    "economic_acceptance",
    "production_approval",
)


def assess_governance(
    registry_bytes,
    champion_bytes,
    disposition_bytes,
    recommendation=None,
    *,
    expected_hashes=None,
):
    """Assess immutable checkpoint inputs.

    Custom fingerprints are for isolated fixture evaluation.
    No assessment grants production authorization.
    """

    fixture_mode = expected_hashes is not None

    expected = (
        CHECKPOINT_HASHES
        if expected_hashes is None
        else expected_hashes
    )

    result = {
        "status": "BLOCKED",
        "registered_champion": None,
        "champion_identity_verified": False,
        "production_champion_revalidated": False,
        "registry_record_count": 0,
        "unique_model_count": 0,
        "archived_duplicate_identities": {},
        "research_experiment_closed": False,
        "historical_recommendation": None,
        "recommendation_status": "MISSING",
        "fixture_mode": fixture_mode,
        "fingerprints": {},
        "blockers": [],
    }

    result.update({
        field: False
        for field in AUTHORIZATION_FIELDS
    })

    def block(reason):
        result["blockers"].append(reason)
        return result

    inputs = {
        "registry": registry_bytes,
        "champion": champion_bytes,
        "disposition": disposition_bytes,
    }

    if (
        not isinstance(expected, dict)
        or set(expected) != set(inputs)
    ):
        return block("INVALID_FINGERPRINT_CONTRACT")

    for name, content in inputs.items():

        if not isinstance(content, bytes) or not content:
            return block(
                f"MISSING_OR_EMPTY_{name.upper()}"
            )

        actual = sha256(content).hexdigest()

        result["fingerprints"][name] = actual

        if actual != expected[name]:
            return block(
                f"{name.upper()}_FINGERPRINT_MISMATCH"
            )

    try:

        reader = csv.DictReader(
            io.StringIO(
                registry_bytes.decode("utf-8-sig")
            ),
            strict=True,
        )

        fields = reader.fieldnames or []

        if (
            not {"Date", "Model", "Status"}.issubset(fields)
            or len(fields) != len(set(fields))
        ):
            return block("INVALID_REGISTRY_SCHEMA")

        rows = list(reader)

    except (UnicodeError, csv.Error, TypeError):
        return block("INVALID_REGISTRY_CONTENT")

    if not rows:
        return block("EMPTY_REGISTRY")

    result["registry_record_count"] = len(rows)

    groups = defaultdict(list)

    registration_keys = set()

    for row in rows:

        if None in row or any(
            value is None
            for value in row.values()
        ):
            return block("INVALID_REGISTRY_ROW")

        model = row.get("Model")
        status = row.get("Status")
        timestamp = row.get("Date")

        if (
            not isinstance(model, str)
            or not model
            or model != model.strip()
            or not isinstance(status, str)
            or status not in VALID_STATUSES
            or not isinstance(timestamp, str)
            or not timestamp
            or timestamp != timestamp.strip()
        ):
            return block("INVALID_REGISTRY_ROW")

        try:
            parsed_timestamp = datetime.fromisoformat(
                timestamp
            )

        except ValueError:
            return block(
                "INVALID_REGISTRATION_TIMESTAMP"
            )

        key = (model, parsed_timestamp)

        if key in registration_keys:
            return block(
                "DUPLICATE_REGISTRATION_RECORD"
            )

        registration_keys.add(key)

        groups[model].append(row)

    result["unique_model_count"] = len(groups)

    champions = [
        row["Model"]
        for row in rows
        if row["Status"] == "Champion"
    ]

    if len(champions) != 1:
        return block(
            "AMBIGUOUS_CHAMPION_REGISTRATION"
        )

    for model, records in groups.items():

        if len(records) == 1:
            continue

        if not all(
            row["Status"] == "Archived"
            for row in records
        ):
            return block(
                "CONFLICTING_MODEL_REGISTRATION"
            )

        result[
            "archived_duplicate_identities"
        ][model] = len(records)

    champion = champions[0]

    result["registered_champion"] = champion

    if champion in RETIRED_MODELS:
        return block("RETIRED_CHAMPION")

    if champion != EXPECTED_CHAMPION:
        return block(
            "UNEXPECTED_CHAMPION_IDENTITY"
        )

    result["champion_identity_verified"] = True

    try:
        disposition = json.loads(
            disposition_bytes.decode("utf-8-sig")
        )

    except (UnicodeError, ValueError, TypeError):
        return block("INVALID_RESEARCH_DISPOSITION")

    if not isinstance(disposition, dict):
        return block("INVALID_RESEARCH_DISPOSITION")

    if disposition.get("status") != EXPECTED_DISPOSITION:
        return block("UNEXPECTED_RESEARCH_DISPOSITION")

    if disposition.get("research_only") is not True:
        return block("RESEARCH_ONLY_STATUS_NOT_CONFIRMED")

    if disposition.get(
        "research_experiment_closed"
    ) is not True:
        return block("RESEARCH_EXPERIMENT_NOT_CLOSED")

    if disposition.get(
        "research_model_promotion"
    ) != "REJECTED":
        return block("UNEXPECTED_PROMOTION_DISPOSITION")

    if disposition.get(
        "production_champion"
    ) != champion:
        return block("DISPOSITION_CHAMPION_MISMATCH")

    required_false = (
        "production_champion_revalidated",
        "production_champion_replacement",
        "production_dataset_replacement",
        "additional_model_fitting_authorized",
        "additional_experiment_optimization_authorized",
        "paper_trading_approved",
        "production_promotion",
        "live_trading",
        "professional_backtesting_production_acceptance",
        "october_reserved_evaluation",
    )

    for field in required_false:

        if disposition.get(field) is not False:
            return block(
                f"UNEXPECTED_DISPOSITION_FIELD:{field}"
            )

    if disposition.get(
        "october_holdout_preserved"
    ) is not True:
        return block("OCTOBER_HOLDOUT_NOT_PRESERVED")

    economic = disposition.get("economic_results")

    if (
        not isinstance(economic, dict)
        or economic.get("economic_acceptance") is not False
    ):
        return block(
            "UNEXPECTED_ECONOMIC_ACCEPTANCE"
        )

    result["research_experiment_closed"] = True

    if recommendation is not None:

        if not isinstance(recommendation, str):
            return block(
                "INVALID_RECOMMENDATION_CONTENT"
            )

        historical = recommendation.strip()

        result["historical_recommendation"] = (
            historical or None
        )

        if not historical:
            classification = "EMPTY"

        elif historical in RETIRED_MODELS:
            classification = "RETIRED"

        elif historical not in groups:
            classification = "UNKNOWN_MODEL"

        elif all(
            row["Status"] == "Archived"
            for row in groups[historical]
        ):
            classification = "ARCHIVED"

        elif all(
            row["Status"] == "Rejected"
            for row in groups[historical]
        ):
            classification = "REJECTED"

        else:
            classification = "HISTORICAL_UNVERIFIED"

        result["recommendation_status"] = classification

    result["status"] = (
        "FIXTURE_GOVERNANCE_ASSESSED"
        if fixture_mode
        else "RESEARCH_GOVERNANCE_ASSESSED"
    )

    return result


def assess_current_checkpoint(project_root):
    """Read the accepted checkpoint without modifying files."""

    root = Path(project_root)

    paths = {
        "registry":
            root / "data/models/model_metrics.csv",

        "champion":
            root / "data/models/champion_model.pkl",

        "disposition":
            root / "data/research/forward_validation/"
            "f1_f3_final_research_disposition.json",
    }

    inputs = {}

    for name, path in paths.items():

        try:
            inputs[name] = path.read_bytes()

        except OSError:
            inputs[name] = None

    recommendation_path = (
        root / "data/models/recommended_champion.txt"
    )

    recommendation = None

    if recommendation_path.is_file():

        try:
            recommendation = recommendation_path.read_text(
                encoding="utf-8-sig"
            )

        except (OSError, UnicodeError):
            recommendation = False

    return assess_governance(
        inputs["registry"],
        inputs["champion"],
        inputs["disposition"],
        recommendation,
    )
