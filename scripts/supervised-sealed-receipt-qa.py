#!/usr/bin/env python3
"""Preserve validated IPC provenance inside a disposable sealed transaction.

Peer/container association is supplied by a controlled QA launcher; no
production startup, trusted live readiness or deployment authority.
"""

import hashlib
import json
import os
import re
import runpy
import stat
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
IPC = runpy.run_path(str(HERE / "supervised-private-receipt-qa.py"))
CORE = runpy.run_path(str(HERE / "supervised-native-observer-qa.py"))
SWITCH = runpy.run_path(str(HERE / "supervised-sealed-switch.py"))
FILE = "native-receipt-proof.json"


def prepare(root, plan):
    """Require one sealed, fresh attempt and an absent proof record."""
    attempt = plan["receipt_attempt"]
    if not isinstance(attempt, dict) or set(attempt) != {"nonce", "instance"}:
        raise ValueError("invalid sealed receipt attempt")
    for key, size in (("nonce", 64), ("instance", 32)):
        value = attempt[key]
        if (
            not isinstance(value, str)
            or not re.fullmatch("[a-f0-9]{" + str(size) + "}", value)
            or value == "0" * size
        ):
            raise ValueError("invalid sealed attempt identity")
    if os.path.lexists(root / FILE):
        raise ValueError("receipt proof already exists")


def capture_runtime(adapter, check):
    """Observe QA runtime and independently resolve process identity."""
    check()
    raw = adapter.observe_ipc_runtime()
    check()
    if not isinstance(raw, dict) or set(raw) != {"runtime", "peer"}:
        raise ValueError("missing IPC runtime")
    peer = tuple(raw["peer"])
    if len(peer) != 3 or any(type(x) is not int or x < 0 for x in peer):
        raise ValueError("invalid IPC peer")
    return (
        CORE["runtime_identity"](raw["runtime"]),
        peer,
        IPC["process_identity"](peer[0]),
    )


def receive(adapter, plan, check, first, started):
    """Read one actual kernel-credential packet, not adapter receipt bytes."""
    runtime, peer, identity = first
    expected = dict(
        plan["receipt_attempt"],
        invocation=runtime["invocation"],
        message_id=plan["native_binding"]["message_id"],
        chat_binding=plan["native_binding"]["chat_binding"],
    )
    check()
    reader = adapter.open_receipt_channel()
    try:
        check()
        receiver = IPC["Receiver"](
            reader, peer, expected, started, started + 10_000_000_000
        )
        if receiver.identity != identity:
            raise ValueError("peer replaced before receive")
        delivery = receiver.receive()
        check()
        return delivery
    finally:
        reader.close()


def observe(root, plan, context, adapter, check, started, wall):
    """Bind delivery, actual snapshots and two stable runtime observations."""
    key, target, _ = context
    first = capture_runtime(adapter, check)
    delivery = receive(adapter, plan, check, first, started)
    finished = time.monotonic_ns()
    paths = (root / "database", root / "observer-post.sqlite")
    binding = CORE["history_binding"](paths, key, target, (wall, time.time()))
    if capture_runtime(adapter, check) != first:
        raise ValueError("IPC runtime drift")
    if (
        CORE["history_binding"](paths, key, target, (wall, time.time()))
        != binding
    ):
        raise ValueError("late IPC history drift")
    runtime, peer, identity = first
    observed = dict(runtime, **binding, delivery=delivery)
    proof = dict(
        attempt=plan["receipt_attempt"].copy(),
        peer=list(peer),
        process=list(identity),
        observed=observed,
        bounds=[started, finished],
    )
    check()
    return observed, (started, finished), proof


def accept(root, plan, context, adapter, check, previous_container):
    """Start once and require collected IPC and history evidence."""
    prepare(root, plan)
    path = root / "observer-post.sqlite"
    if (
        SWITCH["identity"](path) != plan["observer_post_id"]
        or SWITCH["digest"](path) != context[2]
    ):
        raise ValueError("IPC baseline changed")
    wall = time.time()
    started = time.monotonic_ns()
    check()
    if adapter.start_candidate() is not True:
        raise ValueError("IPC candidate start failed")
    check()
    result = observe(root, plan, context, adapter, check, started, wall)
    CORE["NATIVE"]["accept"](
        plan["native_binding"],
        plan["new"],
        previous_container,
        result[0],
        result[1],
    )
    if SWITCH["identity"](path) != plan["observer_post_id"]:
        raise ValueError("IPC snapshot replaced")
    return result


def live_peer(proof):
    """Reject peer exit or replacement before journal publication."""
    if list(IPC["process_identity"](proof["peer"][0])) != proof["process"]:
        raise ValueError("receipt peer no longer live")


def persist(root, plan, reviewed, proof, check):
    """Persist exact sanitized provenance before the verified phase."""
    check()
    live_peer(proof)
    if proof["attempt"] != plan["receipt_attempt"]:
        raise ValueError("receipt attempt changed")
    raw = (
        json.dumps(
            dict(
                schema=1,
                token=plan["token"],
                plan_sha256=reviewed,
                proof=proof,
            ),
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode()
    path = root / FILE
    SWITCH["JOURNAL"]["write_record"](path, raw, True)
    verify_record(path, raw)
    check()
    live_peer(proof)
    return raw


def verify_record(path, raw):
    """Read back the exact private proof before accepting the journal."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) != 0o600
            or stream.read(len(raw) + 1) != raw
        ):
            raise ValueError("receipt proof readback failed")


def commit_guard(root, proof, raw, check):
    """Recheck the proof and live peer immediately before journal publish."""

    def checkpoint(point):
        """Never use an after-publication check as rollback authority."""
        if point == "before-publish":
            check()
            verify_record(root / FILE, raw)
            live_peer(proof)

    return checkpoint


def commit_verified(root, plan, reviewed, proof, check):
    """Bind the fsynced private proof to the canonical verified journal."""
    raw = persist(root, plan, reviewed, proof, check)
    digest = hashlib.sha256(raw).hexdigest()
    checkpoint = commit_guard(root, proof, raw, check)
    SWITCH["JOURNAL"]["advance"](
        root / "transaction.json",
        plan["token"],
        reviewed,
        "candidate-may-have-run",
        "verified",
        checkpoint,
        proof_sha256=digest,
    )
    check_bound(root, plan, reviewed, digest)
    return digest


def check_bound(root, plan, reviewed, digest):
    """Reject missing, changed or downgraded proof and journal records."""
    record = SWITCH["JOURNAL"]["read_record"](
        root / "transaction.json", plan["token"], reviewed
    )
    if (
        not isinstance(digest, str)
        or record["schema"] != 2
        or record["phase"] != "verified"
        or record["proof_sha256"] != digest
    ):
        raise ValueError("verified proof binding absent or changed")
    crash = runpy.run_path(str(HERE / "supervised-proof-crash-qa.py"))
    if crash["read_proof"](root / FILE, plan["token"], reviewed) != digest:
        raise ValueError("verified receipt proof changed")
