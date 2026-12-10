"""Actual kernel IPC within sealed QA lifecycle, synthetic runtime mapping."""

import hashlib
import json
import os
import runpy
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIX = runpy.run_path(
    str(ROOT / "tests/test_supervised_observer_lifecycle_qa.py")
)
SEALED = runpy.run_path(str(ROOT / "scripts/supervised-sealed-receipt-qa.py"))
CORE = FIX["CORE"]
SWITCH = FIX["SWITCH"]
CHILD = """
import json, socket, sys, time
sock=socket.socket(fileno=int(sys.argv[1]))
receipt=json.loads(sys.argv[2])
receipt["observed_ns"]=time.monotonic_ns()
sock.send(json.dumps(receipt).encode())
time.sleep(20)
"""


class Adapter(FIX["Adapter"]):
    def __init__(self, fixture, fault):
        super().__init__(fixture, fault)
        self.reader = None
        self.child = None

    def start_candidate(self):
        super().start_candidate()
        reader, writer = SEALED["IPC"]["channel"]()
        self.reader = reader
        self.test.addCleanup(reader.close)
        binding = self.test.plan["native_binding"]
        receipt = dict(
            self.test.plan["receipt_attempt"],
            method="editMessageMedia",
            message_id=binding["message_id"],
            chat_binding=binding["chat_binding"],
            invocation="b" * 32,
            http_status=200,
            ok=True,
            media_sha256="e" * 64,
        )
        if self.fault == "nonce":
            receipt["nonce"] = "f" * 64
        try:
            self.child = subprocess.Popen(
                [
                    sys.executable,
                    "-c",
                    CHILD,
                    str(writer.fileno()),
                    json.dumps(receipt),
                ],
                pass_fds=(writer.fileno(),),
            )
            self.test.addCleanup(self.stop_child)
        finally:
            writer.close()
        return True

    def stop_child(self):
        if self.child.poll() is None:
            self.child.terminate()
        self.child.wait(timeout=5)

    def observe_ipc_runtime(self):
        runtime = super().observe_runtime()
        if self.fault == "late-death" and self.runtime_calls == 2:
            self.stop_child()
        pid = self.child.pid
        if self.fault == "wrong-peer":
            pid = os.getpid()
        return dict(runtime=runtime, peer=(pid, os.getuid(), os.getgid()))

    def open_receipt_channel(self):
        self.action("ipc")
        if self.fault == "death":
            self.stop_child()
        return self.reader

    def capture_transport(self):
        raise AssertionError("legacy capture forbidden")


@unittest.skipUnless(os.geteuid() == 0, "root fixture required")
class SealedReceiptTests(unittest.TestCase):
    def fixture(self):
        test = FIX["ObserverLifecycleTests"]()
        self.addCleanup(test.doCleanups)
        f = test.fixture()
        f.plan.update(
            observer_mode="sqlite-ipc-v2",
            receipt_attempt=dict(nonce="a" * 64, instance="c" * 32),
        )
        f.reviewed = SWITCH["plan_digest"](f.plan)
        FIX["LIFE"]["ConfigLifecycleTests"]().reset_journal(f)
        f.baseline["plan_sha256"] = f.reviewed
        path = f.baseline_args[0]
        path.unlink()
        f.baseline_args = (
            path,
            CORE["ADMISSION"]["BASE"]["save"](path, f.baseline),
        )
        return f

    def scenario(self, fault=None):
        f = self.fixture()
        a = Adapter(f, fault)
        result = CORE["exercise"](
            f.root, f.plan, f.reviewed, f.baseline_args, f.collect, a
        )
        self.assertFalse(result["production_authorized"])
        return f, a, result

    def test_sealed_ipc(self):
        f, a, result = self.scenario()
        self.assertTrue(result["complete"])
        self.assertEqual(result["phase"], "verified")
        record = json.loads((f.root / SEALED["FILE"]).read_bytes())
        self.assertEqual(record["plan_sha256"], f.reviewed)
        journal = SWITCH["JOURNAL"]["read_record"](
            f.root / "transaction.json", f.plan["token"], f.reviewed
        )
        self.assertEqual(journal["schema"], 2)
        self.assertEqual(
            journal["proof_sha256"],
            hashlib.sha256((f.root / SEALED["FILE"]).read_bytes()).hexdigest(),
        )
        self.assertEqual(record["proof"]["attempt"], f.plan["receipt_attempt"])
        self.assertEqual(record["proof"]["peer"][0], a.child.pid)
        self.assertEqual(record["proof"]["observed"]["container_id"], "c" * 64)

    def test_rejection_forward_only(self):
        for fault in (
            "nonce",
            "wrong-peer",
            "death",
            "late-death",
            "history",
            "late-intent",
            "runtime",
        ):
            with self.subTest(fault=fault):
                f, a, result = self.scenario(fault)
                self.assertFalse(result["complete"])
                self.assertEqual(result["phase"], "candidate-may-have-run")
                self.assertNotIn("publish", a.calls)
                self.assertFalse((f.root / SEALED["FILE"]).exists())

    def test_proof_drift_before_journal(self):
        f, _, result = self.scenario()
        self.assertTrue(result["complete"])
        path = f.root / SEALED["FILE"]
        raw = path.read_bytes()
        proof = json.loads(raw)["proof"]
        guard = SEALED["commit_guard"](f.root, proof, raw, lambda: None)
        guard("before-publish")
        path.write_bytes(raw + b" ")
        with self.assertRaises(ValueError):
            guard("before-publish")

    def test_auxiliary_proof_drift(self):
        f = self.fixture()

        class DriftAdapter(Adapter):
            def publish_metadata(self):
                result = super().publish_metadata()
                path = self.test.root / SEALED["FILE"]
                path.write_bytes(path.read_bytes() + b" ")
                return result

        a = DriftAdapter(f, None)
        result = CORE["exercise"](
            f.root, f.plan, f.reviewed, f.baseline_args, f.collect, a
        )
        self.assertFalse(result["complete"])
        self.assertEqual(result["phase"], "verified")
        self.assertNotIn("install", a.calls)
