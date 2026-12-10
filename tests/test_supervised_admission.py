"""Compose actual private records with strictly synthetic observations."""

import copy
import runpy
import tempfile
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1] / "scripts/supervised-admission.py"
    )
)


def plan_fixture():
    """Use distinct old and new identities and retained synthetic inodes."""
    components = CORE["POLICY"]["COMPONENTS"]
    return {
        "token": "qa-admission",
        "old": dict.fromkeys(components, "a" * 64),
        "new": dict.fromkeys(components, "b" * 64),
        "fence": ((1, 1), (1, 2), (1, 3)),
        "database": (1, 4),
        "intents": ("synthetic-photo", "synthetic-recovery"),
    }


def idle():
    """Return a complete idle service invocation observation."""
    return dict(
        state="inactive",
        result="success",
        main_pid=0,
        control_pid=0,
        invocation="c" * 32 + ":10:12",
    )


def baseline_fixture(plan, reviewed):
    """Create a prior active scheduling baseline on the same boot."""
    roles = CORE["BASE"]["ROLES"]
    return dict(
        schema=1,
        token=plan["token"],
        plan_sha256=reviewed,
        boot_id="12345678-1234-1234-1234-123456789abc",
        container_id="d" * 64,
        timers={
            k: dict(
                state="active",
                enablement=("disabled" if k == "editor" else "enabled"),
            )
            for k in roles
        },
        services={k: idle() for k in roles},
    )


def snapshot(plan, baseline):
    """Synthetic sealed old-pair observation, never live authority."""
    transition = {k: plan[k] for k in ("fence", "database", "intents")}
    transition.update(
        phase="preboot",
        installed=plan["old"].copy(),
        update_marker=plan["token"],
        fence_marker=plan["token"],
    )
    for k in (
        "editor_drained",
        "supervisor_stopped",
        "writer_quiescent",
        "old_pair_verified",
        "new_pair_verified",
    ):
        transition[k] = True
    timers = copy.deepcopy(baseline["timers"])
    for v in timers.values():
        v["state"] = "inactive"
    return dict(
        boot_id=baseline["boot_id"],
        container_id=baseline["container_id"],
        timers=timers,
        services=copy.deepcopy(baseline["services"]),
        extras={k: idle() for k in CORE["EXTRAS"]},
        jobs=[],
        execs=[],
        transition=transition,
        prerequisites=dict.fromkeys(CORE["FLAGS"], True),
    )


class AdmissionTests(unittest.TestCase):
    """No real service or container operations."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.base, self.journal = root / "baseline", root / "journal"
        self.plan = plan_fixture()
        self.reviewed = CORE["plan_digest"](self.plan)
        self.baseline = baseline_fixture(self.plan, self.reviewed)
        self.digest = CORE["BASE"]["save"](self.base, self.baseline)
        j = CORE["JOURNAL"]
        j["initialize"](self.journal, self.plan["token"], self.reviewed)
        j["advance"](
            self.journal,
            self.plan["token"],
            self.reviewed,
            "staged",
            "preboot",
        )
        self.current = snapshot(self.plan, self.baseline)

    def args(self, second=None):
        """Use two separately copied observations by default."""
        return (
            self.plan,
            self.reviewed,
            self.base,
            self.digest,
            self.journal,
            self.current,
            copy.deepcopy(self.current) if second is None else second,
        )

    def test_positive_review_only(self):
        """Complete synthetic evidence does not grant production authority."""
        report = CORE["report"](*self.args())
        self.assertEqual(report["disposition"], "review_sealed_preboot")
        self.assertTrue(report["manual_review_required"])
        self.assertTrue(
            all(
                v is False
                for k, v in report.items()
                if k.endswith("_authorized")
            )
        )

    def test_drift_and_record(self):
        """Reject observation drift, baseline tampering and foreign plan."""
        other = copy.deepcopy(self.current)
        other["jobs"] = ["queued"]
        self.assertEqual(CORE["classify"](*self.args(other)), "hold_drift")
        original = self.reviewed
        self.reviewed = "e" * 64
        self.assertEqual(CORE["classify"](*self.args()), "hold_plan")
        self.reviewed = original
        self.base.write_bytes(self.base.read_bytes() + b" ")
        self.assertEqual(
            CORE["classify"](*self.args()), "hold_invalid_evidence"
        )

    def test_required_prerequisites(self):
        """Every independently established prerequisite is mandatory."""
        for key in CORE["FLAGS"]:
            with self.subTest(key=key):
                self.current["prerequisites"][key] = False
                self.assertEqual(
                    CORE["classify"](*self.args()), "hold_transition"
                )
                self.current["prerequisites"][key] = True

    def test_schedule_hold(self):
        """Active timer, changed enablement, extra service or exec denies."""
        self.current["timers"]["editor"]["state"] = "active"
        self.assertEqual(CORE["classify"](*self.args()), "hold_schedule")
        self.current["timers"]["editor"]["state"] = "inactive"
        self.current["timers"]["editor"]["enablement"] = "enabled"
        self.assertEqual(CORE["classify"](*self.args()), "hold_schedule")
        self.current["timers"]["editor"]["enablement"] = "disabled"
        self.current["extras"]["handoff"]["state"] = "active"
        self.assertEqual(CORE["classify"](*self.args()), "hold_schedule")
        self.current["extras"]["handoff"]["state"] = "inactive"
        self.current["execs"] = ["synthetic"]
        self.assertEqual(CORE["classify"](*self.args()), "hold_schedule")

    def test_pair_and_phase_hold(self):
        """No partial marker, mixed pair or post-boundary admission."""
        t = self.current["transition"]
        t["fence_marker"] = None
        self.assertEqual(CORE["classify"](*self.args()), "hold_transition")
        t["fence_marker"] = self.plan["token"]
        t["installed"]["source"] = self.plan["new"]["source"]
        self.assertEqual(CORE["classify"](*self.args()), "hold_transition")
        t["installed"] = self.plan["old"].copy()
        CORE["JOURNAL"]["advance"](
            self.journal,
            self.plan["token"],
            self.reviewed,
            "preboot",
            "candidate-may-have-run",
        )
        self.assertEqual(CORE["classify"](*self.args()), "hold_transition")

    def test_boot_container_binding(self):
        """Reject independently observed boot or container replacement."""
        for key, value in (
            ("boot_id", "00000000-0000-0000-0000-000000000000"),
            ("container_id", "f" * 64),
        ):
            old = self.current[key]
            self.current[key] = value
            self.assertEqual(
                CORE["classify"](*self.args()), "hold_invalid_evidence"
            )
            self.current[key] = old


if __name__ == "__main__":
    unittest.main()
