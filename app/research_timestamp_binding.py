"""Offline O7-A synthetic binding. No operational trust or timestamp submission."""
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from app.research_prospective_protocol import protocol_fingerprint, AUTHORIZATION_FIELDS
from app.research_timestamp_verification import (
    _openssl, _check, verify_fixture_timestamp, verify_qualified_timestamp,
)


def _digest(value):
    if type(value) is not str or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError("Explicit SHA-256 anchor required")
    return value


def _store(**kwargs):
    from app.research_prospective_capture import verify_capture_store
    return verify_capture_store(**kwargs)


def _manifest(path, snapshot, head, fixture_mode):
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    store = _store(path=path, expected_snapshot_fingerprint=_digest(snapshot),
                   expected_head_fingerprint=_digest(head), fixture_mode=True)
    chain = store["evidence_verification"]
    records = store["records"]
    if (not records or store["status"] != "SYNTHETIC_CAPTURE_STORE_VERIFIED"
            or store["fixture_mode"] is not True
            or chain["chain_verified"] is not True
            or chain["external_snapshot_anchor_checked"] is not True
            or chain["external_head_anchor_checked"] is not True
            or store["snapshot_fingerprint"] != snapshot
            or not head == store["head_fingerprint"] == chain["head_fingerprint"]
            == records[-1]["record_fingerprint"]
            or not len(records) == store["record_count"] == chain["record_count"]):
        raise ValueError("Incomplete or inconsistent capture verification")
    last = records[-1]["payload"]
    return {
        "schema": "O7A_SYNTHETIC_CHAIN_V1",
        "snapshot_fingerprint": snapshot, "head_fingerprint": head,
        "sequence": len(records), "session": last["session"],
        "status": last["status"], "captured_at": last["captured_at"],
    }


def prepare_binding(*, path, expected_snapshot_fingerprint,
                    expected_head_fingerprint, fixture_mode=False):
    """Return the canonical bytes for an offline test signer."""
    manifest = _manifest(path, expected_snapshot_fingerprint,
                         expected_head_fingerprint, fixture_mode)
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def verify_binding(*, path, expected_snapshot_fingerprint, expected_head_fingerprint,
                   expected_binding_sha256, local_test_proof=None,
                   qualified_freetsa_proof=None, fixture_mode=False):
    """Reconstruct SQLite evidence. Both timestamp proof modes are synthetic only."""
    if local_test_proof is not None and qualified_freetsa_proof is not None:
        raise ValueError("Multiple timestamp proof modes")
    manifest = _manifest(path, expected_snapshot_fingerprint,
                         expected_head_fingerprint, fixture_mode)
    digest = protocol_fingerprint(manifest)
    if _digest(expected_binding_sha256) != digest:
        raise ValueError("Binding fingerprint mismatch")
    external = None
    if qualified_freetsa_proof is not None:
        if (type(qualified_freetsa_proof) is not dict
                or set(qualified_freetsa_proof) != {"query.tsq", "reply.tsr"}):
            raise ValueError("Invalid qualified timestamp proof inventory")
        external = verify_qualified_timestamp(
            expected_sha256=digest, query=qualified_freetsa_proof["query.tsq"],
            reply=qualified_freetsa_proof["reply.tsr"], fixture_mode=True)
        source = "QUALIFIED_FREETSA_SIGNER"
    elif local_test_proof is None:
        # The existing qualification fixture contains a different imprint.
        verify_fixture_timestamp(expected_sha256=digest, fixture_mode=True)
        source = "QUALIFICATION_FIXTURE"
    else:
        names = ("root.pem", "query.tsq", "reply.tsr")
        if type(local_test_proof) is not dict or set(local_test_proof) != set(names):
            raise ValueError("Invalid local proof inventory")
        exe = _openssl()
        with TemporaryDirectory() as folder:
            for name in names:
                blob = local_test_proof[name]
                if type(blob) is not bytes or not 0 < len(blob) <= 1048576:
                    raise ValueError("Invalid local proof bytes")
                (Path(folder) / name).write_bytes(blob)
            for option, value in (("-queryfile", "query.tsq"), ("-digest", digest)):
                output = _check(exe, folder, "ts", "-verify", option, value,
                                "-in", "reply.tsr", "-CAfile", "root.pem")
                if output.strip() != b"Verification: OK":
                    raise ValueError("Unconfirmed timestamp")
        source = "LOCAL_TEST_SIGNER"
    report = {
        **{key: False for key in AUTHORIZATION_FIELDS},
        "scope": "SYNTHETIC_FIXTURE_ONLY", "proof_source": source,
        "manifest": manifest, "binding_sha256": digest,
        "synthetic_binding_verified": True, "trusted_timestamp_established": False,
        "capture_timing_verified": False, "operational_trust_accepted": False,
        "operational_authorization": False, "collection_authorized": False,
        "execution_authorized": False, "observation_clock_started": False,
    }
    if external is not None:
        report["external_timestamp"] = external
    report["report_fingerprint"] = protocol_fingerprint(report)
    return report
