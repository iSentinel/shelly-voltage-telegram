# CT116 Offline Boot Plan V1

Scope: ONE_CT116_OFFLINE_BOOT_SMOKE_ONLY.
Proposal only; not authorized or executed by this document.

Preconditions: verify V2 result, exact guest ID/name, unprivileged
AMD64, 2 cores, 2048 MiB RAM, 256 MiB swap, rootfs
local-lvm:vm-116-disk-0,size=16G, nesting=1,keyctl=1,
onboot=0 and stopped status. No network interfaces, extra mounts,
host devices or hooks. Verify volume identity and capacity,
host available RAM at least 4 GiB, and production health.

After explicit approval, start CT116 once without networking.
Use pct exec for bounded read-only guest observations: Debian
release, architecture, systemd state and failed units, root filesystem
capacity, memory, network interface names and absence of non-loopback
network routes. Confirm production application and data paths absent,
Docker/Cosign presence or absence, and no inherited application
configuration. Do not print secrets, SSH keys or machine identity.
Normal boot writes to the new disposable guest are expected.

Return the guest to stopped state with a normal pct shutdown
after the smoke observations, then verify stopped status, unchanged
guest configuration and production health. On any failed start,
unexpected network, timeout or incomplete shutdown, stop the test,
report the exact state; do not retry, force-stop, repair or delete
without separate approval.

No NIC attachment, DNS/firewall changes, package installation,
credential provisioning, production data, live Telegram request,
cutover or rollback. Network and software admission remain separate.
