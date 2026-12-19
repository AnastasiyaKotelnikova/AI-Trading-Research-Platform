import unittest

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_data_provenance import (
    ArtifactFingerprint,
    DatasetProvenance,
    VERIFIED,
    PROVISIONAL,
    BLOCKED,
    file_sha256,
    assess_execution_inputs,
    require_verified_input_contract,
)


START = "2026-01-05"
END = "2026-01-12"
SYMBOLS = frozenset(["A", "B"])


class DataProvenanceAcceptance(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        self.price_file = self.root / "prices.csv"
        self.action_file = self.root / "actions.csv"

        self.price_evidence = (
            self.root / "price_evidence.txt"
        )

        self.action_evidence = (
            self.root / "action_evidence.txt"
        )

        self.price_file.write_text(
            "synthetic price fixture",
            encoding="utf-8",
        )

        self.action_file.write_text(
            "synthetic action fixture",
            encoding="utf-8",
        )

        self.price_evidence.write_text(
            "synthetic price attestation",
            encoding="utf-8",
        )

        self.action_evidence.write_text(
            "synthetic action attestation",
            encoding="utf-8",
        )

        self.prices = DatasetProvenance(
            artifact=self.fingerprint(self.price_file),
            source="SYNTHETIC_PRICE_PROVIDER",
            coverage_start=START,
            coverage_end=END,
            symbols=SYMBOLS,
            price_basis="AS_TRADED_UNADJUSTED",
            evidence=(
                self.fingerprint(self.price_evidence),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
            price_basis_verified=True,
        )

        self.actions = DatasetProvenance(
            artifact=self.fingerprint(self.action_file),
            source="SYNTHETIC_ACTION_PROVIDER",
            coverage_start=START,
            coverage_end=END,
            symbols=SYMBOLS,
            evidence=(
                self.fingerprint(self.action_evidence),
            ),
            point_in_time_verified=True,
            completeness_verified=True,
        )

    def fingerprint(self, path):
        return ArtifactFingerprint(
            str(path),
            file_sha256(path),
        )

    def assess(self, prices=None, **changes):
        values = {
            "prices": (
                self.prices if prices is None else prices
            ),
            "actions": self.actions,
            "required_symbols": SYMBOLS,
            "required_start": START,
            "required_end": END,
        }

        values.update(changes)

        return assess_execution_inputs(**values)

    def test_01_verified_contract(self):
        result = self.assess()

        self.assertEqual(result.status, VERIFIED)
        self.assertTrue(result.input_contract_accepted)
        self.assertEqual(len(result.checked_artifacts), 4)

    def test_02_never_production_approval(self):
        self.assertFalse(
            self.assess().production_approved
        )

    def test_03_modified_price_file_blocked(self):
        self.price_file.write_text(
            "modified",
            encoding="utf-8",
        )

        result = self.assess()

        self.assertEqual(result.status, BLOCKED)
        self.assertIn(
            "PRICES: FINGERPRINT_MISMATCH",
            result.blockers,
        )

    def test_04_modified_action_file_blocked(self):
        self.action_file.write_text(
            "modified",
            encoding="utf-8",
        )

        self.assertEqual(
            self.assess().status, BLOCKED
        )

    def test_05_modified_evidence_blocked(self):
        self.price_evidence.write_text(
            "modified",
            encoding="utf-8",
        )

        self.assertEqual(
            self.assess().status, BLOCKED
        )

    def test_06_missing_artifact_blocked(self):
        self.price_file.unlink()

        self.assertEqual(
            self.assess().status, BLOCKED
        )

    def test_07_missing_evidence_file_blocked(self):
        self.action_evidence.unlink()

        self.assertEqual(
            self.assess().status, BLOCKED
        )

    def test_08_no_evidence_provisional(self):
        result = self.assess(
            replace(self.prices, evidence=())
        )

        self.assertEqual(result.status, PROVISIONAL)

    def test_09_unknown_price_basis_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                price_basis="UNKNOWN",
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_10_split_adjusted_prices_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                price_basis="SPLIT_ADJUSTED",
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_11_total_return_prices_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                price_basis="TOTAL_RETURN_ADJUSTED",
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_12_unverified_price_basis_provisional(self):
        result = self.assess(
            replace(
                self.prices,
                price_basis_verified=False,
            )
        )

        self.assertEqual(result.status, PROVISIONAL)

    def test_13_missing_action_dataset_provisional(self):
        result = self.assess(actions=None)

        self.assertEqual(result.status, PROVISIONAL)

    def test_14_incomplete_price_dates_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                coverage_end="2026-01-09",
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_15_incomplete_action_dates_blocked(self):
        result = self.assess(
            actions=replace(
                self.actions,
                coverage_start="2026-01-06",
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_16_missing_price_symbol_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                symbols=frozenset(["A"]),
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_17_missing_action_symbol_blocked(self):
        result = self.assess(
            actions=replace(
                self.actions,
                symbols=frozenset(["A"]),
            )
        )

        self.assertEqual(result.status, BLOCKED)

    def test_18_point_in_time_unverified(self):
        result = self.assess(
            replace(
                self.prices,
                point_in_time_verified=False,
            )
        )

        self.assertEqual(result.status, PROVISIONAL)

    def test_19_completeness_unverified(self):
        result = self.assess(
            actions=replace(
                self.actions,
                completeness_verified=False,
            )
        )

        self.assertEqual(result.status, PROVISIONAL)

    def test_20_strict_contract_acceptance(self):
        result = self.assess()

        self.assertEqual(
            require_verified_input_contract(result),
            result,
        )

    def test_21_strict_contract_rejects_provisional(self):
        with self.assertRaises(ValueError):
            require_verified_input_contract(
                self.assess(actions=None)
            )

    def test_22_strict_contract_rejects_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                price_basis="UNKNOWN",
            )
        )

        with self.assertRaises(ValueError):
            require_verified_input_contract(result)

        self.assertFalse(
            result.exploratory_research_allowed
        )

    def test_23_invalid_hash_rejected(self):
        with self.assertRaises(ValueError):
            ArtifactFingerprint("prices.csv", "invalid")

    def test_24_invalid_coverage_rejected(self):
        with self.assertRaises(ValueError):
            replace(
                self.prices,
                coverage_start="2026-02-01",
            )

    def test_25_invalid_verification_flag(self):
        with self.assertRaises(TypeError):
            replace(
                self.prices,
                completeness_verified="True",
            )

    def test_26_self_referential_evidence_blocked(self):
        result = self.assess(
            replace(
                self.prices,
                evidence=(self.prices.artifact,),
            )
        )

        self.assertEqual(result.status, BLOCKED)

        self.assertIn(
            "PRICES: SELF_REFERENTIAL_EVIDENCE",
            result.blockers,
        )

    def test_27_required_holding_extension(self):
        result = self.assess(
            required_end="2026-01-13"
        )

        self.assertEqual(result.status, BLOCKED)

    def test_28_deterministic_assessment(self):
        self.assertEqual(
            self.assess(),
            self.assess(),
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
