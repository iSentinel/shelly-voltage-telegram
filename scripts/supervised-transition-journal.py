#!/usr/bin/env python3
"""Durable phase record for a retained-supervisor cutover.

Caller owns both operator and update gates and verifies live evidence.
This module does not control services, clear markers or authorize recovery.
"""

from __future__ import annotations

import json
import os
import re
import stat
import tempfile
from pathlib import Path

TRANSITIONS = {
    "staged": ("preboot",),
    "preboot": ("previous-pair-restored", "candidate-may-have-run"),
    "previous-pair-restored": (),
    "candidate-may-have-run": ("verified",),
    "verified": (),
}
MAX_RECORD = 1024


def encode(
    token: str, plan_sha256: str, phase: str, proof_sha256=None
) -> bytes:
    """Canonical bounded record with an independently reviewed plan digest."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{5,95}", token):
        raise ValueError("invalid transaction token")
    if not re.fullmatch(r"[a-f0-9]{64}", plan_sha256):
        raise ValueError("invalid plan digest")
    if phase not in TRANSITIONS:
        raise ValueError("invalid phase")
    record = dict(schema=1, token=token, plan_sha256=plan_sha256, phase=phase)
    if proof_sha256 is not None:
        if (
            phase != "verified"
            or not isinstance(proof_sha256, str)
            or not re.fullmatch(r"[a-f0-9]{64}", proof_sha256)
        ):
            raise ValueError("invalid journal proof digest")
        record.update(schema=2, proof_sha256=proof_sha256)
    return (
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("ascii")


def private_parent(path: Path) -> None:
    """Require a private caller-owned immediate journal directory."""
    if not path.is_absolute():
        raise ValueError("absolute journal path required")
    info = path.parent.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise ValueError("journal directory not private")


def read_record(path: Path, token: str, plan_sha256: str) -> dict:
    """Read canonical journal; reject linked or foreign records."""
    private_parent(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != os.geteuid()
            or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("journal file not private")
        raw = stream.read(MAX_RECORD + 1)
    if len(raw) > MAX_RECORD:
        raise ValueError("oversized journal")
    data = json.loads(raw.decode("ascii"))
    if not isinstance(data, dict) or not isinstance(data.get("phase"), str):
        raise ValueError("invalid journal")
    phase = data["phase"]
    if raw != encode(token, plan_sha256, phase, data.get("proof_sha256")):
        raise ValueError("journal identity or encoding mismatch")
    return data


def read_phase(path: Path, token: str, plan_sha256: str) -> str:
    """Read the canonical phase for either supported schema."""
    return read_record(path, token, plan_sha256)["phase"]


def sync_parent(path: Path) -> None:
    """Persist journal directory changes."""
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def write_record(
    path: Path, raw: bytes, create: bool, checkpoint=None
) -> None:
    """Fsync data, publish atomically, then fsync the private directory."""
    private_parent(path)
    fd, temp = tempfile.mkstemp(prefix=".phase-", dir=path.parent)
    temporary = Path(temp)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if checkpoint:
            checkpoint("before-publish")
        if create:
            os.link(temporary, path, follow_symlinks=False)
            temporary.unlink()
        else:
            os.replace(temporary, path)
        if checkpoint:
            checkpoint("after-publish")
        sync_parent(path)
    finally:
        temporary.unlink(missing_ok=True)


def initialize(path: Path, token: str, plan_sha256: str) -> None:
    """Create exactly one staged journal, never overwrite existing evidence."""
    write_record(path, encode(token, plan_sha256, "staged"), True)
    if read_phase(path, token, plan_sha256) != "staged":
        raise ValueError("initial journal readback mismatch")


def advance(
    path: Path,
    token: str,
    plan_sha256: str,
    expected: str,
    next_phase: str,
    checkpoint=None,
    proof_sha256=None,
) -> None:
    """Require the expected phase and a legal forward transition."""
    if next_phase not in TRANSITIONS.get(expected, ()):
        raise ValueError("illegal phase transition")
    if read_phase(path, token, plan_sha256) != expected:
        raise ValueError("stale journal phase")
    write_record(
        path,
        encode(token, plan_sha256, next_phase, proof_sha256),
        False,
        checkpoint,
    )
    record = read_record(path, token, plan_sha256)
    if (
        record["phase"] != next_phase
        or record.get("proof_sha256") != proof_sha256
    ):
        raise ValueError("phase readback mismatch")
