#!/usr/bin/env python3
"""Join read-only SQLite and transport observations in a disposable QA run.

Runtime observations and transport capture require a trusted external adapter.
No service control, live database writes or deployment authority.
"""

import copy
import hashlib
import hmac
import re
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
HISTORY = runpy.run_path(str(HERE / "supervised-history-prefix-qa.py"))
RECEIPT = runpy.run_path(str(HERE / "supervised-receipt-collector-qa.py"))
NATIVE = runpy.run_path(str(HERE / "supervised-native-evidence-qa.py"))
KEYS = (
    "telegram_status_message_id",
    "telegram_status_media_identity",
    "telegram_graphic_publish_pending",
    "telegram_recovery_rotation_pending_at",
    "telegram_legacy_text_confirm_pending",
)


def opaque(key, name, value):
    """Bind an exact private intent without returning the raw value."""
    return hmac.new(
        key, (name + ":" + value).encode(), hashlib.sha256
    ).hexdigest()


def metadata(db, key, target):
    """Derive exact known-photo and pending intent bindings from SQLite."""
    message, chat = target
    binding = RECEIPT["chat_binding"](key, chat)
    if type(message) is not int or message <= 0:
        raise ValueError("invalid reviewed status ID")
    values = dict(
        db.execute("SELECT key,value FROM meta WHERE key IN (?,?,?,?,?)", KEYS)
    )
    if (
        set(values) != set(KEYS[:4])
        or values[KEYS[0]] != str(message)
        or values[KEYS[1]] != f"photo:{chat}:{message}"
        or values[KEYS[2]] != f"{chat}:{message}"
        or not isinstance(values[KEYS[3]], str)
        or not values[KEYS[3]]
    ):
        raise ValueError("status identity or pending intent mismatch")
    return dict(
        message_id=message,
        chat_binding=binding,
        intents=tuple(opaque(key, k, values[k]) for k in KEYS[2:4]),
    )


def baseline(path, key, target, wall):
    """Capture reviewed history and metadata from one pre-start snapshot."""
    with HISTORY["snapshot"](path) as db:
        binding = metadata(db, key, target)
        history = HISTORY["compare_history"](db, db, (wall, wall))
    return dict(binding, history_sha256=history["history_sha256"])


def runtime_identity(observed):
    """Require stable, exact runtime identity from the external observer."""
    fields = {"pair", "container_id", "invocation", "ready"}
    if not isinstance(observed, dict) or set(observed) != fields:
        raise ValueError("missing runtime observation")
    if observed["ready"] is not True:
        raise ValueError("candidate not ready")
    if not re.fullmatch(r"[a-f0-9]{64}", observed["container_id"]):
        raise ValueError("invalid container identity")
    if not re.fullmatch(r"[a-f0-9]{32}", observed["invocation"]):
        raise ValueError("invalid invocation identity")
    return copy.deepcopy(observed)


def history_binding(paths, key, target, wall_bounds):
    """Compare preserved metadata and retained history in paired snapshots."""
    with (
        HISTORY["snapshot"](paths[0]) as old,
        HISTORY["snapshot"](paths[1]) as new,
    ):
        before = metadata(old, key, target)
        after = metadata(new, key, target)
        if before != after:
            raise ValueError("retained metadata changed")
        history = HISTORY["compare_history"](old, new, wall_bounds)
    return dict(after, history_sha256=history["history_sha256"])


def observe(
    paths,
    key,
    target,
    wall_bounds,
    monotonic_bounds,
    expected,
    pair,
    previous_container,
    runtime,
    transport,
):
    """Join actual snapshot comparison and captured edit with stable runtime.

    Transport is a sanitized QA input, not a trusted live capture mechanism.
    """
    first = runtime_identity(runtime())
    method, data, media, status, payload, observed_ns, invocation = transport
    if invocation != first["invocation"]:
        raise ValueError("transport invocation mismatch")
    delivery = RECEIPT["collect"](
        key,
        target,
        invocation,
        (method, data, media),
        (status, payload),
        observed_ns,
    )
    binding = history_binding(paths, key, target, wall_bounds)
    if runtime_identity(runtime()) != first:
        raise ValueError("runtime identity changed")
    observed = dict(first, **binding, delivery=delivery)
    NATIVE["accept"](
        expected, pair, previous_container, observed, monotonic_bounds
    )
    return observed
