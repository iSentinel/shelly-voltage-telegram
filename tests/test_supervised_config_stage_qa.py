"""Root-only synthetic local configuration preservation regressions."""

import os
import runpy
import stat
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-config-stage-qa.py"))


@unittest.skipUnless(os.geteuid() == 0, "root ownership fixture required")
class ConfigStageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(
            prefix="svt-config-qa-", dir="/tmp"
        )
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.old = self.root / "old"
        self.new = self.root / "new"
        for path in (self.old, self.new):
            path.mkdir(mode=0o750)
            os.chown(path, 0, 991)
            path.chmod(0o750)
        self.secrets = self.old / "secrets"
        self.secrets.mkdir(mode=0o700)
        self.make_file(self.old / ".env", 0)
        for name in CORE["SECRET_NAMES"]:
            self.make_file(self.secrets / name, 10001)

    def make_file(self, path, uid):
        path.write_bytes(b"synthetic-" + path.name.encode())
        os.chown(path, uid, uid)
        path.chmod(0o600)

    def test_preserve_synthetic_files(self):
        self.assertIs(CORE["exercise"](self.root), True)
        for relative in (
            ".env",
            *["secrets/" + n for n in CORE["SECRET_NAMES"]],
        ):
            old, new = self.old / relative, self.new / relative
            self.assertEqual(old.read_bytes(), new.read_bytes())
            self.assertNotEqual(old.stat().st_ino, new.stat().st_ino)
            self.assertEqual(old.stat().st_uid, new.stat().st_uid)
            self.assertEqual(old.stat().st_gid, new.stat().st_gid)
            self.assertEqual(stat.S_IMODE(new.stat().st_mode), 0o600)
        self.assertEqual(
            stat.S_IMODE((self.new / "secrets").stat().st_mode), 0o700
        )

    def test_source_symlink(self):
        path = self.old / ".env"
        path.unlink()
        path.symlink_to(self.secrets / "telegram_token")
        with self.assertRaises(OSError):
            CORE["exercise"](self.root)
        self.assertFalse((self.new / ".env").exists())

    def test_hardlink(self):
        os.link(self.old / ".env", self.root / "other")
        with self.assertRaises(ValueError):
            CORE["exercise"](self.root)

    def test_bad_mode(self):
        (self.old / ".env").chmod(0o644)
        with self.assertRaises(ValueError):
            CORE["exercise"](self.root)

    def test_extra_secret(self):
        self.make_file(self.secrets / "extra", 10001)
        with self.assertRaises(ValueError):
            CORE["exercise"](self.root)

    def test_destination_collision(self):
        (self.new / ".env").symlink_to(self.root / "absent")
        with self.assertRaises(ValueError):
            CORE["exercise"](self.root)
        self.assertFalse((self.new / "secrets").exists())

    def test_foreign_root(self):
        with self.assertRaises(ValueError):
            CORE["exercise"](Path("/opt/shelly-voltage"))
