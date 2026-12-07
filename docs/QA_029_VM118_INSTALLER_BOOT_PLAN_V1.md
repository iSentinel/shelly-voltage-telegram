# VM118 first installer boot plan V1

Scope: ONE_SVT_VM118_OFFLINE_INSTALLER_BOOT_ONLY.
Proposal only. Requires new explicit owner approval of this exact
plan hash and successful CI for its revision.

Require VM118 stopped, no pending changes, exact configuration SHA256
8657f8d1145c97ad23d5a3a69a7eb13b69b8d0a5fd503190d68d2c22b2818130,
one original 32 GiB disk, no NIC, exact ide2 CD-ROM.
Recheck installer size 794820608 and SHA256
3770c7a54890f7574a68a8b402e553806a81d6bccfb379554caad3a9a857931e.
Require at least 8 GiB host available RAM, KVM available,
unchanged healthy production and stopped unchanged CT116.

One qm set 118 --boot 'order=ide2;scsi0' operation, verify only
boot order changed, no pending changes and still stopped.
Then one qm start 118. Verify running state and QEMU process
associated with VM118. No installer keyboard input, disk
partitioning, OS installation, network or guest credentials.
The owner must observe the actual Debian installer menu via
Proxmox console before any install is approved. Running state alone
does not prove the installer booted successfully.

Leave the VM running for owner console inspection if the exact
preconditions and start succeed. If unexpected state or a failed
command occurs, do not retry, force-stop or automatically roll back;
record the actual residual state and request review.
Do not alter production, CT116, other VMs, firewall or storage
configuration. Remove only owned scratch files.
