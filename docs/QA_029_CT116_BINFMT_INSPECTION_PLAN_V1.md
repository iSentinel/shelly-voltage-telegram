# CT116 Binfmt Inspection Plan V1

Scope: ONE_CT116_OFFLINE_BINFMT_INSPECTION_ONLY.
Proposal only; one explicit owner-approved guest boot, read-only
inspection commands and normal shutdown. No installation or
residual-risk acceptance for package installation is implied.

## Admission

Require successful CI for this exact plan revision, the exact
plan hash, CT116 stopped, configuration SHA256
8ecefd49ecc3c463b37650679cb0fabe505b2a18b78b87111cb77d8217ee84b3,
16 GiB local-lvm rootdir, no NIC or additional mounts, at least
4 GiB host available memory, and unchanged healthy production.
Record host binfmt mount topology and read-only registration
inventory if available, without mounting or accessing registration
write controls. If safe observation is not possible, mark unknown.

## Inspection

Start CT116 once. Confirm the exact Debian package status hash
bdfebab85e14a0d2c545496a90014d02defb769356572f83ab429c7e907a90c2,
empty dpkg audit, and loopback-only link and route inventory using
the qualified offline checker. Read mountinfo, user namespace
identity/mapping, effective binfmt service, mount and automount
unit state, conditions, fragment paths, drop-ins, relevant helper
identity and existing trigger state. Compare guest mount topology
with the host. Do not access an automount path in a way that
triggers mounting. Use passive metadata only; do not probe
writability by writing, invoke binfmt, restart or mask units,
install packages, change networking or execute maintainer scripts.

Record whether the existing admission evidence establishes the
required isolation. Unknown or ambiguous isolation is NO-GO for
provisioning. Do not infer isolation solely from a distinct user
namespace, a unit condition, or missing registration entries.
Normal shutdown once after successful boot, compare configuration,
host read-only inventory and production state. If an inspection
fails, record the partial result and perform normal shutdown;
no forced stop or retry. Ordinary guest boot/shutdown state writes
are expected, not a byte-identical filesystem guarantee.

No production changes, host configuration changes, package
installation, device attachment, network admission or release.
