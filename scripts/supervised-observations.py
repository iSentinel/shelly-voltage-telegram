#!/usr/bin/env python3
"""Read-only observations for the retained-supervisor operator.

Observations are not a held lock or permission to mutate Production.
"""

import json
import re
import subprocess

UNITS = {
    "editor": "shelly-incident-photo-refresh",
    "forecast": "shelly-yasno-refresh",
    "backup": "shelly-voltage-backup",
    "check": "shelly-voltage-update-check",
}
EXTRA = (
    "shelly-yasno-handoff.service",
    "shelly-graphic-emergency-boot.service",
    "shelly-voltage-supervised.service",
    "shelly-voltage-compose.service",
)
BASE = ("Id", "LoadState", "ActiveState")
SERVICE = BASE + (
    "Result",
    "MainPID",
    "ControlPID",
    "InvocationID",
    "ExecMainStartTimestampMonotonic",
    "ExecMainExitTimestampMonotonic",
)


def run(args):
    """Bound read-only subprocess calls and fail on command error."""
    return subprocess.run(
        args, check=True, capture_output=True, text=True, timeout=10
    ).stdout


def properties(raw, expected, unit):
    """Require every requested property exactly once and a loaded unit."""
    result = {}
    for line in raw.splitlines():
        key, separator, value = line.partition("=")
        if not separator or key not in expected or key in result:
            raise ValueError("invalid systemd property output")
        result[key] = value
    if set(result) != set(expected):
        raise ValueError("incomplete systemd properties")
    if result["Id"] != unit or result["LoadState"] != "loaded":
        raise ValueError("unexpected systemd unit identity")
    return result


def number(raw):
    """Parse a bounded unsigned decimal from systemd."""
    if not re.fullmatch(r"[0-9]{1,20}", raw):
        raise ValueError("invalid numeric systemd property")
    return int(raw)


def dormant_invocation(data, start, end):
    """Normalize only a completely idle unit with no recorded execution."""
    if (
        data["ActiveState"] != "inactive"
        or data["Result"] != "success"
        or start != 0
        or end != 0
        or number(data["MainPID"]) != 0
        or number(data["ControlPID"]) != 0
    ):
        raise ValueError("missing invocation for non-dormant unit")
    return "0" * 32


def service_state(data):
    """Bind failures to invocation and monotonic execution timestamps."""
    identity = data["InvocationID"]
    start = number(data["ExecMainStartTimestampMonotonic"])
    end = number(data["ExecMainExitTimestampMonotonic"])
    if identity == "":
        identity = dormant_invocation(data, start, end)
    if not re.fullmatch(r"[a-f0-9]{32}", identity):
        raise ValueError("invalid invocation identity")
    if data["ActiveState"] == "failed" and (
        identity == "0" * 32 or start == 0 or end < start
    ):
        raise ValueError("failed invocation identity unavailable")
    return {
        "state": data["ActiveState"],
        "result": data["Result"],
        "main_pid": number(data["MainPID"]),
        "control_pid": number(data["ControlPID"]),
        "invocation": f"{identity}:{start}:{end}",
    }


def matching_jobs(raw, units):
    """Parse systemd 257 plain rows and retain all matching jobs."""
    matches = []
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) != 4 or not re.fullmatch(r"[0-9]+", parts[0]):
            raise ValueError("unrecognized systemd job row")
        _, unit, kind, state = parts
        if not kind or state not in ("waiting", "running"):
            raise ValueError("unrecognized systemd job state")
        if unit in units or unit.startswith("shelly-voltage-updater-apply@"):
            matches.append(line)
    return matches


def exec_ids(raw, expected):
    """Bind active Docker exec observations to the exact container ID."""
    identity, separator, payload = raw.strip().partition(" ")
    if (
        not separator
        or not re.fullmatch(r"[a-f0-9]{64}", expected)
        or identity != expected
    ):
        raise ValueError("container identity mismatch")
    values = json.loads(payload)
    if values is None:
        return []
    if not isinstance(values, list) or any(
        not isinstance(v, str) or not re.fullmatch(r"[a-f0-9]{64}", v)
        for v in values
    ):
        raise ValueError("invalid Docker exec IDs")
    return values


def show(unit, fields):
    """Read only the requested systemd properties."""
    args = ["systemctl", "show", unit]
    for field in fields:
        args.extend(("-p", field))
    return properties(run(args), fields, unit)


def snapshot(container, expected):
    """Collect bounded observations; caller must handle concurrent drift."""
    timers, services = {}, {}
    for role, stem in UNITS.items():
        timers[role] = show(stem + ".timer", BASE)["ActiveState"]
        services[role] = service_state(show(stem + ".service", SERVICE))
    units = set(EXTRA)
    for stem in UNITS.values():
        units.update((stem + ".service", stem + ".timer"))
    jobs = matching_jobs(
        run(
            ["systemctl", "list-jobs", "--no-legend", "--no-pager", "--plain"]
        ),
        units,
    )
    active_execs = exec_ids(
        run(
            [
                "docker",
                "inspect",
                "--format",
                "{{.Id}} {{json .ExecIDs}}",
                container,
            ]
        ),
        expected,
    )
    return dict(
        timers=timers, services=services, jobs=jobs, execs=active_execs
    )
