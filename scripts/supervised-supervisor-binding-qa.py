#!/usr/bin/env python3
"""Bind a disposable Docker probe to its systemd launcher and Linux PIDs.

QA-only, same observer PID namespace; not a monitor or delivery proof.
"""

import os
import runpy
import select
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = runpy.run_path(str(HERE / "supervised-runtime-identity-qa.py"))
IPC = runpy.run_path(str(HERE / "supervised-private-receipt-qa.py"))
OBS = RUNTIME["OBS"]
PROBE = ("-B", "-c", "import time; time.sleep(45)")
FIELDS = RUNTIME["FIELDS"] + ("ControlGroup",)


def process(pid):
    """Collect only fixed process metadata for the reviewed QA launcher."""
    root = Path("/proc") / str(pid)
    identity = IPC["process_identity"](pid)
    keys = {"Uid", "Gid", "NSpid", "CapEff", "NoNewPrivs"}
    fields = {}
    for line in (root / "status").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in keys:
            fields[key] = value.split()
    argv = (root / "cmdline").read_bytes().split(b"\0")
    if argv[-1] != b"" or set(fields) != keys:
        raise ValueError("incomplete process observation")
    result = dict(
        identity=identity,
        status=fields,
        cgroup=(root / "cgroup").read_text().strip(),
        pidns=os.readlink(root / "ns/pid"),
        argv=tuple(x.decode() for x in argv[:-1]),
    )
    if IPC["process_identity"](pid) != identity:
        raise ValueError("process replaced during observation")
    return result


def launcher_argv(name, expected, invocation):
    """Describe the exact controlled Docker CLI invocation."""
    return (
        "docker",
        "run",
        "--rm",
        "--pull",
        "never",
        "--name",
        name,
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        "10001:10001",
        "--label",
        "svt.qa.invocation=" + invocation,
        "--entrypoint",
        "python",
        RUNTIME["IMAGE"] + expected["digest"],
        *PROBE,
    )


def validate_launcher(service, launcher, name, expected):
    """Bind systemd MainPID to the exact isolated Docker command."""
    group = "/system.slice/" + RUNTIME["unit_name"](name)
    pid = OBS["number"](service["MainPID"])
    if (
        service["ControlGroup"] != group
        or launcher["cgroup"] != "0::" + group
        or launcher["identity"][0] != pid
        or launcher["status"]["Uid"] != ["0"] * 4
        or launcher["status"]["Gid"] != ["0"] * 4
        or launcher["argv"]
        != launcher_argv(name, expected, service["InvocationID"])
    ):
        raise ValueError("launcher identity mismatch")


def validate_worker(runtime, worker, launcher):
    """Bind container init to exact cgroup, credentials and namespaces."""
    pid = runtime["pid"]
    status = worker["status"]
    group = "0::/system.slice/docker-" + runtime["container_id"] + ".scope"
    if (
        worker["identity"][0] != pid
        or worker["cgroup"] != group
        or status["Uid"] != ["10001"] * 4
        or status["Gid"] != ["10001"] * 4
        or status["NSpid"] != [str(pid), "1"]
        or status["CapEff"] != ["0000000000000000"]
        or status["NoNewPrivs"] != ["1"]
        or worker["argv"] != ("python", *PROBE)
        or worker["pidns"] == launcher["pidns"]
        or worker["identity"][2] != launcher["identity"][2]
        or worker["identity"][2] != os.readlink("/proc/self/ns/time")
    ):
        raise ValueError("container process identity mismatch")
    return (pid, 10001, 10001)


def capture(name, expected):
    """Bracket process observations with exact Docker/systemd identities."""
    unit = RUNTIME["unit_name"](name)
    first = OBS["show"](unit, FIELDS)
    invocation = RUNTIME["service_identity"](first, name)
    runtime = RUNTIME["capture"](name, expected)
    if runtime["invocation"] != invocation:
        raise ValueError("supervisor invocation drift")
    launcher = process(OBS["number"](first["MainPID"]))
    worker = process(runtime["pid"])
    validate_launcher(first, launcher, name, expected)
    peer = validate_worker(runtime, worker, launcher)
    if (
        OBS["show"](unit, FIELDS) != first
        or RUNTIME["capture"](name, expected) != runtime
    ):
        raise ValueError("supervisor binding drift")
    return dict(
        runtime=runtime,
        peer=peer,
        launcher=launcher["identity"],
        worker=worker["identity"],
    )


def require_live(fd):
    """Fail if the retained kernel process handle has signaled exit."""
    poller = select.poll()
    poller.register(fd, select.POLLIN)
    if poller.poll(0):
        raise ValueError("retained process exited")


@contextmanager
def retain(name, expected):
    """Keep pidfds for both exact processes across independent rechecks."""
    baseline = capture(name, expected)
    fds = []
    try:
        for key in ("launcher", "worker"):
            fds.append(os.pidfd_open(baseline[key][0]))

        def check():
            """Reject process exit or any observed identity drift."""
            for fd in fds:
                require_live(fd)
            if capture(name, expected) != baseline:
                raise ValueError("retained supervisor changed")
            for fd in fds:
                require_live(fd)

        check()
        yield baseline, check
    finally:
        for fd in fds:
            os.close(fd)
