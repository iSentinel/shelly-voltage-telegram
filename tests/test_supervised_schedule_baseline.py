"""Private immutable baseline filesystem and validation regressions."""

import copy
import runpy
import tempfile
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-schedule-baseline.py"
    )
)


def record():
    """Create synthetic same-boot timer and service evidence."""
    roles = CORE["ROLES"]
    return {
        "schema": 1,
        "token": "qa-baseline",
        "plan_sha256": "a" * 64,
        "boot_id": "12345678-1234-1234-1234-123456789abc",
        "container_id": "b" * 64,
        "timers": {
            k: {
                "state": "active",
                "enablement": "disabled" if k == "editor" else "enabled",
            }
            for k in roles
        },
        "services": {
            k: {
                "state": "inactive",
                "result": "success",
                "main_pid": 0,
                "control_pid": 0,
                "invocation": "c" * 32 + ":10:12",
            }
            for k in roles
        },
    }


class BaselineTests(unittest.TestCase):
    """Only private temporary fixtures."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "schedule.json"
        self.record = record()

    def read(self, digest, **changes):
        """Use independently bound transaction and boot identities."""
        values = {
            k: self.record[k]
            for k in ("token", "plan_sha256", "boot_id", "container_id")
        }
        values.update(changes)
        return CORE["load"](self.path, digest, **values)

    def test_immutable_roundtrip(self):
        """Active disabled editor remains distinguishable from enabled."""
        digest = CORE["save"](self.path, self.record)
        self.assertEqual(self.read(digest), self.record)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            CORE["save"](self.path, self.record)

    def test_foreign_identities(self):
        """Reject cross-boot and unrelated transaction/container records."""
        digest = CORE["save"](self.path, self.record)
        for key, value in (
            ("boot_id", "00000000-0000-0000-0000-000000000000"),
            ("container_id", "d" * 64),
            ("token", "qa-other-token"),
            ("plan_sha256", "e" * 64),
        ):
            with self.assertRaises(ValueError):
                self.read(digest, **{key: value})

    def test_tamper(self):
        """Changes to baseline bytes cannot match the reviewed digest."""
        digest = CORE["save"](self.path, self.record)
        self.path.write_bytes(self.path.read_bytes() + b" ")
        with self.assertRaises(ValueError):
            self.read(digest)

    def test_invalid_observation(self):
        """Missing roles, unknown enablement and malformed service deny."""
        for field, value in (
            ("state", "activating"),
            ("enablement", "masked"),
        ):
            bad = copy.deepcopy(self.record)
            bad["timers"]["editor"][field] = value
            with self.assertRaises(ValueError):
                CORE["encode"](bad)
        bad = copy.deepcopy(self.record)
        del bad["services"]["backup"]
        with self.assertRaises(ValueError):
            CORE["encode"](bad)
        bad = copy.deepcopy(self.record)
        bad["services"]["editor"]["main_pid"] = False
        with self.assertRaises(ValueError):
            CORE["encode"](bad)

    def test_unsafe_record(self):
        """Unsafe permissions or a symlink cannot be used for recovery."""
        digest = CORE["save"](self.path, self.record)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            self.read(digest)
        self.path.chmod(0o600)
        other = self.path.with_name("other")
        self.path.rename(other)
        self.path.symlink_to(other)
        with self.assertRaises(OSError):
            self.read(digest)


if __name__ == "__main__":
    unittest.main()
