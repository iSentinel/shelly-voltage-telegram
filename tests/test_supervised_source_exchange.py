"""Real Linux directory exchange, process death and no fallback."""

import errno
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/supervised-source-exchange.py"
EXCHANGE = runpy.run_path(str(SCRIPT))["exchange_directories"]


def identity(path):
    """Read the real filesystem device and inode."""
    info = path.stat()
    return info.st_dev, info.st_ino


class ExchangeTests(unittest.TestCase):
    """Only temporary directories, never installed release paths."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.current = root / "installed"
        self.stage = root / "work" / "candidate"
        self.current.mkdir()
        self.stage.mkdir(parents=True)
        (self.current / "VERSION").write_text("0.5.27-hw")
        (self.stage / "VERSION").write_text("0.5.29-hw")
        self.expected = (identity(self.current), identity(self.stage))

    def test_exchange_and_preboot_restore(self):
        """Both complete directories remain available after each exchange."""
        EXCHANGE(self.current, self.stage, self.expected)
        self.assertEqual(identity(self.current), self.expected[1])
        self.assertEqual(identity(self.stage), self.expected[0])
        self.assertEqual((self.current / "VERSION").read_text(), "0.5.29-hw")
        EXCHANGE(self.current, self.stage, self.expected[::-1])
        self.assertEqual(identity(self.current), self.expected[0])
        self.assertEqual((self.current / "VERSION").read_text(), "0.5.27-hw")

    def test_stale_and_symlink(self):
        """A stale reviewed identity or linked directory never exchanges."""
        with self.assertRaises(ValueError):
            EXCHANGE(self.current, self.stage, self.expected[::-1])
        link = self.stage.parent / "link"
        link.symlink_to(self.stage)
        with self.assertRaises(ValueError):
            EXCHANGE(self.current, link, self.expected)
        self.assertEqual(identity(self.current), self.expected[0])

    def test_kernel_reject_no_fallback(self):
        """An unsupported filesystem does not trigger alternate renames."""
        with (
            patch.dict(
                EXCHANGE.__globals__,
                {
                    "rename_exchange": self.unsupported,
                },
            ),
            self.assertRaises(OSError),
        ):
            EXCHANGE(self.current, self.stage, self.expected)
        self.assertEqual(identity(self.current), self.expected[0])
        self.assertEqual(identity(self.stage), self.expected[1])

    @staticmethod
    def unsupported(*_args):
        """Simulate unsupported kernel exchange."""
        raise OSError(errno.EOPNOTSUPP, "unsupported")

    def test_process_death_after_exchange(self):
        """Abrupt process exit before fsync leaves an observable whole pair."""
        child = """
import os,runpy,sys
from pathlib import Path
a,b=map(Path,sys.argv[2:])
ids=tuple((p.stat().st_dev,p.stat().st_ino) for p in (a,b))
runpy.run_path(sys.argv[1])["exchange_directories"](
    a,b,ids,lambda:os._exit(77))
"""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                child,
                str(SCRIPT),
                str(self.current),
                str(self.stage),
            ],
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, 77)
        self.assertEqual(identity(self.current), self.expected[1])
        self.assertEqual(identity(self.stage), self.expected[0])
        self.assertEqual((self.stage / "VERSION").read_text(), "0.5.27-hw")
        EXCHANGE(self.current, self.stage, self.expected[::-1])
        self.assertEqual(identity(self.current), self.expected[0])


if __name__ == "__main__":
    unittest.main()
