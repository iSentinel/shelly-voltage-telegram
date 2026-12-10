"""Root-only synthetic metadata publication; no private receipt inputs."""

import json
import os
import runpy
import tempfile
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-version-projection.py"
    )
)
OLD = ("0.5.27-hw", "sha256:" + "a" * 64)
NEW = ("0.5.29-hw", "sha256:" + "b" * 64)


@unittest.skipUnless(
    os.geteuid() == os.getegid() == 0, "root fixture required"
)
class ProjectionTests(unittest.TestCase):
    """All records are fabricated version and digest values."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(
            prefix="svt-projection-qa-", dir="/run"
        )
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.path = self.root / "deployed.json"

    def publish(self, old, new, observed=None):
        """Exercise compare and replace with independent observations."""
        CORE["publish"](
            self.root, old, new, new if observed is None else observed
        )

    def test_roundtrip(self):
        """Only version and digest are exposed; old open fd stays old."""
        self.publish(None, OLD)
        with self.path.open("rb") as old:
            self.publish(OLD, NEW)
            self.assertEqual(old.read(), CORE["encode"](*OLD))
        self.assertEqual(
            json.loads(self.path.read_bytes()),
            dict(version=NEW[0], digest=NEW[1]),
        )
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o644)

    def test_mismatch(self):
        """Wrong prior value or accepted pair cannot replace old value."""
        self.publish(None, OLD)
        with self.assertRaises(ValueError):
            self.publish(None, NEW)
        with self.assertRaises(ValueError):
            self.publish(OLD, NEW, OLD)
        self.assertEqual(self.path.read_bytes(), CORE["encode"](*OLD))

    def test_linked_or_modified(self):
        """Reject links, unsafe mode and noncanonical prior content."""
        self.publish(None, OLD)
        other = self.root / "other"
        os.link(self.path, other)
        with self.assertRaises(ValueError):
            self.publish(OLD, NEW)
        other.unlink()
        self.path.chmod(0o666)
        with self.assertRaises(ValueError):
            self.publish(OLD, NEW)
        self.path.chmod(0o644)
        self.path.write_bytes(self.path.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            self.publish(OLD, NEW)
        self.path.unlink()
        self.path.symlink_to(other)
        with self.assertRaises(OSError):
            self.publish(None, NEW)

    def test_invalid_fields(self):
        """Do not project an unpinned digest or unsupported version."""
        for pair in (("latest", NEW[1]), (NEW[0], "latest")):
            with self.assertRaises(ValueError):
                self.publish(None, pair)
        self.assertFalse(self.path.exists())

    def test_unsafe_directory(self):
        """Reject a writable metadata namespace."""
        self.root.chmod(0o777)
        with self.assertRaises(ValueError):
            self.publish(None, NEW)
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
