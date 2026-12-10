#!/usr/bin/env python3
"""Compose native observer with a held-lock disposable transaction.

The sealed database is a retained snapshot; the separate post database
is a synthetic candidate copy. No live database or service actions.
"""

import copy
import runpy
import stat
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = runpy.run_path(str(HERE / "supervised-native-observer-qa.py"))
SWITCH = runpy.run_path(str(HERE / "supervised-sealed-switch.py"))


def post_path(root, plan):
    """Bind the private candidate copy to the exact reviewed inode."""
    path = root / "observer-post.sqlite"
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or info.st_uid != 0
        or stat.S_IMODE(info.st_mode) != 0o600
        or SWITCH["identity"](path) != plan["observer_post_id"]
        or SWITCH["identity"](path) == plan["protected"][0]
    ):
        raise ValueError("candidate snapshot identity mismatch")
    return path


def checked(check, callback):
    """Observe only inside the continuous boundary scope."""
    check()
    result = callback()
    check()
    return result


def prepare(root, plan, adapter, check):
    """Match both actual snapshots to the sealed reviewed pre-start binding."""
    if plan["observer_mode"] not in ("sqlite-transport-v1", "sqlite-ipc-v2"):
        raise ValueError("unknown native observer mode")
    if plan["observer_mode"] == "sqlite-ipc-v2":
        sealed = runpy.run_path(str(HERE / "supervised-sealed-receipt-qa.py"))
        sealed["prepare"](root, plan)
    key, target = checked(check, adapter.observer_context)
    paths = (root / "database", post_path(root, plan))
    now = time.time()
    expected = plan["native_binding"]
    for path in paths:
        if CORE["baseline"](path, key, target, now) != expected:
            raise ValueError("observer baseline mismatch")
    check()
    post_path(root, plan)
    return key, target, SWITCH["digest"](paths[1])


def accept(root, plan, context, adapter, check, previous_container):
    """Derive native evidence after start, never accept a supplied result."""
    key, target, digest = context
    paths = (root / "database", post_path(root, plan))
    if SWITCH["digest"](paths[1]) != digest:
        raise ValueError("candidate snapshot changed before start")
    wall = time.time()
    started = time.monotonic_ns()
    if checked(check, adapter.start_candidate) is not True:
        raise ValueError("candidate start failed")
    transport = copy.deepcopy(checked(check, adapter.capture_transport))
    finished = time.monotonic_ns()
    wall_end = time.time()

    def runtime():
        """Recheck transaction boundaries around each runtime observation."""
        post_path(root, plan)
        return copy.deepcopy(checked(check, adapter.observe_runtime))

    observed = CORE["observe"](
        paths,
        key,
        target,
        (wall, wall_end),
        (started, finished),
        plan["native_binding"],
        plan["new"],
        previous_container,
        runtime,
        transport,
    )
    final_check(root, plan, check, paths, key, target, (wall, wall_end))
    return observed, (started, finished)


def final_check(root, plan, check, paths, key, target, bounds):
    """Reject late history drift and recheck retained boundaries."""
    check()
    post_path(root, plan)
    if (
        CORE["history_binding"](paths, key, target, bounds)
        != plan["native_binding"]
    ):
        raise ValueError("final history binding changed")
    check()
    post_path(root, plan)
