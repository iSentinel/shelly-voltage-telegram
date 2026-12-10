#!/usr/bin/env python3
"""One-shot private Linux receipt channel for disposable QA only.

The launcher must establish the expected process and runtime provenance.
No listener, public endpoint, production installation or deployment authority.
"""

import json
import os
import re
import runpy
import socket
import struct
import threading
import time
from pathlib import Path

NATIVE = runpy.run_path(
    str(Path(__file__).with_name("supervised-native-evidence-qa.py"))
)
MAX_PACKET = 2048
CREDENTIAL = struct.Struct("3i")


def process_identity(pid):
    """Bind a live process to its start tick and clock namespace."""
    if type(pid) is not int or pid <= 0:
        raise ValueError("invalid process ID")
    root = Path("/proc") / str(pid)
    raw = (root / "stat").read_text()
    fields = raw.rsplit(")", 1)[1].split()
    if fields[0] in ("Z", "X", "x"):
        raise ValueError("process is not live")
    return (pid, int(fields[19]), os.readlink(root / "ns/time"))


def channel():
    """Create an unnamed inherited socket pair with kernel credentials."""
    reader, writer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    try:
        reader.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        return reader, writer
    except OSError:
        reader.close()
        writer.close()
        raise


def send_receipt(writer, bot):
    """Transfer only a private receipt consumed from the application."""
    receipt = bot.take_native_receipt()
    if receipt is None:
        raise ValueError("no native receipt")
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    if not 0 < len(raw) <= MAX_PACKET:
        raise ValueError("invalid receipt size")
    writer.settimeout(2)
    if writer.send(raw) != len(raw):
        raise ValueError("incomplete receipt packet")


def unique_object(pairs):
    """Reject duplicate JSON fields rather than silently overwrite them."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt field")
        result[key] = value
    return result


def close_unexpected_rights(ancillary):
    """Close received descriptors before rejecting ancillary data."""
    for level, kind, data in ancillary:
        if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
            width = struct.calcsize("i")
            for (fd,) in struct.iter_unpack(
                "i", data[: len(data) // width * width]
            ):
                os.close(fd)


def packet(reader, deadline):
    """Read one bounded packet and exactly one kernel credential record."""
    remaining = (deadline - time.monotonic_ns()) / 1_000_000_000
    if not 0 < remaining <= 120:
        raise ValueError("invalid receive deadline")
    reader.settimeout(remaining)
    raw, ancillary, flags, _ = reader.recvmsg(
        MAX_PACKET,
        socket.CMSG_SPACE(CREDENTIAL.size) + socket.CMSG_SPACE(4),
        socket.MSG_CMSG_CLOEXEC,
    )
    close_unexpected_rights(ancillary)
    if not raw or flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC):
        raise ValueError("truncated or empty receipt")
    if len(ancillary) != 1:
        raise ValueError("missing peer credentials")
    level, kind, data = ancillary[0]
    if (level, kind, len(data)) != (
        socket.SOL_SOCKET,
        socket.SCM_CREDENTIALS,
        CREDENTIAL.size,
    ):
        raise ValueError("unexpected ancillary record")
    return json.loads(raw, object_pairs_hook=unique_object), CREDENTIAL.unpack(
        data
    )


def validate(receipt, expected, bounds):
    """Bind nonce and observer instance before validating legacy fields."""
    if not isinstance(receipt, dict):
        raise ValueError("invalid receipt object")
    for key, size in (("nonce", 64), ("instance", 32), ("invocation", 32)):
        value = expected[key]
        if (
            not isinstance(value, str)
            or not re.fullmatch("[a-f0-9]{" + str(size) + "}", value)
            or value == "0" * size
            or receipt.get(key) != value
        ):
            raise ValueError("receipt attempt identity mismatch")
    delivery = {
        k: v for k, v in receipt.items() if k not in ("nonce", "instance")
    }
    NATIVE["validate_delivery"](
        delivery, expected, expected["invocation"], bounds
    )
    return delivery


class Receiver:
    """Single-use channel verifier; a failed attempt cannot be retried."""

    def __init__(self, reader, peer, expected, started, deadline):
        """Pin caller-reviewed peer identity and attempt interval."""
        self.reader = reader
        self.peer = tuple(peer)
        if len(self.peer) != 3 or any(
            type(x) is not int or x < 0 for x in self.peer
        ):
            raise ValueError("invalid peer credentials")
        now = time.monotonic_ns()
        if (
            type(started) is not int
            or type(deadline) is not int
            or not 0 < started <= now < deadline <= now + 120_000_000_000
        ):
            raise ValueError("invalid attempt interval")
        self.identity = process_identity(self.peer[0])
        if self.identity[2] != os.readlink("/proc/self/ns/time"):
            raise ValueError("different monotonic clock namespace")
        self.expected = dict(expected)
        self.started = started
        self.deadline = deadline
        self.used = False
        self.lock = threading.Lock()

    def receive(self):
        """Consume the channel under a lock even on validation failure."""
        with self.lock:
            if self.used:
                raise ValueError("receipt channel already consumed")
            self.used = True
            try:
                receipt, peer = packet(self.reader, self.deadline)
                now = time.monotonic_ns()
                if (
                    peer != self.peer
                    or process_identity(peer[0]) != self.identity
                ):
                    raise ValueError("peer identity changed")
                if time.monotonic_ns() > self.deadline:
                    raise ValueError("receipt arrived late")
                return validate(receipt, self.expected, (self.started, now))
            finally:
                self.reader.close()
