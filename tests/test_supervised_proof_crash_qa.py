"""Actual process interruption of disposable proof/journal writes."""

import hashlib
import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-proof-crash-qa.py"
    )
)
J = CORE["JOURNAL"]
TOKEN = "qa-crash-attempt"
REVIEWED = "a" * 64


@unittest.skipUnless(os.geteuid() == 0, "root fixture required")
class ProofCrashTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(
            prefix="svt-sealed-qa-", dir="/tmp"
        )
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.journal = self.root / "transaction.json"
        self.proof = self.root / CORE["FILE"]
        J["initialize"](self.journal, TOKEN, REVIEWED)
        J["advance"](self.journal, TOKEN, REVIEWED, "staged", "preboot")
        J["advance"](
            self.journal, TOKEN, REVIEWED, "preboot", "candidate-may-have-run"
        )
        self.raw = (
            json.dumps(
                dict(
                    schema=1,
                    token=TOKEN,
                    plan_sha256=REVIEWED,
                    proof={"synthetic": True},
                ),
                sort_keys=True,
                separators=(",", ":"),
            )
            + "\n"
        ).encode()
        self.digest = hashlib.sha256(self.raw).hexdigest()

    def crash(self, record, boundary, proof_digest=None):
        pid = os.fork()
        if pid == 0:

            def stop(point):
                if point == boundary:
                    os._exit(73)

            try:
                if record == "proof":
                    J["write_record"](self.proof, self.raw, True, stop)
                else:
                    J["advance"](
                        self.journal,
                        TOKEN,
                        REVIEWED,
                        "candidate-may-have-run",
                        "verified",
                        stop,
                        proof_sha256=proof_digest,
                    )
            finally:
                os._exit(74)
        _, status = os.waitpid(pid, 0)
        self.assertEqual(os.waitstatus_to_exitcode(status), 73)

    def state(self, expected=None):
        result = CORE["inspect"](self.root, TOKEN, REVIEWED, expected)
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["automatic_recovery"])
        self.assertFalse(result["auxiliary_resume"])
        return result["state"]

    def test_crash_before_proof_publish(self):
        self.crash("proof", "before-publish")
        self.assertEqual(self.state(), "no-proof")

    def test_crash_after_proof_publish(self):
        self.crash("proof", "after-publish")
        self.assertEqual(self.state(self.digest), "orphan-proof")

    def test_crash_before_verified_publish(self):
        J["write_record"](self.proof, self.raw, True)
        self.crash("journal", "before-publish")
        self.assertEqual(self.state(self.digest), "orphan-proof")

    def test_crash_after_verified_publish(self):
        J["write_record"](self.proof, self.raw, True)
        self.crash("journal", "after-publish")
        self.assertEqual(self.state(), "verified-unconfirmed-proof")
        self.assertEqual(
            self.state(self.digest), "verified-requalification-required"
        )
        self.proof.unlink()
        self.assertEqual(self.state(self.digest), "verified-missing-proof")

    def test_invalid_proof(self):
        self.proof.symlink_to(self.journal)
        self.assertEqual(self.state(), "invalid-proof")

    def test_schema_two_binds_exact_proof(self):
        J["write_record"](self.proof, self.raw, True)
        J["advance"](
            self.journal,
            TOKEN,
            REVIEWED,
            "candidate-may-have-run",
            "verified",
            proof_sha256=self.digest,
        )
        self.assertEqual(self.state(), "verified-unconfirmed-proof")
        self.assertEqual(
            self.state(self.digest), "verified-requalification-required"
        )
        changed = json.loads(self.raw)
        changed["proof"]["synthetic"] = False
        self.proof.write_bytes(
            (
                json.dumps(changed, sort_keys=True, separators=(",", ":"))
                + "\n"
            ).encode()
        )
        self.assertEqual(self.state(self.digest), "verified-proof-mismatch")

    def test_digest_not_allowed_preboot(self):
        with self.assertRaises(ValueError):
            J["encode"](TOKEN, REVIEWED, "preboot", self.digest)


    def test_schema_two_crash_before_publication(self):
        J["write_record"](self.proof, self.raw, True)
        self.crash("journal", "before-publish", self.digest)
        record = J["read_record"](self.journal, TOKEN, REVIEWED)
        self.assertEqual(record["schema"], 1)
        self.assertEqual(record["phase"], "candidate-may-have-run")
        self.assertEqual(self.state(self.digest), "orphan-proof")

    def test_schema_two_crash_after_publication(self):
        J["write_record"](self.proof, self.raw, True)
        self.crash("journal", "after-publish", self.digest)
        record = J["read_record"](self.journal, TOKEN, REVIEWED)
        self.assertEqual(record["schema"], 2)
        self.assertEqual(record["proof_sha256"], self.digest)
        self.assertEqual(self.state(), "verified-unconfirmed-proof")
        self.assertEqual(
            self.state(self.digest), "verified-requalification-required"
        )
        self.proof.unlink()
        self.assertEqual(self.state(self.digest), "verified-missing-proof")
