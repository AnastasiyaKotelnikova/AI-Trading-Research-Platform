"""O7-A tests. Ephemeral local CA, no outbound traffic or persistent replay."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from app import research_timestamp_binding as binding


def sign(data):
    exe = binding._openssl()
    with TemporaryDirectory() as folder:
        root = Path(folder)
        def run(*args):
            binding._check(exe, folder, *args)
        (root / "config.cnf").write_text("""[req]
distinguished_name=dn
[dn]
[ca_ext]
basicConstraints=critical,CA:TRUE
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
[signer]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=critical,timeStamping
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
[tsa]
default_tsa=test
[test]
serial=serial
signer_cert=tsa.pem
certs=root.pem
signer_key=tsa.key
signer_digest=sha256
default_policy=1.2.3.4.1
other_policies=1.2.3.4.2
digests=sha256
accuracy=secs:1
ordering=no
tsa_name=yes
ess_cert_id_chain=no
ess_cert_id_alg=sha256
""", encoding="ascii")
        (root / "serial").write_bytes(b"01\n")
        (root / "input.bin").write_bytes(data)
        for name, extra in (("root", ["-x509", "-extensions", "ca_ext", "-days", "1"]),
                            ("tsa", [])):
            run("req", "-new", "-config", "config.cnf", "-newkey", "ec",
                "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
                "-keyout", name+".key", "-subj", "/CN=LocalTest"+name,
                "-out", "root.pem" if name=="root" else "tsa.csr", *extra)
        run("x509", "-req", "-in", "tsa.csr", "-CA", "root.pem",
            "-CAkey", "root.key", "-set_serial", "2", "-days", "1",
            "-extfile", "config.cnf", "-extensions", "signer", "-out", "tsa.pem")
        run("ts", "-query", "-data", "input.bin", "-sha256", "-cert", "-out", "query.tsq")
        run("ts", "-reply", "-config", "config.cnf", "-queryfile", "query.tsq",
            "-out", "reply.tsr")
        return {name: (root / name).read_bytes()
                for name in ("query.tsq", "reply.tsr", "root.pem")}


class BindingTests(TestCase):
    def setUp(self):
        head = "b"*64
        self.args = dict(path="dummy.synthetic.sqlite3", fixture_mode=True,
                         expected_snapshot_fingerprint="a"*64, expected_head_fingerprint=head)
        self.store = dict(status="SYNTHETIC_CAPTURE_STORE_VERIFIED",
            snapshot_fingerprint="a"*64, fixture_mode=True, head_fingerprint=head,
            record_count=1, records=[dict(record_fingerprint=head,
            payload=dict(session="2027-01-04", status="CAPTURED",
                         captured_at="2027-01-04T22:00:00+00:00"))],
            evidence_verification=dict(chain_verified=True, external_snapshot_anchor_checked=True,
            external_head_anchor_checked=True, head_fingerprint=head, record_count=1))
        mock = patch.object(binding, "_store", return_value=self.store)
        mock.start()
        self.addCleanup(mock.stop)
        self.data = binding.prepare_binding(**self.args)
        self.args["expected_binding_sha256"] = sha256(self.data).hexdigest()

    def test_local_signed_binding(self):
        report = binding.verify_binding(**self.args, local_test_proof=sign(self.data))
        self.assertTrue(report["synthetic_binding_verified"])
        self.assertEqual(report["proof_source"], "LOCAL_TEST_SIGNER")
        for name in ("operational_trust_accepted", "capture_timing_verified",
                     "trusted_timestamp_established", "execution_authorized",
                     "observation_clock_started", "collection_authorized"):
            self.assertIs(report[name], False)
        self.assertEqual(report.pop("report_fingerprint"), binding.protocol_fingerprint(report))

    def test_other_signed_payload(self):
        with self.assertRaisesRegex(ValueError, "imprint mismatch"):
            binding.verify_binding(**self.args, local_test_proof=sign(self.data+b"x"))

    def test_unrelated_real_freetsa_proof(self):
        with self.assertRaisesRegex(ValueError, "Evidence fingerprint mismatch"):
            binding.verify_binding(**self.args)

    def test_query_substitution(self):
        proof = sign(self.data)
        proof["query.tsq"] = sign(self.data+b"x")["query.tsq"]
        with self.assertRaisesRegex(ValueError, "OpenSSL verification failed"):
            binding.verify_binding(**self.args, local_test_proof=proof)

    def test_invalid_mode(self):
        self.args["fixture_mode"] = 1
        with self.assertRaises(PermissionError):
            binding.verify_binding(**self.args)

    def test_missing_anchor(self):
        self.args["expected_head_fingerprint"] = None
        with self.assertRaisesRegex(ValueError, "anchor"):
            binding.verify_binding(**self.args)

    def test_unchecked_head(self):
        self.store["evidence_verification"]["external_head_anchor_checked"] = False
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            binding.verify_binding(**self.args)

    def test_changed_binding(self):
        self.store["records"][0]["payload"]["session"] = "2027-01-05"
        with self.assertRaisesRegex(ValueError, "Binding fingerprint"):
            binding.verify_binding(**self.args)

    def test_empty_chain(self):
        self.store["records"] = []
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            binding.verify_binding(**self.args)


class SQLiteBindingTests(TestCase):
    def setUp(self):
        from tests.test_research_prospective_capture import ProspectiveCaptureAcceptance
        self.fixture = ProspectiveCaptureAcceptance()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        first = self.fixture.capture()
        self.args = dict(path=self.fixture.path, fixture_mode=True,
                         expected_snapshot_fingerprint=self.fixture.anchor,
                         expected_head_fingerprint=first["head_fingerprint"])
        self.data = binding.prepare_binding(**self.args)
        self.args["expected_binding_sha256"] = sha256(self.data).hexdigest()

    def test_real_sqlite_and_local_token(self):
        before = self.fixture.path.read_bytes()
        result = binding.verify_binding(**self.args, local_test_proof=sign(self.data))
        self.assertEqual(result["manifest"]["sequence"], 1)
        self.assertEqual(result["manifest"]["head_fingerprint"], self.args["expected_head_fingerprint"])
        self.assertEqual(before, self.fixture.path.read_bytes())

    def test_stale_head(self):
        self.fixture.capture(index=1, missing=True, head=self.args["expected_head_fingerprint"])
        with self.assertRaisesRegex(ValueError, "head anchor mismatch"):
            binding.verify_binding(**self.args, local_test_proof=sign(self.data))

    def test_corrupt_artifact(self):
        self.fixture.modify("UPDATE artifacts SET content = ?", (b"corrupted",))
        with self.assertRaisesRegex(ValueError, "Artifact content mismatch"):
            binding.verify_binding(**self.args, local_test_proof=sign(self.data))
