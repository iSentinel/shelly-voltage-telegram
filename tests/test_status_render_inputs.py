"""Disposable database checks for immutable measured/history inputs."""

import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch
from zoneinfo import ZoneInfo

from test_app import APP, config
from test_qa_yasno_emergency_state import emergency_response
from test_yasno_schedule import response
from test_yasno_widget_preview import settings

from yasno_cache import atomic_write, build_cache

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
        with (
            patch.dict(os.environ, settings("")),
            patch.object(APP.time, "time", return_value=now),
        ):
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

    @staticmethod
    def try_config_lock(monitor):
        """Probe configuration lock availability in a different thread."""
        acquired = monitor.config_lock.acquire(blocking=False)
        if acquired:
            monitor.config_lock.release()
        return acquired

    def test_config_lock_held_during_history_and_released_afterward(self):
        monitor = self.make_monitor()
        original = monitor.storage.status_history_snapshot

        with ThreadPoolExecutor(max_workers=1) as pool:

            def read(now, phases):
                self.assertFalse(
                    pool.submit(self.try_config_lock, monitor).result(
                        timeout=2
                    )
                )
                return original(now, phases)

            with patch.object(
                monitor.storage, "status_history_snapshot", read
            ):
                self.capture(monitor)
            self.assertTrue(
                pool.submit(self.try_config_lock, monitor).result(timeout=2)
            )

    def forecast_capture(self, monitor, source, age):
        """Read a real sealed synthetic forecast at the capture clock."""
        now = datetime.fromtimestamp(NOW, ZoneInfo("Europe/Kyiv"))
        path = monitor.storage.path.parent / "forecast.json"
        fetched = now - timedelta(seconds=age)
        atomic_write(str(path), build_cache(source(fetched), fetched))
        env = settings("")
        env["YASNO_TRUSTED_CACHE_FILE"] = str(path)
        with (
            patch.dict(os.environ, env),
            patch.object(APP.time, "time", return_value=NOW),
        ):
            return APP.capture_status_render_inputs(monitor)

    def test_forecast_capture_is_fixed_and_expiry_is_rechecked(self):
        monitor = self.make_monitor()
        self.populate(monitor)
        frame = self.forecast_capture(monitor, response, 7200)
        state = json.loads(frame.widget_payload)
        self.assertEqual(state["src"], "yasno")
        self.assertEqual(len(state["b"]), 48)
        self.assertEqual(state["u"], NOW - 7200)
        later = self.forecast_capture(monitor, response, 7201)
        self.assertNotIn("b", json.loads(later.widget_payload))
        self.assertEqual(json.loads(frame.widget_payload), state)
        self.assertIn(
            "YASNO",
            APP.widget_fallback_text(
                frame.widget_payload, now=NOW, language="en"
            ),
        )
        self.assertNotIn(
            "YASNO",
            APP.widget_fallback_text(
                frame.widget_payload, now=NOW + 1, language="en"
            ),
        )

    def test_expired_emergency_does_not_restore_bars(self):
        monitor = self.make_monitor()
        self.populate(monitor)
        fresh = self.forecast_capture(monitor, emergency_response, 7200)
        self.assertEqual(json.loads(fresh.widget_payload)["n"], "emergency")
        stale = self.forecast_capture(monitor, emergency_response, 7201)
        state = json.loads(stale.widget_payload)
        self.assertNotIn("n", state)
        self.assertNotIn("b", state)
        self.assertEqual(state["v"], 220.0)

    def test_forecast_read_releases_configuration_lock(self):
        monitor = self.make_monitor()
        with ThreadPoolExecutor(max_workers=1) as pool:

            def forecast(clock):
                self.assertEqual(clock, NOW)
                self.assertTrue(
                    pool.submit(self.try_config_lock, monitor).result(
                        timeout=2
                    )
                )
                return None

            with patch.object(APP, "cached_yasno_preview_args", forecast):
                self.capture(monitor)

    def test_event_context_reports_mismatch_and_missing_identity(self):
        monitor = self.make_monitor()
        self.assertTrue(self.capture(monitor).event_context_consistent)
        monitor.last_voltage_event = ("warning_low", 200.0, 50.0, NOW, "L2")
        self.assertFalse(self.capture(monitor).event_context_consistent)
        event = dict(
            zip(
                ("kind", "voltage", "frequency", "timestamp", "phase"),
                monitor.last_voltage_event,
            )
        )
        monitor.storage.set_meta("last_voltage_event", json.dumps(event))
        frame = self.capture(monitor)
        self.assertTrue(frame.event_context_consistent)
        monitor.last_voltage_event = None
        self.assertFalse(self.capture(monitor).event_context_consistent)
        self.assertTrue(frame.event_context_consistent)

    def test_event_context_detects_observed_change_during_capture(self):
        monitor = self.make_monitor()
        original = monitor.storage.status_history_snapshot

        def read(now, phases):
            result = original(now, phases)
            monitor.last_voltage_event = ("warning_low", 200, 50, NOW, "L2")
            return result

        with patch.object(monitor.storage, "status_history_snapshot", read):
            self.assertFalse(self.capture(monitor).event_context_consistent)

    def test_malformed_or_future_persisted_event_never_matches(self):
        monitor = self.make_monitor()
        for raw in ("{", "{}", "null", '{"kind":"warning_low"}'):
            monitor.storage.set_meta("last_voltage_event", raw)
            self.assertFalse(self.capture(monitor).event_context_consistent)
        monitor.last_voltage_event = ("recovered", 230, 50, NOW + 1, "L2")
        monitor.storage.set_meta(
            "last_voltage_event",
            json.dumps(
                {
                    "kind": "recovered",
                    "voltage": 230,
                    "frequency": 50,
                    "timestamp": NOW + 1,
                    "phase": "L2",
                }
            ),
        )
        self.assertFalse(self.capture(monitor).event_context_consistent)
