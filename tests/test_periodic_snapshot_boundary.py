"""Offline contracts between deferred widget frames and periodic mailbox."""

import json
import unittest

from scripts.periodic_delivery_model import PeriodicMailbox
from telegram_card_png import current_measurement
from telegram_card_v5 import phase_measurements
from telegram_widget_data import widget_public_data
from telegram_widget_fallback import widget_fallback_text

NOW = 1797095000.0


def reading(voltage, stamp):
    """Create synthetic physical measurements, never live observations."""
    return {
        "connectivity": "online",
        "voltage": voltage,
        "frequency": 50.0,
        "last_success": stamp,
    }


def frame(voltage, stamp):
    """Serialize a bounded three-phase snapshot for the offline queue."""
    return widget_public_data(
        reading(230.0, stamp),
        phases={
            "L2": reading(voltage, stamp),
            "L3": reading(231.0, stamp),
        },
        max_sample_age=20,
        language="en",
        now=stamp,
    ).encode()


class PeriodicSnapshotBoundaryTests(unittest.TestCase):
    """Confirm snapshot isolation and deferred expiry across modules."""

    def test_ack_is_bound_to_claimed_not_latest_frame(self):
        box = PeriodicMailbox()
        box.offer(frame(232.0, NOW))
        claimed = box.take()
        box.offer(frame(237.0, NOW + 10))
        self.assertEqual(json.loads(claimed.payload)["p"]["L2"]["v"], 232.0)
        self.assertTrue(box.complete(claimed.sequence, True))
        self.assertEqual(box.snapshot().acknowledged, claimed.sequence)
        latest = box.take()
        self.assertEqual(json.loads(latest.payload)["p"]["L2"]["v"], 237.0)
        self.assertNotEqual(claimed.sequence, latest.sequence)

    def test_delayed_frame_expiry_and_newer_frame_are_independent(self):
        box = PeriodicMailbox()
        box.offer(frame(232.0, NOW))
        old = box.take()
        box.offer(frame(237.0, NOW + 10))
        clock = NOW + 21
        state = json.loads(old.payload)
        self.assertEqual(current_measurement(state, clock)["status"], "stale")
        phases = phase_measurements(state, clock)
        self.assertEqual(
            {p: v["status"] for p, v in phases.items()},
            dict.fromkeys(("L1", "L2", "L3"), "stale"),
        )
        caption = widget_fallback_text(old.payload.decode(), now=clock)
        self.assertNotIn("232.0", caption)
        self.assertTrue(box.complete(old.sequence, False))
        new = box.take()
        phases = phase_measurements(json.loads(new.payload), clock)
        self.assertEqual(phases["L2"]["voltage"], 237.0)
        self.assertIsNone(box.snapshot().acknowledged)

    def test_uncertain_frame_does_not_release_newer_snapshot(self):
        box = PeriodicMailbox()
        box.offer(frame(232.0, NOW))
        old = box.take()
        box.offer(frame(237.0, NOW + 10))
        self.assertTrue(box.complete(old.sequence, None))
        self.assertIsNone(box.snapshot().acknowledged)
        self.assertEqual(box.snapshot().uncertain, old.sequence)
        self.assertIsNone(box.take())
        self.assertIsNone(box.offer(frame(240.0, NOW + 20)))
