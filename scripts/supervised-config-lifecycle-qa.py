#!/usr/bin/env python3
"""Finish a configured synthetic cutover while the original leases are held.

Adapter actions and native observations are simulated. No live deployment.
"""

import runpy
import sqlite3
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = runpy.run_path(str(HERE / "supervised-lifecycle-qa.py"))
SWITCH = CORE["SWITCH"]
CHECKER = runpy.run_path(str(HERE / "supervised-checker-invocation-qa.py"))
NATIVE = runpy.run_path(str(HERE / "supervised-native-evidence-qa.py"))
OBSERVER = runpy.run_path(str(HERE / "supervised-observer-lifecycle-qa.py"))
SEALED = runpy.run_path(str(HERE / "supervised-sealed-receipt-qa.py"))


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


def native(
    root, plan, reviewed, adapter, check, previous_container, observer=None
):
    """Record verified only after both simulated native acknowledgements."""
    proof = None
    if plan.get("observer_mode") == "sqlite-ipc-v2":
        observed, (started, finished), proof = SEALED["accept"](
            root, plan, observer, adapter, check, previous_container
        )
    elif observer is None:
        started = time.monotonic_ns()
        step(check, adapter.start_candidate, "candidate start failed")
        check()
        observed = adapter.native_acceptance()
        finished = time.monotonic_ns()
        check()
    else:
        observed, (started, finished) = OBSERVER["accept"](
            root, plan, observer, adapter, check, previous_container
        )
    NATIVE["accept"](
        plan["native_binding"],
        plan["new"],
        previous_container,
        observed,
        (started, finished),
    )
    check()
    if proof is not None:
        return SEALED["commit_verified"](root, plan, reviewed, proof, check)
    SWITCH["JOURNAL"]["advance"](
        root / "transaction.json",
        plan["token"],
        reviewed,
        "candidate-may-have-run",
        "verified",
    )
    return None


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


def finish(root, plan, reviewed, saved, adapter, checkpoint, observer=None):
    """Finish one simulated attempt, preserving forward-only journal state."""
    stage = "native-acceptance"
    try:

        def check_native():
            """Recheck the pre-verified candidate boundary."""
            guard(root, plan, reviewed, checkpoint, "candidate-may-have-run")

        def check_verified():
            """Recheck the verified candidate boundary."""
            guard(root, plan, reviewed, checkpoint, "verified")
            if plan.get("observer_mode") == "sqlite-ipc-v2":
                SEALED["check_bound"](root, plan, reviewed, digest)

        version = plan["candidate_version"]
        CHECKER["CORE"]["version_tuple"](version)
        digest = native(
            root,
            plan,
            reviewed,
            adapter,
            check_native,
            saved["container_id"],
            observer,
        )
        stage = "auxiliary-acceptance"
        states = {k: v["state"] for k, v in saved["timers"].items()}
        auxiliary(states, adapter, check_verified, version)
        check_verified()
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
        return dict(
            CORE["report"](root, plan, reviewed, stage, False), switched=True
        )
    return dict(
        CORE["report"](root, plan, reviewed, "complete", True), switched=True
    )
