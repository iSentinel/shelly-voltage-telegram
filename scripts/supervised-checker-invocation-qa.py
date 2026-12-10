#!/usr/bin/env python3
"""Bind disposable checker unit identity and one successful invocation.

No systemd commands, production writes or deployment authority.
"""

import re
import runpy
from pathlib import Path

CORE = runpy.run_path(
    str(Path(__file__).with_name("supervised-checker-contract-qa.py"))
)
NAME = re.compile(r"svt-checker-qa-[a-z0-9_]{8}")
INVOCATION = re.compile(r"[a-f0-9]{32}")


def qa_unit(signed, name):
    """Derive exact isolated QA path and lifecycle substitutions."""
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("invalid disposable checker name")
    root = f"/run/{name}"
    replacements = (
        (
            "StateDirectory=shelly-voltage-release-check",
            f"StateDirectory={name}",
        ),
        ("/opt/shelly-voltage/scripts/github_update.py", f"{root}/checker.py"),
        ("/opt/shelly-voltage/VERSION", f"{root}/VERSION"),
        ("/opt/shelly-voltage/RELEASE_VERSION", f"{root}/RELEASE_VERSION"),
        (
            "/var/lib/shelly-voltage-version/deployed.json",
            f"{root}/deployed.json",
        ),
        ("Type=oneshot\n", "Type=oneshot\nRemainAfterExit=yes\n"),
        ("After=network-online.target\nWants=network-online.target\n", ""),
    )
    raw = CORE["derive_unit"](signed)
    for old, new in replacements:
        if raw.count(old.encode()) != 1:
            raise ValueError("ambiguous QA unit substitution")
        raw = raw.replace(old.encode(), new.encode(), 1)
    return raw


def expected_properties(name, invocation=""):
    """Describe a clean pre-run or retained successful QA oneshot."""
    unit = name + ".service"
    return dict(
        Id=unit,
        FragmentPath=f"/run/systemd/system/{unit}",
        DropInPaths="",
        DynamicUser="yes",
        NeedDaemonReload="no",
        Type="oneshot",
        InvocationID=invocation,
        ActiveState="active" if invocation else "inactive",
        SubState="exited" if invocation else "dead",
        Result="success",
        ExecMainCode="1" if invocation else "0",
        ExecMainStatus="0",
    )


def accept_invocation(
    signed, name, raw, before, after, report, bounds, version
):
    """Bind QA bytes, independent observations and fresh checked status.

    This does not authenticate supplied observations or authorize deployment.
    """
    if raw != qa_unit(signed, name):
        raise ValueError("QA checker unit bytes mismatch")
    if before != expected_properties(name):
        raise ValueError("checker pre-run observation mismatch")
    invocation = after.get("InvocationID") if isinstance(after, dict) else None
    if (
        not isinstance(invocation, str)
        or not INVOCATION.fullmatch(invocation)
        or invocation == "0" * 32
    ):
        raise ValueError("new checker invocation required")
    if after != expected_properties(name, invocation):
        raise ValueError("checker completed invocation mismatch")
    return CORE["validate_status"](report, version, *bounds)
