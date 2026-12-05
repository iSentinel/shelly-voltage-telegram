# CT116 Offline Boot Plan V2

Scope: ONE_CT116_OFFLINE_BOOT_SMOKE_RETRY_ONLY.
Proposal; not executed. V1 approval was consumed.
V1 hash: af4459e506f343c8f0317bb44f187f8401d4bf9cce4ea07fed9b57a38ce16550.
V1 job: job_01M935MYBP005PW81G6YTQGF0B.
V1 boot succeeded: Debian 13 AMD64, systemd running, zero failed
units, 15 GiB root free, 2031 MiB available RAM. The test mistakenly
treated the regular sysfs bonding_masters control file as an interface.
It stopped before route and application-absence checks. Normal shutdown
succeeded. Configuration SHA256 remains
8ecefd49ecc3c463b37650679cb0fabe505b2a18b78b87111cb77d8217ee84b3.
Production unchanged. No second boot performed.

Repeat all V1 admission checks, including the exact guest configuration
and stopped state. Start CT116 once. Retain V1 bounded OS, systemd,
memory, disk, application absence, Docker/Cosign inventory and normal
shutdown checks. Replace the sysfs listing assertion with read-only
captures of ip -j link show, ip -j -4 route show table all and
ip -j -6 route show table all. Require successful capture of all three.
Evaluate on the host with scripts/qa-offline-network-inventory.py,
SHA256 998365a716b6bd38f772ceeb0673b89ed0ee9a6453bc7466acfbcb3d2c152447, against those three JSON files in a private temporary
directory. It requires an actual single loopback link, and permits
only loopback destinations without gateways in either address family.
The checker passed unit tests and real read-only CT114 captures.
Do not treat this as an executed CT116 network check.

On failed start, inspection or shutdown report the actual state.
Use normal shutdown after successful start; no force stop or retry.
No NICs, changes to network configuration, package installs, secrets,
production data or cutover. Verify final stopped status and exact
configuration, unchanged production, and clean private scratch files.
