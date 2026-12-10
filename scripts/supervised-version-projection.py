#!/usr/bin/env python3
"""Publish minimal version metadata in a disposable QA namespace.

The caller must independently verify signatures and accept the candidate.
This module does not install a service, deploy an image or grant authority.
"""

import json
import os
import re
import stat
import tempfile
from pathlib import Path

VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+-hw")
DIGEST = re.compile(r"sha256:[a-f0-9]{64}")


def encode(version, digest):
    """Project exactly two validated public fields."""
    if not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError("invalid release version")
    if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
        raise ValueError("invalid immutable digest")
    return (
        json.dumps(dict(version=version, digest=digest), sort_keys=True) + "\n"
    ).encode("ascii")


def directory(path):
    """Require a root-controlled namespace and nonwritable ancestors."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("invalid directory")
    if not path.name.startswith("svt-projection-qa-"):
        raise ValueError("disposable QA namespace required")
    for parent in (path, *path.parents):
        info = parent.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != 0
            or info.st_mode & 0o022
        ):
            raise ValueError("unsafe projection directory")


def read(path):
    """Observe an absent or canonical root-owned version projection."""
    directory(path.parent)
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != 0
            or info.st_gid != 0
            or stat.S_IMODE(info.st_mode) != 0o644
        ):
            raise ValueError("unsafe existing projection")
        raw = stream.read(1025)
    if len(raw) > 1024:
        raise ValueError("oversized projection")
    value = json.loads(raw)
    if set(value) != {"version", "digest"} or encode(**value) != raw:
        raise ValueError("noncanonical projection")
    return raw


def sync_directory(path):
    """Persist publication in the directory."""
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(folder, previous, accepted, observed):
    """Replace only a reviewed prior value with matching pair evidence.

    Caller serializes publication; accepted/observed are sanitized
    (version, immutable digest) tuples from separate checks.
    """
    directory(folder)
    if os.geteuid() != 0 or os.getegid() != 0:
        raise ValueError("root publication required")
    if accepted != observed:
        raise ValueError("accepted pair mismatch")
    raw = encode(*accepted)
    target = folder / "deployed.json"
    expected = None if previous is None else encode(*previous)
    if read(target) != expected:
        raise ValueError("previous projection changed")
    with tempfile.NamedTemporaryFile(
        dir=folder, prefix=".projection-", delete=False
    ) as stream:
        temp = Path(stream.name)
        try:
            os.fchmod(stream.fileno(), 0o644)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            if read(target) != expected:
                raise ValueError("projection changed before publication")
            os.replace(temp, target)
            sync_directory(folder)
            if read(target) != raw:
                raise ValueError("projection readback mismatch")
        finally:
            temp.unlink(missing_ok=True)
