#!/usr/bin/env python3
"""Collect one synthetic media-edit receipt at the transport boundary.

No network calls, credentials, production hooks or deployment authority.
The caller must independently bind the invocation and observer provenance.
"""

import hashlib
import hmac
import json
import re

PNG = b"\x89PNG\r\n\x1a\n"
MAX_MEDIA = 10_000_000


def chat_binding(key, chat):
    """Derive an opaque per-attempt chat binding without exporting the ID."""
    if not isinstance(key, bytes) or len(key) != 32:
        raise ValueError("invalid binding key")
    if not isinstance(chat, str) or not re.fullmatch(
        r"-?[1-9][0-9]{0,18}", chat
    ):
        raise ValueError("invalid chat identity")
    return hmac.new(
        key, b"svt-chat-v1:" + chat.encode(), hashlib.sha256
    ).hexdigest()


def verify_request(data, media, message, chat):
    """Match the exact multipart target and hash the actual uploaded bytes."""
    if (
        type(message) is not int
        or message < 1
        or not isinstance(data, dict)
        or set(data) != {"chat_id", "message_id", "media"}
        or data["chat_id"] != chat
        or data["message_id"] != str(message)
    ):
        raise ValueError("unexpected edit request")
    payload = json.loads(data["media"])
    if (
        not isinstance(payload, dict)
        or set(payload) != {"type", "media", "caption"}
        or payload["type"] != "photo"
        or payload["media"] != "attach://photo"
        or not isinstance(payload["caption"], str)
        or len(payload["caption"]) > 1024
        or not isinstance(media, bytes)
        or not media.startswith(PNG)
        or not 8 < len(media) <= MAX_MEDIA
    ):
        raise ValueError("invalid edit media")
    return payload["caption"], hashlib.sha256(media).hexdigest()


def verify_response(status, payload, message, chat, caption):
    """Reject no-op, ambiguous, foreign or non-HTTP-200 replies."""
    if type(status) is not int or status != 200:
        raise ValueError("unexpected HTTP status")
    if not isinstance(payload, dict) or payload.get("ok") is not True:
        raise ValueError("unconfirmed Telegram edit")
    result = payload.get("result")
    if (
        not isinstance(result, dict)
        or type(result.get("message_id")) is not int
    ):
        raise ValueError("invalid edited message")
    target = result.get("chat")
    if (
        result["message_id"] != message
        or not isinstance(target, dict)
        or type(target.get("id")) is not int
        or str(target["id"]) != chat
        or result.get("caption", "") != caption
    ):
        raise ValueError("foreign edited message")
    photos = result.get("photo")
    if not isinstance(photos, list) or not any(
        isinstance(item, dict)
        and isinstance(item.get("file_id"), str)
        and bool(item["file_id"])
        for item in photos
    ):
        raise ValueError("missing photo receipt")


def collect(key, target, invocation, request, response, observed_ns):
    """Return only strict, sanitized evidence from one observed edit."""
    message, chat = target
    method, data, media = request
    status, payload = response
    if method != "editMessageMedia":
        raise ValueError("not an existing media edit")
    if (
        not isinstance(invocation, str)
        or not re.fullmatch(r"[a-f0-9]{32}", invocation)
        or invocation == "0" * 32
        or type(observed_ns) is not int
        or observed_ns <= 0
    ):
        raise ValueError("invalid observer identity")
    caption, digest = verify_request(data, media, message, chat)
    verify_response(status, payload, message, chat, caption)
    return dict(
        method=method,
        message_id=message,
        chat_binding=chat_binding(key, chat),
        invocation=invocation,
        http_status=status,
        ok=True,
        observed_ns=observed_ns,
        media_sha256=digest,
    )
