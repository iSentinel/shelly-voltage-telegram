#!/usr/bin/env python3
"""Bind synthetic config staging to two actual locks and admission review.

Private QA fixtures only. No live switch, authority or secret output.
"""

import os
import re
import runpy
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = runpy.run_path(str(HERE / "supervised-config-stage-qa.py"))
REVIEW = runpy.run_path(str(HERE / "supervised-locked-review.py"))


def identity(info):
    """Identify a directory without treating normal writes as replacement."""
    return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode


@contextmanager
def directory(parent, name, owner):
    """Keep a directory fd and verify its pathname on entry and exit."""
    fd = os.open(name, CONFIG["DIR_FLAGS"], dir_fd=parent)
    try:
        CONFIG["require_directory"](fd, *owner)
        expected = identity(os.fstat(fd))
        if (
            identity(os.stat(name, dir_fd=parent, follow_symlinks=False))
            != expected
        ):
            raise ValueError("configuration directory replaced")
        yield fd
        if (
            identity(os.stat(name, dir_fd=parent, follow_symlinks=False))
            != expected
        ):
            raise ValueError("configuration directory replaced")
    finally:
        os.close(fd)


def tree(parent, name, include_secrets=True):
    """Observe exact root/scripts identities and private file inventory."""
    with directory(parent, name, (0, 991, 0o750)) as fd:
        with directory(fd, "scripts", (0, 991, 0o710)) as scripts:
            result = (identity(os.fstat(fd)), identity(os.fstat(scripts)))
        if not include_secrets:
            return result
        with directory(fd, "secrets", (0, 0, 0o700)) as secrets:
            return (
                *result,
                identity(os.fstat(secrets)),
                CONFIG["inventory"](fd, secrets),
            )


def stage_once(parent):
    """Stage once, bind original source and destination directory identity."""
    old = tree(parent, "old")
    new = tree(parent, "new", False)
    with (
        directory(parent, "old", (0, 991, 0o750)) as src,
        directory(parent, "new", (0, 991, 0o750)) as dst,
    ):
        CONFIG["stage"](src, dst)
    copied = tree(parent, "new")
    if tree(parent, "old") != old or copied[:2] != new:
        raise ValueError("configuration tree drift during staging")
    if {k: v[0] for k, v in old[-1].items()} != {
        k: v[0] for k, v in copied[-1].items()
    }:
        raise ValueError("configuration bytes differ")
    return old, copied


def check_trees(parent, expected):
    """Detect replacement, permission changes and byte drift in either tree."""
    if (tree(parent, "old"), tree(parent, "new")) != expected:
        raise ValueError("configuration tree drift after staging")


def configured_review(parent, lock_root, args, collect):
    """Derive config evidence inside both existing review leases."""
    expected = None

    def observe_config():
        """Stage once and recheck both trees around each observation."""
        nonlocal expected
        if expected is None:
            expected = stage_once(parent)
        check_trees(parent, expected)
        observation = collect()
        check_trees(parent, expected)
        flags = observation["prerequisites"]
        if "config_qualified" in flags:
            raise ValueError(
                "caller must not assert configuration qualification"
            )
        flags["config_qualified"] = True
        return observation

    return REVIEW["locked_review"](lock_root, args, observe_config)


def exercise(root, args, collect):
    """Run a review-only transaction in the exact disposable namespace."""
    root = Path(root)
    if (
        os.geteuid() != 0
        or os.getegid() != 0
        or root.parent not in (Path("/tmp"), Path("/var/tmp"))
        or not re.fullmatch(r"svt-config-qa-[a-z0-9_]{8}", root.name)
    ):
        raise ValueError("disposable root-only fixture required")
    with directory(None, root, (0, 0, 0o700)) as parent:
        return configured_review(
            parent, root / "svt-review-qa-locks", args, collect
        )
