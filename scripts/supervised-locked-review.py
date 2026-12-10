#!/usr/bin/env python3
"""Hold both reviewed QA lock inodes throughout a read-only review.

No service actions, marker clearance, production admission or rollback.
The actual cutover operator must separately validate its lock namespace.
"""

import fcntl
import os
import runpy
import stat
from contextlib import contextmanager
from pathlib import Path

ADMISSION = runpy.run_path(
    str(Path(__file__).resolve().with_name("supervised-admission.py"))
)


def check_inode(path, fd):
    """Reject replacement, linked aliases and unsafe lock metadata."""
    info = os.fstat(fd)
    linked = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o600
        or info.st_nlink != 1
        or (info.st_dev, info.st_ino) != (linked.st_dev, linked.st_ino)
    ):
        raise ValueError("review lock identity changed")
    return info.st_dev, info.st_ino


@contextmanager
def lease(path):
    """Acquire an existing lock, without creating or unlinking it."""
    fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        identity = check_inode(path, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if check_inode(path, fd) != identity:
            raise ValueError("review lock identity changed")
        yield fd
    finally:
        os.close(fd)


def qa_paths(root):
    """Confine this rehearsal to an owned private disposable namespace."""
    if not root.is_absolute() or not root.name.startswith("svt-review-qa-"):
        raise ValueError("disposable review directory required")
    info = root.lstat()
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise ValueError("private review directory required")
    return root / "operator.lock", root / "updater.lock"


def observe(collect, locks):
    """Derive lock flags inside the scope, never from caller booleans."""
    for path, fd in locks:
        check_inode(path, fd)
    result = collect()
    for path, fd in locks:
        check_inode(path, fd)
    flags = result["prerequisites"]
    if any(k in flags for k in ("operator_lock_held", "updater_lock_held")):
        raise ValueError("caller must not assert lock ownership")
    flags.update(operator_lock_held=True, updater_lock_held=True)
    return result


def locked_review(root, args, collect):
    """Hold both locks for two observations and the complete classifier."""
    operator, updater = qa_paths(root)
    with lease(operator) as first, lease(updater) as second:
        locks = ((operator, first), (updater, second))
        if check_inode(operator, first) == check_inode(updater, second):
            raise ValueError("lock roles share an inode")
        a = observe(collect, locks)
        b = observe(collect, locks)
        result = ADMISSION["report"](*args, a, b)
        for path, fd in locks:
            check_inode(path, fd)
        return result
