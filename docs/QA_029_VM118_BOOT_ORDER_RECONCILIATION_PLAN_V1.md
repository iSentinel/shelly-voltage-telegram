# VM118 boot order reconciliation plan V1

Scope: ONE_SVT_VM118_BOOT_ORDER_RECONCILIATION_ONLY.
Proposal only; requires separate explicit owner approval of this
exact plan hash and successful CI for this revision.

The previous authorized ISO attachment returned zero but failed
its postcondition when Proxmox automatically appended ide2 to
boot order. The previous approval is consumed. Do not retry.

Require VM118 stopped, exact current qm config SHA256
1024fec65f62cd13289d77a18da9a1b86f1614aa6e3727b2e8221df7c05c9e91,
no pending config changes, no NIC, exact original single raw
32 GiB disk local-lvm:vm-118-disk-0, boot order scsi0;ide2,
ide2 local:iso/debian-13.8.0-amd64-netinst.iso,media=cdrom,size=758M.
Verify ISO size 794820608 and SHA256
3770c7a54890f7574a68a8b402e553806a81d6bccfb379554caad3a9a857931e.
Require CT116 stopped with exact original config and healthy
unchanged production.

One qm set 118 --boot order=scsi0 operation only, to restore the
original boot order. Verify that boot is the only configuration
difference from the admitted current configuration; verify exact
CD-ROM, disk, unchanged ISO, no NIC, no pending config, stopped
state, unchanged CT116 and production. Record resulting digest.
No boot, CD-ROM reattachment, package installation, guest command,
network change, retry or automatic rollback. On unexpected result,
record residue and stop. Remove only owned scratch files.
