"""Auxiliary scheduling policy regressions on synthetic observations."""

import runpy
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-auxiliary-policy.py"
    )
)


def observation(state="inactive", result="success", invocation="qa-1"):
    """Return a complete synthetic service observation."""
    return dict(
        state=state,
        result=result,
        main_pid=0,
        control_pid=0,
        invocation=invocation,
    )


class AuxiliaryTests(unittest.TestCase):
    """No systemd actions or live admission."""

    def setUp(self):
        self.saved = dict(
            editor="active",
            forecast="active",
            backup="inactive",
            check="active",
        )
        self.timers = dict.fromkeys(self.saved, "inactive")
        self.before = {k: observation() for k in self.saved}
        self.after = {k: observation() for k in self.saved}

    def ready(self, jobs=None, execs=None):
        """Evaluate complete evidence with optional outstanding work."""
        return CORE["drain_ready"](
            self.saved,
            self.timers,
            self.before,
            self.after,
            [] if jobs is None else jobs,
            [] if execs is None else execs,
        )

    def test_complete(self):
        """A stopped schedule and drained services pass."""
        self.assertTrue(self.ready())
        self.timers["editor"] = "active"
        self.assertFalse(self.ready())

    def test_new_failure_and_baseline(self):
        """An old unchanged failure is different from a new failed task."""
        self.before["check"] = observation("failed", "exit-code")
        self.after["check"] = self.before["check"].copy()
        self.assertTrue(self.ready())
        self.after["check"]["invocation"] = "qa-2"
        self.assertFalse(self.ready())

    def test_outstanding_work(self):
        """Any job, exec ID, active process or absent evidence denies."""
        self.assertFalse(self.ready(jobs=["qa-job"]))
        self.assertFalse(self.ready(execs=["qa-exec"]))
        self.after["editor"]["main_pid"] = 123
        self.assertFalse(self.ready())
        self.after["editor"]["main_pid"] = 0
        del self.after["editor"]["invocation"]
        self.assertFalse(self.ready())

    def test_restore_paths(self):
        """Old pair resumes original schedule; verified new omits editor."""
        restore = CORE["restore_plan"]
        self.assertEqual(
            restore(self.saved, "previous-pair-restored", False),
            ("editor", "forecast", "check"),
        )
        self.assertEqual(
            restore(self.saved, "verified", True), ("forecast", "check")
        )
        for phase in ("staged", "preboot", "candidate-may-have-run"):
            with self.assertRaises(ValueError):
                restore(self.saved, phase, False)
        with self.assertRaises(ValueError):
            restore(self.saved, "verified", False)

    def test_inventory_drift(self):
        """No silent acceptance of unknown roles or states."""
        self.saved["foreign"] = "active"
        self.assertFalse(self.ready())
        with self.assertRaises(ValueError):
            CORE["restore_plan"](self.saved, "verified", True)


if __name__ == "__main__":
    unittest.main()
