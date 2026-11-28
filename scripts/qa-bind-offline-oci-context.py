#!/usr/bin/env python3
"""Bind reviewed QA recipe to a local OCI context without building."""

import argparse
import hashlib
import io
import json
import runpy
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs/qa/report-worker-apt-review"
STAGE = runpy.run_path(str(ROOT / "scripts/qa-stage-report-build-inputs.py"))
RECIPE_SHA = "cbf6af836f6f7bb70c2b1fdfa3c1b09c53fede0f442e3985693a55f9b514dd06"
LAYOUT_SHA = "331cc242444a05568348b5f32d104bee798bfa739399c2656c0d7295bad32fbe"
BUILDER_SHA = (
    "39dac9dfa0881242647243eae02f9ef2cd4174ca43080387a20c7516c5540a8f"
)


def sha(data):
    """Return content digest."""
    return hashlib.sha256(data).hexdigest()


def read_tar(path, digest, size, count):
    """Read only an exact archive with unique ordinary members."""
    data = STAGE["checked_bytes"](path, digest, size)
    result = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as tar:
        for member in tar:
            if not member.isfile() or member.name in result:
                raise ValueError("Invalid archive member")
            result[member.name] = tar.extractfile(member).read()
    if len(result) != count:
        raise ValueError("Archive member count mismatch")
    return result


def bind_recipe(recipe, digest):
    """Replace the single exact registry FROM with a named local context."""
    lines = recipe.decode().splitlines(keepends=True)
    expected = f"FROM python@sha256:{digest}\n"
    if lines.count(expected) != 1:
        raise ValueError("Original base reference mismatch")
    if sum(line.lstrip().upper().startswith("FROM ") for line in lines) != 1:
        raise ValueError("Unexpected additional base reference")
    return "".join(
        "FROM qa-reviewed-base\n" if line == expected else line
        for line in lines
    ).encode()


def verify_layout(path, entry, arch):
    """Check exact OCI layout bytes and platform manifest binding."""
    files = read_tar(path, entry["archive_sha256"], entry["bytes"], 8)
    raw = files["index.json"]
    if sha(raw) != entry["index_sha256"]:
        raise ValueError("Local OCI index mismatch")
    manifests = json.loads(raw)["manifests"]
    if len(manifests) != 1:
        raise ValueError("Local OCI manifest count mismatch")
    descriptor = manifests[0]
    if descriptor["digest"] != entry["original_manifest_digest"]:
        raise ValueError("Local OCI manifest mismatch")
    if descriptor["platform"]["architecture"] != arch:
        raise ValueError("Local OCI platform mismatch")
    return descriptor["digest"]


def prepare(args):
    """Create a new archive while retaining the original context unchanged."""
    read = STAGE["checked_bytes"]
    recipes = json.loads(read(EVIDENCE / "recipe-review.json", RECIPE_SHA))
    layouts = json.loads(
        read(EVIDENCE / "base-layout-review.json", LAYOUT_SHA)
    )
    builder = json.loads(
        read(EVIDENCE / "standalone-builder/review.json", BUILDER_SHA)
    )
    entry = recipes["platforms"][args.arch]
    layout = layouts["platforms"][args.arch]
    manifest = verify_layout(args.base, layout, args.arch)
    if manifest != "sha256:" + entry["base_manifest_sha256"]:
        raise ValueError("Recipe and local OCI manifest mismatch")
    files = read_tar(args.context, entry["context_sha256"], entry["bytes"], 55)
    if sha(files["Dockerfile"]) != entry["recipe_sha256"]:
        raise ValueError("Recipe hash mismatch")
    files["Dockerfile"] = bind_recipe(files["Dockerfile"], manifest[7:])
    binding = {
        "platform": "linux/" + args.arch,
        "base_archive_sha256": layout["archive_sha256"],
        "base_manifest_digest": manifest,
        "source_context_sha256": entry["context_sha256"],
        "recipe_sha256": sha(files["Dockerfile"]),
        "builder_commit": builder["commit"],
        "frontend": "dockerfile.v0",
        "oci_layout_name": "qa-reviewed-base",
        "frontend_context": "context:qa-reviewed-base=oci-layout://"
        + "qa-reviewed-base@"
        + manifest,
        "resolver_qualified": args.arch == "amd64",
        "build_authorized": False,
        "deployment_authorized": False,
    }
    files["local-oci-binding.json"] = (
        json.dumps(binding, sort_keys=True, indent=2) + "\n"
    ).encode()
    STAGE["write_archive"](files, args.output)


def main():
    """Prepare context only; no builder invocation or extraction."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arch", choices=("amd64", "arm64"), required=True)
    for name in ("context", "base", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        prepare(args)
    except (OSError, ValueError, KeyError, tarfile.TarError) as exc:
        parser.exit(1, f"QA LOCAL OCI BINDING: FAIL: {exc}\n")
    print(f"QA LOCAL OCI BINDING: PASS {args.arch}; no build executed")


if __name__ == "__main__":
    main()
