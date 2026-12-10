#!/usr/bin/env python3
"""Validate structured synthetic native evidence; do not authenticate it.

A real collector must establish provenance, timing and signed pair itself.
No Telegram, database, container or production actions.
"""

import re

HEX64 = re.compile(r"[a-f0-9]{64}")
HEX32 = re.compile(r"[a-f0-9]{32}")
PAIR = {"source", "receipt", "override", "unit"}
BINDING = {"message_id", "chat_binding", "intents", "history_sha256"}
OBSERVED = {
    "pair",
    "container_id",
    "invocation",
    "ready",
    "message_id",
    "chat_binding",
    "intents",
    "history_sha256",
    "delivery",
}


def match(pattern, value):
    """Reject malformed identities without converting input types."""
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def validate_binding(binding):
    """Require explicit reviewed status and retained history identities."""
    if not isinstance(binding, dict) or set(binding) != BINDING:
        raise ValueError("missing native binding")
    if type(binding["message_id"]) is not int or binding["message_id"] <= 0:
        raise ValueError("invalid message identity")
    for key in ("chat_binding", "history_sha256"):
        if not match(HEX64, binding[key]):
            raise ValueError("invalid native binding digest")
    intents = binding["intents"]
    if (
        not isinstance(intents, tuple)
        or len(intents) != 2
        or any(not isinstance(x, str) or not x for x in intents)
    ):
        raise ValueError("invalid retained intent identity")


def validate_delivery(delivery, binding, invocation, bounds):
    """Require an exact edit receipt, not a fresh post or stale receipt."""
    fields = {
        "method",
        "message_id",
        "chat_binding",
        "invocation",
        "http_status",
        "ok",
        "observed_ns",
        "media_sha256",
    }
    if not isinstance(delivery, dict) or set(delivery) != fields:
        raise ValueError("missing delivery evidence")
    if (
        delivery["method"] != "editMessageMedia"
        or type(delivery["message_id"]) is not int
        or delivery["message_id"] != binding["message_id"]
        or delivery["chat_binding"] != binding["chat_binding"]
        or delivery["invocation"] != invocation
        or type(delivery["http_status"]) is not int
        or delivery["http_status"] != 200
        or delivery["ok"] is not True
        or not match(HEX64, delivery["media_sha256"])
    ):
        raise ValueError("delivery identity mismatch")
    started, finished = bounds
    if (
        any(
            type(x) is not int
            for x in (started, finished, delivery["observed_ns"])
        )
        or not 0 < started <= delivery["observed_ns"] <= finished
    ):
        raise ValueError("delivery outside observed attempt")


def accept(binding, pair, previous_container, observed, bounds):
    """Match independent observations to the reviewed native contract.

    History digest describes a retained pre-cutover prefix, not a mutable
    whole database. This checks evidence shape, not collector authenticity.
    """
    validate_binding(binding)
    if not isinstance(observed, dict) or set(observed) != OBSERVED:
        raise ValueError("missing native evidence")
    if not isinstance(pair, dict) or set(pair) != PAIR:
        raise ValueError("invalid expected pair")
    if any(not match(HEX64, value) for value in pair.values()):
        raise ValueError("invalid expected pair digest")
    if observed["pair"] != pair or observed["ready"] is not True:
        raise ValueError("candidate pair or readiness mismatch")
    if (
        not match(HEX64, previous_container)
        or not match(HEX64, observed["container_id"])
        or observed["container_id"] == previous_container
        or not match(HEX32, observed["invocation"])
        or observed["invocation"] == "0" * 32
    ):
        raise ValueError("new candidate identity required")
    if any(observed[key] != binding[key] for key in BINDING):
        raise ValueError("native status or retained history mismatch")
    validate_delivery(
        observed["delivery"], binding, observed["invocation"], bounds
    )
    return True
