#!/usr/bin/env python3
"""Validate the reviewed checker unit and fresh release-check evidence.

QA-only pure functions: no installation, service execution or authority.
"""

import hashlib
import re
from datetime import datetime

SIGNED_SHA = "b83d42dcf756ddafe749b1e28c82a19e41afb9478f358fa0da0423097bf57904"
DERIVED_SHA = (
    "692cee432aa6f3e8bacf9277ad1133fb9698872870cb82ff09395ae311e4bdf5"
)
OLD = (
    b"LoadCredential=deployed.json:"
    b"/var/lib/shelly-voltage-update-check/deployed.json\n"
)
NEW = (
    b"LoadCredential=deployed.json:"
    b"/var/lib/shelly-voltage-version/deployed.json\n"
)
VERSION = re.compile(
    r"(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\."
    r"(0|[1-9][0-9]{0,8})-hw"
)
FIELDS = {
    "checked_at",
    "installed",
    "latest",
    "available",
    "release_url",
    "auto_install",
}


def derive_unit(raw):
    """Accept only the exact signed unit and reviewed single-line change."""
    if (
        not isinstance(raw, bytes)
        or hashlib.sha256(raw).hexdigest() != SIGNED_SHA
    ):
        raise ValueError("signed checker unit mismatch")
    if raw.count(OLD) != 1:
        raise ValueError("ambiguous credential path")
    derived = raw.replace(OLD, NEW, 1)
    if hashlib.sha256(derived).hexdigest() != DERIVED_SHA:
        raise ValueError("derived checker unit mismatch")
    return derived


def version_tuple(value):
    """Reject noncanonical release identities."""
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if match is None:
        raise ValueError("invalid release version")
    return tuple(map(int, match.groups()))


def checked_time(value):
    """Require an explicitly timezone-aware timestamp."""
    if not isinstance(value, str):
        raise ValueError("invalid checked_at")
    timestamp = datetime.fromisoformat(value)
    if timestamp.utcoffset() is None:
        raise ValueError("naive checked_at")
    return timestamp


def validate_status(status, expected, started, finished):
    """Validate the report against an independent invocation interval.

    The caller must separately establish unit identity, successful execution
    and provenance of the observed report. This is not signature verification.
    """
    if not isinstance(status, dict) or set(status) != FIELDS:
        raise ValueError("unexpected checker status fields")
    if not isinstance(started, datetime) or not isinstance(finished, datetime):
        raise ValueError("invalid invocation bounds")
    if started.utcoffset() is None or finished.utcoffset() is None:
        raise ValueError("naive invocation bounds")
    if not started <= checked_time(status["checked_at"]) <= finished:
        raise ValueError("checker report outside invocation")
    if status["installed"] != expected or status["auto_install"] is not False:
        raise ValueError("unexpected checker installation state")
    current = version_tuple(expected)
    latest = version_tuple(status["latest"])
    if status["available"] is not (latest > current):
        raise ValueError("inconsistent release availability")
    url = "https://github.com/iSentinel/shelly-voltage-telegram/releases/tag/v"
    if status["release_url"] != url + status["latest"]:
        raise ValueError("unexpected release URL")
    return True
