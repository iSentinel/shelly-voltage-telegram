"""Regression tests for offline package transaction review."""

import json
import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = runpy.run_path(str(ROOT / "scripts/qa-local-apt-solver.py"))
MANIFEST = (
    ROOT / "docs/QA_029_CT116_APT_PAYLOAD_MANIFEST_V2.json"
).read_text()


def fixture():
    """Construct synthetic transaction records with manifest identities."""
    expected = TOOL["manifest_set"](MANIFEST)
    lines = [TOOL["SUMMARY"]]
    for name, (version, arch) in expected.items():
        previous = TOOL["BASELINE_UPGRADES"].get(name)
        old = f" [{previous}]" if previous else ""
        tail = " []" if previous else ""
        lines.append(f"Inst {name}{old} ({version} local-deb [{arch}]){tail}")
    return expected, lines


class LocalSolverTests(unittest.TestCase):
    """A simulation never grants installation authorization."""

    def test_exact_fixture(self):
        expected, lines = fixture()
        TOOL["review"](expected, "\n".join(lines))

    def test_reject_changed_transactions(self):
        expected, lines = fixture()
        for changed in (
            lines[:-1],
            lines + [lines[-1]],
            lines + ["Remv example [1]"],
            lines + ["Purg example [1]"],
            lines[:1] + [lines[1].replace("local-deb", "remote")] + lines[2:],
            [line.replace(" [20250419]", "") for line in lines],
            lines[1:],
            lines + [lines[0]],
            lines + ["Inst extra (1 local-deb [amd64])"],
            lines[:1]
            + [
                lines[1]
                .replace("[amd64]", "[arm64]")
                .replace("[all]", "[arm64]")
            ]
            + lines[2:],
        ):
            with (
                self.subTest(changed=changed[-1]),
                self.assertRaises(ValueError),
            ):
                TOOL["review"](expected, "\n".join(changed))

    def test_baseline_old_versions_and_identity(self):
        expected, lines = fixture()
        wrong_version = [
            line.replace(" [20250419]", " [20250418]") for line in lines
        ]
        swapped_upgrade = [
            line.replace(" [20250419]", "").replace(
                "Inst containerd (", "Inst containerd [20250419] ("
            )
            for line in lines
        ]
        for changed in (wrong_version, swapped_upgrade):
            with self.assertRaises(ValueError):
                TOOL["review"](expected, "\n".join(changed))

    def test_manifest_digest(self):
        self.assertEqual(
            TOOL["verified_manifest"](MANIFEST), TOOL["manifest_set"](MANIFEST)
        )
        with self.assertRaises(ValueError):
            TOOL["verified_manifest"](MANIFEST + " ")

    def test_duplicate_manifest_identity(self):
        rows = json.loads(MANIFEST)
        rows[-1] = rows[0]
        with self.assertRaises(ValueError):
            TOOL["manifest_set"](json.dumps(rows))

    def test_manifest_count(self):
        with self.assertRaises(ValueError):
            TOOL["manifest_set"]("[]")


if __name__ == "__main__":
    unittest.main()
