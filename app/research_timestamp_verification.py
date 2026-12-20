"""O7-A offline verification of the single qualified FreeTSA fixture."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import os
import re
import shutil
import subprocess

ARCHIVE_SHA256 = "4a51b47c151f5c2afb3f892d35a2fb668a3963c6a9192af0a14a2105d5c90e17"
PROOF = Path(__file__).resolve().parents[1] / "tests/fixtures/o7_freetsa/SYNTHETIC_PROOF.zip"


def _openssl():
    exe = shutil.which("openssl")
    if exe:
        return exe
    git = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git"
    for name in ("usr/bin/openssl.exe", "mingw64/bin/openssl.exe"):
        if (git / name).is_file():
            return str(git / name)
    raise FileNotFoundError("OpenSSL required for offline verification")


def _check(exe, directory, *args):
    result = subprocess.run(
        [exe, *args], cwd=directory, capture_output=True,
        stdin=subprocess.DEVNULL, timeout=20, check=False,
    )
    if result.returncode:
        raise ValueError("OpenSSL verification failed: " +
                         result.stderr.decode(errors="replace")[-600:])
    return result.stdout


def verify_fixture_timestamp(*, expected_sha256, fixture_mode=False):
    """Require a separately supplied SHA-256 digest of the exact stamped bytes."""
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    if type(expected_sha256) is not str or not re.fullmatch("[a-f0-9]{64}", expected_sha256):
        raise ValueError("Expected lowercase SHA-256 digest")
    archive = PROOF.read_bytes()
    if sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unrecognized qualification archive")
    with ZipFile(BytesIO(archive)) as source:
        if sha256(source.read("synthetic.bin")).hexdigest() != expected_sha256:
            raise ValueError("Evidence fingerprint mismatch")
        exe = _openssl()
        with TemporaryDirectory() as folder:
            for name in ("ca.pem", "tsa.crt", "crl.pem", "request.tsq", "response.tsr"):
                (Path(folder) / name).write_bytes(source.read(name))
            _check(exe, folder, "verify", "-CAfile", "ca.pem", "-CRLfile",
                   "crl.pem", "-crl_check", "-purpose", "timestampsign", "tsa.crt")
            for option, value in (("-queryfile", "request.tsq"), ("-digest", expected_sha256)):
                output = _check(exe, folder, "ts", "-verify", option, value,
                                "-in", "response.tsr", "-CAfile", "ca.pem")
                if output.strip() != b"Verification: OK":
                    raise ValueError("Missing OpenSSL verification confirmation")
    return {
        "scope": "SYNTHETIC_FIXTURE_ONLY",
        "fixture_timestamp_verified": True,
        "sha256": expected_sha256,
        "proof_archive_sha256": ARCHIVE_SHA256,
        "capture_chain_verified": False,
        "operational_trust_accepted": False,
        "collection_authorized": False,
        "execution_authorized": False,
        "observation_clock_started": False,
    }

def _signed_time(text):
    """Read the UTC signing instant from OpenSSL's RFC3161 reply display."""
    from datetime import datetime, timezone
    matches = re.findall(r"^Time stamp: (.+) GMT[ \t]*$", text, re.MULTILINE)
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous signed timestamp")
    for fmt in ("%b %d %H:%M:%S %Y", "%b %d %H:%M:%S.%f %Y"):
        try:
            return datetime.strptime(matches[0], fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    raise ValueError("Invalid signed timestamp")


def verify_qualified_timestamp(*, expected_sha256, query, reply, fixture_mode=False):
    """Offline RFC3161 verification against the already qualified FreeTSA pins.

    A historical CRL is checked at the signed instant, not treated as current
    revocation evidence. No network, operational trust or authority is granted.
    """
    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")
    if type(expected_sha256) is not str or not re.fullmatch("[a-f0-9]{64}", expected_sha256):
        raise ValueError("Expected lowercase SHA-256 digest")
    for blob in (query, reply):
        if type(blob) is not bytes or not 0 < len(blob) <= 1048576:
            raise ValueError("Invalid timestamp proof bytes")
    archive = PROOF.read_bytes()
    if sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unrecognized qualification archive")
    exe = _openssl()
    with ZipFile(BytesIO(archive)) as source, TemporaryDirectory() as folder:
        root = Path(folder)
        for name in ("ca.pem", "tsa.crt", "crl.pem"):
            (root / name).write_bytes(source.read(name))
        (root / "query.tsq").write_bytes(query)
        (root / "reply.tsr").write_bytes(reply)
        query_text = _check(exe, folder, "ts", "-query", "-in", "query.tsq", "-text").decode("ascii").replace("\r\n", "\n")
        details = _check(exe, folder, "ts", "-reply", "-in", "reply.tsr", "-text").decode("ascii").replace("\r\n", "\n")
        for description in (query_text, details):
            if re.findall(r"^Hash Algorithm: ([^\r\n]+)", description, re.MULTILINE) != ["sha256"]:
                raise ValueError("Timestamp requires SHA-256")
        nonces = re.findall(r"^Nonce: 0x([0-9A-Fa-f]+)[ \t]*$", query_text, re.MULTILINE)
        if len(nonces) != 1 or int(nonces[0], 16) == 0:
            raise ValueError("Timestamp query nonce required")
        if re.findall(r"^Status: ([^\r\n]+)", details, re.MULTILINE) != ["Granted."]:
            raise ValueError("Timestamp must be granted without modifications")
        signed_at = _signed_time(details)
        # The instant is untrusted until signature verification succeeds.
        # Historical replay is possible only within the pinned certificate
        # and archived CRL validity windows.
        epoch = str(int(signed_at.timestamp()))
        _check(exe, folder, "verify", "-attime", epoch, "-CAfile", "ca.pem",
               "-CRLfile", "crl.pem", "-crl_check", "-purpose", "timestampsign", "tsa.crt")
        for option, value in (("-queryfile", "query.tsq"), ("-digest", expected_sha256)):
            output = _check(exe, folder, "ts", "-verify", option, value,
                            "-in", "reply.tsr", "-CAfile", "ca.pem",
                            "-untrusted", "tsa.crt", "-attime", epoch)
            if output.strip() != b"Verification: OK":
                raise ValueError("Missing OpenSSL verification confirmation")
        _check(exe, folder, "ts", "-reply", "-in", "reply.tsr", "-token_out", "-out", "token.der")
        # Ignore embedded signer certificates for this second signature check.
        # The signer must be the certificate from the fingerprint-bound archive.
        _check(exe, folder, "cms", "-verify", "-inform", "DER", "-in", "token.der",
               "-nointern", "-certfile", "tsa.crt", "-CAfile", "ca.pem",
               "-purpose", "timestampsign", "-attime", epoch, "-out", "tstinfo.der")
    return {
        "scope": "SYNTHETIC_EXTERNAL_TIMESTAMP",
        "sha256": expected_sha256,
        "query_sha256": sha256(query).hexdigest(),
        "reply_sha256": sha256(reply).hexdigest(),
        "proof_archive_sha256": ARCHIVE_SHA256,
        "signed_timestamp_utc": signed_at.isoformat(),
        "external_timestamp_verified": True,
        "qualified_signer_verified": True,
        "archived_revocation_checked_at_signed_time": True,
        "current_revocation_certified": False,
        "capture_timing_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "collection_authorized": False,
        "execution_authorized": False,
        "observation_clock_started": False,
    }



TRUST_POLICY_V1 = (
    "372b7bc32ac405ad283c8b2b915847a277"
    "95dd572da8a27cb6c58338a0f288da"
)


def _validate_trust_policy_v1(policy):
    from app.research_prospective_protocol import (
        protocol_fingerprint
    )

    if type(policy) is not dict:
        raise ValueError("Missing trust policy")

    payload = {
        key: value for key, value in policy.items()
        if key != "policy_fingerprint"
    }

    if (
        policy.get("policy_fingerprint") != TRUST_POLICY_V1
        or protocol_fingerprint(payload) != TRUST_POLICY_V1
    ):
        raise ValueError("Trust policy fingerprint mismatch")


def _signed_accuracy_metadata(details):
    """Interpret bounded OpenSSL timestamp display fields.

    This parser alone does not establish signature validity.
    """
    rows = re.findall(
        r"^Accuracy: ([^\r\n]+)$",
        details,
        re.MULTILINE
    )

    if len(rows) != 1:
        raise ValueError("Missing or ambiguous signed accuracy")

    value = r"(unspecified|0x[0-9A-Fa-f]{1,8})"

    match = re.fullmatch(
        value + r" seconds, "
        + value + r" millis, "
        + value + r" micros",
        rows[0]
    )

    if match is None:
        raise ValueError("Unsupported signed accuracy format")

    seconds, millis, micros = (
        0 if part == "unspecified" else int(part, 16)
        for part in match.groups()
    )

    if millis > 999 or micros > 999:
        raise ValueError("Invalid signed accuracy component")

    total_us = (
        seconds * 1000000
        + millis * 1000
        + micros
    )

    if not 0 < total_us <= 500000:
        raise ValueError("Signed accuracy outside approved bound")

    accuracy_ms = (total_us + 999) // 1000

    if re.findall(
        r"^Ordering: ([^\r\n]+)$",
        details,
        re.MULTILINE
    ) != ["no"]:
        raise ValueError("Unsupported ordering profile")

    signed_at = _signed_time(details)

    if signed_at.microsecond % 1000 != 0:
        raise ValueError("Unsupported timestamp precision")

    return {
        "signed_timestamp_utc": signed_at.isoformat(),
        "signed_accuracy_us": total_us,
        "signed_accuracy_ms": accuracy_ms,
        "conservative_uncertainty_ms": accuracy_ms + 1,
        "ordering_asserted": False
    }


def verify_qualified_timestamp_metadata(
    *, policy, expected_sha256, query, reply,
    fixture_mode=False
):
    """Verify archived qualified proof before accepting signed metadata."""
    from app.research_prospective_protocol import (
        protocol_fingerprint
    )

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v1(policy)

    verified = verify_qualified_timestamp(
        expected_sha256=expected_sha256,
        query=query,
        reply=reply,
        fixture_mode=True
    )

    if (
        verified["external_timestamp_verified"] is not True
        or verified["qualified_signer_verified"] is not True
        or verified["query_sha256"] != sha256(query).hexdigest()
        or verified["reply_sha256"] != sha256(reply).hexdigest()
    ):
        raise ValueError("Timestamp verification binding mismatch")

    exe = _openssl()

    with TemporaryDirectory() as folder:
        (Path(folder) / "reply.tsr").write_bytes(reply)

        details = _check(
            exe, folder,
            "ts", "-reply", "-in", "reply.tsr", "-text"
        ).decode("ascii").replace("\r\n", "\n")

    metadata = _signed_accuracy_metadata(details)

    if (
        metadata["signed_timestamp_utc"]
        != verified["signed_timestamp_utc"]
    ):
        raise ValueError("Signed timestamp metadata mismatch")

    result = {
        **verified,
        **metadata,
        "trust_policy": TRUST_POLICY_V1,
        "signed_metadata_verified": True,
        "current_revocation_certified": False,
        "capture_timing_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False
    }

    result["report_fingerprint"] = protocol_fingerprint(result)
    return result



def _crl_validity_window(text):
    from datetime import datetime, timezone

    values = []

    for field in ("lastUpdate", "nextUpdate"):
        matches = re.findall(
            rf"^{field}=([^\r\n]+)$",
            text,
            re.MULTILINE
        )

        if len(matches) != 1:
            raise ValueError("Missing or ambiguous CRL validity field")

        try:
            value = datetime.strptime(
                matches[0],
                "%b %d %H:%M:%S %Y GMT"
            ).replace(tzinfo=timezone.utc)
        except ValueError as error:
            raise ValueError("Invalid CRL validity time") from error

        values.append(value)

    if values[0] >= values[1]:
        raise ValueError("Invalid CRL validity window")

    return tuple(values)


def verify_qualified_crl_freshness(
    *, policy, crl, expected_crl_sha256,
    reference_utc, freshness_rule,
    expected_freshness_rule, fixture_mode=False
):
    """Verify pinned-signer CRL status at a synthetic reference instant.

    No current operational revocation status is certified.
    """
    from datetime import datetime, timezone
    from app.research_prospective_protocol import (
        protocol_fingerprint
    )

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v1(policy)

    if (
        type(crl) is not bytes
        or not 0 < len(crl) <= 1048576
        or sha256(crl).hexdigest() != expected_crl_sha256
    ):
        raise ValueError("CRL evidence anchor mismatch")

    if (
        type(freshness_rule) is not dict
        or set(freshness_rule) != {
            "scope", "maximum_age_seconds"
        }
        or freshness_rule["scope"] != "SYNTHETIC_ONLY"
        or type(freshness_rule["maximum_age_seconds"]) is not int
        or freshness_rule["maximum_age_seconds"] <= 0
        or protocol_fingerprint(freshness_rule)
        != expected_freshness_rule
    ):
        raise ValueError("Invalid synthetic freshness rule")

    if type(reference_utc) is not str:
        raise ValueError("Invalid reference time")

    try:
        reference = datetime.strptime(
            reference_utc, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ValueError("Invalid reference time") from error

    if reference.strftime("%Y-%m-%dT%H:%M:%SZ") != reference_utc:
        raise ValueError("Noncanonical reference time")

    archive = PROOF.read_bytes()

    if sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unrecognized qualification archive")

    exe = _openssl()

    with ZipFile(BytesIO(archive)) as source:
        with TemporaryDirectory() as folder:
            root = Path(folder)

            for name in ("ca.pem", "tsa.crt"):
                (root / name).write_bytes(source.read(name))

            (root / "provided.crl").write_bytes(crl)

            details = _check(
                exe, folder,
                "crl", "-in", "provided.crl",
                "-noout", "-lastupdate", "-nextupdate"
            ).decode("ascii").replace("\r\n", "\n")

            issued, expires = _crl_validity_window(details)

            if not issued <= reference < expires:
                raise ValueError("CRL outside validity window")

            age = int((reference - issued).total_seconds())

            if age > freshness_rule["maximum_age_seconds"]:
                raise ValueError("CRL freshness limit exceeded")

            output = _check(
                exe, folder,
                "verify",
                "-attime", str(int(reference.timestamp())),
                "-no-CApath", "-no-CAstore",
                "-CAfile", "ca.pem",
                "-CRLfile", "provided.crl",
                "-crl_check",
                "-purpose", "timestampsign",
                "tsa.crt"
            )

            if output.strip() != b"tsa.crt: OK":
                raise ValueError("Certificate status unconfirmed")

    result = {
        "scope": "SYNTHETIC_CRL_FRESHNESS_ONLY",
        "trust_policy": TRUST_POLICY_V1,
        "freshness_rule": expected_freshness_rule,
        "crl_sha256": expected_crl_sha256,
        "reference_utc": reference_utc,
        "crl_issued_utc": issued.isoformat(),
        "crl_expires_utc": expires.isoformat(),
        "crl_age_seconds": age,
        "maximum_age_seconds": freshness_rule["maximum_age_seconds"],
        "certificate_status_at_reference_verified": True,
        "synthetic_freshness_rule_satisfied": True,
        "current_revocation_certified": False,
        "contemporaneous_revocation_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }

    result["report_fingerprint"] = protocol_fingerprint(result)
    return result



def _verify_ocsp_fixture_status(
    *, ca, certificate, response, reference_utc,
    maximum_age_seconds, fixture_mode=False
):
    """Offline OCSP verification. Caller certificates are fixture material."""
    from datetime import datetime, timezone

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    for blob in (ca, certificate, response):
        if type(blob) is not bytes or not 0 < len(blob) <= 1048576:
            raise ValueError("Invalid OCSP evidence bytes")

    if (
        type(maximum_age_seconds) is not int
        or not 0 < maximum_age_seconds <= 2147483647
    ):
        raise ValueError("Invalid synthetic freshness limit")

    if type(reference_utc) is not str:
        raise ValueError("Invalid OCSP reference time")

    try:
        reference = datetime.strptime(
            reference_utc, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ValueError("Invalid OCSP reference time") from error

    if reference.strftime("%Y-%m-%dT%H:%M:%SZ") != reference_utc:
        raise ValueError("Noncanonical OCSP reference time")

    exe = _openssl()

    with TemporaryDirectory() as folder:
        root = Path(folder)

        (root / "ca.pem").write_bytes(ca)
        (root / "tsa.crt").write_bytes(certificate)
        (root / "response.der").write_bytes(response)

        _check(
            exe, folder,
            "verify",
            "-attime", str(int(reference.timestamp())),
            "-no-CApath", "-no-CAstore",
            "-CAfile", "ca.pem",
            "-purpose", "timestampsign",
            "tsa.crt"
        )

        result = subprocess.run(
            [
                exe, "ocsp",
                "-respin", "response.der",
                "-issuer", "ca.pem",
                "-sha256", "-cert", "tsa.crt",
                "-CAfile", "ca.pem",
                "-no-CApath", "-no-CAstore",
                "-no_nonce",
                "-resp_text",
                "-attime", str(int(reference.timestamp())),
                "-validity_period", "0",
                "-status_age", str(maximum_age_seconds)
            ],
            cwd=folder,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=20,
            check=False
        )

        if (
            result.returncode != 0
            or result.stderr.strip() != b"Response verify OK"
        ):
            raise ValueError("OCSP signature or status verification failed")

        text = result.stdout.decode("ascii").replace("\r\n", "\n")

    if re.findall(
        r"^    OCSP Response Status: (.+)$",
        text, re.MULTILINE
    ) != ["successful (0x0)"]:
        raise ValueError("OCSP response unsuccessful")

    if len(re.findall(
        r"^    Certificate ID:$", text, re.MULTILINE
    )) != 1:
        raise ValueError("Ambiguous OCSP certificate inventory")

    if re.findall(
        r"^      Hash Algorithm: (.+)$",
        text, re.MULTILINE
    ) != ["sha256"]:
        raise ValueError("Unsupported OCSP certificate identifier")

    if re.findall(
        r"^    Cert Status: (.+)$",
        text, re.MULTILINE
    ) != ["good"]:
        raise ValueError("OCSP certificate status not good")

    if re.findall(
        r"^tsa\.crt: (.+)$",
        text, re.MULTILINE
    ) != ["good"]:
        raise ValueError("OCSP certificate identity not confirmed")

    times = {}

    for name in ("Produced At", "This Update", "Next Update"):
        matches = re.findall(
            rf"^    {name}: ([^\r\n]+)$",
            text, re.MULTILINE
        )

        if len(matches) != 1:
            raise ValueError("Missing or ambiguous OCSP time field")

        try:
            times[name] = datetime.strptime(
                matches[0], "%b %d %H:%M:%S %Y GMT"
            ).replace(tzinfo=timezone.utc)
        except ValueError as error:
            raise ValueError("Invalid OCSP timestamp field") from error

    issued = times["This Update"]
    produced = times["Produced At"]
    expires = times["Next Update"]

    if not issued <= produced <= reference < expires:
        raise ValueError("OCSP validity window mismatch")

    age = int((reference - issued).total_seconds())

    if age > maximum_age_seconds:
        raise ValueError("OCSP freshness limit exceeded")

    return {
        "scope": "SYNTHETIC_OCSP_ONLY",
        "ca_sha256": sha256(ca).hexdigest(),
        "certificate_sha256": sha256(certificate).hexdigest(),
        "response_sha256": sha256(response).hexdigest(),
        "reference_utc": reference_utc,
        "produced_at": produced.isoformat(),
        "this_update": issued.isoformat(),
        "next_update": expires.isoformat(),
        "status_age_seconds": age,
        "maximum_age_seconds": maximum_age_seconds,
        "certificate_status_at_reference_verified": True,
        "current_revocation_certified": False,
        "contemporaneous_revocation_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }


def verify_qualified_ocsp_freshness(
    *, policy, response, expected_response_sha256,
    reference_utc, freshness_rule,
    expected_freshness_rule, fixture_mode=False
):
    """Bind offline OCSP verification to qualified FreeTSA certificate pins."""
    from app.research_prospective_protocol import (
        protocol_fingerprint
    )

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v1(policy)

    if (
        type(response) is not bytes
        or not 0 < len(response) <= 1048576
        or sha256(response).hexdigest() != expected_response_sha256
    ):
        raise ValueError("OCSP response anchor mismatch")

    if (
        type(freshness_rule) is not dict
        or set(freshness_rule) != {
            "scope", "maximum_age_seconds"
        }
        or freshness_rule["scope"] != "SYNTHETIC_ONLY"
        or protocol_fingerprint(freshness_rule)
        != expected_freshness_rule
    ):
        raise ValueError("Invalid OCSP freshness rule")

    archive = PROOF.read_bytes()

    if sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unrecognized qualification archive")

    with ZipFile(BytesIO(archive)) as source:
        result = _verify_ocsp_fixture_status(
            ca=source.read("ca.pem"),
            certificate=source.read("tsa.crt"),
            response=response,
            reference_utc=reference_utc,
            maximum_age_seconds=freshness_rule["maximum_age_seconds"],
            fixture_mode=True
        )

    result["trust_policy"] = TRUST_POLICY_V1
    result["freshness_rule"] = expected_freshness_rule
    result["report_fingerprint"] = protocol_fingerprint(result)

    return result



TRUST_POLICY_V2 = "b7b83c3ede6c2b4759002bb04446f9817140dc3e3906497945d2172c0571d2bf"


def _validate_trust_policy_v2(parent_policy, amendment):
    from app.research_prospective_protocol import protocol_fingerprint

    _validate_trust_policy_v1(parent_policy)

    if type(amendment) is not dict:
        raise ValueError("Missing Version 2 trust amendment")

    payload = {
        key: value for key, value in amendment.items()
        if key != "policy_fingerprint"
    }

    if (
        amendment.get("policy_fingerprint") != TRUST_POLICY_V2
        or protocol_fingerprint(payload) != TRUST_POLICY_V2
        or amendment["parent_policy_fingerprint"] != TRUST_POLICY_V1
    ):
        raise ValueError("Version 2 trust policy mismatch")


def _verify_ocsp_without_next_update_fixture(
    *, parent_policy, amendment, ca, certificate,
    response, reference_utc, fixture_mode=False
):
    from datetime import datetime, timezone

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v2(parent_policy, amendment)

    for blob in (ca, certificate, response):
        if type(blob) is not bytes or not 0 < len(blob) <= 1048576:
            raise ValueError("Invalid OCSP evidence bytes")

    if type(reference_utc) is not str:
        raise ValueError("Invalid reference time")

    try:
        reference = datetime.strptime(
            reference_utc, "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
    except ValueError as error:
        raise ValueError("Invalid reference time") from error

    if reference.strftime("%Y-%m-%dT%H:%M:%SZ") != reference_utc:
        raise ValueError("Noncanonical reference time")

    exe = _openssl()

    with TemporaryDirectory() as folder:
        root = Path(folder)

        (root / "ca.pem").write_bytes(ca)
        (root / "tsa.crt").write_bytes(certificate)
        (root / "response.der").write_bytes(response)

        _check(
            exe, folder,
            "verify",
            "-attime", str(int(reference.timestamp())),
            "-no-CApath", "-no-CAstore",
            "-CAfile", "ca.pem",
            "-purpose", "timestampsign",
            "tsa.crt"
        )

        # The CLI limit is only an additional bounded historical
        # replay constraint. The approved 60-second decision limit
        # is enforced below against the supplied reference instant.
        result = subprocess.run(
            [
                exe, "ocsp",
                "-respin", "response.der",
                "-issuer", "ca.pem",
                "-sha256", "-cert", "tsa.crt",
                "-CAfile", "ca.pem",
                "-no-CApath", "-no-CAstore",
                "-no_nonce",
                "-resp_text",
                "-attime", str(int(reference.timestamp())),
                "-validity_period", "0",
                "-status_age", str(
                    amendment["historical_replay_cli_maximum_age_seconds"]
                )
            ],
            cwd=folder,
            capture_output=True,
            stdin=subprocess.DEVNULL,
            timeout=20,
            check=False
        )

        if (
            result.returncode != 0
            or result.stderr.strip() != b"Response verify OK"
        ):
            raise ValueError("OCSP cryptographic verification failed")

        text = result.stdout.decode("ascii").replace("\r\n", "\n")

    checks = (
        (r"^    OCSP Response Status: (.+)$", "successful (0x0)"),
        (r"^      Hash Algorithm: (.+)$", "sha256"),
        (r"^    Cert Status: (.+)$", "good"),
        (r"^tsa\.crt: (.+)$", "good")
    )

    for pattern, expected in checks:
        if re.findall(pattern, text, re.MULTILINE) != [expected]:
            raise ValueError("OCSP identity or status mismatch")

    if len(re.findall(
        r"^    Certificate ID:$",
        text, re.MULTILINE
    )) != 1:
        raise ValueError("Ambiguous OCSP certificate inventory")

    if re.search(r"^\s*Next Update:", text, re.MULTILINE):
        raise ValueError("Use the strict nextUpdate verification path")

    times = {}

    for field in ("Produced At", "This Update"):
        matches = re.findall(
            rf"^    {field}: ([^\r\n]+)$",
            text, re.MULTILINE
        )

        if len(matches) != 1:
            raise ValueError("Missing signed OCSP time field")

        try:
            times[field] = datetime.strptime(
                matches[0], "%b %d %H:%M:%S %Y GMT"
            ).replace(tzinfo=timezone.utc)
        except ValueError as error:
            raise ValueError("Invalid OCSP time") from error

    issued = times["This Update"]
    produced = times["Produced At"]

    if not issued <= produced <= reference:
        raise ValueError("Future-dated or inconsistent OCSP status")

    status_age = int((reference - issued).total_seconds())
    produced_age = int((reference - produced).total_seconds())

    limit = amendment["maximum_status_age_seconds"]

    if not (
        0 <= status_age <= limit
        and 0 <= produced_age <= limit
    ):
        raise ValueError("Approved 60-second freshness limit exceeded")

    return {
        "scope": "OFFLINE_OCSP_V2_QUALIFICATION_ONLY",
        "response_sha256": sha256(response).hexdigest(),
        "ca_sha256": sha256(ca).hexdigest(),
        "certificate_sha256": sha256(certificate).hexdigest(),
        "reference_utc": reference_utc,
        "produced_at": produced.isoformat(),
        "this_update": issued.isoformat(),
        "next_update": None,
        "status_age_seconds": status_age,
        "produced_age_seconds": produced_age,
        "maximum_age_seconds": limit,
        "signed_expiry_established": False,
        "request_nonce_binding_established": False,
        "certificate_status_at_reference_verified": True,
        "current_revocation_certified": False,
        "contemporaneous_revocation_verified": False,
        "operational_trust_accepted": False,
        "operational_authorization": False,
        "observation_clock_started": False
    }


def verify_qualified_ocsp_without_next_update_v2(
    *, parent_policy, amendment, response,
    expected_response_sha256, reference_utc,
    fixture_mode=False
):
    from app.research_prospective_protocol import protocol_fingerprint

    if fixture_mode is not True:
        raise PermissionError("Synthetic fixture mode required")

    _validate_trust_policy_v2(parent_policy, amendment)

    if (
        type(response) is not bytes
        or not 0 < len(response) <= 1048576
        or sha256(response).hexdigest() != expected_response_sha256
    ):
        raise ValueError("OCSP response anchor mismatch")

    archive = PROOF.read_bytes()

    if sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Unrecognized qualification archive")

    with ZipFile(BytesIO(archive)) as source:
        result = _verify_ocsp_without_next_update_fixture(
            parent_policy=parent_policy,
            amendment=amendment,
            ca=source.read("ca.pem"),
            certificate=source.read("tsa.crt"),
            response=response,
            reference_utc=reference_utc,
            fixture_mode=True
        )

    result["trust_policy"] = TRUST_POLICY_V2
    result["parent_trust_policy"] = TRUST_POLICY_V1
    result["report_fingerprint"] = protocol_fingerprint(result)

    return result
