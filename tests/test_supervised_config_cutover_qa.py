"""Exercise a single dual-lock configured source exchange and journal."""

import fcntl
import os
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-config-cutover-qa.py"))
SWITCH = CORE["SWITCH"]
FIXTURE = runpy.run_path(str(ROOT / "tests/test_supervised_sealed_switch.py"))
ADMISSION = runpy.run_path(str(ROOT / "tests/test_supervised_admission.py"))


@unittest.skipUnless(os.geteuid() == 0, "root fixture required")
class ConfigCutoverTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(
            prefix="svt-sealed-qa-", dir="/tmp"
        )
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.plan = FIXTURE["fixture"](self.root)
        self.prepare_sources()
        self.plan["intents"] = ("synthetic-photo", "synthetic-recovery")
        self.plan["admission"] = CORE["admission_plan"](self.plan)
        self.reviewed = SWITCH["plan_digest"](self.plan)
        journal = SWITCH["JOURNAL"]
        path = self.root / "transaction.json"
        journal["initialize"](path, self.plan["token"], self.reviewed)
        journal["advance"](
            path, self.plan["token"], self.reviewed, "staged", "preboot"
        )
        self.baseline = ADMISSION["baseline_fixture"](self.plan, self.reviewed)
        base = self.root / "baseline.json"
        digest = CORE["ADMISSION"]["BASE"]["save"](base, self.baseline)
        self.baseline_args = (base, digest)
        folder = self.root / "svt-review-qa-locks"
        folder.mkdir(mode=0o700)
        self.locks = CORE["REVIEW"]["qa_paths"](folder)
        for lock in self.locks:
            lock.touch(mode=0o600)

    def prepare_sources(self):
        for side, folder in (("old", "live"), ("new", "stage")):
            source = self.root / folder / "source"
            os.chown(source, 0, 991)
            source.chmod(0o750)
            scripts = source / "scripts"
            scripts.mkdir(mode=0o710)
            os.chown(scripts, 0, 991)
            scripts.chmod(0o710)
            (scripts / "helper.py").write_text(side)
            self.plan[side]["source"] = SWITCH["source_digest"](source)
        source = self.root / "live/source"
        secrets = source / "secrets"
        secrets.mkdir(mode=0o700)
        (source / ".env").write_text("synthetic env")
        (source / ".env").chmod(0o600)
        for name in CORE["CONFIG"]["CONFIG"]["SECRET_NAMES"]:
            file = secrets / name
            file.write_text("synthetic data")
            os.chown(file, 10001, 10001)
            file.chmod(0o600)

    def collect(self):
        for lock in self.locks:
            with (
                lock.open("rb+") as stream,
                self.assertRaises(BlockingIOError),
            ):
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        observation = ADMISSION["snapshot"](
            self.plan["admission"], self.baseline
        )
        for flag in (
            "operator_lock_held",
            "updater_lock_held",
            "config_qualified",
        ):
            del observation["prerequisites"][flag]
        return observation

    def run_cutover(self, collect=None):
        return CORE["exercise"](
            self.root,
            self.plan,
            self.reviewed,
            self.baseline_args,
            collect or self.collect,
        )

    def test_complete_exchange(self):
        result = self.run_cutover()
        self.assertTrue(result["switched"])
        self.assertFalse(result["production_authorized"])
        self.assertEqual(result["phase"], "candidate-may-have-run")
        self.assertEqual(
            SWITCH["installed"](self.root, True), self.plan["new"]
        )
        self.assertEqual(
            (self.root / "live/source/.env").read_text(), "synthetic env"
        )
        with self.assertRaises(ValueError):
            self.run_cutover()

    def test_hold_no_exchange(self):
        def collect():
            observation = self.collect()
            observation["jobs"] = ["synthetic queued"]
            return observation

        self.assertFalse(self.run_cutover(collect)["switched"])
        self.assertEqual(
            SWITCH["installed"](self.root, True), self.plan["old"]
        )

    def test_config_drift(self):
        def collect():
            observation = self.collect()
            (self.root / "stage/source/.env").write_text("changed")
            return observation

        with self.assertRaises(ValueError):
            self.run_cutover(collect)
        self.assertEqual(
            SWITCH["installed"](self.root, True), self.plan["old"]
        )

    def test_pair_drift(self):
        def collect():
            observation = self.collect()
            (self.root / "stage/source/scripts/helper.py").write_text(
                "foreign"
            )
            return observation

        with self.assertRaises(ValueError):
            self.run_cutover(collect)
        self.assertEqual(
            SWITCH["installed"](self.root, True), self.plan["old"]
        )

    def inject_boundary(self, fault):
        """Inject a fault inside the actual switch, not before admission."""
        original = SWITCH["switch"]

        def wrapped(root, plan, reviewed, target, checkpoint):
            def observe(point):
                for lock in self.locks:
                    with (
                        lock.open("rb+") as stream,
                        self.assertRaises(BlockingIOError),
                    ):
                        fcntl.flock(
                            stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB
                        )
                fault(point)
                checkpoint(point)

            return original(root, plan, reviewed, target, observe)

        return patch.dict(SWITCH, switch=wrapped)

    def assert_preboot(self):
        self.assertEqual(
            SWITCH["phase"](self.root, self.plan, self.reviewed), "preboot"
        )

    def test_config_after_exchange(self):
        def fault(point):
            if point == "source":
                (self.root / "live/source/.env").write_text("foreign")

        with self.inject_boundary(fault), self.assertRaises(ValueError):
            self.run_cutover()
        self.assert_preboot()

    def test_lock_replaced_before_journal(self):
        def fault(point):
            if point == "before-journal":
                self.locks[0].rename(self.locks[0].with_suffix(".old"))
                self.locks[0].touch(mode=0o600)

        with self.inject_boundary(fault), self.assertRaises(ValueError):
            self.run_cutover()
        self.assert_preboot()

    def test_parent_replaced_after_exchange(self):
        def fault(point):
            if point == "source":
                (self.root / "stage").rename(self.root / "retired")
                (self.root / "stage").mkdir(mode=0o700)

        with self.inject_boundary(fault), self.assertRaises(ValueError):
            self.run_cutover()
        self.assert_preboot()

    def test_unchecked_switch_denied(self):
        with self.assertRaises(ValueError):
            SWITCH["switch"](self.root, self.plan, self.reviewed, "new")
        self.assert_preboot()

    def test_busy_no_stage(self):
        with (
            CORE["REVIEW"]["lease"](self.locks[1]),
            self.assertRaises(BlockingIOError),
        ):
            self.run_cutover()
        self.assertFalse((self.root / "stage/source/.env").exists())
