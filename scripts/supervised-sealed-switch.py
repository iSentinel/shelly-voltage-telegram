#!/usr/bin/env python3
"""Sealed file-switch core; caller supplies verified pairs and exclusive gates.

No service control, marker publication/clearance, database writes or CLI.
The private layout is intentionally restricted to disposable QA fixtures.
"""

import hashlib
import json
import runpy
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOURNAL = runpy.run_path(str(HERE / "supervised-transition-journal.py"))
EXCHANGE = runpy.run_path(str(HERE / "supervised-source-exchange.py"))
FILES = ("receipt", "override", "unit")
COMPONENTS = ("source", *FILES)
PROTECTED = ("database", "fence", "fence/owner", "fence/transaction")


def identity(path):
    """Return identity without following a final symlink."""
    info = path.lstat()
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError("unsafe fixture entry")
    return [info.st_dev, info.st_ino]


def digest(path):
    """Hash regular fixture file bytes or a complete flat source tree."""
    identity(path)
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    rows = []
    for entry in sorted(path.iterdir()):
        identity(entry)
        if not entry.is_file():
            raise ValueError("fixture source must be flat")
        rows.append([entry.name, digest(entry)])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def plan_digest(plan):
    """Bind exact immutable plan content."""
    return hashlib.sha256(
        json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def require_seal(root, plan, reviewed):
    """Validate the private fixture, exact plan and both owned markers."""
    if not root.name.startswith("svt-sealed-qa-"):
        raise ValueError("disposable fixture only")
    if stat.S_IMODE(root.lstat().st_mode) != 0o700 or root.is_symlink():
        raise ValueError("private fixture required")
    if plan_digest(plan) != reviewed:
        raise ValueError("reviewed plan mismatch")
    for name in ("update-marker", "fence-marker"):
        path = root / name
        identity(path)
        if path.read_bytes() != (plan["token"] + "\n").encode():
            raise ValueError("marker mismatch")
    if [identity(root / name) for name in PROTECTED] != plan["protected"]:
        raise ValueError("protected identity changed")
    if digest(root / "database") != plan["database_sha"]:
        raise ValueError("database bytes changed")


def installed(root):
    """Observe all four installed components independently."""
    return {name: digest(root / "live" / name) for name in COMPONENTS}


def phase(root, plan, reviewed):
    """Read the exact bound journal phase."""
    return JOURNAL["read_phase"](
        root / "transaction.json", plan["token"], reviewed
    )


def require_pairs(root, plan):
    """Reject drift in either backup file set or source inode."""
    for side in ("old", "new"):
        for name in FILES:
            if digest(root / side / name) != plan[side][name]:
                raise ValueError("reviewed backup changed")
    current = installed(root)
    for name in COMPONENTS:
        if current[name] not in (plan["old"][name], plan["new"][name]):
            raise ValueError("foreign installed component")
    source = root / "live/source"
    other = root / "stage/source"
    state = "old" if current["source"] == plan["old"]["source"] else "new"
    opposite = "new" if state == "old" else "old"
    if (
        identity(source) != plan["source_ids"][state]
        or identity(other) != plan["source_ids"][opposite]
        or digest(other) != plan[opposite]["source"]
    ):
        raise ValueError("source identity or staged bytes changed")


def exchange_source(root, plan, target):
    """Exchange the source only if the target is not installed."""
    current = installed(root)
    if current["source"] != plan[target]["source"]:
        source = root / "live/source"
        other = root / "stage/source"
        expected = tuple(tuple(identity(p)) for p in (source, other))
        EXCHANGE["exchange_directories"](source, other, expected)


def switch(root, plan, reviewed, target, checkpoint=None):
    """Complete one sealed preboot switch or restore, never open gates."""
    require_seal(root, plan, reviewed)
    if phase(root, plan, reviewed) != "preboot" or target not in (
        "old",
        "new",
    ):
        raise ValueError("outside preboot window")
    require_pairs(root, plan)
    exchange_source(root, plan, target)
    if checkpoint:
        checkpoint("source")
    for name in FILES:
        require_seal(root, plan, reviewed)
        if digest(root / "live" / name) != plan[target][name]:
            JOURNAL["write_record"](
                root / "live" / name,
                (root / target / name).read_bytes(),
                False,
            )
        if checkpoint:
            checkpoint(name)
    require_seal(root, plan, reviewed)
    require_pairs(root, plan)
    if installed(root) != plan[target]:
        raise ValueError("pair readback mismatch")
    next_phase = (
        "candidate-may-have-run"
        if target == "new"
        else "previous-pair-restored"
    )
    JOURNAL["advance"](
        root / "transaction.json",
        plan["token"],
        reviewed,
        "preboot",
        next_phase,
    )
