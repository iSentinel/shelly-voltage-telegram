#!/usr/bin/env python3
"""Exercise the ordered cutover lifecycle with disposable QA adapters.

Only the flat synthetic sealed-switch layout is accepted. The supplied
adapter represents simulated service actions and acceptance evidence.
This is not a Production command and performs no automatic recovery.
"""

import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
SWITCH = runpy.run_path(str(HERE / "supervised-sealed-switch.py"))
AUX = runpy.run_path(str(HERE / "supervised-auxiliary-policy.py"))
JOURNAL = SWITCH["JOURNAL"]


def phase(root, plan, reviewed):
    """Read the independently bound durable switch phase."""
    return SWITCH["phase"](root, plan, reviewed)


def require(ok, reason):
    """Fail closed unless the fixture adapter explicitly confirms success."""
    if ok is not True:
        raise ValueError(reason)


def report(root, plan, reviewed, stage, complete):
    """Expose the durable boundary, never grant live authority."""
    return dict(
        stage=stage,
        phase=phase(root, plan, reviewed),
        complete=complete,
        production_authorized=False,
        automatic_recovery=False,
    )


def accept_candidate(root, plan, reviewed, adapter):
    """Record verified only after a simulated native acceptance."""
    require(
        phase(root, plan, reviewed) == "candidate-may-have-run",
        "candidate boundary absent",
    )
    require(adapter.start_candidate(), "candidate start failed")
    require(adapter.native_acceptance(), "native acceptance failed")
    require(SWITCH["installed"](root) == plan["new"], "pair drift")
    JOURNAL["advance"](
        root / "transaction.json",
        plan["token"],
        reviewed,
        "candidate-may-have-run",
        "verified",
    )


def finish_auxiliary(saved, adapter):
    """Publish then resume normal schedules, checker only after success."""
    roles = AUX["restore_plan"](saved, "verified", True)
    require(adapter.publish_metadata(), "projection failed")
    require(adapter.install_checker(), "checker configuration failed")
    for role in roles:
        if role != "check":
            require(adapter.resume(role), "auxiliary resume failed")
    require(adapter.check_release(), "release check failed")
    if "check" in roles:
        require(adapter.resume("check"), "checker timer resume failed")


def exercise(root, plan, reviewed, saved, adapter):
    """Execute a single QA attempt, with no implicit retry or rollback."""
    SWITCH["require_seal"](root, plan, reviewed)
    if not AUX["valid_inventory"](saved):
        raise ValueError("invalid schedule baseline")
    if phase(root, plan, reviewed) != "preboot":
        raise ValueError("single preboot attempt required")
    stage = "admission"
    try:
        require(adapter.admitted(), "admission denied")
        stage = "sealed-switch"
        SWITCH["switch"](root, plan, reviewed, "new")
        stage = "native-acceptance"
        accept_candidate(root, plan, reviewed, adapter)
        stage = "auxiliary-acceptance"
        finish_auxiliary(saved, adapter)
    except (OSError, ValueError):
        return report(root, plan, reviewed, stage, False)
    return report(root, plan, reviewed, "complete", True)
