"""Disposable database checks for immutable measured/history inputs."""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import Mock, patch

from test_app import APP, config

NOW = 1797095000.0
PHASES = ("L1", "L2", "L3")


class StatusRenderInputsTests(unittest.TestCase):
    """No publication or live meter access during capture."""

    def make_monitor(self, model="pro3em"):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        monitor = APP.Monitor(
            config(
                database_path=Path(folder.name) / "inputs.sqlite3",
                shelly_meter_type=model,
                stale_after=20,
            )
        )
        monitor.storage.initialize()
        monitor.telegram.send = Mock()
        monitor.telegram.edit = Mock()
        return monitor

    def populate(self, monitor):
        for phase in monitor.active_phases():
            monitor.storage.add(NOW - 5, 220.0, 50.0, phase)
            with patch.object(APP.time, "time", return_value=NOW - 5):
                monitor.phase_states[phase].success(220.0, 50.0, 1.0)

    def capture(self, monitor, now=NOW):
        with patch.object(APP.time, "time", return_value=now):
            return APP.capture_status_render_inputs(monitor)

    def test_capture_is_detached_from_later_samples_and_settings(self):
        monitor = self.make_monitor()
        self.populate(monitor)
        old = self.capture(monitor)
        with monitor.config_lock:
            monitor.language = "en"
            monitor.warning_low = 210.0
            monitor.storage.add(NOW + 1, 237.0, 50.0, "L2")
            with patch.object(APP.time, "time", return_value=NOW + 1):
                monitor.phase_states["L2"].success(237.0, 50.0, 1.0)
        new = self.capture(monitor, NOW + 2)
        self.assertEqual(json.loads(old.widget_payload)["p"]["L2"]["v"], 220)
        self.assertEqual(json.loads(new.widget_payload)["p"]["L2"]["v"], 237)
        self.assertEqual(old.history.phases[1].count, 1)
        self.assertEqual(new.history.phases[1].count, 2)
        self.assertNotEqual(old.voltage_limits, new.voltage_limits)
        self.assertEqual(old.captured_at, old.history.captured_at)
        self.assertEqual(old.phase_labels, PHASES)
        with self.assertRaises(FrozenInstanceError):
            old.language = "ru"

    def test_stale_live_projection_does_not_promote_historical_value(self):
        monitor = self.make_monitor()
        self.populate(monitor)
        result = self.capture(monitor, NOW + 21)
        state = json.loads(result.widget_payload)
        self.assertEqual(state["s"], "stale")
        self.assertEqual(state["p"]["L2"], {"s": "stale"})
        self.assertEqual(result.history.phases[1].latest[1], 220.0)

    def test_single_phase_and_no_publication(self):
        monitor = self.make_monitor("pro_em50")
        self.populate(monitor)
        result = self.capture(monitor)
        self.assertEqual(result.phase_labels, ("L",))
        self.assertEqual(len(result.history.phases), 1)
        self.assertNotIn("p", json.loads(result.widget_payload))
        monitor.telegram.send.assert_not_called()
        monitor.telegram.edit.assert_not_called()

    def test_config_lock_held_during_history_and_released_afterward(self):
        monitor = self.make_monitor()
        original = monitor.storage.status_history_snapshot

        def try_lock():
            acquired = monitor.config_lock.acquire(blocking=False)
            if acquired:
                monitor.config_lock.release()
            return acquired

        with ThreadPoolExecutor(max_workers=1) as pool:

            def read(now, phases):
                self.assertFalse(pool.submit(try_lock).result(timeout=2))
                return original(now, phases)

            with patch.object(
                monitor.storage, "status_history_snapshot", read
            ):
                self.capture(monitor)
            self.assertTrue(pool.submit(try_lock).result(timeout=2))
