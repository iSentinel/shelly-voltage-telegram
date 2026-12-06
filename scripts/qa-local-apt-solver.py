#!/usr/bin/env python3
"""Review an exact CT116 offline APT simulation; never install packages."""

import argparse
import hashlib
import json
import re
from pathlib import Path

MAX_BYTES = 1024 * 1024
INSTALL = re.compile(
    r"Inst (\S+)(?: \[([^]]+)\])? "
    r"\((\S+) local-deb \[([^]]+)\]\)(?: \[[^]]*\])*"
)
SUMMARY = "6 upgraded, 25 newly installed, 0 to remove and 0 not upgraded."
MANIFEST_SHA256 = (
    "28d933402031002bf0818d1a9b400d01e1bb713607288690ce5b5d31af546184"
)
BASELINE_UPGRADES = {
    "python3.13": "3.13.5-2",
    "python3.13-minimal": "3.13.5-2",
    "libpython3.13-stdlib": "3.13.5-2",
    "libpython3.13-minimal": "3.13.5-2",
    "ca-certificates": "20250419",
    "python3-requests": "2.32.3+dfsg-5",
}


def verified_manifest(text: str) -> dict:
    """Bind CLI admission to the canonical V2 manifest bytes."""
    if hashlib.sha256(text.encode("utf-8")).hexdigest() != MANIFEST_SHA256:
        raise ValueError("manifest digest")
    return manifest_set(text)


def read_bounded(path: Path) -> str:
    """Read a bounded regular text file."""
    if not path.is_file() or path.is_symlink():
        raise ValueError("regular file required")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input too large")
    return data.decode("utf-8")


def manifest_set(text: str) -> dict:
    """Require a unique 31-package AMD64 manifest."""
    rows = json.loads(text)
    if not isinstance(rows, list) or len(rows) != 31:
        raise ValueError("manifest count")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("manifest row")
        name, version, arch = (
            row.get(k) for k in ("package", "version", "arch")
        )
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9+.-]*", name)
            or not isinstance(version, str)
            or not re.fullmatch(r"[0-9][a-zA-Z0-9.+:~_-]*", version)
            or arch not in ("amd64", "all")
            or name in result
        ):
            raise ValueError("manifest identity")
        result[name] = (version, arch)
    return result


def review(expected: dict, output: str) -> None:
    """Reject nonlocal, duplicate, additional or missing install records."""
    actual = {}
    upgrades = 0
    summaries = 0
    for line in output.splitlines():
        if line == SUMMARY:
            summaries += 1
        if line.startswith(("Remv ", "Purg ")):
            raise ValueError("removal")
        if not line.startswith("Inst "):
            continue
        match = INSTALL.fullmatch(line)
        if not match:
            raise ValueError("install record")
        name, previous, version, arch = match.groups()
        if name in actual:
            raise ValueError("duplicate install")
        if previous != BASELINE_UPGRADES.get(name):
            raise ValueError("baseline version mismatch")
        actual[name] = (version, arch)
        upgrades += previous is not None
    if actual != expected or upgrades != 6 or summaries != 1:
        raise ValueError("transaction mismatch")


def main() -> int:
    """Print a non-authorizing result without raw input."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("simulation", type=Path)
    args = parser.parse_args()
    try:
        review(
            verified_manifest(read_bounded(args.manifest)),
            read_bounded(args.simulation),
        )
    except (OSError, ValueError):
        print("EXACT_LOCAL_APT_SOLVER=FAIL")
        return 1
    print("EXACT_LOCAL_APT_SOLVER=PASS (simulation only)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
