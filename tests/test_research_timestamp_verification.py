from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired
from app import research_timestamp_verification as adapter

DIGEST = "26746b277d4f979143cb9fd1a7d5b6cc78581c99a674e68d47e8c4f8509ac572"


def verify(value=DIGEST):
    return adapter.verify_fixture_timestamp(expected_sha256=value, fixture_mode=True)


class TimestampTests(TestCase):
    def test_offline_binding_and_scope(self):
        result = verify()
        self.assertEqual(result["sha256"], DIGEST)
        self.assertIs(result["fixture_timestamp_verified"], True)
        for key in ("capture_chain_verified", "operational_trust_accepted",
                    "execution_authorized", "collection_authorized", "observation_clock_started"):
            self.assertIs(result[key], False)

    def test_unrelated_chain_head(self):
        with self.assertRaisesRegex(ValueError, "Evidence fingerprint mismatch"):
            verify("0" * 64)

    def test_archive_digest_is_not_evidence_digest(self):
        with self.assertRaisesRegex(ValueError, "Evidence fingerprint mismatch"):
            verify(adapter.ARCHIVE_SHA256)

    def test_fixture_guard(self):
        for value in (False, 1, None, "true"):
            with self.assertRaises(PermissionError):
                adapter.verify_fixture_timestamp(expected_sha256=DIGEST, fixture_mode=value)

    def test_invalid_digest(self):
        for value in (None, False, "", DIGEST.upper(), DIGEST[:-1], "g" * 64):
            with self.assertRaises(ValueError):
                verify(value)

    def test_archive_replacement(self):
        with patch.object(Path, "read_bytes", return_value=b"replacement"):
            with self.assertRaisesRegex(ValueError, "archive"):
                verify()

    def test_revocation_check_failure(self):
        with patch.object(adapter.subprocess, "run", return_value=CompletedProcess([], 1, b"", b"CRL expired")):
            with self.assertRaisesRegex(ValueError, "CRL expired"):
                verify()

    def test_request_rejected(self):
        with patch.object(adapter.subprocess, "run", side_effect=[
            CompletedProcess([], 0, b"OK"), CompletedProcess([], 1, b"", b"nonce mismatch")]):
            with self.assertRaisesRegex(ValueError, "nonce mismatch"):
                verify()

    def test_no_digest_confirmation(self):
        with patch.object(adapter.subprocess, "run", side_effect=[
            CompletedProcess([], 0, b"OK"), CompletedProcess([], 0, b"Verification: OK"),
            CompletedProcess([], 0, b"")]):
            with self.assertRaisesRegex(ValueError, "confirmation"):
                verify()

    def test_timeout(self):
        with patch.object(adapter.subprocess, "run", side_effect=TimeoutExpired("openssl", 20)):
            with self.assertRaises(TimeoutExpired):
                verify()
