# CT116 offline boot result

2026-12-05 15:28 Europe/Kyiv. Offline Boot Plan V2 PASS.
Scope: ONE_CT116_OFFLINE_BOOT_SMOKE_RETRY_ONLY.
Plan SHA256:
a6a3ad50930adc019e94c32c60e4b4799b6aee89a99e614dc7ef79346af24029
Gateway job job_01M93670MG00914VAZJQVMFGHF succeeded.
Plan CI run 47524472127 passed.

The sole authorized start completed. Debian 13 x86_64,
systemd running, zero failed units. Rootfs 571 MiB used, 15 GiB
available; memory 2031 MiB available out of 2048 MiB, swap unused.
The actual iproute2 inventory contained only lo, three IPv4
loopback routes and one IPv6 loopback route. The exact reviewed
checker passed. The five inspected Shelly application/state/unit
paths were absent; Docker and Cosign were not found on PATH.
No wider claim about uninspected filesystem content is made.
No software was installed or network configuration changed.

Normal shutdown succeeded. CT116 is stopped, configuration SHA256
8ecefd49ecc3c463b37650679cb0fabe505b2a18b78b87111cb77d8217ee84b3
unchanged. Production health/image/restart count unchanged.
This completes the approved offline boot scope, not provisioning,
network admission, or atomic cutover.
