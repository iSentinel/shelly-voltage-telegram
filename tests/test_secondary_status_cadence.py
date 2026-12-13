"""Exercise independent phase status cadence without live Telegram traffic."""

from __future__ import annotations

import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

from test_app import APP, config


class SecondaryStatusCadenceTests(unittest.TestCase):
    """Keep the periodic update tied to acknowledged three-phase readings."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.monitor = APP.Monitor(
            config(
                shelly_meter_type="pro3em",
                database_path=Path(folder.name) / "status.sqlite3",
                significant_change=2.0,
            )
        )
        self.monitor.telegram.enabled = True
        self.monitor.storage.get_meta = Mock(return_value=None)
        for phase in ("L1", "L2", "L3"):
            self.set_phase(phase, 230.0)
        with patch.object(APP.time, "monotonic", return_value=100.0):
            self.monitor.finish_voltage_status_update()

    def set_phase(self, phase, voltage, connectivity="online"):
        """Supply a deterministic phase snapshot."""
        state = self.monitor.phase_states[phase]
        state.snapshot = Mock(
            return_value={"voltage": voltage, "connectivity": connectivity}
        )

    def due(self, now):
        """Evaluate cadence against unchanged primary readings."""
        with patch.object(APP.time, "monotonic", return_value=now):
            return self.monitor.telegram_due(230.0, "online")

    def test_secondary_voltage_triggers_after_minimum(self):
        for phase in ("L2", "L3"):
            with self.subTest(phase=phase):
                self.set_phase(phase, 233.0)
                self.assertFalse(self.due(114.9))
                self.assertTrue(self.due(115.0))
                self.set_phase(phase, 230.0)

    def test_small_changes_wait_for_periodic_update(self):
        self.set_phase("L2", 231.9)
        self.set_phase("L3", 228.1)
        self.assertFalse(self.due(159.9))
        self.assertTrue(self.due(160.0))

    def test_secondary_loss_and_recovery(self):
        self.set_phase("L2", 230.0, "offline")
        self.assertTrue(self.due(115.0))
        with patch.object(APP.time, "monotonic", return_value=115.0):
            self.monitor.finish_voltage_status_update()
        self.set_phase("L2", 230.0, "online")
        self.assertFalse(self.due(129.9))
        self.assertTrue(self.due(130.0))

    def test_offline_history_is_not_live_voltage(self):
        self.set_phase("L3", 228.0, "offline")
        with patch.object(APP.time, "monotonic", return_value=115.0):
            self.monitor.finish_voltage_status_update()
        self.set_phase("L3", 250.0, "offline")
        self.assertFalse(self.due(130.0))

    def test_acknowledgement_only_after_success(self):
        monitor = self.monitor
        previous = monitor.last_sent_secondary.copy()
        self.set_phase("L2", 234.0)
        monitor.upsert_status_message = Mock(side_effect=[False, True])
        with (
            patch.object(APP.time, "monotonic", return_value=115.0),
            patch.object(APP, "channel_status_text", return_value="test"),
        ):
            monitor.update_status()
            self.assertEqual(monitor.last_sent_secondary, previous)
            self.assertEqual(monitor.last_telegram, 100.0)
            monitor.update_status()
        self.assertEqual(monitor.last_sent_secondary["L2"], (234.0, "online"))
        self.assertEqual(monitor.last_telegram, 115.0)
        self.assertFalse(self.due(130.0))

    def test_periodic_update_serializes_due_check_and_acknowledgement(self):
        """Concurrent refresh cannot reuse a decision made before an ACK."""
        monitor = self.monitor
        self.enable_adaptive()
        self.set_phase("L2", 236.0)
        entered = threading.Event()
        release = threading.Event()

        def deliver(*args):
            entered.set()
            if not release.wait(5):
                raise TimeoutError("fixture delivery was not released")
            return True

        monitor.upsert_status_message = Mock(side_effect=deliver)
        with (
            patch.object(APP.time, "monotonic", return_value=110.0),
            patch.object(APP, "channel_status_text", return_value="test"),
            ThreadPoolExecutor(max_workers=2) as pool,
        ):
            first = pool.submit(monitor.update_status)
            try:
                self.assertTrue(entered.wait(5))
                acquired = monitor.config_lock.acquire(blocking=False)
                if acquired:
                    monitor.config_lock.release()
                self.assertFalse(acquired)
                second = pool.submit(monitor.update_status)
            finally:
                release.set()
            first.result(timeout=5)
            second.result(timeout=5)
        monitor.upsert_status_message.assert_called_once()
        self.assertEqual(monitor.last_sent_secondary["L2"], (236.0, "online"))
        self.assertEqual(monitor.last_telegram, 110.0)

    def test_periodic_update_accepts_existing_config_lock(self):
        """The periodic path can safely run within the polling lock."""
        monitor = self.monitor
        self.enable_adaptive()
        self.set_phase("L3", 236.0)
        monitor.upsert_status_message = Mock(return_value=True)
        with (
            monitor.config_lock,
            patch.object(APP.time, "monotonic", return_value=110.0),
            patch.object(APP, "channel_status_text", return_value="test"),
        ):
            monitor.update_status()
        monitor.upsert_status_message.assert_called_once()
        self.assertEqual(monitor.last_sent_secondary["L3"], (236.0, "online"))

    def enable_adaptive(self, minimum=10.0):
        """Opt into the native policy without relaxing a configured floor."""
        self.monitor.cfg = APP.replace(
            self.monitor.cfg,
            telegram_adaptive_status_enabled=True,
            telegram_min_edit_interval=minimum,
        )

    def test_adaptive_fast_medium_and_stable_boundaries(self):
        self.enable_adaptive()
        for phase in ("L2", "L3"):
            with self.subTest(phase=phase):
                for voltage, delay in (
                    (235.0, 10.0),
                    (232.0, 15.0),
                    (231.9, 60.0),
                ):
                    self.set_phase(phase, voltage)
                    self.assertFalse(self.due(100.0 + delay - 0.1))
                    self.assertTrue(self.due(100.0 + delay))
                self.set_phase(phase, 230.0)

    def test_adaptive_fastest_phase_wins(self):
        self.enable_adaptive()
        self.set_phase("L2", 232.0)
        self.set_phase("L3", 235.0)
        self.assertFalse(self.due(109.9))
        self.assertTrue(self.due(110.0))

    def test_adaptive_phase_or_quality_transition(self):
        self.enable_adaptive()
        self.set_phase("L3", 230.0, "offline")
        self.assertTrue(self.due(110.0))
        self.set_phase("L3", 208.0)
        with patch.object(APP.time, "monotonic", return_value=110.0):
            self.monitor.finish_voltage_status_update()
        self.set_phase("L3", 207.0)
        self.assertFalse(self.due(119.9))
        self.assertTrue(self.due(120.0))

    def test_adaptive_respects_configured_minimum(self):
        self.enable_adaptive(minimum=20.0)
        self.set_phase("L2", 235.0)
        self.assertFalse(self.due(119.9))
        self.assertTrue(self.due(120.0))

    def test_adaptive_stable_never_faster_than_sixty_seconds(self):
        self.enable_adaptive()
        self.monitor.cfg = APP.replace(self.monitor.cfg, telegram_interval=5)
        self.assertFalse(self.due(159.9))
        self.assertTrue(self.due(160.0))

    def test_adaptive_primary_phase(self):
        self.enable_adaptive()
        with patch.object(APP.time, "monotonic", return_value=110.0):
            self.assertTrue(self.monitor.telegram_due(235.0, "online"))

    def test_adaptive_env_is_opt_in(self):
        for value, expected in (("false", False), ("true", True)):
            with patch.dict(
                APP.os.environ, {"TELEGRAM_ADAPTIVE_STATUS_ENABLED": value}
            ):
                self.assertIs(
                    APP.telegram_settings()[
                        "telegram_adaptive_status_enabled"
                    ],
                    expected,
                )

    def test_single_phase_keeps_original_policy(self):
        monitor = APP.Monitor(config())
        monitor.last_sent_voltage = 230.0
        monitor.last_sent_connectivity = "online"
        monitor.last_telegram = 100.0
        with patch.object(APP.time, "monotonic", return_value=115.0):
            self.assertFalse(monitor.telegram_due(230.0, "online"))
            self.assertTrue(monitor.telegram_due(231.0, "online"))


if __name__ == "__main__":
    unittest.main()
