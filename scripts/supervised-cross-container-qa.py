#!/usr/bin/env python3
"""Disposable cross-container receipt observation; no production authority."""

import json
import os
import re
import runpy
import secrets
import socket
import stat
import time
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
BIND = runpy.run_path(str(HERE / "supervised-supervisor-binding-qa.py"))
RUNTIME = BIND["RUNTIME"]
IPC = BIND["IPC"]
OBS = BIND["OBS"]
WORKER = "/qa/scripts/supervised-cross-container-worker-qa.py"


def scope(root):
    """Require the private disposable root and fixed source/socket paths."""
    root = Path(root)
    info = root.lstat()
    if (
        root.parent != Path("/tmp")
        or not re.fullmatch(r"svt-cross-qa-[a-zA-Z0-9]{8}", root.name)
        or not stat.S_ISDIR(info.st_mode)
        or info.st_uid != 0
        or stat.S_IMODE(info.st_mode) != 0o755
    ):
        raise ValueError("invalid QA root")
    for name in ("source", "ipc"):
        info = (root / name).lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0:
            raise ValueError("invalid QA directory")
        if info.st_mode & 0o022:
            raise ValueError("writable QA directory")
    return root


@contextmanager
def listener(root):
    """Listen once on an isolated socket, inaccessible to unrelated UIDs."""
    path = scope(root) / "ipc" / "receipt.sock"
    if os.path.lexists(path):
        raise ValueError("QA socket already exists")
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        server.bind(str(path))
        try:
            os.chown(path, 10001, 10001)
            os.chmod(path, 0o600)
            server.listen(1)
            server.settimeout(10)
            yield server
        finally:
            path.unlink(missing_ok=True)


def args(root, name, expected, invocation):
    """Build the exact read-only QA launcher profile."""
    prefix = BIND["launcher_argv"](name, expected, invocation)[:-6]
    return (
        *prefix,
        "--tmpfs",
        "/tmp:rw,nosuid,nodev,size=64m",
        "--mount",
        f"type=bind,source={root}/source,target=/qa,readonly",
        "--mount",
        f"type=bind,source={root}/ipc,target=/ipc,readonly",
        "--entrypoint",
        "python",
        RUNTIME["IMAGE"] + expected["digest"],
        "-B",
        WORKER,
    )


def mounts(values, root):
    """Reject anything beyond the two exact readonly disposable binds."""
    expected = {(str(root / "source"), "/qa"), (str(root / "ipc"), "/ipc")}
    if not isinstance(values, list) or len(values) != 2:
        raise ValueError("unexpected mount inventory")
    actual = set()
    for mount in values:
        if mount.get("Type") != "bind" or mount.get("RW") is not False:
            raise ValueError("unexpected writable mount")
        actual.add((mount.get("Source"), mount.get("Destination")))
    if actual != expected:
        raise ValueError("foreign mount")


def runtime(root, name, expected, invocation):
    """Verify actual Docker identity and exact extra QA mounts."""
    raw = OBS["run"](
        [
            "docker",
            "inspect",
            "--type",
            "container",
            "--format",
            RUNTIME["FORMAT"],
            name,
        ]
    )
    values = RUNTIME["decode"](raw)
    mounts(values[-1], root)
    values[-1] = []
    return RUNTIME["validate_container"](values, expected, invocation)


def capture(root, name, expected):
    """Verify launcher, PID 1 and stable runtime across observations."""
    scope(root)
    unit = RUNTIME["unit_name"](name)
    first = OBS["show"](unit, BIND["FIELDS"])
    invocation = RUNTIME["service_identity"](first, name)
    observed = runtime(root, name, expected, invocation)
    launcher = BIND["process"](int(first["MainPID"]))
    worker = BIND["process"](observed["pid"])
    if launcher["argv"] != args(root, name, expected, invocation):
        raise ValueError("foreign QA launcher")
    if worker["argv"] != ("python", "-B", WORKER):
        raise ValueError("foreign QA worker")
    # The preceding exact profile checks replace only the sleep-probe argv.
    BIND["validate_launcher"](
        first,
        dict(launcher, argv=BIND["launcher_argv"](name, expected, invocation)),
        name,
        expected,
    )
    peer = BIND["validate_worker"](
        observed, dict(worker, argv=("python", *BIND["PROBE"])), launcher
    )
    if (
        OBS["show"](unit, BIND["FIELDS"]) != first
        or runtime(root, name, expected, invocation) != observed
    ):
        raise ValueError("QA runtime changed")
    return dict(
        runtime=observed,
        peer=peer,
        launcher=launcher["identity"],
        worker=worker["identity"],
    )


@contextmanager
def retained(root, name, expected):
    """Pin both processes with pidfds and reobserve before acceptance."""
    baseline = capture(root, name, expected)
    fds = []
    try:
        for key in ("launcher", "worker"):
            fds.append(os.pidfd_open(baseline[key][0]))

        def check():
            """Fail on original-process exit or runtime change."""
            for fd in fds:
                BIND["require_live"](fd)
            if capture(root, name, expected) != baseline:
                raise ValueError("cross-container identity changed")
            for fd in fds:
                BIND["require_live"](fd)

        check()
        yield baseline, check
    finally:
        for fd in fds:
            os.close(fd)


def exchange(server, bound, check):
    """Send fresh challenge, bind kernel peer, consume exactly one receipt."""
    started = time.monotonic_ns()
    deadline = started + 20_000_000_000
    key = secrets.token_bytes(32)
    nonce = secrets.token_hex(32)
    check()
    reader, _ = server.accept()
    with reader:
        reader.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        peer, expected = bootstrap(reader, bound, key, nonce, deadline)
        check()
        receiver = IPC["Receiver"](reader, peer, expected, started, deadline)
        if receiver.identity != bound["worker"]:
            raise ValueError("worker identity changed")
        delivery = receiver.receive()
        check()
        return dict(
            delivery=delivery, nonce=nonce, instance=expected["instance"]
        )


def bootstrap(reader, bound, key, nonce, deadline):
    """Require kernel-authenticated connection and bootstrap message."""
    import hmac
    from hashlib import sha256

    invocation = bound["runtime"]["invocation"]
    peer = IPC["CREDENTIAL"].unpack(
        reader.getsockopt(
            socket.SOL_SOCKET, socket.SO_PEERCRED, IPC["CREDENTIAL"].size
        )
    )
    if peer != bound["peer"]:
        raise ValueError("foreign connected peer")
    challenge = dict(
        key=key.hex(), nonce=nonce, invocation=invocation, deadline=deadline
    )
    reader.send(json.dumps(challenge).encode())
    hello, sender = IPC["packet"](reader, deadline)
    if sender != peer or set(hello) != {"instance"}:
        raise ValueError("foreign bootstrap")
    expected = dict(
        nonce=nonce,
        instance=hello["instance"],
        invocation=invocation,
        message_id=1807,
        chat_binding=hmac.new(key, b"svt-chat-v1:-100123", sha256).hexdigest(),
    )
    return peer, expected
