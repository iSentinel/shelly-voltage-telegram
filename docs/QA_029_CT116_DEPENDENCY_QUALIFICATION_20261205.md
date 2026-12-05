# CT116 host-side dependency qualification

Gateway job job_01M939N26B004EN9CHSQXGX8RG succeeded.
CT116 was stopped throughout; no guest or system package installation.

## Cosign

Existing host Cosign v3.0.6 linux/amd64, SHA256
c956e5dfcac53d52bcf058360d579472f0c1d2d9b69f55209e256fe7783f4c74,
matched the official release asset digest and published checksum.
Both its binary bundle and signed checksum list verified with the
existing host verifier and a temporary TUF cache. Expected signer
and issuer follow the official Sigstore installation documentation:
https://docs.sigstore.dev/cosign/system_config/installation/
keyless@projectsigstore.iam.gserviceaccount.com,
https://accounts.google.com. No trust bypass. This uses an existing
verifier, not an independent bootstrap of its trust.

## Python

The published v0.5.29-hw requirements.txt was resolved against PyPI
for host Python 3.13.5 AMD64, wheel-only. Eight wheels (7397883 bytes)
matched non-yanked PyPI release metadata, exact size and SHA256.
The canonical lock file QA_029_CT116_PYTHON313_AMD64_LOCK.txt has
SHA256 8c277589ec4de3e92cb06a5a8d2bbade7a973d124c730fd70f882dd5d0dcff22.
A fresh temporary venv installed those wheels using --no-index,
--require-hashes and --only-binary=:all:. pip check, imports and
Pillow PNG create/verify succeeded. PyPI hash matching is integrity
evidence, not a cryptographic publisher signature or security audit.
This is a host QA candidate lock, not the exact dependencies inside
the released image or an authorized guest installation. Further
compatibility/security review is required before provisioning.
All temporary payloads were discarded.

## Remaining gates

Actual CT116 package baseline, pinned dependency bundle admission,
isolated egress design and guest install/daemon checks remain open.
