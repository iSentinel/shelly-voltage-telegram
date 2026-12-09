#!/usr/bin/env python3
"""Linux directory exchange primitive for a sealed QA cutover.

Caller must hold the transaction/owner gates and verify both trees.
No CLI, supervisor control, marker clearance or deployment authority.
"""

from __future__ import annotations

import ctypes
import os
import stat
from pathlib import Path

RENAME_EXCHANGE = 2


def directory_fd(path: Path) -> int:
    """Open a directory without following its final symbolic link."""
    return os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)


def checked_directory(parent: int, name: str, device: int) -> tuple[int, int]:
    """Reject non-directories and different filesystem devices."""
    if not name or name in (".", "..") or "/" in name:
        raise ValueError("invalid exchange name")
    info = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISDIR(info.st_mode) or info.st_dev != device:
        raise ValueError("exchange requires real same-filesystem directories")
    return info.st_dev, info.st_ino


def rename_exchange(first: int, a: str, second: int, b: str) -> None:
    """Perform the atomic kernel operation; never fall back to two renames."""
    libc = ctypes.CDLL(None, use_errno=True)
    try:
        exchange = libc.renameat2
    except AttributeError as exc:
        raise OSError("renameat2 unavailable") from exc
    exchange.argtypes = (
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_uint,
    )
    exchange.restype = ctypes.c_int
    if exchange(
        first, os.fsencode(a), second, os.fsencode(b), RENAME_EXCHANGE
    ):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


def exchange_directories(
    installed: Path, staged: Path, expected: tuple, checkpoint=None
) -> None:
    """Exchange exact directory inodes, fsync parents and verify readback.

    Expected identities are independently captured under exclusive ownership.
    Checkpoint is a QA fault hook, never a recovery or authorization callback.
    If fsync/readback fails, the exchange outcome is uncertain.
    """
    if not installed.is_absolute() or not staged.is_absolute():
        raise ValueError("absolute paths required")
    first = directory_fd(installed.parent)
    try:
        second = directory_fd(staged.parent)
        try:
            device = os.fstat(first).st_dev
            if os.fstat(second).st_dev != device:
                raise ValueError("parent filesystems differ")
            current = (
                checked_directory(first, installed.name, device),
                checked_directory(second, staged.name, device),
            )
            if current != expected or current[0] == current[1]:
                raise ValueError("reviewed directory identity mismatch")
            rename_exchange(first, installed.name, second, staged.name)
            if checkpoint:
                checkpoint()
            os.fsync(first)
            os.fsync(second)
            observed = (
                checked_directory(first, installed.name, device),
                checked_directory(second, staged.name, device),
            )
            if observed != current[::-1]:
                raise ValueError("directory exchange readback mismatch")
        finally:
            os.close(second)
    finally:
        os.close(first)
