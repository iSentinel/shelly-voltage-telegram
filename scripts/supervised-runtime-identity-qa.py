#!/usr/bin/env python3
"""Read exact disposable systemd/Docker runtime identities, not readiness.

No service changes or Production admission. A probe is not the bot monitor.
"""

import json
import re
import runpy
from pathlib import Path

OBS = runpy.run_path(
    str(Path(__file__).with_name("supervised-observations.py"))
)
NAME = re.compile(r"svt-runtime-qa-[a-z0-9]{8}")
HEX64 = re.compile(r"[a-f0-9]{64}")
HEX32 = re.compile(r"[a-f0-9]{32}")
IMAGE = "ghcr.io/isentinel/shelly-voltage-telegram@"
FIELDS = OBS["SERVICE"] + ("SubState", "Type", "Restart", "FragmentPath")
FORMAT = (
    "{{json .Id}} {{json .Image}} {{json .Config.Image}} "
    "{{json .Config.Labels}} {{json .State}} {{json .RestartCount}} "
    "{{json .HostConfig.NetworkMode}} {{json .HostConfig.ReadonlyRootfs}} "
    "{{json .HostConfig.RestartPolicy.Name}} {{json .Mounts}}"
)


def unit_name(name):
    """Restrict all runtime queries to the disposable namespace."""
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError("invalid QA runtime name")
    return name + ".service"


def decode(raw):
    """Decode the fixed sequence of JSON values without exposing secrets."""
    decoder = json.JSONDecoder()
    values = []
    while raw.strip():
        value, end = decoder.raw_decode(raw.lstrip())
        values.append(value)
        raw = raw.lstrip()[end:]
    if len(values) != 10:
        raise ValueError("unexpected Docker observation")
    return values


def service_identity(data, name):
    """Require a fresh active transient service and stable invocation."""
    unit = unit_name(name)
    invocation = data["InvocationID"]
    if (
        data["Id"] != unit
        or data["LoadState"] != "loaded"
        or data["ActiveState"] != "active"
        or data["SubState"] != "running"
        or data["Result"] != "success"
        or data["Type"] != "exec"
        or data["Restart"] != "no"
        or data["ControlPID"] != "0"
        or data["FragmentPath"] != f"/run/systemd/transient/{unit}"
        or not HEX32.fullmatch(invocation)
        or invocation == "0" * 32
        or OBS["number"](data["MainPID"]) <= 0
        or OBS["number"](data["ExecMainStartTimestampMonotonic"]) <= 0
        or data["ExecMainExitTimestampMonotonic"] != "0"
    ):
        raise ValueError("unexpected QA service identity")
    return invocation


def validate_container(values, expected, invocation):
    """Require exact immutable image and restricted disposable runtime."""
    cid, image, reference, labels, state, restarts, net, ro, policy, mounts = (
        values
    )
    if (
        not isinstance(cid, str)
        or not HEX64.fullmatch(cid)
        or image != expected["image_id"]
        or reference != IMAGE + expected["digest"]
        or labels.get("org.opencontainers.image.revision")
        != expected["commit"]
        or labels.get("org.opencontainers.image.version")
        != "v" + expected["version"]
        or labels.get("svt.qa.invocation") != invocation
        or type(restarts) is not int
        or restarts != 0
        or net != "none"
        or ro is not True
        or policy != "no"
        or mounts != []
    ):
        raise ValueError("unexpected QA container identity")
    require_running(state)
    return dict(
        container_id=cid,
        invocation=invocation,
        image_id=image,
        started_at=state["StartedAt"],
        pid=state["Pid"],
    )


def require_running(state):
    """Reject stopped, restarting or killed probe containers."""
    if (
        state.get("Running") is not True
        or state.get("Status") != "running"
        or state.get("Restarting") is not False
        or state.get("OOMKilled") is not False
        or type(state.get("Pid")) is not int
        or state["Pid"] <= 0
        or not isinstance(state.get("StartedAt"), str)
        or not state["StartedAt"].startswith("20")
    ):
        raise ValueError("unexpected QA container state")


def capture(name, expected):
    """Bracket Docker inspection with two real systemd observations."""
    unit = unit_name(name)
    first = OBS["show"](unit, FIELDS)
    invocation = service_identity(first, name)
    raw = OBS["run"](
        ["docker", "inspect", "--type", "container", "--format", FORMAT, name]
    )
    result = validate_container(decode(raw), expected, invocation)
    if OBS["show"](unit, FIELDS) != first:
        raise ValueError("service changed during runtime observation")
    return result
