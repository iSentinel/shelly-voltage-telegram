# CT116 Base Creation Plan V1

Scope: ONE_CT116_OFFLINE_BASE_CREATION_ONLY.
Status: proposal; not executed and not authorized by this document.

## Exact proposed resources

- VMID: 116; hostname: shelly-cutover-qa.
- Unprivileged LXC, AMD64, Debian 13, 2 cores, 2048 MiB memory,
  256 MiB swap, 16 GiB rootfs on local-lvm.
- Template: local:vztmpl/debian-13-standard_13.1-2_amd64.tar.zst.
- Template size: 129710398 bytes.
- Template SHA256:
  ca6dffb91c3239fedc30af2c11389198140de1f1fc3d58082f3d9f4239b92e1b
- Features: nesting=1,keyctl=1, matching the existing unprivileged
  Docker QA guest. No privileged container or host device access.
- No network interface, additional mounts, onboot, start or secrets.

## Before allocation

Repeat VMID/volume absence, storage and memory admission and template
hash immediately before creation. Require at least 32 GiB available
on local-lvm and 4 GiB available host RAM at admission. These are
conservative planning margins, not reservations. Abort on conflicts,
template mismatch or unexpected host/storage pressure. No changes to
CT110, CT111, CT113, CT114, VM115 or existing backups.

The template hash is a local identity check, not an independent
vendor signature. Do not fetch or replace the template implicitly.

## Authorized action after separate owner approval only

Create CT116 once, using the exact resources above, and keep it
stopped. Do not attach a NIC, start it, install software, set passwords
or add keys. Do not include any production data. Record task outcome,
resulting CT configuration and root volume identity. Verify the new
guest is stopped, unprivileged, has no network or additional mount
points, and that existing production remains unchanged.

If creation is partial or fails, report the exact residue. Do not
retry, delete an unexpected volume, or clean up another guest.
Removal of an admitted guest is a separate decision.

## Subsequent stages (not included)

1. Review isolated network and registry/signature-service access,
   DNS, firewall and test-only endpoint design.
2. Boot and provision a fresh test-only Docker/Cosign environment.
3. Qualify exact signed baseline and full-stack interrupted cutover.
4. Resolve changed-monitor recovery/rollback policy without weakening
   signature, receipt or writer-fence checks.

The successful native ARM64 application smoke does not imply full-stack
cutover or production authorization. Production remains NO-GO.
