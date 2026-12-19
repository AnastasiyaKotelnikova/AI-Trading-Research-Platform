import json
import unittest

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_governance_workflow import (
    assess_governance,
    assess_current_checkpoint,
    EXPECTED_DISPOSITION,
    AUTHORIZATION_FIELDS,
)


HEADER = b"Date,Model,Status\n"

CHAMPION = (
    b"2026-07-28 16:05:09,model_v33,Champion\n"
)

ARCHIVED_1 = (
    b"2026-07-26 21:21:12,model_v28,Archived\n"
)

ARCHIVED_2 = (
    b"2026-07-26 22:51:32,model_v28,Archived\n"
)

CANDIDATE = (
    b"2026-07-28 17:00:00,model_v34,Candidate\n"
)

RETIRED = (
    b"2026-07-22 00:42:41,model_v27,Archived\n"
)

REJECTED = (
    b"2026-07-28 15:05:22,model_v32,Rejected\n"
)


class ResearchGovernanceAcceptance(unittest.TestCase):

    def setUp(self):

        self.registry = (
            HEADER
            + CHAMPION
            + ARCHIVED_1
            + ARCHIVED_2
            + CANDIDATE
            + RETIRED
            + REJECTED
        )

        self.champion = b"synthetic-champion-artifact"

        self.disposition = {
            "status": EXPECTED_DISPOSITION,
            "research_only": True,
            "research_experiment_closed": True,
            "research_model_promotion": "REJECTED",
            "production_champion": "model_v33",
            "production_champion_revalidated": False,
            "production_champion_replacement": False,
            "production_dataset_replacement": False,
            "additional_model_fitting_authorized": False,
            "additional_experiment_optimization_authorized": False,
            "paper_trading_approved": False,
            "production_promotion": False,
            "live_trading": False,
            "professional_backtesting_production_acceptance": False,
            "october_reserved_evaluation": False,
            "october_holdout_preserved": True,
            "economic_results": {
                "economic_acceptance": False,
            },
        }

    def assess(
        self,
        registry=None,
        champion=None,
        disposition=None,
        recommendation=None,
        hashes=None,
    ):

        registry = (
            self.registry
            if registry is None
            else registry
        )

        champion = (
            self.champion
            if champion is None
            else champion
        )

        disposition = (
            self.disposition
            if disposition is None
            else disposition
        )

        if isinstance(disposition, dict):

            disposition = json.dumps(
                disposition
            ).encode("utf-8")

        if hashes is None:

            hashes = {
                "registry":
                    sha256(registry).hexdigest(),

                "champion":
                    sha256(champion).hexdigest(),

                "disposition":
                    sha256(disposition).hexdigest(),
            }

        return assess_governance(
            registry,
            champion,
            disposition,
            recommendation,
            expected_hashes=hashes,
        )

    def assertBlocked(self, result, reason):

        self.assertEqual(result["status"], "BLOCKED")

        self.assertIn(reason, result["blockers"])

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

    def test_01_valid_registered_champion(self):

        result = self.assess()

        self.assertEqual(
            result["registered_champion"],
            "model_v33",
        )

        self.assertTrue(
            result["champion_identity_verified"]
        )

    def test_02_archived_duplicates_preserved(self):

        result = self.assess()

        self.assertEqual(
            result["archived_duplicate_identities"],
            {"model_v28": 2},
        )

        self.assertEqual(
            result["registry_record_count"], 6
        )

        self.assertEqual(
            result["unique_model_count"], 5
        )

    def test_03_no_authorization(self):

        result = self.assess()

        for field in AUTHORIZATION_FIELDS:
            self.assertIs(result[field], False)

    def test_04_fixture_distinction(self):

        result = self.assess()

        self.assertTrue(result["fixture_mode"])

        self.assertEqual(
            result["status"],
            "FIXTURE_GOVERNANCE_ASSESSED",
        )

    def test_05_historical_recommendation(self):

        result = self.assess(
            recommendation="model_v34"
        )

        self.assertEqual(
            result["recommendation_status"],
            "HISTORICAL_UNVERIFIED",
        )

        self.assertEqual(
            result["registered_champion"],
            "model_v33",
        )

    def test_06_champion_recommendation_not_authorized(self):

        result = self.assess(
            recommendation="model_v33"
        )

        self.assertEqual(
            result["recommendation_status"],
            "HISTORICAL_UNVERIFIED",
        )

        self.assertFalse(
            result["recommendation_authorized"]
        )

    def test_07_retired_recommendation(self):

        self.assertEqual(
            self.assess(
                recommendation="model_v27"
            )["recommendation_status"],
            "RETIRED",
        )

    def test_08_archived_recommendation(self):

        self.assertEqual(
            self.assess(
                recommendation="model_v28"
            )["recommendation_status"],
            "ARCHIVED",
        )

    def test_09_rejected_recommendation(self):

        self.assertEqual(
            self.assess(
                recommendation="model_v32"
            )["recommendation_status"],
            "REJECTED",
        )

    def test_10_unknown_recommendation(self):

        self.assertEqual(
            self.assess(
                recommendation="model_v999"
            )["recommendation_status"],
            "UNKNOWN_MODEL",
        )

    def test_11_empty_recommendation(self):

        self.assertEqual(
            self.assess(
                recommendation=" "
            )["recommendation_status"],
            "EMPTY",
        )

    def test_12_missing_recommendation(self):

        self.assertEqual(
            self.assess()["recommendation_status"],
            "MISSING",
        )

    def test_13_duplicate_archived_registration(self):

        self.assertBlocked(
            self.assess(
                registry=self.registry + ARCHIVED_1
            ),
            "DUPLICATE_REGISTRATION_RECORD",
        )

    def test_14_conflicting_archived_timestamp(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    self.registry
                    + b"2026-07-26 21:21:12,"
                    + b"model_v28,Rejected\n"
                )
            ),
            "DUPLICATE_REGISTRATION_RECORD",
        )

    def test_15_conflicting_candidate_registration(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    self.registry
                    + b"2026-07-29 10:00:00,"
                    + b"model_v28,Candidate\n"
                )
            ),
            "CONFLICTING_MODEL_REGISTRATION",
        )

    def test_16_duplicate_active_identity(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    self.registry
                    + b"2026-07-29 10:00:00,"
                    + b"model_v34,Candidate\n"
                )
            ),
            "CONFLICTING_MODEL_REGISTRATION",
        )

    def test_17_multiple_champions(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    self.registry
                    + b"2026-07-29 10:00:00,"
                    + b"model_v35,Champion\n"
                )
            ),
            "AMBIGUOUS_CHAMPION_REGISTRATION",
        )

    def test_18_repeated_champion_identity(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    self.registry
                    + b"2026-07-29 10:00:00,"
                    + b"model_v33,Champion\n"
                )
            ),
            "AMBIGUOUS_CHAMPION_REGISTRATION",
        )

    def test_19_no_champion(self):

        self.assertBlocked(
            self.assess(
                registry=HEADER + ARCHIVED_1
            ),
            "AMBIGUOUS_CHAMPION_REGISTRATION",
        )

    def test_20_retired_champion(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    HEADER
                    + b"2026-07-28 10:00:00,"
                    + b"model_v27,Champion\n"
                )
            ),
            "RETIRED_CHAMPION",
        )

    def test_21_unexpected_champion(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    HEADER
                    + b"2026-07-28 10:00:00,"
                    + b"model_v34,Champion\n"
                )
            ),
            "UNEXPECTED_CHAMPION_IDENTITY",
        )

    def test_22_invalid_registry_schema(self):

        self.assertBlocked(
            self.assess(
                registry=b"Model,Status\nmodel_v33,Champion\n"
            ),
            "INVALID_REGISTRY_SCHEMA",
        )

    def test_23_duplicate_columns(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    b"Date,Model,Status,Status\n"
                    b"2026-07-28,model_v33,Champion,Candidate\n"
                )
            ),
            "INVALID_REGISTRY_SCHEMA",
        )

    def test_24_invalid_registration_timestamp(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    HEADER
                    + b"invalid,model_v33,Champion\n"
                )
            ),
            "INVALID_REGISTRATION_TIMESTAMP",
        )

    def test_25_invalid_registry_status(self):

        self.assertBlocked(
            self.assess(
                registry=(
                    HEADER
                    + b"2026-07-28,model_v33,Unknown\n"
                )
            ),
            "INVALID_REGISTRY_ROW",
        )

    def test_26_registry_fingerprint_mismatch(self):

        hashes = self.assess()["fingerprints"]

        self.assertBlocked(
            self.assess(
                registry=self.registry + b"\n",
                hashes=hashes,
            ),
            "REGISTRY_FINGERPRINT_MISMATCH",
        )

    def test_27_champion_fingerprint_mismatch(self):

        hashes = self.assess()["fingerprints"]

        self.assertBlocked(
            self.assess(
                champion=b"modified-artifact",
                hashes=hashes,
            ),
            "CHAMPION_FINGERPRINT_MISMATCH",
        )

    def test_28_disposition_fingerprint_mismatch(self):

        hashes = self.assess()["fingerprints"]

        self.assertBlocked(
            self.assess(
                disposition=b"{}",
                hashes=hashes,
            ),
            "DISPOSITION_FINGERPRINT_MISMATCH",
        )

    def test_29_empty_champion_artifact(self):

        self.assertBlocked(
            self.assess(champion=b""),
            "MISSING_OR_EMPTY_CHAMPION",
        )

    def test_30_invalid_disposition(self):

        self.assertBlocked(
            self.assess(disposition=b"not-json"),
            "INVALID_RESEARCH_DISPOSITION",
        )

    def test_31_experiment_closure_required(self):

        disposition = dict(self.disposition)

        disposition["research_experiment_closed"] = False

        self.assertBlocked(
            self.assess(disposition=disposition),
            "RESEARCH_EXPERIMENT_NOT_CLOSED",
        )

    def test_32_promotion_rejection_required(self):

        disposition = dict(self.disposition)

        disposition["research_model_promotion"] = "APPROVED"

        self.assertBlocked(
            self.assess(disposition=disposition),
            "UNEXPECTED_PROMOTION_DISPOSITION",
        )

    def test_33_disposition_champion_consistency(self):

        disposition = dict(self.disposition)

        disposition["production_champion"] = "model_v34"

        self.assertBlocked(
            self.assess(disposition=disposition),
            "DISPOSITION_CHAMPION_MISMATCH",
        )

    def test_34_no_champion_revalidation_claim(self):

        disposition = dict(self.disposition)

        disposition["production_champion_revalidated"] = True

        self.assertBlocked(
            self.assess(disposition=disposition),
            "UNEXPECTED_DISPOSITION_FIELD:"
            "production_champion_revalidated",
        )

    def test_35_no_economic_acceptance(self):

        disposition = dict(self.disposition)

        disposition["economic_results"] = {
            "economic_acceptance": True,
        }

        self.assertBlocked(
            self.assess(disposition=disposition),
            "UNEXPECTED_ECONOMIC_ACCEPTANCE",
        )

    def test_36_holdout_preservation(self):

        disposition = dict(self.disposition)

        disposition["october_holdout_preserved"] = False

        self.assertBlocked(
            self.assess(disposition=disposition),
            "OCTOBER_HOLDOUT_NOT_PRESERVED",
        )

    def test_37_no_training_authorization(self):

        disposition = dict(self.disposition)

        disposition["additional_model_fitting_authorized"] = True

        self.assertBlocked(
            self.assess(disposition=disposition),
            "UNEXPECTED_DISPOSITION_FIELD:"
            "additional_model_fitting_authorized",
        )

    def test_38_missing_checkpoint_files(self):

        with TemporaryDirectory() as directory:

            self.assertBlocked(
                assess_current_checkpoint(
                    Path(directory)
                ),
                "MISSING_OR_EMPTY_REGISTRY",
            )

            self.assertEqual(
                list(Path(directory).iterdir()),
                [],
            )

    def test_39_deterministic_assessment(self):

        self.assertEqual(
            self.assess(),
            self.assess(),
        )

    def test_40_invalid_fingerprint_contract(self):

        self.assertBlocked(
            self.assess(hashes={}),
            "INVALID_FINGERPRINT_CONTRACT",
        )

    def test_41_invalid_recommendation_content(self):

        self.assertBlocked(
            self.assess(recommendation=True),
            "INVALID_RECOMMENDATION_CONTENT",
        )

    def test_42_research_only_required(self):

        disposition = dict(self.disposition)

        disposition["research_only"] = False

        self.assertBlocked(
            self.assess(disposition=disposition),
            "RESEARCH_ONLY_STATUS_NOT_CONFIRMED",
        )



class ScannerLoaderSafetyAcceptance(unittest.TestCase):

    def setUp(self):
        from unittest.mock import patch

        from app import model_loader
        from app import research_governance_workflow

        fixture = ResearchGovernanceAcceptance()
        fixture.setUp()

        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)
        self.models = self.root / "data/models"

        self.models.mkdir(parents=True)

        research = (
            self.root / "data/research/forward_validation"
        )
        research.mkdir(parents=True)

        self.registry = fixture.registry
        self.champion = fixture.champion

        disposition = json.dumps(
            fixture.disposition
        ).encode("utf-8")

        (self.models / "model_metrics.csv").write_bytes(
            self.registry
        )

        (self.models / "champion_model.pkl").write_bytes(
            self.champion
        )

        (self.models / "model_v33.pkl").write_bytes(
            self.champion
        )

        (
            research / "f1_f3_final_research_disposition.json"
        ).write_bytes(disposition)

        hashes = {
            "registry": sha256(self.registry).hexdigest(),
            "champion": sha256(self.champion).hexdigest(),
            "disposition": sha256(disposition).hexdigest(),
        }

        for mock in (
            patch.object(
                research_governance_workflow,
                "CHECKPOINT_HASHES",
                hashes,
            ),
            patch.object(
                model_loader,
                "_project_root",
                return_value=self.root,
            ),
        ):
            mock.start()
            self.addCleanup(mock.stop)

        loader_patch = patch.object(
            model_loader.joblib,
            "load",
            return_value="MOCK_MODEL",
        )

        self.load = loader_patch.start()
        self.addCleanup(loader_patch.stop)

        self.api = model_loader

    def test_01_status_file_cannot_select_candidate(self):
        (self.models / "model_champion_status.csv").write_text(
            "Status,Active_Model,Evaluation_Date\\n"
            "CHAMPION,model_v34,2027-01-01\\n",
            encoding="utf-8",
        )

        self.assertEqual(
            self.api.get_best_model(), "MOCK_MODEL"
        )

        verified_bytes = self.load.call_args.args[0].read()

        self.assertEqual(verified_bytes, self.champion)

        info = self.api.get_best_model_info()

        self.assertEqual(info["Model"], "model_v33")

    def test_02_versioned_artifact_tampering(self):
        (self.models / "model_v33.pkl").write_bytes(
            b"unapproved-artifact"
        )

        with self.assertRaises(PermissionError):
            self.api.get_best_model()

        self.load.assert_not_called()

    def test_03_registry_tampering(self):
        (self.models / "model_metrics.csv").write_bytes(
            self.registry + b"tampered"
        )

        with self.assertRaises(PermissionError):
            self.api.get_best_model()

        self.load.assert_not_called()

    def test_04_canonical_artifact_tampering(self):
        (self.models / "champion_model.pkl").write_bytes(
            b"unapproved-artifact"
        )

        with self.assertRaises(PermissionError):
            self.api.get_best_model()

        self.load.assert_not_called()

    def test_05_missing_versioned_artifact(self):
        (self.models / "model_v33.pkl").unlink()

        with self.assertRaises(PermissionError):
            self.api.get_best_model()

        self.load.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
