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
