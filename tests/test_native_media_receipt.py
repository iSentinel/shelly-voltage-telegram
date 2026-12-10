"""Private one-shot native receipt transport tests; no Telegram traffic."""

import hashlib
import hmac
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from test_app import APP, config


class NativeReceiptTests(unittest.TestCase):
    def setUp(self):
        self.bot = APP.Telegram(
            config(telegram_token="test-only", telegram_chat_id="-100123")
        )
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.card = Path(folder.name) / "card.png"
        self.raw = bytes.fromhex("89504e470d0a1a0a") + b"fixture"
        self.card.write_bytes(self.raw)
        self.key = b"k" * 32
        self.nonce = "a" * 64
        self.invocation = "b" * 32
        self.arm()

    def arm(self):
        self.bot.arm_native_receipt(
            self.key,
            (1807, "-100123"),
            self.nonce,
            self.invocation,
            time.monotonic_ns() + 10_000_000_000,
        )

    def response(self, status=200, message=1807, ok=True):
        result = Mock(status_code=status)
        result.json.return_value = dict(
            ok=ok,
            result=dict(
                message_id=message,
                chat={"id": -100123},
                photo=[{"file_id": "private-fixture"}],
                caption="QA",
            ),
        )
        self.bot.api_session.post = Mock(return_value=result)
        return result

    def edit(self, message=1807):
        return self.bot.edit_photo(message, self.card, "QA", "-100123")

    def test_actual_upload_and_one_shot(self):
        reply = self.response()

        def post(*args, **kwargs):
            upload = kwargs["files"]["photo"][1].read()
            self.assertEqual(upload, self.raw)
            self.card.write_bytes(self.raw + b"changed")
            return reply

        self.bot.api_session.post.side_effect = post
        self.assertTrue(self.edit())
        receipt = self.bot.take_native_receipt()
        self.assertEqual(
            receipt["media_sha256"], hashlib.sha256(self.raw).hexdigest()
        )
        self.assertEqual(receipt["nonce"], self.nonce)
        self.assertEqual(receipt["invocation"], self.invocation)
        binding = hmac.new(self.key, b"svt-chat-v1:-100123", hashlib.sha256)
        self.assertEqual(receipt["chat_binding"], binding.hexdigest())
        self.assertNotIn("-100123", repr(receipt))
        self.assertNotIn("private-fixture", repr(receipt))
        self.assertIsNone(self.bot.take_native_receipt())
        with self.assertRaises(ValueError):
            self.arm()

    def test_http_failure_consumes_attempt(self):
        self.response(500)
        with self.assertRaises(RuntimeError):
            self.edit()
        self.response()
        self.assertTrue(self.edit())
        self.assertIsNone(self.bot.take_native_receipt())

    def test_noop_has_no_receipt(self):
        result = self.response(400, ok=False)
        result.json.return_value = dict(
            ok=False, error_code=400, description="message is not modified"
        )
        self.assertFalse(self.edit())
        self.assertIsNone(self.bot.take_native_receipt())

    def test_foreign_response(self):
        self.response(message=1819)
        with self.assertRaises(RuntimeError):
            self.edit()
        self.assertIsNone(self.bot.take_native_receipt())

    def test_other_target_does_not_consume(self):
        self.response(message=1819)
        self.assertTrue(self.edit(1819))
        self.assertIsNone(self.bot.take_native_receipt())
        self.response()
        self.assertTrue(self.edit())
        self.assertIsNotNone(self.bot.take_native_receipt())

    def test_expired_attempt(self):
        self.bot._native_receipt._deadline = 1
        self.response()
        self.assertTrue(self.edit())
        self.assertIsNone(self.bot.take_native_receipt())

    def monitor(self):
        """Attach the armed transport to a disposable three-phase monitor."""
        monitor = APP.Monitor(
            config(
                database_path=self.card.with_suffix(".sqlite3"),
                shelly_meter_type="pro3em",
            )
        )
        monitor.storage.initialize()
        monitor.telegram = self.bot
        return monitor

    def test_ready_meter_does_not_prove_delivery(self):
        monitor = self.monitor()
        with patch.object(APP.time, "time", return_value=1000.0):
            for state in monitor.phase_states.values():
                state.success(225.0, 50.0, 1.0)
            self.assertEqual(APP.readiness(monitor)[0], 200)
            delivery = APP.status_delivery_snapshot(monitor)
        self.assertIsNone(delivery["last_success_age_seconds"])
        self.assertIsNone(self.bot.take_native_receipt())

    def test_private_receipt_is_not_public_health_evidence(self):
        monitor = self.monitor()
        monitor.storage.set_meta(
            "telegram_graphic_publish_pending", "private-intent"
        )
        self.response()
        self.assertTrue(self.edit())
        with patch.object(APP.time, "time", return_value=1000.0):
            monitor.state.success(225.0, 50.0, 1.0)
            code, readiness = APP.readiness(monitor)
            health = APP.service_snapshot(monitor)
            metrics = APP.status_delivery_metrics(monitor)
        self.assertEqual(code, 503)
        self.assertEqual(readiness["unready_phases"], ["L2", "L3"])
        self.assertTrue(
            health["telegram_status_delivery"]["reconciliation_required"]
        )
        receipt = self.bot.take_native_receipt()
        self.assertIsNotNone(receipt)
        public = json.dumps([readiness, health, metrics])
        for key in (
            "nonce",
            "invocation",
            "instance",
            "chat_binding",
            "media_sha256",
            "message_id",
        ):
            with self.subTest(key=key):
                self.assertNotIn(key, public)
                self.assertNotIn(str(receipt[key]), public)
        self.assertNotIn("private-intent", public)
        self.assertIsNone(self.bot.take_native_receipt())

    def test_rate_limit_prevents_retry_and_caption_fallback(self):
        monitor = self.monitor()
        result = self.response(429, ok=False)
        result.json.return_value = dict(
            ok=False, error_code=429, parameters={"retry_after": 125}
        )
        self.bot.edit_photo_caption = Mock()
        with (
            patch.object(APP.time, "monotonic", return_value=100.0),
            self.assertRaises(APP.TelegramMediaRateLimited),
        ):
            monitor.edit_graphic_photo(1807, self.card, "QA", "photo")
        self.bot.api_session.post.assert_called_once()
        self.bot.edit_photo_caption.assert_not_called()
        with (
            patch.object(APP.time, "monotonic", return_value=224.9),
            self.assertRaises(APP.TelegramMediaRateLimited),
        ):
            self.edit()
        self.bot.api_session.post.assert_called_once()
        self.assertIsNone(self.bot.take_native_receipt())
        self.response()
        with patch.object(APP.time, "monotonic", return_value=225.0):
            self.assertTrue(self.edit())
        self.bot.api_session.post.assert_called_once()
        self.assertIsNone(self.bot.take_native_receipt())

    def test_malformed_rate_limit_uses_safe_floor(self):
        for retry in (None, True, -1, float("nan"), "bad", 5):
            with self.subTest(retry=retry):
                self.assertEqual(
                    APP.media_retry_delay(
                        {"parameters": {"retry_after": retry}}
                    ),
                    60.0,
                )

    def test_non_json_rate_limit_blocks_transport(self):
        result = self.response(429)
        result.json.side_effect = ValueError("private response")
        with (
            patch.object(APP.time, "monotonic", return_value=100.0),
            self.assertRaises(APP.TelegramMediaRateLimited),
        ):
            self.edit()
        self.assertEqual(self.bot._media_edit_blocked_until, 160.0)
        self.assertIsNone(self.bot.take_native_receipt())
