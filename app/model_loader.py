"""Checkpoint-bound scanner model loading.

Historical status reports are descriptive only.
They cannot select or authorize a different model.
"""

from io import BytesIO
from pathlib import Path

import pandas as pd
import joblib

from app.research_governance_workflow import (
    assess_governance,
    AUTHORIZATION_FIELDS,
)


MODEL_FOLDER = "data/models"

CHAMPION_STATUS_FILE = (
    "data/models/model_champion_status.csv"
)

OPTIMIZED_MODEL = (
    "data/models/optimized_trading_model.pkl"
)


def _project_root():
    return Path(__file__).resolve().parents[1]


def _verified_checkpoint():

    root = _project_root()

    try:
        registry = (
            root / MODEL_FOLDER / "model_metrics.csv"
        ).read_bytes()

        canonical = (
            root / MODEL_FOLDER / "champion_model.pkl"
        ).read_bytes()

        disposition = (
            root / "data/research/forward_validation/"
            "f1_f3_final_research_disposition.json"
        ).read_bytes()

    except OSError as exc:
        raise PermissionError(
            "MODEL_CHECKPOINT_UNAVAILABLE"
        ) from exc

    assessment = assess_governance(
        registry,
        canonical,
        disposition,
    )

    if (
        assessment.get("status")
        != "RESEARCH_GOVERNANCE_ASSESSED"
        or assessment.get("fixture_mode") is not False
        or assessment.get("champion_identity_verified") is not True
        or any(
            assessment.get(field) is not False
            for field in AUTHORIZATION_FIELDS
        )
    ):
        raise PermissionError(
            "MODEL_CHECKPOINT_VERIFICATION_FAILED"
        )

    model_id = assessment["registered_champion"]

    try:
        versioned = (
            root / MODEL_FOLDER / f"{model_id}.pkl"
        ).read_bytes()

    except OSError as exc:
        raise PermissionError(
            "VERSIONED_CHAMPION_UNAVAILABLE"
        ) from exc

    if versioned != canonical:
        raise PermissionError(
            "VERSIONED_CHAMPION_ARTIFACT_MISMATCH"
        )

    return model_id, versioned, registry


def get_best_model():
    """Load only the existing checkpoint-bound research model."""

    model_id, content, _ = _verified_checkpoint()

    print("Loading verified research champion:", model_id)

    # Deserialize the exact bytes that were verified,
    # not a second read from a mutable path.
    return joblib.load(BytesIO(content))


def get_best_model_info():

    model_id, _, registry = _verified_checkpoint()

    metrics = pd.read_csv(BytesIO(registry))

    matching = metrics[
        (metrics["Model"] == model_id)
        & (metrics["Status"] == "Champion")
    ]

    if len(matching) != 1:
        raise PermissionError(
            "CHAMPION_METADATA_AMBIGUOUS"
        )

    row = matching.iloc[0]

    return {
        "Model": model_id,
        "Accuracy": float(row.get("Accuracy", 0)),
        "F1": float(row.get("F1", 0)),
        "Win_Rate": row.get("Win_Rate", 0),
        "Average_Return": row.get("Average_Return", 0),
        "Completed_Trades": row.get("Completed_Trades", 0),
        "Status": row["Status"],
        "Date": row["Date"],
        "Performance_Evidence_Verified": False,
    }


def load_champion_status():
    """Read historical status without granting model authority."""

    path = _project_root() / CHAMPION_STATUS_FILE

    if not path.is_file():
        return None

    return pd.read_csv(path)
