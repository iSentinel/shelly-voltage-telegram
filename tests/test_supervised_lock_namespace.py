"""Root-only sticky namespace rehearsal, never the actual /run/lock."""

import os
import runpy
import subprocess
import tempfile
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-lock-namespace.py"
    )
)


@unittest.skipUnless(
    os.geteuid() == os.getegid() == 0, "root fixture required"
)
class NamespaceTests(unittest.TestCase):
    """Use a private parent and disposable sticky directory."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(
            prefix="svt-lock-namespace-", dir="/run"
        )
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "lock"
        self.path.mkdir()
        self.path.chmod(0o1777)
        self.operator, self.updater = (
            self.path / name for name in CORE["NAMES"]
        )

    def external(self, path):
        """Use the same shell lock primitive as the released updater."""
        return subprocess.run(
            ["flock", "-n", str(path), "true"], check=False, timeout=3
        ).returncode

    def test_absent_create_and_reuse(self):
        """First creation matches updater flock and later retains inodes."""
        with CORE["dual_lease"](self.path) as check:
            check()
            self.assertEqual(self.external(self.operator), 1)
            self.assertEqual(self.external(self.updater), 1)
            original = [p.stat().st_ino for p in (self.operator, self.updater)]
        with CORE["dual_lease"](self.path):
            self.assertEqual(
                [p.stat().st_ino for p in (self.operator, self.updater)],
                original,
            )
        self.assertEqual(self.external(self.updater), 0)

    def test_existing_updater_contention(self):
        """A pre-existing updater file is retained on contention."""
        import fcntl

        self.updater.touch(mode=0o600)
        before = self.updater.stat().st_ino
        with self.updater.open("rb+") as stream:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
            with (
                self.assertRaises(BlockingIOError),
                CORE["dual_lease"](self.path),
            ):
                self.fail("busy updater admitted")
            self.assertEqual(self.external(self.operator), 0)
        self.assertEqual(self.updater.stat().st_ino, before)

    def test_untrusted_precreation(self):
        """A foreign owner or linked path is not repaired or replaced."""
        self.updater.touch(mode=0o600)
        os.chown(self.updater, 10001, 10001)
        original = self.updater.stat().st_ino
        with self.assertRaises(ValueError), CORE["dual_lease"](self.path):
            self.fail("foreign owner admitted")
        self.assertEqual(self.updater.stat().st_ino, original)
        self.updater.unlink()
        self.updater.symlink_to(self.operator)
        with self.assertRaises(OSError), CORE["dual_lease"](self.path):
            self.fail("linked lock admitted")

    def test_namespace_replacement(self):
        """A swapped namespace is detected by the explicit boundary check."""
        with (
            self.assertRaises(ValueError),
            CORE["dual_lease"](self.path) as check,
        ):
            self.path.rename(self.path.with_name("retired"))
            self.path.mkdir()
            self.path.chmod(0o1777)
            check()

    def test_unsafe_mode(self):
        """An unreviewed nonsticky namespace cannot create files."""
        self.path.chmod(0o777)
        with self.assertRaises(ValueError), CORE["dual_lease"](self.path):
            self.fail("unsafe namespace admitted")
        self.assertFalse(self.operator.exists())


if __name__ == "__main__":
    unittest.main()
