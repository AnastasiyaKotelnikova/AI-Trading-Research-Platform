"""Local synthetic OCSP verified-response acceptance."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

import pytest

from app import research_timestamp_verification as verifier
from app.research_prospective_protocol import protocol_fingerprint as fp

POLICY = json.loads(
    Path("docs/O7_FREETSA_TRUST_POLICY_V1.json")
    .read_text(encoding="utf-8")
)


def stamp(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture(scope="module")
def material(tmp_path_factory):
    folder = tmp_path_factory.mktemp("local_ocsp")
    exe = verifier._openssl()

    def run(*args):
        return verifier._check(exe, folder, *args)

    run(
        "req", "-new", "-x509", "-newkey", "rsa:2048",
        "-noenc", "-keyout", "ca.key", "-out", "ca.pem",
        "-subj", "/CN=Local Synthetic CA",
        "-days", "2",
        "-addext", "basicConstraints=critical,CA:TRUE",
        "-addext",
        "keyUsage=critical,keyCertSign,cRLSign,digitalSignature"
    )

    run(
        "req", "-new", "-newkey", "rsa:2048",
        "-noenc", "-keyout", "tsa.key", "-out", "tsa.csr",
        "-subj", "/CN=Local Synthetic TSA"
    )

    (folder / "extensions.txt").write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "extendedKeyUsage=critical,timeStamping\n"
        "keyUsage=critical,digitalSignature\n",
        encoding="ascii"
    )

    for serial, output in (("1", "tsa.crt"), ("2", "other.crt")):
        run(
            "x509", "-req",
            "-in", "tsa.csr",
            "-CA", "ca.pem", "-CAkey", "ca.key",
            "-set_serial", serial, "-days", "1",
            "-extfile", "extensions.txt",
            "-out", output
        )

    now = datetime.now(timezone.utc)
    expiry = (now + timedelta(days=1)).strftime("%y%m%d%H%M%SZ")
    revoked = (now - timedelta(seconds=1)).strftime("%y%m%d%H%M%SZ")

    (folder / "index.txt").write_text(
        f"V\t{expiry}\t\t01\tunknown\t/CN=Local Synthetic TSA\n",
        encoding="ascii"
    )

    run(
        "ocsp", "-issuer", "ca.pem",
        "-sha256", "-cert", "tsa.crt",
        "-no_nonce", "-reqout", "request.der"
    )

    def respond(output, expiry_options):
        run(
            "ocsp", "-index", "index.txt",
            "-rsigner", "ca.pem", "-rkey", "ca.key",
            "-CA", "ca.pem", "-reqin", "request.der",
            "-respout", output, *expiry_options
        )

    respond("good.der", ("-ndays", "1"))
    respond("no_next.der", ())

    output = run(
        "ocsp", "-respin", "good.der",
        "-issuer", "ca.pem", "-sha256", "-cert", "tsa.crt",
        "-CAfile", "ca.pem", "-no_nonce", "-resp_text"
    ).decode("ascii").replace("\r\n", "\n")

    signature_text = re.search(
        r"^    Signature Value:\n"
        r"((?:        [0-9a-fA-F:]+\n)+)",
        output, re.MULTILINE
    )

    assert signature_text is not None

    signature = bytes.fromhex(
        signature_text.group(1).replace(":", "")
    )

    good = (folder / "good.der").read_bytes()

    assert good.count(signature) == 1

    altered = bytearray(signature)
    altered[len(altered) // 2] ^= 1

    tampered = good.replace(signature, bytes(altered), 1)

    (folder / "index.txt").write_text(
        f"R\t{expiry}\t{revoked}\t01\tunknown\t/CN=Local Synthetic TSA\n",
        encoding="ascii"
    )

    respond("revoked.der", ("-ndays", "1"))

    return {
        "args": {
            "ca": (folder / "ca.pem").read_bytes(),
            "certificate": (folder / "tsa.crt").read_bytes(),
            "response": good,
            "reference_utc": stamp(datetime.now(timezone.utc)),
            "maximum_age_seconds": 3600,
            "fixture_mode": True
        },
        "other": (folder / "other.crt").read_bytes(),
        "tampered": tampered,
        "revoked": (folder / "revoked.der").read_bytes(),
        "no_next": (folder / "no_next.der").read_bytes()
    }


@pytest.fixture
def args(material):
    return dict(material["args"])


def test_local_positive(args):
    result = verifier._verify_ocsp_fixture_status(**args)

    assert result["certificate_status_at_reference_verified"] is True
    assert result["current_revocation_certified"] is False
    assert result["operational_authorization"] is False


@pytest.mark.parametrize("defect", [
    "tampered",
    "revoked",
    "no_next",
    "wrong_certificate"
])
def test_invalid_response(args, material, defect):
    if defect == "wrong_certificate":
        args["certificate"] = material["other"]
    else:
        args["response"] = material[defect]

    with pytest.raises(ValueError):
        verifier._verify_ocsp_fixture_status(**args)


@pytest.mark.parametrize("defect", [
    "before_production",
    "stale",
    "expired"
])
def test_invalid_reference(args, defect):
    result = verifier._verify_ocsp_fixture_status(**args)

    produced = datetime.fromisoformat(result["produced_at"])
    issued = datetime.fromisoformat(result["this_update"])
    expires = datetime.fromisoformat(result["next_update"])

    if defect == "before_production":
        reference = produced - timedelta(seconds=1)
    elif defect == "stale":
        reference = issued + timedelta(seconds=3601)
    else:
        reference = expires

    args["reference_utc"] = stamp(reference)

    with pytest.raises(ValueError):
        verifier._verify_ocsp_fixture_status(**args)


@pytest.mark.parametrize("age", [True, 0, -1])
def test_invalid_freshness_limit(args, age):
    args["maximum_age_seconds"] = age

    with pytest.raises(ValueError):
        verifier._verify_ocsp_fixture_status(**args)


def test_nonfixture_rejected(args):
    args["fixture_mode"] = False

    with pytest.raises(PermissionError):
        verifier._verify_ocsp_fixture_status(**args)


def test_local_signer_not_freetsa(args):
    rule = {
        "scope": "SYNTHETIC_ONLY",
        "maximum_age_seconds": 3600
    }

    with pytest.raises(ValueError):
        verifier.verify_qualified_ocsp_freshness(
            policy=POLICY,
            response=args["response"],
            expected_response_sha256=sha256(
                args["response"]
            ).hexdigest(),
            reference_utc=args["reference_utc"],
            freshness_rule=rule,
            expected_freshness_rule=fp(rule),
            fixture_mode=True
        )


def test_wrong_response_anchor(args):
    rule = {
        "scope": "SYNTHETIC_ONLY",
        "maximum_age_seconds": 3600
    }

    with pytest.raises(ValueError):
        verifier.verify_qualified_ocsp_freshness(
            policy=POLICY,
            response=args["response"],
            expected_response_sha256="0" * 64,
            reference_utc=args["reference_utc"],
            freshness_rule=rule,
            expected_freshness_rule=fp(rule),
            fixture_mode=True
        )
