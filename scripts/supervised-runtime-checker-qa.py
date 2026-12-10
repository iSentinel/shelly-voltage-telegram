#!/usr/bin/env python3
"""Bind isolated runtime observation, projection and checker evidence.

QA-only; a running probe is not native production acceptance.
"""

import re
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNTIME = runpy.run_path(str(HERE / "supervised-runtime-identity-qa.py"))
PROJECT = runpy.run_path(str(HERE / "supervised-version-projection.py"))
CHECK = runpy.run_path(str(HERE / "supervised-checker-invocation-qa.py"))


def projected_unit(signed, name, folder):
    """Derive the exact checker credential path from a QA projection."""
    PROJECT["directory"](folder)
    raw = CHECK["qa_unit"](signed, name)
    old = f"/run/{name}/deployed.json\n".encode()
    new = (str(folder / "deployed.json") + "\n").encode()
    if raw.count(old) != 1:
        raise ValueError("ambiguous projection credential")
    if folder.parent != Path("/run") or not folder.name.isascii():
        raise ValueError("invalid isolated projection path")
    if not re.fullmatch(r"svt-projection-qa-[a-z0-9_]{8}", folder.name):
        raise ValueError("invalid projection name")
    return raw.replace(old, new, 1)


def stable(name, expected, previous):
    """Reobserve real runtime and reject any identity change."""
    current = RUNTIME["capture"](name, expected)
    if current != previous:
        raise ValueError("runtime identity changed")
    return current


def publish(name, expected, folder, previous):
    """Publish only the independently observed disposable image identity."""
    first = RUNTIME["capture"](name, expected)
    second = stable(name, expected, first)
    pair = (expected["version"], expected["digest"])
    if first["image_id"] != second["image_id"]:
        raise ValueError("image changed")
    PROJECT["publish"](folder, previous, pair, pair)
    stable(name, expected, first)
    return first


def verify_projection(folder, expected):
    """Require exact canonical projection content."""
    raw = PROJECT["encode"](expected["version"], expected["digest"])
    if PROJECT["read"](folder / "deployed.json") != raw:
        raise ValueError("projection changed")


def accept(name, expected, identity, folder, evidence):
    """Verify exact projected unit, fresh checker result and stable probe."""
    stable(name, expected, identity)
    verify_projection(folder, expected)
    if not isinstance(evidence, dict) or set(evidence) != {
        "signed",
        "name",
        "raw",
        "before",
        "after",
        "report",
        "bounds",
    }:
        raise ValueError("invalid checker evidence")
    signed, checker = evidence["signed"], evidence["name"]
    if evidence["raw"] != projected_unit(signed, checker, folder):
        raise ValueError("projection credential mismatch")
    canonical = dict(evidence, raw=CHECK["qa_unit"](signed, checker))
    CHECK["accept_invocation"](**canonical, version=expected["version"])
    verify_projection(folder, expected)
    stable(name, expected, identity)
    return dict(
        complete=True,
        production_authorized=False,
        container_id=identity["container_id"],
        invocation=identity["invocation"],
        checker_invocation=evidence["after"]["InvocationID"],
    )
