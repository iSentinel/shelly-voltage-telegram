# CT116 Offline Debian Provisioning Plan V1

Scope: ONE_CT116_OFFLINE_DEBIAN_PROVISION_ONLY.
Proposal, not executed. Explicit owner approval must include acceptance
of the residual risks documented below. This is not production admission.

## Verified inputs and exclusions

CT116 stopped, configuration SHA256:
8ecefd49ecc3c463b37650679cb0fabe505b2a18b78b87111cb77d8217ee84b3.
Volume local-lvm:vm-116-disk-0, 16 GiB. No NIC, extra mounts,
devices or hooks. Actual dpkg status SHA256:
bdfebab85e14a0d2c545496a90014d02defb769356572f83ab429c7e907a90c2.
31-package manifest QA_029_CT116_APT_PAYLOAD_MANIFEST_V2.json:
28d933402031002bf0818d1a9b400d01e1bb713607288690ce5b5d31af546184.
Total payload 90572688 bytes, 25 new packages, six upgrades, zero removals.

Use only the manifest Debian packages. No Cosign install, PyPI wheel
install, Pillow override, image pull, Docker daemon operation, application
installation, Telegram/Shelly request or production credential/data.
No new release, tag, firewall, host forwarding, NIC or host package
change. No acceptance of online or production use.

## Residual risk and host staging admission

The selected six Debian source packages have 78 open tracker records
(68 unassigned urgency, ten unimportant). No fixed version is listed
for those open records in trixie. This is not an exhaustive audit.
The isolated rehearsal is proposed to qualify package installation only;
it cannot establish runtime security. Do not execute without explicit
owner acceptance of this residual risk and this exact plan.

Before any guest change, verify plan and manifest hashes, template
identity, CT116 configuration and volume, stopped state, host available
RAM >=4 GiB, host scratch available >=1 GiB and healthy unchanged
production. Reacquire exact 31 packages from authenticated Debian
stable/security/updates indexes in private temporary APT state; match
name, architecture, version, size and SHA256 for every payload.
No unauthenticated packages or fallback version. Inspect all package
control archives and maintainer scripts for unexpected service execution,
network or host-affecting actions; abort on uncertainty. Verify the
complete bundle and exact offline solver transaction before installation.
If manifest or package baseline differs, abort; require revised plan.

## One guest start and one installation transaction

Use one offline pct start, confirm Debian 13 AMD64, healthy systemd,
exact dpkg status hash, empty dpkg audit and loopback-only link and route
inventory using the qualified checker (SHA256
998365a716b6bd38f772ceeb0673b89ed0ee9a6453bc7466acfbcb3d2c152447).
Require at least 2 GiB guest free rootfs and no existing Docker/Containerd
services or unexpected policy-rc.d. Capture actual state. Transfer only
the verified bundle to a new private guest scratch path, reverify all
31 packages, reject extraneous paths or symlinks.

Before installing, create a guest-only temporary policy-rc.d returning
101, only if absent, and persistent guest-only masks for docker.service,
docker.socket and containerd.service. Verify masks and inactive services.
Do not remove any pre-existing policy or unit configuration. Ensure
maintainer script review supports this startup prevention; abort if
direct daemon starts or other uncontrolled actions are possible.

Run one local APT simulation against exact local .deb paths, no downloads,
no recommends, no removals and no additional package changes. Require
the full 31-package name/version/architecture transaction to match.
Then perform one corresponding offline APT installation transaction
using only verified local paths, no download, no recommends, no removals.
No retries, dpkg repair, forced dependencies or broad upgrades.

Check dpkg audit, all 31 exact installed versions/architectures, no
unplanned package changes, daemon/socket inactivity, masks, and unchanged
loopback-only network. Read-only docker CLI and compose version checks
are allowed; do not invoke the daemon or run a container. Leave masks
in place. Remove only the temporary policy file if created by this job
and unchanged, and owned scratch files; do not remove evidence or other
guest files. Normal shutdown and verify exact guest configuration,
stopped state and unchanged production health/image/restart count.
If any install or cleanup step fails, record partial state, attempt normal
shutdown after successful start, no force stop, rollback, repair or retry.
Do not claim runtime acceptance. Guest package changes and persistent
service masks are expected on success; later daemon unmask/start,
Cosign/Python provisioning, networking and application cutover require
separate approvals.
