"""Exact signed unit and fresh read-only checker report regressions."""

import runpy
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(ROOT / "scripts/supervised-checker-contract-qa.py"))


class CheckerContractTests(unittest.TestCase):
    """Validate only review evidence, with no service or network actions."""

    def setUp(self):
        """Prepare a signed unit and independently bounded fixture."""
        self.raw = (
            ROOT / "systemd/shelly-voltage-update-check.service"
        ).read_bytes()
        self.now = datetime(2026, 12, 10, 7, tzinfo=timezone.utc)
        self.report = {
            "checked_at": self.now.isoformat(),
            "installed": "0.5.29-hw",
            "latest": "0.5.29-hw",
            "available": False,
            "release_url": (
                "https://github.com/iSentinel/shelly-voltage-telegram/"
                "releases/tag/v0.5.29-hw"
            ),
            "auto_install": False,
        }

    def validate(self, report):
        """Use independently captured invocation boundaries."""
        return CORE["validate_status"](
            report,
            "0.5.29-hw",
            self.now - timedelta(seconds=1),
            self.now + timedelta(seconds=1),
        )

    def test_exact_derivation(self):
        """Verify the reviewed one-line change."""
        derived = CORE["derive_unit"](self.raw)
        self.assertEqual(derived, self.raw.replace(CORE["OLD"], CORE["NEW"]))

    def test_modified_units_refused(self):
        """Reject any modified signed input."""
        for raw in (
            self.raw + b"\n",
            self.raw.replace(b"DynamicUser=yes", b"DynamicUser=no"),
            self.raw.replace(CORE["OLD"], CORE["NEW"]),
        ):
            with self.subTest(raw=raw[-32:]), self.assertRaises(ValueError):
                CORE["derive_unit"](raw)

    def test_fresh_status(self):
        """Accept the exact current release."""
        self.assertTrue(self.validate(self.report))

    def test_newer_release(self):
        """Accept a consistent newer release observation."""
        report = dict(self.report, latest="0.5.30-hw", available=True)
        report["release_url"] = report["release_url"].replace(
            "0.5.29", "0.5.30"
        )
        self.assertTrue(self.validate(report))

    def test_fail_closed_report(self):
        """Refuse stale or malformed evidence."""
        for fields in (
            {"installed": "0.5.27-hw"},
            {"auto_install": 0},
            {"auto_install": True},
            {"available": 0},
            {"available": True},
            {"latest": "0.05.29-hw"},
            {"release_url": "https://example.invalid"},
            {"checked_at": (self.now - timedelta(minutes=1)).isoformat()},
            {"checked_at": (self.now + timedelta(minutes=1)).isoformat()},
            {"checked_at": self.now.replace(tzinfo=None).isoformat()},
            {"unexpected": "field"},
        ):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                self.validate(dict(self.report, **fields))

    def test_missing_fields(self):
        """Require every signed checker status field."""
        for field in self.report:
            report = dict(self.report)
            del report[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.validate(report)


if __name__ == "__main__":
    unittest.main()
