"""Actual flock lifetime around synthetic admission observations."""

import fcntl
import os
import runpy
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-locked-review.py"))
FIXTURE = runpy.run_path(str(ROOT / "tests/test_supervised_admission.py"))


class LockedReviewTests(unittest.TestCase):
    """Use private temporary files, never Production locks."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="svt-review-qa-")
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.operator, self.updater = CORE["qa_paths"](self.root)
        for path in (self.operator, self.updater):
            path.touch(mode=0o600)
        fixture = FIXTURE["AdmissionTests"]()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.args = fixture.args()[:5]

    def collect(self):
        """Check actual contention during collection of synthetic evidence."""
        for path in (self.operator, self.updater):
            with (
                path.open("rb+") as stream,
                self.assertRaises(BlockingIOError),
            ):
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        data = FIXTURE["snapshot"](self.fixture.plan, self.fixture.baseline)
        for key in ("operator_lock_held", "updater_lock_held"):
            del data["prerequisites"][key]
        return data

    def test_review_and_release(self):
        """Both actual locks are held during collection, released afterward."""
        result = CORE["locked_review"](self.root, self.args, self.collect)
        self.assertEqual(result["disposition"], "review_sealed_preboot")
        self.assertFalse(result["production_authorized"])
        with CORE["lease"](self.operator), CORE["lease"](self.updater):
            pass

    def test_busy_second(self):
        """Failure to acquire updater unwinds the operator lease."""
        with CORE["lease"](self.updater):
            with self.assertRaises(BlockingIOError):
                CORE["locked_review"](self.root, self.args, self.collect)
            with CORE["lease"](self.operator):
                pass

    def test_replaced_inode(self):
        """Detect a replaced pathname even while the old inode is locked."""

        def collect():
            """Simulate independent QA pathname replacement."""
            data = self.collect()
            self.operator.rename(self.root / "retired")
            self.operator.touch(mode=0o600)
            return data

        with self.assertRaises(ValueError):
            CORE["locked_review"](self.root, self.args, collect)

    def test_forged_flags(self):
        """Caller-provided lock assertions are never accepted."""

        def collect():
            """Inject a caller assertion."""
            data = self.collect()
            data["prerequisites"]["operator_lock_held"] = True
            return data

        with self.assertRaises(ValueError):
            CORE["locked_review"](self.root, self.args, collect)

    def test_missing_and_linked(self):
        """Never recreate missing or linked lock files."""
        self.operator.unlink()
        with self.assertRaises(FileNotFoundError):
            CORE["locked_review"](self.root, self.args, self.collect)
        self.assertFalse(self.operator.exists())
        os.link(self.updater, self.operator)
        with self.assertRaises(ValueError):
            CORE["locked_review"](self.root, self.args, self.collect)


if __name__ == "__main__":
    unittest.main()
