# VM118 Debian installer provenance and media inventory

2026-12-07. Creation plan CI 47727522896 passed 4/4 jobs.
The VM creation plan is unchanged and has not been authorized.

Gateway job job_01M971NGP000Z07WX4ABJX9W8G found the local
Debian 13.8.0 AMD64 netinst ISO, 794820608 bytes. ISO9660 El Torito
metadata identifies a bootable x86 image. Its SHA256 matches the
checksum downloaded from:
https://cdimage.debian.org/debian-cd/current/amd64/iso-cd/

The first signature check with the installed Debian archive keyring
could not verify the signature because the separate CD signing key
was absent. No system keyring was changed.

Gateway job job_01M971PRJC00ZXEA1EGFMY8QAC fetched the CD key from
the Debian keyserver over HTTPS, checked its full fingerprint
against https://www.debian.org/CD/verify and verified the detached
signature using an isolated temporary keyring. VALIDSIG:
DF9B9C49EAA9298432589D76DA87E80D6294BE9B (2026-11-21).
No invalid, expired or revoked signature markers were observed.

- ISO SHA256: 3770c7a54890f7574a68a8b402e553806a81d6bccfb379554caad3a9a857931e
- SHA256SUMS SHA256: d83c76727f9ff6ed6a021ff3c428166093acc5489181f06969ecb3d113b2f8f8
- Signature SHA256: 8e616f33d1182ebbae3533f2a59e7dca2b0afc7345fbeb1f2a3283e9b7e1c754
- Temporary CD keyring SHA256: b170997fa60b664a5fa0b8f69fde618c8f3fd1209a7bb50739f59666be4b1f22

Publisher signature and exact local image hash PASS. This establishes
the provenance against the Debian-published CD key fingerprint,
not an independent personal web-of-trust audit.

Read-only ISO inventory: 531 .deb paths, 461 indexed binary package
records. Media contains linux-image-amd64 6.12.117-1,
systemd 257.13-1~deb13u1, apt 3.0.4, python3 3.13.5-1,
python3.13 3.13.5-2+deb13u5 and ca-certificates 20250419+deb13u1.
Docker.io, docker-cli, containerd, runc, python3-venv and curl
are absent from the inspected binary index. The media inventory
is not a dependency closure or a successful offline installation.
The Debian installer base boot and installation remain separate
owner-approved stages. Re-resolve dependencies against actual
VM package status; do not reuse CT116's pinned baseline.

No VM creation, boot, media attachment or package installation
occurred. Temporary downloads and keyrings were discarded.
