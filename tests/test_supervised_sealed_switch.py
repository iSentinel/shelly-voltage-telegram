"""Real filesystem interruption rehearsal with synthetic release bytes."""

import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = (
    Path(__file__).resolve().parents[1] / "scripts/supervised-sealed-switch.py"
)
CORE = runpy.run_path(str(SCRIPT))


def fixture(root):
    """Construct private synthetic old/new pairs and retained identities."""
    for name in ("live", "stage", "old", "new", "fence"):
        (root / name).mkdir(mode=0o700)
    for side, directory in (("old", "live"), ("new", "stage")):
        source = root / directory / "source"
        source.mkdir()
        (source / "VERSION").write_text(side)
        for name in CORE["FILES"]:
            data = f"{side}-{name}"
            (root / side / name).write_text(data)
            if side == "old":
                (root / "live" / name).write_text(data)
    for name in ("database", "fence/owner", "fence/transaction"):
        (root / name).write_text("retained")
    plan = {
        "token": "qa-sealed-switch",
        "protected": [CORE["identity"](root / n) for n in CORE["PROTECTED"]],
        "database_sha": CORE["digest"](root / "database"),
        "source_ids": {
            side: CORE["identity"](root / directory / "source")
            for side, directory in (("old", "live"), ("new", "stage"))
        },
    }
    for side, directory in (("old", "live"), ("new", "stage")):
        plan[side] = {
            n: CORE["digest"](root / side / n) for n in CORE["FILES"]
        }
        plan[side]["source"] = CORE["digest"](root / directory / "source")
    for name in ("update-marker", "fence-marker"):
        (root / name).write_text(plan["token"] + "\n")
    return plan


def prepare(root):
    """Create exact bound preboot journal and independent digest."""
    plan = fixture(root)
    reviewed = CORE["plan_digest"](plan)
    journal = CORE["JOURNAL"]
    path = root / "transaction.json"
    journal["initialize"](path, plan["token"], reviewed)
    journal["advance"](path, plan["token"], reviewed, "staged", "preboot")
    return plan, reviewed


CHILD = """
import json,os,runpy,sys
from pathlib import Path
script,folder,raw,digest,point=sys.argv[1:]
def die(at):
    if at==point:
        os._exit(77)
runpy.run_path(script)["switch"](
    Path(folder),json.loads(raw),digest,"new",die)
"""


class SwitchTests(unittest.TestCase):
    """No production paths, credentials, services or actual release pair."""

    def test_success_is_forward_only(self):
        """New pair is complete before the durable no-rollback boundary."""
        with tempfile.TemporaryDirectory(prefix="svt-sealed-qa-") as folder:
            root = Path(folder)
            plan, reviewed = prepare(root)
            CORE["switch"](root, plan, reviewed, "new")
            self.assertEqual(CORE["installed"](root), plan["new"])
            self.assertEqual(
                CORE["phase"](root, plan, reviewed), "candidate-may-have-run"
            )
            CORE["require_seal"](root, plan, reviewed)
            with self.assertRaises(ValueError):
                CORE["switch"](root, plan, reviewed, "old")

    def test_process_exit_after_each_component(self):
        """Restore the exact old pair after real abrupt process exit."""
        for point in CORE["COMPONENTS"]:
            with tempfile.TemporaryDirectory(
                prefix="svt-sealed-qa-"
            ) as folder:
                root = Path(folder)
                plan, reviewed = prepare(root)
                result = subprocess.run(
                    [
                        sys.executable,
                        "-c",
                        CHILD,
                        str(SCRIPT),
                        folder,
                        json.dumps(plan),
                        reviewed,
                        point,
                    ],
                    check=False,
                    timeout=10,
                )
                self.assertEqual(result.returncode, 77)
                self.assertEqual(
                    CORE["phase"](root, plan, reviewed), "preboot"
                )
                CORE["switch"](root, plan, reviewed, "old")
                self.assertEqual(CORE["installed"](root), plan["old"])
                self.assertEqual(
                    CORE["phase"](root, plan, reviewed),
                    "previous-pair-restored",
                )
                CORE["require_seal"](root, plan, reviewed)

    def test_drift_denied_before_switch(self):
        """Foreign markers, backup, installed bytes and database deny."""
        for name in (
            "update-marker",
            "fence-marker",
            "old/unit",
            "new/receipt",
            "live/override",
            "database",
        ):
            with tempfile.TemporaryDirectory(
                prefix="svt-sealed-qa-"
            ) as folder:
                root = Path(folder)
                plan, reviewed = prepare(root)
                (root / name).write_text("foreign")
                with self.assertRaises(ValueError):
                    CORE["switch"](root, plan, reviewed, "new")
                self.assertEqual(
                    CORE["identity"](root / "live/source"),
                    plan["source_ids"]["old"],
                )


if __name__ == "__main__":
    unittest.main()
