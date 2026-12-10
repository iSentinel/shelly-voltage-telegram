#!/usr/bin/env python3
"""Classify auxiliary drain and timer restoration evidence.

Pure policy: no systemd calls, marker clearance or deployment authority.
"""

ROLES = ("editor", "forecast", "backup", "check")


def valid_inventory(states: dict) -> bool:
    """Require the exact reviewed timer inventory and stable states."""
    return (
        isinstance(states, dict)
        and set(states) == set(ROLES)
        and all(v in ("active", "inactive") for v in states.values())
    )


def service_drained(before: dict, after: dict) -> bool:
    """Accept clean idle work or an unchanged pre-existing failure."""
    required = {"state", "result", "main_pid", "control_pid", "invocation"}
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if set(before) != required or set(after) != required:
        return False
    if any(
        type(after[k]) is not int or after[k] != 0
        for k in ("main_pid", "control_pid")
    ):
        return False
    if after["state"] == "inactive" and after["result"] == "success":
        return True
    return (
        after == before
        and before["state"] == "failed"
        and isinstance(before["invocation"], str)
        and bool(before["invocation"])
    )


def drain_ready(
    saved: dict,
    timers: dict,
    before: dict,
    after: dict,
    queued_jobs: object,
    exec_ids: object,
) -> bool:
    """Fail closed on any unobserved or unfinished auxiliary operation."""
    if not valid_inventory(saved) or not valid_inventory(timers):
        return False
    if any(v != "inactive" for v in timers.values()):
        return False
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    if set(before) != set(ROLES) or set(after) != set(ROLES):
        return False
    if queued_jobs != [] or exec_ids != []:
        return False
    return all(service_drained(before[k], after[k]) for k in ROLES)


def restore_plan(saved: dict, phase: str, native_accepted: bool) -> tuple:
    """Return timers to resume only after independently accepted recovery."""
    if not valid_inventory(saved):
        raise ValueError("unknown timer inventory")
    if phase == "previous-pair-restored" and native_accepted is False:
        return tuple(k for k in ROLES if saved[k] == "active")
    if phase == "verified" and native_accepted is True:
        return tuple(
            k for k in ROLES if k != "editor" and saved[k] == "active"
        )
    raise ValueError("no timer restoration disposition")
