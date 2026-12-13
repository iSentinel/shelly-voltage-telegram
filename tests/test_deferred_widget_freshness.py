"""Preserve strict sample freshness across delayed rendering."""

import json
import unittest

from telegram_card_png import current_measurement
from telegram_card_v5 import phase_measurements
from telegram_widget_data import widget_public_data
from telegram_widget_fallback import widget_fallback_text

NOW = 1797095000.0


class DeferredWidgetFreshnessTests(unittest.TestCase):
    def payload(self, age=20):
        reading = {
            "connectivity": "online",
            "voltage": 230.0,
            "frequency": 50.0,
            "last_success": NOW,
        }
        return widget_public_data(
            reading,
            now=NOW,
            max_sample_age=age,
            phases={"L2": reading, "L3": reading},
            language="en",
        )

    def test_delayed_frame_preserves_stricter_age_all_phases(self):
        payload = self.payload()
        state = json.loads(payload)
        for stamp, expected in ((NOW + 20, "online"), (NOW + 21, "stale")):
            self.assertEqual(
                current_measurement(state, stamp)["status"], expected
            )
            self.assertEqual(
                {
                    p: v["status"]
                    for p, v in phase_measurements(state, stamp).items()
                },
                dict.fromkeys(("L1", "L2", "L3"), expected),
            )
        self.assertIn("230.0", widget_fallback_text(payload, now=NOW + 20))
        self.assertNotIn("230.0", widget_fallback_text(payload, now=NOW + 21))

    def test_legacy_default_and_upper_cap(self):
        for limit in (60, 90):
            state = json.loads(self.payload(limit))
            self.assertNotIn("max_age", state)
            self.assertEqual(
                current_measurement(state, NOW + 60)["status"], "online"
            )
            self.assertEqual(
                current_measurement(state, NOW + 61)["status"], "stale"
            )

    def test_invalid_encoded_limits_fail_closed(self):
        for value in (None, True, 0, -1, 61, "20", float("nan")):
            state = json.loads(self.payload())
            state["max_age"] = value
            self.assertEqual(
                current_measurement(state, NOW)["status"], "stale"
            )
            self.assertNotIn(
                "Voltage: 230.0",
                widget_fallback_text(json.dumps(state), now=NOW),
            )

    def test_invalid_capture_limit_is_stale(self):
        for value in (0, -1, True, float("nan"), float("inf")):
            self.assertEqual(json.loads(self.payload(value))["s"], "stale")
