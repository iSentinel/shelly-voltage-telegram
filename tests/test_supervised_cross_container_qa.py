"""Disposable mount and launcher profile regression."""

import runpy
import unittest
from pathlib import Path

CORE = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/supervised-cross-container-qa.py"
    )
)


class CrossContainerTests(unittest.TestCase):
    def setUp(self):
        self.root = Path("/tmp/svt-cross-qa-abcdefgh")
        self.mounts = [
            dict(
                Type="bind",
                RW=False,
                Source=str(self.root / name),
                Destination=dest,
            )
            for name, dest in (("source", "/qa"), ("ipc", "/ipc"))
        ]

    def test_exact_mounts(self):
        CORE["mounts"](self.mounts, self.root)

    def test_foreign_mounts(self):
        for replacement in (
            dict(self.mounts[0], RW=True),
            dict(self.mounts[0], Source="/foreign"),
            dict(self.mounts[0], Destination="/data"),
        ):
            with (
                self.subTest(replacement=replacement),
                self.assertRaises(ValueError),
            ):
                CORE["mounts"]([replacement, self.mounts[1]], self.root)

    def test_launcher_profile(self):
        argv = CORE["args"](
            self.root,
            "svt-runtime-qa-abcdefgh",
            {"digest": "sha256:" + "a" * 64},
            "b" * 32,
        )
        self.assertEqual(argv[-2:], ("-B", CORE["WORKER"]))
        self.assertEqual(argv.count("--mount"), 2)
        self.assertIn("none", argv)
        self.assertNotIn("--privileged", argv)
