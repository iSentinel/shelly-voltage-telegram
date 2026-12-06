# CT116 template startup-policy and APT hook preflight

Observed 2026-12-06. Solver evidence CI 47693318734 passed all four
jobs on 7d75cbcf2126b860fd63bd2bb82b5455f925dabf.

Gateway job job_01M96KDN05006G4VV6HFEA775Z inspected the verified
Debian template archive member inventory and helper source. No
target Docker/containerd unit, init script, policy-rc.d or target
helper state file was present in the inspected template paths.
The helper-owned system mask state directory is
/var/lib/systemd/deb-systemd-helper-masked. The actual guest state
must still be checked under the approved V1 plan; a template
inventory is not a live filesystem assertion.

Read-only host admission passed: CT116 stopped, configuration hash
matched, rootdir volume 17179869184 bytes, available host memory
22128468 KiB, available scratch 46049996 KiB.

Gateway job job_01M96KEJNZ00H5VG3GFV4M2H0J inspected the three
template APT configuration fragments:
- 70debconf: dpkg-preconfigure --apt pre-install hook.
- 01autoremove: package classification and autoremove policy.
- 20listchanges: apt-listchanges --apt pre-install hook.

The template contains 16 existing control files for the six
upgraded packages. These include old Python preinst/prerm/postinst
and CA certificate config/postinst/postrm/trigger files.
Upgrade-side execution review must cover old and new control
files, triggers and effective APT hook configuration, not just
new archives. Inventory alone does not qualify their execution.
The actual guest effective configuration must be inspected before
the proposed transaction, including noninteractive behavior.
Any uncertainty remains an abort condition under V1. No hook,
unit, package or guest configuration has been modified.

Plan V1 remains unchanged:
06f4cbfb897dd2fdf44f32f1c8d3f017334ed2b1ea68a1df260a908592666d67.
No installation approval or residual-risk acceptance received.
