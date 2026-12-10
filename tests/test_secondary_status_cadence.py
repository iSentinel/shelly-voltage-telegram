"""Exercise independent phase status cadence without live Telegram traffic."""

from __future__ import annotations

import tempfile
import unittest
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
