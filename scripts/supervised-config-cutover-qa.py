#!/usr/bin/env python3
"""Run a single configured sealed-switch rehearsal under actual dual locks.

Synthetic release and service observations only. No live deployment authority.
"""

import copy
import os
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
SWITCH = runpy.run_path(str(HERE / "supervised-sealed-switch.py"))
CONFIG = runpy.run_path(str(HERE / "supervised-config-review-qa.py"))
REVIEW = CONFIG["REVIEW"]
ADMISSION = REVIEW["ADMISSION"]


def admission_pair(pair):
    """Bind classifier image identity to the fixture image override."""
    return {
        "source": pair["source"],
        "receipt": pair["receipt"],
        "image": pair["override"],
        "unit": pair["unit"],
    }


def admission_plan(plan):
    """Derive exact classifier identities from the same sealed plan."""
    return dict(
        token=plan["token"],
        old=admission_pair(plan["old"]),
        new=admission_pair(plan["new"]),
        fence=tuple(tuple(x) for x in plan["protected"][1:]),
        database=tuple(plan["protected"][0]),
        intents=plan["intents"],
    )


def stage_config(live, staged):
    """Copy only synthetic private files and retain in-memory identities."""
    old = CONFIG["tree"](live, "source")
    new = CONFIG["tree"](staged, "source", False)
    with (
        CONFIG["directory"](live, "source", (0, 991, 0o750)) as src,
        CONFIG["directory"](staged, "source", (0, 991, 0o750)) as dst,
    ):
        CONFIG["CONFIG"]["stage"](src, dst)
    copied = CONFIG["tree"](staged, "source")
    if CONFIG["tree"](live, "source") != old or copied[:2] != new:
        raise ValueError("source directory drift")
    if {k: v[0] for k, v in old[-1].items()} != {
        k: v[0] for k, v in copied[-1].items()
    }:
        raise ValueError("configuration bytes differ")
    return old, copied


def check_config(live, staged, expected, exchanged):
    """Verify exact retained source/config identities after any exchange."""
    observed = (
        CONFIG["tree"](live, "source"),
        CONFIG["tree"](staged, "source"),
    )
    if observed != (expected[::-1] if exchanged else expected):
        raise ValueError("configuration drift at cutover boundary")


def collect_bound(root, plan, reviewed, collect, locks):
    """Derive file evidence and config qualification within held locks."""
    SWITCH["require_seal"](root, plan, reviewed)
    SWITCH["require_pairs"](root, plan)
    observation = REVIEW["observe"](lambda: copy.deepcopy(collect()), locks)
    flags = observation["prerequisites"]
    if "config_qualified" in flags:
        raise ValueError("caller asserted config qualification")
    flags["config_qualified"] = True
    transition = observation["transition"]
    if transition["installed"] != admission_pair(
        SWITCH["installed"](root, True)
    ):
        raise ValueError("observed pair mismatch")
    return observation


def check_paths(root, parents):
    """Reject renamed or replaced fixture directories before writes."""
    for path, fd in zip((root, root / "live", root / "stage"), parents):
        if CONFIG["identity"](path.lstat()) != CONFIG["identity"](
            os.fstat(fd)
        ):
            raise ValueError("cutover parent path replaced")


def boundary(root, parents, locks, expected, exchanged):
    """Keep pathname, lock and configuration evidence in the same scope."""
    check_paths(root, parents)
    for path, fd in locks:
        REVIEW["check_inode"](path, fd)
    check_config(*parents[1:], expected, exchanged)


def load_baseline(baseline, plan, reviewed, observation):
    """Reload the exact admission-bound schedule record."""
    return ADMISSION["BASE"]["load"](
        *baseline,
        plan["token"],
        reviewed,
        observation["boot_id"],
        observation["container_id"],
    )


def switch_and_finish(
    root, plan, reviewed, checkpoint, report, saved, adapter
):
    """Retain the existing lease scope through optional QA acceptance."""
    observer = None
    if adapter is not None:
        life = runpy.run_path(str(HERE / "supervised-config-lifecycle-qa.py"))
        life["CHECKER"]["CORE"]["version_tuple"](plan.get("candidate_version"))
        life["NATIVE"]["validate_binding"](plan.get("native_binding"))
        if plan["native_binding"]["intents"] != plan["intents"]:
            raise ValueError("native intent binding mismatch")
        if "observer_mode" in plan:
            observer = life["OBSERVER"]["prepare"](
                root, plan, adapter, lambda: checkpoint("before-source")
            )
    elif "observer_mode" in plan:
        raise ValueError("observer adapter required")
    SWITCH["switch"](root, plan, reviewed, "new", checkpoint)
    checkpoint("after-journal")
    if adapter is None:
        return dict(
            report, switched=True, phase=SWITCH["phase"](root, plan, reviewed)
        )
    return life["finish"](
        root, plan, reviewed, saved, adapter, checkpoint, observer
    )


def execute_locked(
    root, plan, reviewed, baseline, collect, locks, parents, adapter=None
):
    """Stage, classify and switch without releasing either lease."""
    live, staged = parents[1:]
    check_paths(root, parents)
    SWITCH["require_seal"](root, plan, reviewed)
    SWITCH["require_pairs"](root, plan)
    expected = stage_config(live, staged)
    observations = []
    for _ in range(2):
        boundary(root, parents, locks, expected, False)
        observations.append(
            collect_bound(root, plan, reviewed, collect, locks)
        )
        boundary(root, parents, locks, expected, False)
    report = ADMISSION["report"](
        plan["admission"],
        reviewed,
        *baseline,
        root / "transaction.json",
        *observations,
        plan,
    )
    if report["disposition"] != "review_sealed_preboot":
        return dict(report, switched=False)

    def checkpoint(point):
        """Check both actual lease identities and exchanged configuration."""
        boundary(root, parents, locks, expected, point != "before-source")

    saved = load_baseline(baseline, plan, reviewed, observations[0])
    return switch_and_finish(
        root, plan, reviewed, checkpoint, report, saved, adapter
    )


def exercise(root, plan, reviewed, baseline, collect, adapter=None):
    """Admit only a root-owned disposable synthetic transaction."""
    root = Path(root)
    if (
        os.geteuid() != 0
        or os.getegid() != 0
        or root.parent not in (Path("/tmp"), Path("/var/tmp"))
        or not root.name.startswith("svt-sealed-qa-")
    ):
        raise ValueError("disposable root-only cutover required")
    SWITCH["require_seal"](root, plan, reviewed)
    if plan["admission"] != admission_plan(plan):
        raise ValueError("classifier plan mismatch")
    if SWITCH["phase"](root, plan, reviewed) != "preboot":
        raise ValueError("single preboot attempt required")
    operator, updater = REVIEW["qa_paths"](root / "svt-review-qa-locks")
    with (
        CONFIG["directory"](None, root, (0, 0, 0o700)) as parent,
        REVIEW["lease"](operator) as first,
        REVIEW["lease"](updater) as second,
        CONFIG["directory"](parent, "live", (0, 0, 0o700)) as live,
        CONFIG["directory"](parent, "stage", (0, 0, 0o700)) as staged,
    ):
        locks = ((operator, first), (updater, second))
        if REVIEW["check_inode"](operator, first) == REVIEW["check_inode"](
            updater, second
        ):
            raise ValueError("lock roles share an inode")
        return execute_locked(
            root,
            plan,
            reviewed,
            baseline,
            collect,
            locks,
            (parent, live, staged),
            adapter,
        )
