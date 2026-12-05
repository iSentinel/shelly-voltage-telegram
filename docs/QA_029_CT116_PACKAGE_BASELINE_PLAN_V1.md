# CT116 Package Baseline Capture Plan V1

Scope: ONE_CT116_OFFLINE_PACKAGE_BASELINE_CAPTURE_ONLY.
Proposal, not executed. No install or network changes.

Require CT116 stopped, exact configuration SHA256
8ecefd49ecc3c463b37650679cb0fabe505b2a18b78b87111cb77d8217ee84b3,
approved offline boot result, unchanged volume, adequate host RAM,
healthy production and no NIC, mounts, devices or hooks.

One offline start, bounded read-only observations via pct exec:
OS and architecture, systemd state, actual iproute2 link and all-table
IPv4/IPv6 route inventories checked with the previously qualified
offline-network checker (SHA256
998365a716b6bd38f772ceeb0673b89ed0ee9a6453bc7466acfbcb3d2c152447),
dpkg audit, package status SHA256, and actual dpkg/status content
captured to a private host temporary file for comparison with the
verified local template. Do not publish raw guest status or other
guest files. Report only package name/version/architecture differences
and digest. No package update, installation, credential, mount or
network modification. No production data. Normal shutdown after
successful start even on inspection failure; no force stop or retry.
Verify stopped status, exact config, unchanged production, and scratch
cleanup. A different package baseline requires fresh APT resolution
before any install plan. Installation requires separate approval.
