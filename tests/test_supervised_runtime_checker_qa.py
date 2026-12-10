"""Disposable projection binding with synthetic runtime observations."""

import os
import runpy
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-runtime-checker-qa.py"))


@unittest.skipUnless(os.geteuid() == 0, "root fixture required")
class RuntimeCheckerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(
            prefix="svt-projection-qa-", dir="/run"
        )
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.expected = dict(
            version="0.5.29-hw",
            digest="sha256:" + "a" * 64,
            image_id="sha256:" + "b" * 64,
        )
        self.identity = dict(
            container_id="c" * 64,
            invocation="d" * 32,
            image_id=self.expected["image_id"],
        )
        self.name = "svt-runtime-qa-abcdefgh"
        self.capture = patch.dict(
            CORE["RUNTIME"], {"capture": lambda *args: self.identity.copy()}
        )
        self.capture.start()
        self.addCleanup(self.capture.stop)
        self.prepare_evidence()

    def prepare_evidence(self):
        signed = (
            ROOT / "systemd/shelly-voltage-update-check.service"
        ).read_bytes()
        name = "svt-checker-qa-ubnldxwl"
        now = datetime.now(timezone.utc)
        self.evidence = dict(
            signed=signed,
            name=name,
            raw=CORE["projected_unit"](signed, name, self.folder),
            before=CORE["CHECK"]["expected_properties"](name),
            after=CORE["CHECK"]["expected_properties"](name, "e" * 32),
            bounds=(now, now),
            report=dict(
                checked_at=now.isoformat(),
                installed="0.5.29-hw",
                latest="0.5.29-hw",
                available=False,
                auto_install=False,
                release_url=(
                    "https://github.com/iSentinel/shelly-voltage-telegram/"
                    "releases/tag/v0.5.29-hw"
                ),
            ),
        )

    def publish(self):
        return CORE["publish"](self.name, self.expected, self.folder, None)

    def accept(self):
        return CORE["accept"](
            self.name, self.expected, self.identity, self.folder, self.evidence
        )

    def test_chain(self):
        self.assertEqual(self.publish(), self.identity)
        result = self.accept()
        self.assertTrue(result["complete"])
        self.assertFalse(result["production_authorized"])

    def test_tempfile_underscore_name(self):
        renamed = self.folder.with_name(
            "svt-projection-qa-" + self.folder.name[-7:] + "_"
        )
        self.folder.rename(renamed)
        try:
            raw = CORE["projected_unit"](
                self.evidence["signed"], self.evidence["name"], renamed
            )
            self.assertIn(str(renamed).encode(), raw)
        finally:
            renamed.rename(self.folder)

    def test_projection_drift(self):
        self.publish()
        (self.folder / "deployed.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.accept()

    def test_wrong_credential(self):
        self.publish()
        self.evidence["raw"] = CORE["CHECK"]["qa_unit"](
            self.evidence["signed"], self.evidence["name"]
        )
        with self.assertRaises(ValueError):
            self.accept()

    def test_runtime_drift(self):
        self.publish()
        with (
            patch.dict(
                CORE["RUNTIME"],
                {"capture": lambda *args: dict(self.identity, pid=1)},
            ),
            self.assertRaises(ValueError),
        ):
            self.accept()
