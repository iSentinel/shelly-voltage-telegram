#!/usr/bin/env python3
"""Stage synthetic local configuration in a disposable root-owned fixture.

Never access the production namespace. A partial stage is not accepted.
"""

import os
import re
import stat
from pathlib import Path

SECRET_NAMES = (
    "shelly_password",
    "shelly_l2_password",
    "shelly_l3_password",
    "telegram_token",
    "telegram_chat_id",
)
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
LIMIT = 128 * 1024


def metadata(info):
    """Capture file identity and metadata for in-memory comparisons."""
    return (
        info.st_dev,
        info.st_ino,
        info.st_mode,
        info.st_uid,
        info.st_gid,
        info.st_nlink,
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def require_directory(fd, uid, gid, mode):
    """Require the exact reviewed directory metadata."""
    info = os.fstat(fd)
    if (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) != (
        uid,
        gid,
        mode,
    ):
        raise ValueError("unexpected directory metadata")


def snapshot(fd, name, uid, gid):
    """Read bounded bytes only from a regular, unlinked private file."""
    handle = os.open(name, FILE_FLAGS, dir_fd=fd)
    with os.fdopen(handle, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or (info.st_uid, info.st_gid) != (uid, gid)
            or stat.S_IMODE(info.st_mode) != 0o600
            or not 0 < info.st_size <= LIMIT
        ):
            raise ValueError("unsafe configuration file")
        data = stream.read(LIMIT + 1)
        current = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if (
            len(data) != info.st_size
            or metadata(os.fstat(stream.fileno())) != metadata(info)
            or metadata(current) != metadata(info)
        ):
            raise ValueError("configuration changed during read")
    return data, metadata(info)


def write_private(fd, name, data, uid, gid):
    """Create exclusively, preserve ownership and verify durable bytes."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    handle = os.open(name, flags, 0o600, dir_fd=fd)
    with os.fdopen(handle, "wb") as stream:
        os.fchown(stream.fileno(), uid, gid)
        os.fchmod(stream.fileno(), 0o600)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    if snapshot(fd, name, uid, gid)[0] != data:
        raise ValueError("staged configuration mismatch")


def inventory(old, secrets):
    """Capture the entire reviewed six-file set without exporting bytes."""
    if set(os.listdir(secrets)) != set(SECRET_NAMES):
        raise ValueError("unexpected secret inventory")
    return {
        ".env": snapshot(old, ".env", 0, 0),
        **{
            name: snapshot(secrets, name, 10001, 10001)
            for name in SECRET_NAMES
        },
    }


def require_absent(fd, name):
    """Reject even a dangling symlink or an existing empty directory."""
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise ValueError("staged configuration collision")


def stage(old, new):
    """Copy only reviewed files, and fail closed on drift or collisions."""
    require_directory(old, 0, 991, 0o750)
    require_directory(new, 0, 991, 0o750)
    for name in (".env", "secrets"):
        require_absent(new, name)
    secrets = os.open("secrets", DIR_FLAGS, dir_fd=old)
    try:
        require_directory(secrets, 0, 0, 0o700)
        initial = inventory(old, secrets)
        os.mkdir("secrets", 0o700, dir_fd=new)
        target = os.open("secrets", DIR_FLAGS, dir_fd=new)
        try:
            os.fchown(target, 0, 0)
            os.fchmod(target, 0o700)
            write_private(new, ".env", initial[".env"][0], 0, 0)
            for name in SECRET_NAMES:
                write_private(target, name, initial[name][0], 10001, 10001)
            os.fsync(target)
            os.fsync(new)
            if inventory(old, secrets) != initial:
                raise ValueError("source configuration drift")
            copied = inventory(new, target)
            if any(copied[k][0] != v[0] for k, v in initial.items()):
                raise ValueError("staged configuration drift")
        finally:
            os.close(target)
    finally:
        os.close(secrets)
    return True


def exercise(root):
    """Accept only a private fixture directly under /var/tmp or /tmp."""
    root = Path(root)
    if (
        os.geteuid() != 0
        or root.parent not in (Path("/var/tmp"), Path("/tmp"))
        or not re.fullmatch(r"svt-config-qa-[a-z0-9_]{8}", root.name)
    ):
        raise ValueError("disposable root-only fixture required")
    fd = os.open(root, DIR_FLAGS)
    try:
        require_directory(fd, 0, 0, 0o700)
        old = os.open("old", DIR_FLAGS, dir_fd=fd)
        try:
            new = os.open("new", DIR_FLAGS, dir_fd=fd)
            try:
                return stage(old, new)
            finally:
                os.close(new)
        finally:
            os.close(old)
    finally:
        os.close(fd)
