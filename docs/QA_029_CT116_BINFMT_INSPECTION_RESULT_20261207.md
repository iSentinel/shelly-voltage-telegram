# CT116 passive binfmt inspection result

2026-12-07, one owner-approved attempt consumed.
Scope: ONE_CT116_OFFLINE_BINFMT_INSPECTION_ONLY.
Plan SHA256:
63fe158a05017610cb9e65e4e7f783cadbf67fab7de1f97a471a3e2ab0f1c28b.
CI 47704386399 completed 4/4 successfully on
01d6e8db28e1c4fcbe73eb5ce4d103bb05e4b5a8.
Trigger review CI 47704210913 passed 4/4.
Gateway job job_01M970EM1000VGW9BPVDES5STH succeeded (rc=0).

## Observations

One start and one normal shutdown succeeded. Debian 13 AMD64, exact
dpkg status SHA256 matched the admitted baseline, empty dpkg audit,
qualified loopback-only link and route checker PASS.
Guest PID1 user namespace differed from host; UID/GID mappings
0 -> 100000 for 65536 IDs. Guest mount namespace distinct.
Guest /proc/sys and /sys were read-only mount views; /proc/sys/net
was a separate read-write proc view. Guest PID1 mountinfo showed
no binfmt_misc or binfmt automount. All three binfmt units loaded,
inactive/dead with ConditionResult=no; service and automount static,
mount disabled. No drop-ins reported. Effective service requires a
binfmt mount point; automount requires writable /proc/sys.
Actual helper hashes matched earlier inspected template files,
including systemd.postinst. The 21 registered file-trigger rules
remain present, including /usr/lib/binfmt.d; Unincorp empty.

Host mount and unit metadata matched before and after, host mount
topology observed during guest uptime also matched. Host registration
directory was intentionally not traversed because an underlying
automount exists. Registration inventory UNKNOWN: no claim that
individual registrations were compared. No write probes, package
installation, explicit binfmt calls, masks or network changes.
Ordinary boot/shutdown state changes are not excluded.

## Disposition

PASS_PASSIVE_INSPECTION_ONLY. Approval consumed.
Observed topology and unit state are consistent with the binfmt
service condition not being met in this boot, but neither passive
observations nor namespace identity prove future trigger behavior
or shared-kernel isolation. No trigger was executed. Under the
approved plan, remaining uncertainty is NO-GO for provisioning.
Do not execute the original installation plan on this basis.
Evaluate a documented confinement/trigger argument without
changing the host, or propose a separately approved disposable
VM with an independent guest kernel if LXC isolation cannot be
established. No VM creation or guest restart authorized here.

CT116 stopped, configuration SHA256 unchanged. Production running,
healthy, zero container restarts, same image as before.
Temporary files removed.
