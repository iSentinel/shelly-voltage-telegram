# VM118 verified installer ISO attachment plan V1

Scope: ONE_SVT_VM118_OFFLINE_ISO_ATTACHMENT_ONLY.
Proposal only; requires a new explicit owner approval and exact
successful CI for the plan revision. No boot or OS installation.

Require VM118 stopped and exact qm config SHA256
6ff9f8bf9087f5b538ccb1f0cc4e754754fefc412c57dbf0cc17e0d46f555aaf,
one owned 32 GiB raw disk local-lvm:vm-118-disk-0, no NIC,
CD/DVD, passthrough, extra disks or shared folders.
Require CT116 stopped and configuration hash unchanged, healthy
unchanged production. Recheck existing local ISO
local:iso/debian-13.8.0-amd64-netinst.iso, size 794820608 bytes,
SHA256 3770c7a54890f7574a68a8b402e553806a81d6bccfb379554caad3a9a857931e,
against previously verified publisher-signed checksum evidence
in QA_029_VM118_ISO_PROVENANCE_20261207.md.
Abort on any mismatch. No new media or download authorized.

One qm set 118 --ide2 local:iso/debian-13.8.0-amd64-netinst.iso,media=cdrom
operation only. Preserve boot order scsi0. Verify the only config
difference is ide2 pointing to that exact read-only CD-ROM
(with provider-added size metadata permitted); verify ISO hash,
single original disk, stopped state, no NIC, unchanged CT116
and production. Record new config digest. No startup, boot order
change, installer execution, package installation or guest command.
No retry or automatic rollback on partial failure; record residue.
Remove only owned temporary files. Later boot/install requires a
separate approved plan including offline installer choices.
