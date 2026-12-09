"""Condition semantics without systemd or production paths."""

import itertools
import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

GUARD = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-boot-guard.py"
    )
)
EVALUATE = GUARD["evaluate"]


class GuardTests(unittest.TestCase):
    """Every marker combination and observation failure denies startup."""

    def test_marker_matrix(self):
        """Both must be observed absent before returning clear."""
        for first, second in itertools.product((False, True), repeat=2):
            with patch.dict(
                EVALUATE.__globals__,
                {
                    "marker_present": lambda p: first
                    if p.name == "one"
                    else second,
                },
            ):
                self.assertEqual(
                    EVALUATE(Path("/one"), Path("/two")), int(first or second)
                )

    def test_errors_are_fatal(self):
        """An unreadable namespace cannot be mistaken for clear."""
        for error in (OSError, ValueError):

            def fail(_path, error=error):
                """Simulate failed observation."""
                raise error("unavailable")

            with patch.dict(EVALUATE.__globals__, {"marker_present": fail}):
                self.assertEqual(EVALUATE(Path("/one"), Path("/two")), 255)


if __name__ == "__main__":
    unittest.main()
