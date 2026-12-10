#!/usr/bin/env python3
"""Finish a configured synthetic cutover while the original leases are held.

Adapter actions and native observations are simulated. No live deployment.
"""

import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = runpy.run_path(str(HERE / "supervised-lifecycle-qa.py"))
SWITCH = CORE["SWITCH"]
CHECKER = runpy.run_path(str(HERE / "supervised-checker-invocation-qa.py"))


def guard(root, plan, reviewed, checkpoint, phase):
    """Bind every action to the retained pair, journal and private config."""
    checkpoint("lifecycle")
    SWITCH["require_seal"](root, plan, reviewed)
    SWITCH["require_pairs"](root, plan)
    CORE["require"](
        SWITCH["installed"](root, True) == plan["new"], "pair drift"
    )
    CORE["require"](
        SWITCH["phase"](root, plan, reviewed) == phase, "phase drift"
    )


def step(check, action, reason):
    """Stop on failure or boundary drift; never retry an adapter action."""
    check()
    result = action()
    check()
    CORE["require"](result, reason)


def native(root, plan, reviewed, adapter, check):
    """Record verified only after both simulated native acknowledgements."""
    step(check, adapter.start_candidate, "candidate start failed")
    step(check, adapter.native_acceptance, "native acceptance failed")
    SWITCH["JOURNAL"]["advance"](
        root / "transaction.json",
        plan["token"],
        reviewed,
        "candidate-may-have-run",
        "verified",
    )


def checker_accepted(adapter, version):
    """Validate exact QA unit and structured invocation, never a boolean."""
    observed = adapter.checker_evidence()
    if not isinstance(observed, dict) or set(observed) != {
        "signed",
        "name",
        "raw",
        "before",
        "after",
        "report",
        "bounds",
    }:
        raise ValueError("missing checker evidence")
    return CHECKER["accept_invocation"](**observed, version=version)


def auxiliary(saved, adapter, check, version):
    """Resume only baseline-active roles and require checker evidence."""
    roles = CORE["AUX"]["restore_plan"](saved, "verified", True)
    step(check, adapter.publish_metadata, "projection failed")
    step(check, adapter.install_checker, "checker install failed")
    for role in roles:
        if role != "check":
            step(check, lambda: adapter.resume(role), "resume failed")
    step(check, lambda: checker_accepted(adapter, version), "checker failed")
    if "check" in roles:
        step(check, lambda: adapter.resume("check"), "checker timer failed")


def finish(root, plan, reviewed, saved, adapter, checkpoint):
    """Finish one simulated attempt, preserving forward-only journal state."""
    stage = "native-acceptance"
    try:

        def check_native():
            """Recheck the pre-verified candidate boundary."""
            guard(root, plan, reviewed, checkpoint, "candidate-may-have-run")

        def check_verified():
            """Recheck the verified candidate boundary."""
            guard(root, plan, reviewed, checkpoint, "verified")

        version = plan["candidate_version"]
        CHECKER["CORE"]["version_tuple"](version)
        native(root, plan, reviewed, adapter, check_native)
        stage = "auxiliary-acceptance"
        states = {k: v["state"] for k, v in saved["timers"].items()}
        auxiliary(states, adapter, check_verified, version)
        check_verified()
    except (OSError, ValueError, KeyError, TypeError):
        return dict(
            CORE["report"](root, plan, reviewed, stage, False), switched=True
        )
    return dict(
        CORE["report"](root, plan, reviewed, "complete", True), switched=True
    )
