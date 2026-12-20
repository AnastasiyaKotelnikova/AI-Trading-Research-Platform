"""New O7-E cross-source comparisons only."""
import unittest

from app.research_economic_evidence import BASE, FIDELITY, _match_inventory, _route


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.days = ["2027-01-04", "2027-01-05", "2027-01-06"]
        self.captured = self.days[:2]
        self.missing = {self.days[-1]: "OUTAGE"}
        self.manifest = dict(replay_fingerprint="a" * 64, execution_sessions=self.days,
                             captured_sessions=self.captured, missing_sessions=self.missing)

    def match(self, **changes):
        _match_inventory({**self.manifest, **changes}, "a" * 64, self.days,
                         tuple(self.captured), self.missing)

    def test_exact_inventory(self):
        self.match()

    def test_foreign_replay(self):
        with self.assertRaisesRegex(ValueError, "replay_fingerprint"):
            self.match(replay_fingerprint="b" * 64)

    def test_same_count_different_dates(self):
        with self.assertRaisesRegex(ValueError, "captured_sessions"):
            self.match(captured_sessions=self.days[1:])

    def test_reason_substitution(self):
        with self.assertRaisesRegex(ValueError, "missing_sessions"):
            self.match(missing_sessions={self.days[-1]: "OTHER"})

    def test_execution_order(self):
        with self.assertRaisesRegex(ValueError, "execution_sessions"):
            self.match(execution_sessions=self.days[::-1])

    def test_base_route(self):
        self.assertEqual(_route(dict(status=BASE, manifest={}), None), "BASE")

    def test_fee_route(self):
        fee = "f" * 64
        item = dict(status=FIDELITY, manifest=dict(fee_configuration_fingerprint=fee))
        self.assertEqual(_route(item, fee), "FIDELITY")

    def test_no_fee_downgrade(self):
        with self.assertRaises(ValueError):
            _route(dict(status=FIDELITY, manifest={}), None)

    def test_wrong_fee(self):
        item = dict(status=FIDELITY, manifest=dict(fee_configuration_fingerprint="d" * 64))
        with self.assertRaises(ValueError):
            _route(item, "f" * 64)
