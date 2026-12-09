"""Pure decision matrix for a retained supervisor and shared writer fence."""

import itertools
import runpy
import unittest
from pathlib import Path

POLICY = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-transition-policy.py"
    )
)
COMPONENTS = POLICY["COMPONENTS"]


def fixture():
    """Return synthetic independently reviewed and observed identities."""
    plan = {
        "token": "qa-cutover-test",
        "old": dict.fromkeys(COMPONENTS, "a" * 64),
        "new": dict.fromkeys(COMPONENTS, "b" * 64),
        "fence": ((1, 10), (1, 11), (1, 12)),
        "database": (1, 20),
        "intents": ("photo:synthetic:101", "recovery:synthetic"),
    }
    observed = {
        "fence": plan["fence"],
        "database": plan["database"],
        "intents": plan["intents"],
        "editor_drained": True,
        "supervisor_stopped": True,
        "writer_quiescent": True,
        "old_pair_verified": True,
        "new_pair_verified": True,
        "phase": "preboot",
        "installed": plan["old"].copy(),
        "update_marker": plan["token"],
        "fence_marker": plan["token"],
    }
    return plan, observed


class TransitionTests(unittest.TestCase):
    """Check both sides of the first possible candidate execution."""

    def test_preboot_partial_pair(self):
        """All sixteen old/new component combinations remain sealed."""
        plan, observed = fixture()
        for states in itertools.product(("old", "new"), repeat=4):
            observed["installed"] = {
                k: plan[v][k] for k, v in zip(COMPONENTS, states)
            }
            self.assertEqual(
                POLICY["decide"](plan, observed), "review_restore_previous"
            )

    def test_postgate_never_restore(self):
        """All mixed and old combinations deny after the durable boundary."""
        plan, observed = fixture()
        for phase in ("candidate-may-have-run", "verified"):
            observed["phase"] = phase
            for states in itertools.product(("old", "new"), repeat=4):
                observed["installed"] = {
                    k: plan[v][k] for k, v in zip(COMPONENTS, states)
                }
                expected = (
                    "review_resume_candidate"
                    if states == ("new",) * 4
                    else "blocked"
                )
                self.assertEqual(POLICY["decide"](plan, observed), expected)

    def test_marker_matrix(self):
        """A partial preboot marker state never permits a pair rewrite."""
        plan, observed = fixture()
        for left, right in itertools.product(
            (None, plan["token"], "foreign"), repeat=2
        ):
            observed.update(update_marker=left, fence_marker=right)
            expected = "blocked"
            if left == right == plan["token"]:
                expected = "review_restore_previous"
            if left is right is None:
                expected = "review_previous_start"
            self.assertEqual(POLICY["decide"](plan, observed), expected)
            observed["phase"] = "candidate-may-have-run"
            observed["installed"] = plan["new"].copy()
            expected = (
                "blocked"
                if "foreign" in (left, right)
                else "review_resume_candidate"
            )
            self.assertEqual(POLICY["decide"](plan, observed), expected)
            observed["phase"] = "preboot"
            observed["installed"] = plan["old"].copy()

    def test_continuity_faults(self):
        """No inference of ownership, identity or unchanged pending records."""
        plan, baseline = fixture()
        for field in (
            "editor_drained",
            "supervisor_stopped",
            "writer_quiescent",
            "old_pair_verified",
            "new_pair_verified",
            "database",
            "fence",
            "intents",
        ):
            with self.subTest(field=field):
                observed = dict(baseline, **{field: False})
                self.assertEqual(POLICY["decide"](plan, observed), "blocked")
        observed = dict(
            baseline, installed=dict.fromkeys(COMPONENTS, "c" * 64)
        )
        self.assertEqual(POLICY["decide"](plan, observed), "blocked")

    def test_no_authority(self):
        """Even the happy path grants no operation or marker clearance."""
        plan, observed = fixture()
        report = POLICY["report"](plan, observed)
        self.assertTrue(report["manual_review_required"])
        for key in (
            "production_authorized",
            "rollback_authorized",
            "database_restore_authorized",
            "marker_clear_authorized",
        ):
            self.assertIs(report[key], False)

    def test_staged_and_restored(self):
        """Clean old pair only; no recovery before staging."""
        plan, observed = fixture()
        observed.update(phase="staged", update_marker=None, fence_marker=None)
        self.assertEqual(
            POLICY["decide"](plan, observed), "staged_no_recovery"
        )
        observed["phase"] = "previous-pair-restored"
        self.assertEqual(
            POLICY["decide"](plan, observed), "review_previous_start"
        )
        observed["installed"] = plan["new"]
        self.assertEqual(POLICY["decide"](plan, observed), "blocked")


if __name__ == "__main__":
    unittest.main()
