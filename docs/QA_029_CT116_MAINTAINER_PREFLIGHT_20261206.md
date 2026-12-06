# CT116 offline maintainer-script preflight

Observed 2026-12-06. Plan V1 CI 47677668736 passed all four jobs.
Plan SHA256 unchanged:
06f4cbfb897dd2fdf44f32f1c8d3f017334ed2b1ea68a1df260a908592666d67.

Job job_01M9672R6000JEWJGMXPYQKGYE reacquired all 31 exact Debian
payloads (90,572,688 bytes) from signed stable/security/updates indexes
using private APT state. Every package name, version, architecture,
byte count and SHA256 matched manifest V2. Extracted control archives
only: 44 maintainer-script/config/trigger files in 23 packages.
No maintainer script ran and host dpkg status hash was unchanged.
All payloads and temporary control archives were deleted.

## Observed install-side effects

- containerd postinst calls deb-systemd-helper unmask/enable,
  systemctl daemon-reload, deb-systemd-invoke start or restart.
- docker.io postinst creates the docker group, uses invoke-rc.d
  without force, deb-systemd-helper unmask/enable,
  systemctl daemon-reload and deb-systemd-invoke start for
  docker.service and docker.socket.
- iptables uses update-alternatives; CA certificates update trust
  files and triggers; shared libraries trigger ldconfig.
- Python package maintainer scripts are present; the initial
  command-pattern inventory is not a complete control-flow review.

Job job_01M9674WFS00Z4EH2YNAW6JFXR extracted the actual helper
sources from the hash-verified template. SHA256:
- deb-systemd-helper: a895d5f077651960b6ca4ed9c53f8b36eae422ae170f61c972d0c6579e9f8732
- deb-systemd-invoke: 92eadae89f4df4cd6088f6316f5390b685faf8d0e312a4e5af3a507caaf81bdb
- invoke-rc.d: 1d389fa6f6297e77b2ba1d2df4a6ec60f4d4d37815b727889f38ba602e713f77

The template helper unmask_service preserves an administrator
/dev/null mask when its own masked-state file is absent. It can
remove a mask when that state file exists. deb-systemd-invoke exits
without performing the requested systemctl operation on policy
return 101. invoke-rc.d honors 101 unless forced. These are static
observations, not proof of an actual installation transaction.

## Admission implications

Under the existing V1 abort-on-uncertainty requirement, confirm
actual helper identity and absence of stale helper-owned mask state
for all three target units, as well as pre-existing policy or unit
configuration, before any approved installation. Verify both policy
and administrator masks before and after the transaction. Do not
remove pre-existing state or assume masks prevent every possible
maintainer-script action. Complete review of the reacquired control
archives and exact local-path solver transaction remains mandatory.
No guest boot, package installation, service start or configuration
change occurred. V1 approval and residual-risk acceptance remain
outstanding; the plan itself is unchanged. No online use is admitted.
