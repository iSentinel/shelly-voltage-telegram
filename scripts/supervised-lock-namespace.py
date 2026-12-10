#!/usr/bin/env python3
"""Shared operator/updater lock namespace for a reviewed caller.

No CLI, service mutation or cutover authorization. Never unlink a lock.
The only writable ancestor allowed is the root-owned sticky lock directory.
"""

import fcntl
import os
import stat
from contextlib import contextmanager

NAMES = ("shelly-signed-forward.lock", "shelly-voltage-updater.lock")


def directory_identity(path):
    """Require the exact root-controlled sticky namespace and its ancestors."""
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("absolute lock directory required")
    for parent in path.parents:
        info = parent.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != 0
            or info.st_mode & 0o022
        ):
            raise ValueError("unsafe lock ancestor")
    info = path.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != 0
        or stat.S_IMODE(info.st_mode) != 0o1777
    ):
        raise ValueError("unreviewed lock directory")
    return info.st_dev, info.st_ino


def check_directory(path, parent):
    """Detect a changed directory pathname while the fd remains open."""
    info = os.fstat(parent)
    if directory_identity(path) != (info.st_dev, info.st_ino):
        raise ValueError("lock directory identity changed")


def check_file(parent, name, fd):
    """Require a private root-owned regular file and the same linked inode."""
    info = os.fstat(fd)
    linked = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != 0
        or info.st_gid != 0
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_nlink != 1
        or (info.st_dev, info.st_ino) != (linked.st_dev, linked.st_ino)
    ):
        raise ValueError("unsafe or replaced lock file")


@contextmanager
def lease(parent, name):
    """Create exclusively if absent; otherwise retain existing inode."""
    if name not in NAMES:
        raise ValueError("unknown lock role")
    flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
    try:
        fd = os.open(
            name, flags | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=parent
        )
    except FileExistsError:
        fd = os.open(name, flags, dir_fd=parent)
    try:
        check_file(parent, name, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        check_file(parent, name, fd)
        yield fd
    finally:
        os.close(fd)


def check_all(path, parent, locks):
    """Recheck the path and both held lock identities at a boundary."""
    check_directory(path, parent)
    if len(locks) != len(NAMES):
        raise ValueError("incomplete held locks")
    for name, fd in zip(NAMES, locks):
        check_file(parent, name, fd)


@contextmanager
def dual_lease(path):
    """Retain operator then updater descriptors for the caller's scope."""
    if os.geteuid() != 0 or os.getegid() != 0:
        raise ValueError("root operator required")
    directory_identity(path)
    parent = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        check_directory(path, parent)
        with (
            lease(parent, NAMES[0]) as first,
            lease(parent, NAMES[1]) as second,
        ):
            locks = (first, second)
            check_all(path, parent, locks)
            yield lambda: check_all(path, parent, locks)
            check_all(path, parent, locks)
    finally:
        os.close(parent)
