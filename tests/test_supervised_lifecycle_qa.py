"""Real synthetic switch and journal, simulated service adapter."""

import runpy
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
CORE = runpy.run_path(str(HERE / "scripts/supervised-lifecycle-qa.py"))
FIXTURE = runpy.run_path(str(HERE / "tests/test_supervised_sealed_switch.py"))


class Adapter:
    """Record simulated actions, fail a selected acknowledgement."""

    def __init__(self, failure=None):
        self.calls = []
        self.failure = failure

    def step(self, name):
        """Do not actually touch a service or Telegram."""
        self.calls.append(name)
        return name != self.failure

    def admitted(self):
        return self.step("admitted")

    def start_candidate(self):
        return self.step("start")

    def native_acceptance(self):
        return self.step("native")

    def publish_metadata(self):
        return self.step("publish")

    def install_checker(self):
        return self.step("install-checker")

    def resume(self, role):
        return self.step("resume-" + role)

    def check_release(self):
        return self.step("check")


class LifecycleTests(unittest.TestCase):
    """Test actual fixture file switching and durable acceptance ordering."""

    def scenario(self, failure=None, saved=None):
        """Run one disposable attempt and return evidence."""
        folder = tempfile.TemporaryDirectory(prefix="svt-sealed-qa-")
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        plan, reviewed = FIXTURE["prepare"](root)
        adapter = Adapter(failure)
        if saved is None:
            saved = dict.fromkeys(CORE["AUX"]["ROLES"], "active")
        result = CORE["exercise"](root, plan, reviewed, saved, adapter)
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["automatic_recovery"])
        return root, plan, reviewed, adapter.calls, result

    def test_success_order(self):
        """No editor resume; checker timer is last."""
        root, plan, _, calls, result = self.scenario()
        self.assertTrue(result["complete"])
        self.assertEqual(result["phase"], "verified")
        self.assertEqual(
            calls,
            [
                "admitted",
                "start",
                "native",
                "publish",
                "install-checker",
                "resume-forecast",
                "resume-backup",
                "check",
                "resume-check",
            ],
        )
        self.assertEqual(CORE["SWITCH"]["installed"](root), plan["new"])

    def test_admission_failure(self):
        """No source change without explicit simulated admission."""
        root, plan, _, calls, result = self.scenario("admitted")
        self.assertFalse(result["complete"])
        self.assertEqual(result["phase"], "preboot")
        self.assertEqual(calls, ["admitted"])
        self.assertEqual(CORE["SWITCH"]["installed"](root), plan["old"])

    def test_start_and_delivery_failure(self):
        """After the boundary, failures leave the candidate pair intact."""
        for failure in ("start", "native"):
            root, plan, reviewed, calls, result = self.scenario(failure)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "candidate-may-have-run")
            self.assertNotIn("publish", calls)
            self.assertEqual(CORE["SWITCH"]["installed"](root), plan["new"])
            with self.assertRaises(ValueError):
                CORE["SWITCH"]["switch"](root, plan, reviewed, "old")

    def test_auxiliary_failures(self):
        """No old-pair restore or continued actions after auxiliary failure."""
        for failure in (
            "publish",
            "install-checker",
            "resume-forecast",
            "resume-backup",
            "check",
            "resume-check",
        ):
            root, plan, reviewed, calls, result = self.scenario(failure)
            self.assertFalse(result["complete"])
            self.assertEqual(result["phase"], "verified")
            self.assertEqual(calls[-1], failure)
            self.assertNotIn("resume-editor", calls)
            self.assertEqual(CORE["SWITCH"]["installed"](root), plan["new"])
            with self.assertRaises(ValueError):
                CORE["SWITCH"]["switch"](root, plan, reviewed, "old")

    def test_inactive_schedules(self):
        """Previously inactive timers remain inactive."""
        saved = dict(
            editor="active",
            forecast="inactive",
            backup="active",
            check="inactive",
        )
        _, _, _, calls, result = self.scenario(saved=saved)
        self.assertTrue(result["complete"])
        self.assertIn("check", calls)
        self.assertNotIn("resume-check", calls)
        self.assertNotIn("resume-forecast", calls)

    def test_no_retry_after_boundary(self):
        """An already crossed fixture cannot run the same attempt again."""
        root, plan, reviewed, _, _ = self.scenario("native")
        adapter = Adapter()
        saved = dict.fromkeys(CORE["AUX"]["ROLES"], "active")
        with self.assertRaises(ValueError):
            CORE["exercise"](root, plan, reviewed, saved, adapter)
        self.assertEqual(adapter.calls, [])


if __name__ == "__main__":
    unittest.main()
