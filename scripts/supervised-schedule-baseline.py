#!/usr/bin/env python3
"""Immutable auxiliary schedule evidence for a retained supervisor.

No timer, Docker, marker or deployment operations. Caller holds the locks
and binds the record digest to an independently reviewed transaction.
"""

import hashlib
import json
import os
import re
import runpy
import stat
from pathlib import Path

JOURNAL = runpy.run_path(
    str(Path(__file__).resolve().with_name("supervised-transition-journal.py"))
)
ROLES = {"editor", "forecast", "backup", "check"}
MAX_RECORD = 8192
BOOT = r"[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}"
SERVICE_KEYS = {"state", "result", "main_pid", "control_pid", "invocation"}


def matches(pattern, value):
    """Validate strings without coercing missing or malformed values."""
    return isinstance(value, str) and re.fullmatch(pattern, value) is not None


def validate_service(value):
    """Require complete original service evidence."""
    if not isinstance(value, dict) or set(value) != SERVICE_KEYS:
        raise ValueError("invalid service baseline")
    if value["state"] not in (
        "active",
        "inactive",
        "activating",
        "deactivating",
        "failed",
    ):
        raise ValueError("invalid original service state")
    if not matches(r"[a-z-]{1,40}", value["result"]):
        raise ValueError("invalid service result")
    if any(
        type(value[k]) is not int or not 0 <= value[k] < 2**32
        for k in ("main_pid", "control_pid")
    ):
        raise ValueError("invalid service pid")
    if not matches(
        r"[a-f0-9]{32}:[0-9]{1,20}:[0-9]{1,20}", value["invocation"]
    ):
        raise ValueError("invalid invocation evidence")


def validate(record):
    """Check the exact schema and independently bound identities."""
    keys = {
        "schema",
        "token",
        "plan_sha256",
        "boot_id",
        "container_id",
        "timers",
        "services",
    }
    if not isinstance(record, dict) or set(record) != keys:
        raise ValueError("invalid baseline schema")
    if type(record["schema"]) is not int or record["schema"] != 1:
        raise ValueError("unsupported baseline schema")
    JOURNAL["encode"](record["token"], record["plan_sha256"], "staged")
    if not matches(BOOT, record["boot_id"]) or not matches(
        r"[a-f0-9]{64}", record["container_id"]
    ):
        raise ValueError("invalid boot or container identity")
    timers, services = record["timers"], record["services"]
    if not all(
        isinstance(v, dict) and set(v) == ROLES for v in (timers, services)
    ):
        raise ValueError("invalid role inventory")
    for role in ROLES:
        timer = timers[role]
        if not isinstance(timer, dict) or set(timer) != {
            "state",
            "enablement",
        }:
            raise ValueError("invalid timer evidence")
        if timer["state"] not in ("active", "inactive") or timer[
            "enablement"
        ] not in ("enabled", "disabled"):
            raise ValueError("unreviewed timer state")
        validate_service(services[role])


def encode(record):
    """Return bounded canonical ASCII bytes."""
    validate(record)
    raw = (
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("ascii")
    if len(raw) > MAX_RECORD:
        raise ValueError("oversized baseline")
    return raw


def read_raw(path):
    """Read a private regular record with no linked aliases."""
    JOURNAL["private_parent"](path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("unsafe baseline record")
        raw = stream.read(MAX_RECORD + 1)
    if len(raw) > MAX_RECORD:
        raise ValueError("oversized baseline")
    return raw


def save(path, record):
    """Create once, fsync using the journal primitive and verify readback."""
    raw = encode(record)
    JOURNAL["write_record"](path, raw, True)
    if read_raw(path) != raw:
        raise ValueError("baseline readback mismatch")
    return hashlib.sha256(raw).hexdigest()


def load(path, digest, token, plan_sha256, boot_id, container_id):
    """Reject foreign, altered or cross-boot baseline observations."""
    raw = read_raw(path)
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("baseline digest mismatch")
    record = json.loads(raw.decode("ascii"))
    if encode(record) != raw:
        raise ValueError("noncanonical baseline")
    expected = (token, plan_sha256, boot_id, container_id)
    actual = tuple(
        record[k] for k in ("token", "plan_sha256", "boot_id", "container_id")
    )
    if actual != expected:
        raise ValueError("baseline identity mismatch")
    return record
