#!/usr/bin/env python3
"""Compose preboot evidence for manual review; never authorize a cutover.

The caller must independently establish exclusive locks and real observations.
No service, marker, database or container changes are performed here.
"""

import hashlib
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = runpy.run_path(str(HERE / "supervised-schedule-baseline.py"))
AUX = runpy.run_path(str(HERE / "supervised-auxiliary-policy.py"))
POLICY = runpy.run_path(str(HERE / "supervised-transition-policy.py"))
JOURNAL = BASE["JOURNAL"]
EXTRAS = {"handoff", "emergency"}
FLAGS = (
    "operator_lock_held",
    "updater_lock_held",
    "config_qualified",
    "boot_guard_verified",
    "editor_receipt_confirmed",
)
SNAPSHOT = {
    "boot_id",
    "container_id",
    "timers",
    "services",
    "extras",
    "jobs",
    "execs",
    "transition",
    "prerequisites",
}


def plan_digest(plan):
    """Bind the exact reviewed transition plan to both private records."""
    return hashlib.sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode("ascii")
    ).hexdigest()


def extra_idle(extras):
    """Require both unscheduled auxiliary units to be demonstrably idle."""
    if not isinstance(extras, dict) or set(extras) != EXTRAS:
        return False
    for value in extras.values():
        BASE["validate_service"](value)
        if value["state"] != "inactive" or value["result"] != "success":
            return False
        if value["main_pid"] or value["control_pid"]:
            return False
    return True


def schedule_ready(baseline, current):
    """Check stable enablement, stopped timers and drained invocations."""
    timers = current["timers"]
    if not isinstance(timers, dict) or set(timers) != BASE["ROLES"]:
        return False
    for role, value in timers.items():
        if not isinstance(value, dict) or set(value) != {
            "state",
            "enablement",
        }:
            return False
        if value["enablement"] != baseline["timers"][role]["enablement"]:
            return False
    for value in current["services"].values():
        BASE["validate_service"](value)
    return AUX["drain_ready"](
        {k: v["state"] for k, v in baseline["timers"].items()},
        {k: v["state"] for k, v in timers.items()},
        baseline["services"],
        current["services"],
        current["jobs"],
        current["execs"],
    ) and extra_idle(current["extras"])


def pair_ready(plan, current, phase):
    """Only a sealed preboot state with the exact previous pair qualifies."""
    transition = current["transition"]
    flags = current["prerequisites"]
    if not isinstance(flags, dict) or set(flags) != set(FLAGS):
        return False
    if any(flags[k] is not True for k in FLAGS):
        return False
    if transition.get("phase") != phase or phase != "preboot":
        return False
    if transition.get("installed") != plan["old"]:
        return False
    if any(
        transition.get(k) != plan["token"]
        for k in ("update_marker", "fence_marker")
    ):
        return False
    return POLICY["decide"](plan, transition) == "review_restore_previous"


def classify(
    plan,
    reviewed,
    baseline_path,
    baseline_digest,
    journal_path,
    first,
    second,
    binding=None,
):
    """Join durable records and repeated evidence without taking actions."""
    try:
        if not isinstance(first, dict) or set(first) != SNAPSHOT:
            return "hold_observation"
        if first != second:
            return "hold_drift"
        bound = plan if binding is None else binding
        if plan_digest(bound) != reviewed:
            return "hold_plan"
        if binding is not None and binding.get("admission") != plan:
            return "hold_plan"
        baseline = BASE["load"](
            baseline_path,
            baseline_digest,
            plan["token"],
            reviewed,
            first["boot_id"],
            first["container_id"],
        )
        phase = JOURNAL["read_phase"](journal_path, plan["token"], reviewed)
        if not schedule_ready(baseline, first):
            return "hold_schedule"
        if not pair_ready(plan, first, phase):
            return "hold_transition"
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return "hold_invalid_evidence"
    return "review_sealed_preboot"


def report(*args):
    """A positive classification still requires independent operator review."""
    return {
        "disposition": classify(*args),
        "manual_review_required": True,
        "production_authorized": False,
        "marker_clear_authorized": False,
        "rollback_authorized": False,
        "database_restore_authorized": False,
    }
