"""Research-only market data provenance contract.

Validates declared metadata, evidence references, file
fingerprints and execution compatibility.

Does not independently certify external data accuracy,
point-in-time availability or corporate action completeness.
"""

from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from pathlib import Path
import re


VERIFIED = "VERIFIED_INPUT_CONTRACT"
PROVISIONAL = "PROVISIONAL_RESEARCH_ONLY"
BLOCKED = "BLOCKED"

PRICE_BASES = {
    "AS_TRADED_UNADJUSTED",
    "SPLIT_ADJUSTED",
    "TOTAL_RETURN_ADJUSTED",
    "UNKNOWN",
}


def canonical_date(value):
    if not isinstance(value, str):
        raise ValueError("Expected ISO date string")

    parsed = date.fromisoformat(value)

    if parsed.isoformat() != value:
        raise ValueError("Noncanonical date")

    return parsed


def validate_text(value):
    if (
        not isinstance(value, str)
        or not value.strip()
        or value.strip() != value
    ):
        raise ValueError("Invalid metadata text")


def validate_hash(value):
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[0-9a-f]{64}", value) is None
    ):
        raise ValueError("Invalid SHA256 fingerprint")


def file_sha256(path):
    hasher = sha256()

    with Path(path).open("rb") as stream:
        for chunk in iter(
            lambda: stream.read(1024 * 1024),
            b"",
        ):
            hasher.update(chunk)

    return hasher.hexdigest()


@dataclass(frozen=True)
class ArtifactFingerprint:
    path: str
    sha256: str

    def __post_init__(self):
        validate_text(self.path)
        validate_hash(self.sha256)


@dataclass(frozen=True)
class DatasetProvenance:
    artifact: ArtifactFingerprint
    source: str
    coverage_start: str
    coverage_end: str
    symbols: frozenset
    price_basis: str = "UNKNOWN"
    evidence: tuple = ()
    point_in_time_verified: bool = False
    completeness_verified: bool = False
    price_basis_verified: bool = False

    def __post_init__(self):
        if not isinstance(
            self.artifact, ArtifactFingerprint
        ):
            raise TypeError("Expected artifact fingerprint")

        validate_text(self.source)

        start = canonical_date(self.coverage_start)
        end = canonical_date(self.coverage_end)

        if start > end:
            raise ValueError("Invalid coverage interval")

        if (
            not isinstance(self.symbols, frozenset)
            or not self.symbols
        ):
            raise ValueError("Expected nonempty symbol set")

        for symbol in self.symbols:
            validate_text(symbol)

        if self.price_basis not in PRICE_BASES:
            raise ValueError("Unsupported price basis")

        if not isinstance(self.evidence, tuple):
            raise TypeError("Expected evidence tuple")

        for item in self.evidence:
            if not isinstance(
                item, ArtifactFingerprint
            ):
                raise TypeError("Invalid evidence fingerprint")

        for flag in (
            self.point_in_time_verified,
            self.completeness_verified,
            self.price_basis_verified,
        ):
            if type(flag) is not bool:
                raise TypeError("Expected Boolean verification flag")


@dataclass(frozen=True)
class ProvenanceAssessment:
    status: str
    blockers: tuple
    limitations: tuple
    checked_artifacts: tuple

    @property
    def input_contract_accepted(self):
        return self.status == VERIFIED

    @property
    def exploratory_research_allowed(self):
        return self.status != BLOCKED

    @property
    def production_approved(self):
        return False


def assess_execution_inputs(
    prices,
    actions,
    required_symbols,
    required_start,
    required_end,
):
    """Check evidence and compatibility without running trades.

    A verified contract means supplied attestations and
    fingerprints satisfy this interface. It is not an
    independent certification of historical market data.
    """

    if not isinstance(prices, DatasetProvenance):
        raise TypeError("Expected price provenance")

    if (
        actions is not None
        and not isinstance(actions, DatasetProvenance)
    ):
        raise TypeError("Expected action provenance")

    if isinstance(required_symbols, str):
        raise TypeError("Expected collection of symbols")

    required_symbols = frozenset(required_symbols)

    if not required_symbols:
        raise ValueError("Required symbols cannot be empty")

    for symbol in required_symbols:
        validate_text(symbol)

    start = canonical_date(required_start)
    end = canonical_date(required_end)

    if start > end:
        raise ValueError("Invalid required coverage")

    blockers = []
    limitations = []
    checked = []

    def check_artifact(artifact, label):
        path = Path(artifact.path)

        if not path.is_file():
            blockers.append(
                f"{label}: ARTIFACT_MISSING"
            )
            return

        try:
            actual = file_sha256(path)
        except OSError:
            blockers.append(
                f"{label}: ARTIFACT_UNREADABLE"
            )
            return

        if actual != artifact.sha256:
            blockers.append(
                f"{label}: FINGERPRINT_MISMATCH"
            )
            return

        checked.append(
            (label, artifact.path, actual)
        )

    def check_dataset(dataset, label):
        check_artifact(dataset.artifact, label)

        if (
            canonical_date(dataset.coverage_start) > start
            or canonical_date(dataset.coverage_end) < end
        ):
            blockers.append(
                f"{label}: INSUFFICIENT_DATE_COVERAGE"
            )

        missing = required_symbols - dataset.symbols

        if missing:
            blockers.append(
                f"{label}: INSUFFICIENT_SYMBOL_COVERAGE"
            )

        if not dataset.evidence:
            limitations.append(
                f"{label}: VERIFICATION_EVIDENCE_MISSING"
            )

        dataset_path = Path(
            dataset.artifact.path
        ).resolve()

        for index, item in enumerate(dataset.evidence):
            if Path(item.path).resolve() == dataset_path:
                blockers.append(
                    f"{label}: SELF_REFERENTIAL_EVIDENCE"
                )

            check_artifact(
                item,
                f"{label}_EVIDENCE_{index + 1}",
            )

        if not dataset.point_in_time_verified:
            limitations.append(
                f"{label}: POINT_IN_TIME_UNVERIFIED"
            )

        if not dataset.completeness_verified:
            limitations.append(
                f"{label}: COMPLETENESS_UNVERIFIED"
            )

    check_dataset(prices, "PRICES")

    if prices.price_basis == "UNKNOWN":
        blockers.append("PRICE_BASIS_UNKNOWN")

    elif prices.price_basis != "AS_TRADED_UNADJUSTED":
        blockers.append("INCOMPATIBLE_EXECUTION_PRICE_BASIS")

    if not prices.price_basis_verified:
        limitations.append("PRICE_BASIS_UNVERIFIED")

    if actions is None:
        limitations.append(
            "CORPORATE_ACTION_COVERAGE_UNVERIFIED"
        )

    else:
        check_dataset(actions, "ACTIONS")

    if blockers:
        status = BLOCKED

    elif limitations:
        status = PROVISIONAL

    else:
        status = VERIFIED

    return ProvenanceAssessment(
        status=status,
        blockers=tuple(blockers),
        limitations=tuple(limitations),
        checked_artifacts=tuple(checked),
    )


def require_verified_input_contract(assessment):
    """Prevent provisional inputs entering strict evaluation."""

    if not isinstance(
        assessment, ProvenanceAssessment
    ):
        raise TypeError("Expected provenance assessment")

    if not assessment.input_contract_accepted:
        raise ValueError(
            "Strict execution input contract not satisfied: "
            + assessment.status
        )

    return assessment
