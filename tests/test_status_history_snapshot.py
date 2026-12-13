"""Offline SQLite history snapshot contracts for deferred status rendering."""

import json
import tempfile
import unittest
from dataclasses import FrozenInstanceError
from pathlib import Path
from unittest.mock import patch

from test_app import APP

NOW = 1797095000.0
PHASES = ("L1", "L2", "L3")


class StatusHistorySnapshotTests(unittest.TestCase):
    """Use disposable databases and verify the existing writer fence."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = APP.Storage(
            Path(folder.name) / "snapshot.sqlite3", "Europe/Kyiv"
        )
        self.storage.initialize()

    def test_history_scope_and_capture_bound(self):
        for phase in PHASES:
            self.storage.add(NOW - 10, 220.0, 50.0, phase)
            self.storage.add(NOW, 240.0, 50.0, phase)
            self.storage.add(NOW + 1, 399.0, 50.0, phase)
        snapshot = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual(snapshot.captured_at, NOW)
        for phase, result in zip(PHASES, snapshot.phases):
            self.assertEqual(result.phase, phase)
            self.assertEqual(result.count, 2)
            self.assertEqual(result.minimum, 220.0)
            self.assertEqual(result.maximum, 240.0)
            self.assertEqual(result.average, 230.0)
            self.assertEqual(result.latest, (NOW, 240.0, 50.0))
        with self.assertRaises(FrozenInstanceError):
            snapshot.phases[0].count = 100

    def test_writer_fence_preserves_snapshot_and_releases_after_read(self):
        for phase in PHASES:
            self.storage.add(NOW - 10, 220.0, 50.0, phase)
        original = self.storage.phase_history_snapshot
        wrote = []

        def read(db, phase, start, now):
            result = original(db, phase, start, now)
            self.assertEqual(db.execute("PRAGMA query_only").fetchone()[0], 1)
            if phase == "L1":
                with self.assertRaisesRegex(
                    APP.WriterFenceError, "SVT_WRITER_LOCK_BUSY"
                ):
                    self.storage.add(NOW - 1, 250.0, 50.0, "L2")
                wrote.append(True)
            return result

        with patch.object(self.storage, "phase_history_snapshot", read):
            old = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual(wrote, [True])
        self.assertEqual([p.count for p in old.phases], [1, 1, 1])
        self.storage.add(NOW - 1, 250.0, 50.0, "L2")
        new = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual([p.count for p in new.phases], [1, 2, 1])
        self.assertEqual(new.phases[1].latest, (NOW - 1, 250.0, 50.0))

    def test_previous_day_latest_is_history_not_today_aggregate(self):
        self.storage.add(NOW - 86400, 225.0, 50.0)
        result = self.storage.status_history_snapshot(NOW, ("L1",)).phases[0]
        self.assertEqual(result.count, 0)
        self.assertIsNone(result.average)
        self.assertEqual(result.latest, (NOW - 86400, 225.0, 50.0))

    def test_empty_and_invalid_scope(self):
        result = self.storage.status_history_snapshot(NOW, ("L1",))
        self.assertEqual(result.phases[0].count, 0)
        self.assertIsNone(result.phases[0].latest)
        for scope in ((), ("L2",), ("L1", "L1"), ("L1", "L3")):
            with self.assertRaises(ValueError):
                self.storage.status_history_snapshot(NOW, scope)
        for clock in (0, -1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                self.storage.status_history_snapshot(clock, ("L1",))

    def test_persisted_events_are_detached_with_history(self):
        self.storage.set_meta("last_voltage_event", '{"kind":"warning_low"}')
        self.storage.set_meta("voltage_episode", '{"start_at":100}')
        self.storage.set_meta(APP.RECOVERY_STATUS_STABLE_KEY, "123")
        frame = self.storage.status_history_snapshot(NOW, PHASES)
        self.storage.set_meta("last_voltage_event", '{"kind":"recovered"}')
        self.storage.delete_meta("voltage_episode")
        self.storage.delete_meta(APP.RECOVERY_STATUS_STABLE_KEY)
        new = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual(frame.events.event_json, '{"kind":"warning_low"}')
        self.assertEqual(frame.events.episode_json, '{"start_at":100}')
        self.assertEqual(frame.events.recovery_stable_since, "123")
        self.assertEqual(new.events.event_json, '{"kind":"recovered"}')
        self.assertIsNone(new.events.episode_json)
        self.assertIsNone(new.events.recovery_stable_since)
        with self.assertRaises(FrozenInstanceError):
            frame.events.event_json = None

    def test_oversized_event_context_releases_fence(self):
        self.storage.set_meta("voltage_episode", "é" * 32769)
        with self.assertRaisesRegex(ValueError, "oversized event context"):
            self.storage.status_history_snapshot(NOW, PHASES)
        self.storage.delete_meta("voltage_episode")
        frame = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertIsNone(frame.events.episode_json)

    def test_finalized_episode_uses_same_phase_history_transaction(self):
        start, end = NOW - 100, NOW - 20
        episode = {
            "phase": "L2",
            "start_at": start,
            "last_at": end,
            "finalized_at": end,
            "transitions": [
                {"at": start, "kind": "warning_low", "voltage": 200},
                {"at": end, "kind": "recovered", "voltage": 230},
            ],
        }
        self.storage.set_meta("voltage_episode", json.dumps(episode))
        for ts, voltage, phase in (
            (start - 1, 180, "L2"),
            (start, 200, "L2"),
            (end, 230, "L2"),
            (end + 1, 250, "L2"),
            (start, 400, "L1"),
        ):
            self.storage.add(ts, voltage, 50, phase)
        frame = self.storage.status_history_snapshot(NOW, PHASES)
        row = frame.episode_range
        self.assertEqual((row.phase, row.start, row.end), ("L2", start, end))
        self.assertEqual((row.count, row.average), (2, 215))
        self.assertEqual(row.abnormal_seconds, 80)
        self.assertEqual(frame.phases[1].count, 4)
        self.storage.add(start + 1, 210, 50, "L2")
        self.assertEqual(frame.episode_range.count, 2)
        new = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual(new.episode_range.count, 3)

    def test_invalid_episode_stays_raw_without_projected_statistics(self):
        self.storage.set_meta("voltage_episode", '{"start_at":100}')
        frame = self.storage.status_history_snapshot(NOW, PHASES)
        self.assertEqual(frame.events.episode_json, '{"start_at":100}')
        self.assertIsNone(frame.episode_range)
