"""Test exact recipe and local layout binding without invoking a builder."""

import hashlib
import json
import runpy
import tempfile
import unittest
from pathlib import Path

SCRIPT = runpy.run_path(
    str(
        Path(__file__).resolve().parents[1]
        / "scripts/qa-bind-offline-oci-context.py"
    )
)
DIGEST = "a" * 64


class BindingTests(unittest.TestCase):
    """Preserve reviewed recipe bytes except for the bound FROM."""

    def test_exact_replacement(self):
        """Only the original FROM line may change."""
        source = f"FROM python@sha256:{DIGEST}\nRUN --network=none true\n"
        result = SCRIPT["bind_recipe"](source.encode(), DIGEST)
        self.assertEqual(
            result, b"FROM qa-reviewed-base\nRUN --network=none true\n"
        )

    def test_wrong_reference(self):
        """Reject a different immutable base digest."""
        with self.assertRaisesRegex(ValueError, "reference mismatch"):
            SCRIPT["bind_recipe"](b"FROM python:latest\n", DIGEST)

    def test_extra_from(self):
        """Reject unreviewed extra stages."""
        source = f"FROM python@sha256:{DIGEST}\nFROM scratch\n"
        with self.assertRaisesRegex(ValueError, "additional base"):
            SCRIPT["bind_recipe"](source.encode(), DIGEST)

    def test_layout_platform(self):
        """An exact archive cannot be used for a different architecture."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "base.tar"
            index = json.dumps(
                {
                    "manifests": [
                        {
                            "digest": "sha256:" + DIGEST,
                            "platform": {
                                "architecture": "amd64",
                                "os": "linux",
                            },
                        }
                    ]
                }
            ).encode()
            files = {"index.json": index}
            files.update({f"blob-{i}": b"x" for i in range(7)})
            SCRIPT["STAGE"]["write_archive"](files, path)
            entry = {
                "archive_sha256": hashlib.sha256(
                    path.read_bytes()
                ).hexdigest(),
                "bytes": path.stat().st_size,
                "index_sha256": hashlib.sha256(index).hexdigest(),
                "original_manifest_digest": "sha256:" + DIGEST,
            }
            self.assertEqual(
                SCRIPT["verify_layout"](path, entry, "amd64"),
                "sha256:" + DIGEST,
            )
            with self.assertRaisesRegex(ValueError, "platform mismatch"):
                SCRIPT["verify_layout"](path, entry, "arm64")

    def test_corrupt_archive(self):
        """Reject changed bytes before reading the archive."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.tar"
            path.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "SHA256"):
                SCRIPT["read_tar"](path, DIGEST, 7, 8)
