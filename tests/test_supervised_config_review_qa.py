"""Real dual locks, synthetic configuration, and review-only admission."""

import fcntl
import os
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-config-review-qa.py"))
CONFIG = runpy.run_path(str(ROOT / "tests/test_supervised_config_stage_qa.py"))
ADMISSION = runpy.run_path(str(ROOT / "tests/test_supervised_admission.py"))


@unittest.skipUnless(os.geteuid() == 0, "root fixture required")
class ConfigReviewTests(unittest.TestCase):
    def setUp(self):
        fixture = CONFIG["ConfigStageTests"]()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.root, self.old, self.new = fixture.root, fixture.old, fixture.new
        for path in (self.old, self.new):
            scripts = path / "scripts"
            scripts.mkdir(mode=0o710)
            os.chown(scripts, 0, 991)
            scripts.chmod(0o710)
        locks = self.root / "svt-review-qa-locks"
        locks.mkdir(mode=0o700)
        self.locks = CORE["REVIEW"]["qa_paths"](locks)
        for lock in self.locks:
            lock.touch(mode=0o600)
        self.admission = ADMISSION["AdmissionTests"]()
        self.admission.setUp()
        self.addCleanup(self.admission.doCleanups)
        self.calls = 0

    def collect(self):
        """Assert actual lock contention for each observation."""
        self.calls += 1
        for lock in self.locks:
            with (
                lock.open("rb+") as stream,
                self.assertRaises(BlockingIOError),
            ):
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        observation = ADMISSION["snapshot"](
            self.admission.plan, self.admission.baseline
        )
        flags = observation["prerequisites"]
        for key in (
            "operator_lock_held",
            "updater_lock_held",
            "config_qualified",
        ):
            del flags[key]
        return observation

    def review(self, collect=None):
        return CORE["exercise"](
            self.root, self.admission.args()[:5], collect or self.collect
        )

    def test_locked_config_review(self):
        result = self.review()
        self.assertEqual(result["disposition"], "review_sealed_preboot")
        self.assertFalse(result["production_authorized"])
        self.assertEqual(self.calls, 2)
        self.assertEqual(
            (self.old / ".env").read_bytes(), (self.new / ".env").read_bytes()
        )
        with self.assertRaises(ValueError):
            self.review()

    def test_content_drift(self):
        def collect():
            observation = self.collect()
            (self.new / ".env").write_bytes(b"drift")
            return observation

        with self.assertRaises(ValueError):
            self.review(collect)

    def test_replaced_directory(self):
        def collect():
            observation = self.collect()
            secrets = self.old / "secrets"
            secrets.rename(self.old / "retired")
            secrets.mkdir(mode=0o700)
            return observation

        with self.assertRaises(ValueError):
            self.review(collect)

    def test_permission_drift(self):
        def collect():
            observation = self.collect()
            (self.new / "scripts").chmod(0o755)
            return observation

        with self.assertRaises(ValueError):
            self.review(collect)

    def test_forged_configuration(self):
        def collect():
            observation = self.collect()
            observation["prerequisites"]["config_qualified"] = True
            return observation

        with self.assertRaises(ValueError):
            self.review(collect)

    def test_busy_lock_no_stage(self):
        with (
            CORE["REVIEW"]["lease"](self.locks[1]),
            self.assertRaises(BlockingIOError),
        ):
            self.review()
        self.assertFalse((self.new / ".env").exists())
        self.assertEqual(self.calls, 0)
