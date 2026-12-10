"""Deterministic adaptive Telegram mirror policy regressions."""

import copy
import runpy
import unittest
from pathlib import Path

POLICY = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/adaptive-mirror-policy.py"
    )
)


def sample(voltage=220.0):
    """Construct three independent online phase observations."""
    return {
        phase: ["online", "normal", voltage] for phase in ("L1", "L2", "L3")
    }


class AdaptiveMirrorTests(unittest.TestCase):
    def setUp(self):
        self.current = sample()
        self.state = POLICY["confirmed"](self.current, 100.0)

    def test_initial_and_stable(self):
        self.assertEqual(
            POLICY["decide"](POLICY["empty"](), self.current, 100),
            (True, "initial"),
        )
        self.assertEqual(
            POLICY["decide"](self.state, self.current, 159), (False, "stable")
        )
        self.assertEqual(
            POLICY["decide"](self.state, self.current, 160), (True, "stable")
        )

    def test_any_phase_fast_change(self):
        for phase in self.current:
            changed = copy.deepcopy(self.current)
            changed[phase][2] += 5
            with self.subTest(phase=phase):
                self.assertEqual(
                    POLICY["decide"](self.state, changed, 109),
                    (False, "voltage-fast"),
                )
                self.assertEqual(
                    POLICY["decide"](self.state, changed, 110),
                    (True, "voltage-fast"),
                )

    def test_medium_and_accumulated_drift(self):
        changed = sample(221)
        self.assertEqual(
            POLICY["decide"](self.state, changed, 114), (False, "stable")
        )
        changed = sample(222)
        self.assertEqual(
            POLICY["decide"](self.state, changed, 114),
            (False, "voltage-medium"),
        )
        self.assertEqual(
            POLICY["decide"](self.state, changed, 115),
            (True, "voltage-medium"),
        )

    def test_phase_and_quality_transition(self):
        for change in (["offline", "unknown", None], ["online", "low", 219]):
            changed = copy.deepcopy(self.current)
            changed["L3"] = change
            with self.subTest(change=change):
                self.assertEqual(
                    POLICY["decide"](self.state, changed, 110),
                    (True, "phase-or-quality"),
                )

    def test_backoff_keeps_confirmed_baseline(self):
        state = POLICY["failed"](self.state, 110, 120)
        self.assertEqual(state["last"], 100)
        self.assertEqual(state["phases"], self.current)
        self.assertEqual(
            POLICY["decide"](state, sample(210), 229), (False, "cooldown")
        )
        self.assertEqual(
            POLICY["decide"](state, sample(210), 230), (True, "voltage-fast")
        )
        self.assertEqual(
            POLICY["failed"](self.state, 110)["blocked_until"], 140
        )

    def test_invalid_sample_and_clock(self):
        changed = sample(float("nan"))
        with self.assertRaises(ValueError):
            POLICY["decide"](self.state, changed, 110)
        with self.assertRaises(ValueError):
            POLICY["decide"](self.state, self.current, 99)
        changed = sample()
        changed["L2"] = ["offline", "unknown", 220]
        with self.assertRaises(ValueError):
            POLICY["decide"](self.state, changed, 110)

    def test_zero_voltage_is_urgent(self):
        changed = copy.deepcopy(self.current)
        changed["L2"] = ["online", "critical", 0.0]
        self.assertEqual(
            POLICY["decide"](self.state, changed, 110),
            (True, "phase-or-quality"),
        )
