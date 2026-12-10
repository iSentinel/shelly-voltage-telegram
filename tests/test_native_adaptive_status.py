"""Opt-in adaptive native photo refresh with real disposable SQLite."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from test_app import APP, config


class NativeAdaptiveTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = patch.dict(
            os.environ,
            {
                "TELEGRAM_ADAPTIVE_STATUS_ENABLED": "1",
                "TELEGRAM_GRAPHIC_STYLE": "v5",
                "TELEGRAM_GRAPHIC_CHANNEL_ENABLED": "1",
                "TELEGRAM_GRAPHIC_OWNER_APPROVED": "1",
            },
        )
        env.start()
        self.addCleanup(env.stop)
        self.monitor = APP.Monitor(
            config(
                database_path=Path(folder.name) / "qa.sqlite3",
                shelly_meter_type="pro3em",
                telegram_token="synthetic",
                telegram_chat_id="-100123",
                telegram_status_chat_id="-100123",
                telegram_min_edit_interval=10,
            )
        )
        self.monitor.storage.initialize()
        self.meta = {
            "telegram_status_message_id": "1807",
            "telegram_status_media_identity": "photo:-100123:1807",
            "telegram_graphic_publish_pending": "-100123:1807",
            APP.RECOVERY_ROTATION_PENDING_KEY: "1000",
        }
        for key, value in self.meta.items():
            self.monitor.storage.set_meta(key, value)
        self.mock_telegram()

    def mock_telegram(self):
        """Install isolated transport mocks."""
        for method in (
            "edit_photo",
            "edit_photo_caption",
            "send",
            "send_status_photo",
            "pin",
            "delete",
        ):
            setattr(self.monitor.telegram, method, Mock(return_value=True))

    def tick(self, elapsed, l2=220, l3=220):
        """Run actual periodic status code with fresh synthetic phase data."""
        with (
            patch.object(APP.time, "time", return_value=1000.0 + elapsed),
            patch.object(APP.time, "monotonic", return_value=100.0 + elapsed),
        ):
            for phase, volts in (("L1", 220), ("L2", l2), ("L3", l3)):
                self.monitor.phase_states[phase].success(volts, 50, 1)
            self.monitor.update_status()

    def assert_intents_unchanged(self):
        for key, value in self.meta.items():
            self.assertEqual(self.monitor.storage.get_meta(key), value)
        for method in (
            "edit_photo_caption",
            "send",
            "send_status_photo",
            "pin",
            "delete",
        ):
            getattr(self.monitor.telegram, method).assert_not_called()

    def test_secondary_change_and_stable_skip(self):
        self.tick(0)
        self.tick(10)
        self.assertEqual(self.monitor.telegram.edit_photo.call_count, 1)
        self.tick(11, l2=225)
        self.assertEqual(self.monitor.telegram.edit_photo.call_count, 2)
        self.tick(22, l2=225, l3=223)
        self.assertEqual(self.monitor.telegram.edit_photo.call_count, 2)
        self.tick(26, l2=225, l3=223)
        self.assertEqual(self.monitor.telegram.edit_photo.call_count, 3)
        self.assertEqual(self.monitor._adaptive_state["phases"]["L3"][2], 223)
        self.assert_intents_unchanged()

    def test_failure_preserves_pending_and_does_not_advance(self):
        self.monitor.telegram.edit_photo.side_effect = [
            RuntimeError("QA"),
            True,
        ]
        self.tick(0)
        self.assertIsNone(self.monitor.last_status_success)
        self.tick(10, l2=230)
        self.assertEqual(self.monitor.telegram.edit_photo.call_count, 1)
        self.tick(30, l2=230)
        self.assertEqual(self.monitor.last_status_success, 130)
        self.assert_intents_unchanged()

    def test_ineligible_target_preserves_legacy_routing(self):
        self.monitor.storage.set_meta(
            "telegram_graphic_publish_pending", "-100123:999"
        )
        self.assertIsNone(self.monitor.adaptive_periodic_target())
        self.monitor.storage.delete_meta("telegram_graphic_publish_pending")
        self.assertIsNone(self.monitor.adaptive_periodic_target())
        self.monitor.telegram.edit_photo.assert_not_called()
