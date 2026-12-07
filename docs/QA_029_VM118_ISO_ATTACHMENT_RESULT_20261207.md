# VM118 ISO attachment attempt result

2026-12-07. One explicit owner-approved attempt consumed.
Scope: ONE_SVT_VM118_OFFLINE_ISO_ATTACHMENT_ONLY.
Approved plan SHA256:
9cfb57de0a64b3b0a0c4d4787e8655ad00140036591c99b29d99d87bb02116a1.
CI 47729995355 passed 4/4 on 15586455b28c10f1e8c0bb3f75759aba412a002a.

Gateway job job_01M973BAD700N3MEA11B0WE96M passed admission.
One qm set 118 --ide2 local:iso/debian-13.8.0-amd64-netinst.iso,media=cdrom
returned zero. Proxmox automatically appended ide2 to the boot order
(scsi0;ide2) although no boot option was passed. The strict
configuration comparison rejected this additional change.
Result: FAIL_POSTCONDITION, not an accepted attachment.

Read-only follow-up job job_01M973CM4Y00MX4DFPHVFCBB07 confirmed:
VM118 stopped; ide2 exact ISO, media=cdrom,size=758M;
boot order scsi0;ide2; onboot 0; no NIC or pending changes;
one original raw 32 GiB disk. ISO SHA256 unchanged.
Current qm config SHA256:
1024fec65f62cd13289d77a18da9a1b86f1614aa6e3727b2e8221df7c05c9e91.
Previous digest:
6ff9f8bf9087f5b538ccb1f0cc4e754754fefc412c57dbf0cc17e0d46f555aaf.

No VM boot, guest commands, network attachment, retries or rollback.
CT116 stopped and exact config unchanged; production healthy, same
image, zero container restarts. Temporary working files removed.

The provider's automatic boot-order change violates the explicit
preservation requirement. Do not mark the plan PASS or reuse its
approval. Keep VM118 stopped. A separate exact reconciliation plan
must restore the original boot order while retaining the verified
CD-ROM, or the owner must choose another disposition.
