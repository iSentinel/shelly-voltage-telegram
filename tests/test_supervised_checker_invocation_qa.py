"""Exercise isolated checker invocation evidence and fail-closed gates."""

import runpy
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(
    str(ROOT / "scripts/supervised-checker-invocation-qa.py")
)


class InvocationTests(unittest.TestCase):
    def setUp(self):
        self.signed = (
            ROOT / "systemd/shelly-voltage-update-check.service"
        ).read_bytes()
        self.name = "svt-checker-qa-ubnldxwl"
        self.before = CORE["expected_properties"](self.name)
        self.after = CORE["expected_properties"](
            self.name, "9c190006ca454532b228b8bb8e8dc8bb"
        )
        now = datetime(2026, 12, 10, 6, 5, 19, tzinfo=timezone.utc)
        self.bounds = (now, now + timedelta(seconds=1))
        self.report = {
            "checked_at": now.isoformat(),
            "installed": "0.5.29-hw",
            "latest": "0.5.29-hw",
            "available": False,
            "auto_install": False,
            "release_url": (
                "https://github.com/iSentinel/shelly-voltage-telegram/"
                "releases/tag/v0.5.29-hw"
            ),
        }
        self.raw = CORE["qa_unit"](self.signed, self.name)

    def accept_checker(self, **changes):
        values = dict(
            signed=self.signed,
            name=self.name,
            raw=self.raw,
            before=self.before,
            after=self.after,
            report=self.report,
            bounds=self.bounds,
            version="0.5.29-hw",
        )
        values.update(changes)
        return CORE["accept_invocation"](**values)

    def test_complete_invocation(self):
        self.assertIs(self.accept_checker(), True)

    def test_wrong_unit(self):
        for raw in (self.signed, self.raw + b"\n"):
            with self.assertRaises(ValueError):
                self.accept_checker(raw=raw)
        with self.assertRaises(ValueError):
            self.accept_checker(name="shelly-voltage-update-check")

    def test_dirty_before(self):
        for changes in (
            {"InvocationID": self.after["InvocationID"]},
            {"ActiveState": "active"},
            {"Result": "exit-code"},
            {"DropInPaths": "/run/foreign.conf"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.accept_checker(before=dict(self.before, **changes))

    def test_failed_or_foreign_after(self):
        for changes in (
            {"InvocationID": ""},
            {"InvocationID": "0" * 32},
            {"ExecMainStatus": "1"},
            {"ExecMainCode": "2"},
            {"Result": "exit-code"},
            {"DynamicUser": "no"},
            {"DropInPaths": "/run/foreign.conf"},
            {"NeedDaemonReload": "yes"},
            {"FragmentPath": "/etc/systemd/system/foreign.service"},
            {"SubState": "running"},
            {"Unknown": "value"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.accept_checker(after=dict(self.after, **changes))

    def test_stale_or_malformed_report(self):
        for changes in (
            {"checked_at": "2026-12-09T06:05:19+00:00"},
            {"auto_install": True},
            {"installed": "0.5.27-hw"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.accept_checker(report=dict(self.report, **changes))
