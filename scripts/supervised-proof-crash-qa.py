#!/usr/bin/env python3
"""Read-only crash assessment for disposable sealed IPC transactions.

An observed verified phase cannot authorize automatic continuation.
"""

import hashlib
import json
import os
import re
import runpy
import stat
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOURNAL = runpy.run_path(str(HERE / "supervised-transition-journal.py"))
MAX_PROOF = 8192
FILE = "native-receipt-proof.json"


def read_proof(path, token, reviewed):
    """Read bounded canonical private proof and return only its digest."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or info.st_uid != 0
            or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("unsafe retained proof")
        raw = stream.read(MAX_PROOF + 1)
    if not 0 < len(raw) <= MAX_PROOF:
        raise ValueError("invalid retained proof size")
    data = json.loads(raw)
    canonical = (
        json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()
    if (
        raw != canonical
        or not isinstance(data, dict)
        or set(data) != {"schema", "token", "plan_sha256", "proof"}
        or type(data["schema"]) is not int
        or data["schema"] != 1
        or data["token"] != token
        or data["plan_sha256"] != reviewed
        or not isinstance(data["proof"], dict)
    ):
        raise ValueError("foreign retained proof")
    return hashlib.sha256(raw).hexdigest()


def inspect(root, token, reviewed, expected_digest=None):
    """Classify retained records without interpreting them as authorization."""
    if (
        os.geteuid() != 0
        or root.parent not in (Path("/tmp"), Path("/var/tmp"))
        or not root.name.startswith("svt-sealed-qa-")
    ):
        raise ValueError("disposable root-only assessment required")
    if expected_digest is not None and not re.fullmatch(
        r"[a-f0-9]{64}", expected_digest
    ):
        raise ValueError("invalid independent proof digest")
    record = JOURNAL["read_record"](root / "transaction.json", token, reviewed)
    phase = record["phase"]
    try:
        digest = read_proof(root / FILE, token, reviewed)
    except FileNotFoundError:
        digest = None
    except (OSError, ValueError, TypeError):
        return result(phase, "invalid-proof")
    if phase == "verified":
        if digest is None:
            state = "verified-missing-proof"
        elif record["schema"] == 2 and digest != record["proof_sha256"]:
            state = "verified-proof-mismatch"
        elif digest != expected_digest:
            state = "verified-unconfirmed-proof"
        else:
            state = "verified-requalification-required"
    elif digest is not None:
        state = "orphan-proof"
    else:
        state = "no-proof"
    return result(phase, state)


def result(phase, state):
    """All crash assessments remain manual and non-authorizing."""
    return dict(
        phase=phase,
        state=state,
        production_authorized=False,
        automatic_recovery=False,
        auxiliary_resume=False,
    )
