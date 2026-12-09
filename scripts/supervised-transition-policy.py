#!/usr/bin/env python3
"""Classify supervised cutover recovery evidence, never execute a cutover."""

from __future__ import annotations

import re

COMPONENTS = ("source", "receipt", "image", "unit")
PHASES = (
    "staged",
    "preboot",
    "previous-pair-restored",
    "candidate-may-have-run",
    "verified",
)


def evidence_valid(plan: dict, observed: dict) -> bool:
    """Require exact reviewed identities, fence and database continuity."""
    if set(plan) != {"token", "old", "new", "fence", "database", "intents"}:
        return False
    if not isinstance(plan["token"], str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9._-]{5,95}", plan["token"]
    ):
        return False
    for pair in (plan["old"], plan["new"]):
        if not isinstance(pair, dict) or set(pair) != set(COMPONENTS):
            return False
        if not all(
            isinstance(v, str) and re.fullmatch(r"[a-f0-9]{64}", v)
            for v in pair.values()
        ):
            return False
    if any(plan["old"][k] == plan["new"][k] for k in COMPONENTS):
        return False
    if not isinstance(plan["fence"], tuple) or len(plan["fence"]) != 3:
        return False
    if not isinstance(plan["intents"], tuple) or len(plan["intents"]) != 2:
        return False
    return (
        observed.get("fence") == plan["fence"]
        and observed.get("database") == plan["database"]
        and observed.get("intents") == plan["intents"]
        and observed.get("editor_drained") is True
        and observed.get("supervisor_stopped") is True
        and observed.get("writer_quiescent") is True
        and observed.get("old_pair_verified") is True
        and observed.get("new_pair_verified") is True
    )


def pair_state(plan: dict, installed: object) -> str:
    """Accept only old/new components, never an unreviewed third identity."""
    if not isinstance(installed, dict) or set(installed) != set(COMPONENTS):
        return "foreign"
    if installed == plan["old"]:
        return "old"
    if installed == plan["new"]:
        return "new"
    if all(
        installed[k] in (plan["old"][k], plan["new"][k]) for k in COMPONENTS
    ):
        return "mixed"
    return "foreign"


def decide(plan: dict, observed: dict) -> str:
    """Select a conservative manual recovery disposition from evidence."""
    if not evidence_valid(plan, observed):
        return "blocked"
    phase = observed.get("phase")
    if phase not in PHASES:
        return "blocked"
    state = pair_state(plan, observed.get("installed"))
    if state == "foreign":
        return "blocked"
    token = plan["token"]
    markers = (observed.get("update_marker"), observed.get("fence_marker"))
    if any(m not in (None, token) for m in markers):
        return "blocked"
    sealed = markers == (token, token)
    clear = markers == (None, None)
    if phase == "staged":
        return "staged_no_recovery" if state == "old" and clear else "blocked"
    if phase == "preboot":
        if sealed:
            return "review_restore_previous"
        return (
            "review_previous_start" if state == "old" and clear else "blocked"
        )
    if phase == "previous-pair-restored":
        return (
            "review_previous_start" if state == "old" and clear else "blocked"
        )
    # The candidate may have written even if no new rows are observed.
    if state == "new":
        return "review_resume_candidate"
    return "blocked"


def report(plan: dict, observed: dict) -> dict:
    """Never confuse policy classification with verified recovery authority."""
    return {
        "disposition": decide(plan, observed),
        "manual_review_required": True,
        "production_authorized": False,
        "rollback_authorized": False,
        "database_restore_authorized": False,
        "marker_clear_authorized": False,
    }
