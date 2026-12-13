"""Status delivery observations must not be confused with meter liveness."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from test_app import APP, config


class StatusDeliveryHealthTests(unittest.TestCase):
    """Use real disposable SQLite and mocked Telegram status operations."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.monitor = APP.Monitor(
            config(database_path=Path(folder.name) / "status.sqlite3")
        )
        self.monitor.storage.initialize()
        self.monitor.telegram.enabled = True

    def test_pending_visible_even_if_polling_works(self):
        monitor = self.monitor
        monitor.telegram_last_poll_success = APP.time.monotonic()
        monitor.storage.set_meta("telegram_graphic_publish_pending", "")
        state = APP.service_snapshot(monitor)["telegram_status_delivery"]
        self.assertTrue(state["graphic_pending"])
        self.assertTrue(state["reconciliation_required"])
        self.assertFalse(state["text_pending"])
        self.assertIsNone(state["last_success_age_seconds"])
        self.assertIn(
            "shelly_telegram_status_reconciliation_required 1",
            APP.metrics_text(monitor),
        )
        monitor.storage.delete_meta("telegram_graphic_publish_pending")
        monitor.storage.set_meta(
            "telegram_legacy_text_confirm_pending", "private-marker"
        )
        state = APP.status_delivery_snapshot(monitor)
        self.assertTrue(state["text_pending"])
        self.assertNotIn("private-marker", json.dumps(state))

    def test_success_age_survives_retry_cadence_reset(self):
        monitor = self.monitor
        with patch.object(APP.time, "monotonic", return_value=100.0):
            monitor.finish_voltage_status_update()
        monitor.last_telegram = 0.0
        with patch.object(APP.time, "monotonic", return_value=130.0):
            state = APP.status_delivery_snapshot(monitor)
            self.assertEqual(state["last_success_age_seconds"], 30.0)
            self.assertFalse(state["reconciliation_required"])
            self.assertIn(
                "shelly_telegram_status_success_age_seconds 30.000",
                APP.metrics_text(monitor),
            )

    def test_periodic_observations_before_any_attempt(self):
        """Keep unknown duration and outcome separate from success."""
        monitor = self.monitor
        state = APP.status_delivery_snapshot(monitor)
        self.assertFalse(state["adaptive_enabled"])
        self.assertIsNone(state["last_periodic_attempt_duration_seconds"])
        self.assertIsNone(state["last_periodic_attempt_ok"])
        self.assertIn(
            "shelly_telegram_status_last_periodic_attempt_ok NaN",
            APP.status_delivery_metrics(monitor),
        )

    def test_periodic_attempt_records_latency_and_result(self):
        """A failed attempt never advances the acknowledged baseline."""
        monitor = self.monitor
        monitor.cfg = APP.replace(
            monitor.cfg,
            telegram_adaptive_status_enabled=True,
            telegram_min_edit_interval=10.0,
        )
        monitor.state.restore(APP.time.time(), 230.0, 50.0)
        clock = [100.0]

        def deliver(*args):
            clock[0] += 3.5
            return monitor.upsert_status_message.call_count == 2

        monitor.upsert_status_message = Mock(side_effect=deliver)
        with (
            patch.object(APP, "channel_status_text", return_value="fixture"),
            patch.object(APP.time, "monotonic", side_effect=lambda: clock[0]),
        ):
            monitor.update_status()
            state = APP.status_delivery_snapshot(monitor)
            self.assertTrue(state["adaptive_enabled"])
            self.assertEqual(state["min_edit_interval_seconds"], 10.0)
            self.assertEqual(
                state["last_periodic_attempt_duration_seconds"], 3.5
            )
            self.assertFalse(state["last_periodic_attempt_ok"])
            self.assertIsNone(state["last_success_age_seconds"])
            clock[0] = 110.0
            monitor.update_status()
            state = APP.status_delivery_snapshot(monitor)
            self.assertTrue(state["last_periodic_attempt_ok"])
            self.assertEqual(state["last_success_age_seconds"], 0.0)
            self.assertEqual(monitor.last_telegram, 113.5)
            self.assertFalse(monitor.telegram_due(237.0, "online"))

    def test_periodic_exception_records_failure_without_swallowing(self):
        """Unexpected exceptions remain visible to the caller."""
        monitor = self.monitor
        monitor.upsert_status_message = Mock(
            side_effect=RuntimeError("fixture")
        )
        with (
            patch.object(APP, "channel_status_text", return_value="fixture"),
            patch.object(APP.time, "monotonic", side_effect=[10.0, 12.0]),
            self.assertRaisesRegex(RuntimeError, "fixture"),
        ):
            monitor.attempt_periodic_status(monitor.status_message_key())
        self.assertEqual(monitor.last_periodic_attempt, (2.0, False))
        self.assertIsNone(monitor.last_status_success)

    def test_unreadable_metadata_is_unknown_not_clear(self):
        with patch.object(
            APP.sqlite3, "connect", side_effect=sqlite3.OperationalError
        ):
            state = APP.status_delivery_snapshot(self.monitor)
            self.assertIsNone(state["reconciliation_required"])
            self.assertIn(
                "shelly_telegram_status_reconciliation_required NaN",
                APP.status_delivery_metrics(self.monitor),
            )

    def test_missing_database_is_not_created(self):
        path = self.monitor.storage.path.with_name("missing.sqlite3")
        self.monitor.storage.path = path
        state = APP.status_delivery_snapshot(self.monitor)
        self.assertIsNone(state["reconciliation_required"])
        self.assertFalse(path.exists())

    def test_disabled_does_not_open_database(self):
        self.monitor.telegram.enabled = False
        with patch.object(APP.sqlite3, "connect") as connect:
            state = APP.status_delivery_snapshot(self.monitor)
        connect.assert_not_called()
        self.assertFalse(state["enabled"])
        self.assertIsNone(state["reconciliation_required"])


if __name__ == "__main__":
    unittest.main()
