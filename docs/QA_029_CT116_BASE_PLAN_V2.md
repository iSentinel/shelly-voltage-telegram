# CT116 Base Creation Plan V2

Scope: ONE_CT116_OFFLINE_BASE_CREATION_RETRY_ONLY.
Status: proposed; not executed. V1 approval was consumed.

V1 SHA256: d035b9fbdceae3fc991859961e10190b25403024977418b2ee2ab6f168f66ff8.
V1 creation job: job_01M931P85T00VWSVMRZCPFKY18 (FAIL).
Read-only residue checks: job_01M931Q9JA00JPAJKGMY5WJ2RK
and job_01M931RA34005HVD3GVTZNBFS8.

V1 allocated a volume and created ext4, then failed to extract the
archive: the inherited umask 077 created root-owned mode 0700
directories under /var/lib/lxc/116. The identical mapped user namespace
could traverse /var/lib/lxc but not /var/lib/lxc/116 or its rootfs.
Proxmox removed the volume. No CT/VM configuration remains.
Only two empty root-owned directories remain, not mounted.
This is an execution-environment error, not a demonstrated template defect.

## Admission and scoped cleanup

All V1 resource and safety constraints apply unchanged. Recheck the
original plan hash and local template SHA256, available VMID 116,
no volume and no guest configuration, sufficient host memory and
storage, and production health before any change.

Verify that /var/lib/lxc/116 and /var/lib/lxc/116/rootfs are real
directories (not symlinks), owned by root:root with mode 0700,
with exactly the observed two entries in the tree, and no mounts
at or below either path. Abort if any discrepancy exists.
Remove only these two empty directories, using rmdir on rootfs
then its parent. No recursive deletion, chmod of host directories,
or changes to other guests. If cleanup fails, stop.

## Single retry

Immediately before the single pct create call set umask 022 in
its process context. Keep private scratch files under a mode 0700
temporary directory; do not loosen their permissions. No host-wide
umask, permission, subuid, storage or networking changes.

Use exactly the V1 resources: VMID 116, shelly-cutover-qa,
unprivileged Debian 13 AMD64 LXC, 2 cores, 2048 MiB RAM,
256 MiB swap, 16 GiB local-lvm rootfs, nesting=1,keyctl=1.
Use the existing 129710398-byte template with SHA256
ca6dffb91c3239fedc30af2c11389198140de1f1fc3d58082f3d9f4239b92e1b.
Do not attach NICs, extra mounts, secrets or keys; keep onboot=0,
start=0. Do not start or install software. Verify stopped status,
exact configuration and volume identity, and unchanged production.

Abort on any new error; report residue without another retry.
Subsequent boot, provisioning and network admission are out of scope.
Production deployment remains NO-GO.
