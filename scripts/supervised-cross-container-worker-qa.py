#!/usr/bin/env python3
"""Network-disabled QA renderer and transport worker; synthetic target only."""

import hashlib
import json
import runpy
import socket
import sys
import tempfile
import time
from email import policy
from email.parser import BytesParser
from pathlib import Path

from requests import Response
from requests.adapters import BaseAdapter

sys.path.insert(0, "/qa")
sys.path.insert(0, "/qa/tests")
from test_app import APP, config  # noqa: E402
from test_telegram_card_png import NOW, fixture  # noqa: E402

IPC = runpy.run_path("/qa/scripts/supervised-private-receipt-qa.py")


class OfflineAdapter(BaseAdapter):
    """Inspect the prepared multipart bytes without external requests."""

    def send(self, request, **kwargs):
        """Return an exact synthetic media edit response."""
        if not request.url.endswith("/editMessageMedia"):
            raise ValueError("unexpected method")
        raw = (
            b"Content-Type: "
            + request.headers["Content-Type"].encode()
            + b"\r\nMIME-Version: 1.0\r\n\r\n"
            + request.body
        )
        message = BytesParser(policy=policy.default).parsebytes(raw)
        fields = {
            p.get_param("name", header="content-disposition"): p.get_payload(
                decode=True
            )
            for p in message.iter_parts()
        }
        if fields["message_id"] != b"1807" or fields["chat_id"] != b"-100123":
            raise ValueError("unexpected target")
        self.digest = hashlib.sha256(fields["photo"]).hexdigest()
        response = Response()
        response.status_code = 200
        response._content = json.dumps(
            dict(
                ok=True,
                result=dict(
                    message_id=1807,
                    chat={"id": -100123},
                    photo=[{"file_id": "synthetic"}],
                    caption="QA",
                ),
            )
        ).encode()
        response.request = request
        return response

    def close(self):
        """No resources or network connections are opened."""


def main():
    """Receive one challenge and deliver one native app receipt."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as writer:
        writer.settimeout(20)
        writer.connect("/ipc/receipt.sock")
        challenge = json.loads(writer.recv(2048))
        bot = APP.Telegram(
            config(telegram_token="synthetic", telegram_chat_id="-100123")
        )
        adapter = OfflineAdapter()
        bot.api_session.mount("https://", adapter)
        bot.arm_native_receipt(
            bytes.fromhex(challenge["key"]),
            (1807, "-100123"),
            challenge["nonce"],
            challenge["invocation"],
            challenge["deadline"],
        )
        writer.send(
            json.dumps({"instance": bot._native_receipt._instance}).encode()
        )
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "card.png"
            APP.render_card_png(fixture(), path, now=NOW)
            if bot.edit_photo(1807, path, "QA", "-100123") is not True:
                raise ValueError("unconfirmed QA edit")
            if bot._native_receipt._receipt["media_sha256"] != adapter.digest:
                raise ValueError("multipart digest mismatch")
            IPC["send_receipt"](writer, bot)
            if bot.take_native_receipt() is not None:
                raise ValueError("replayed app receipt")
        time.sleep(40)


if __name__ == "__main__":
    main()
