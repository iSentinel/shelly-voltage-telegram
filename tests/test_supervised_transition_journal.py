"""Real private journal writes and subprocess interruption boundaries."""

import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/supervised-transition-journal.py"
JOURNAL = runpy.run_path(str(SCRIPT))
TOKEN, PLAN = "qa-transition-test", "a" * 64


class JournalTests(unittest.TestCase):
    """Use temporary private evidence only, not installed state."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "transaction.json"
        JOURNAL["initialize"](self.path, TOKEN, PLAN)

    def phase(self):
        """Read the independently bound current phase."""
        return JOURNAL["read_phase"](self.path, TOKEN, PLAN)

    def move(self, old, new):
        """Exercise a real atomic phase update."""
        JOURNAL["advance"](self.path, TOKEN, PLAN, old, new)

    def test_forward_only(self):
        """Once a candidate may run, the previous pair is out of scope."""
        self.move("staged", "preboot")
        self.move("preboot", "candidate-may-have-run")
        for old, new in (
            ("candidate-may-have-run", "preboot"),
            ("preboot", "previous-pair-restored"),
        ):
            with self.assertRaises(ValueError):
                self.move(old, new)
        self.move("candidate-may-have-run", "verified")
        self.assertEqual(self.phase(), "verified")

    def test_preboot_restore_terminal(self):
        """Previous-pair restoration is terminal for this token."""
        self.move("staged", "preboot")
        self.move("preboot", "previous-pair-restored")
        with self.assertRaises(ValueError):
            self.move("previous-pair-restored", "candidate-may-have-run")
        self.assertEqual(self.phase(), "previous-pair-restored")

    def test_identity_and_no_overwrite(self):
        """Reject foreign identity and repeated initialization."""
        with self.assertRaises(FileExistsError):
            JOURNAL["initialize"](self.path, TOKEN, PLAN)
        for token, digest in (("qa-other-token", PLAN), (TOKEN, "b" * 64)):
            with self.assertRaises(ValueError):
                JOURNAL["read_phase"](self.path, token, digest)
        self.assertEqual(self.phase(), "staged")

    def test_noncanonical_and_linked(self):
        """Reject ambiguous bytes, permissions and hard-linked evidence."""
        raw = self.path.read_bytes()
        self.path.write_bytes(raw + b" ")
        with self.assertRaises(ValueError):
            self.phase()
        self.path.write_bytes(raw)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.phase()
        self.path.chmod(0o600)
        os.link(self.path, self.path.with_name("other"))
        with self.assertRaises(ValueError):
            self.phase()

    def interrupt(self, point):
        """Exit without Python cleanup on an actual journal write boundary."""
        child = """
import os,runpy,sys
from pathlib import Path
script,path,token,digest,point=sys.argv[1:]
def die(at):
    if at==point:
        os._exit(77)
runpy.run_path(script)["advance"](
    Path(path),token,digest,"preboot","candidate-may-have-run",die)
"""
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                child,
                str(SCRIPT),
                str(self.path),
                TOKEN,
                PLAN,
                point,
            ],
            check=False,
            timeout=10,
        )
        self.assertEqual(result.returncode, 77)

    def test_interruption_before_publish(self):
        """Preboot remains visible if the new record was not installed."""
        self.move("staged", "preboot")
        self.interrupt("before-publish")
        self.assertEqual(self.phase(), "preboot")
        self.move("preboot", "previous-pair-restored")

    def test_interruption_after_publish(self):
        """The visible candidate boundary never permits previous restore."""
        self.move("staged", "preboot")
        self.interrupt("after-publish")
        self.assertEqual(self.phase(), "candidate-may-have-run")
        with self.assertRaises(ValueError):
            self.move("preboot", "previous-pair-restored")
        self.move("candidate-may-have-run", "verified")


if __name__ == "__main__":
    unittest.main()
