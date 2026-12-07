# VM118 first installer boot result

2026-12-07. One explicit owner-approved attempt consumed.
Scope: ONE_SVT_VM118_OFFLINE_INSTALLER_BOOT_ONLY.
Plan SHA256:
4d6dc8678da54d810ef20d1d6e7fbdeb5ce6478085166c1d6622d04163dc1bca.
CI 47734132911 passed 4/4 on 19c6122f5433e5a1d7c6ef0192b1f9705cfef54a.
Gateway job job_01M977PZBN009H0Q4KYD2NJ9N6 succeeded.

One qm set changed only boot order to ide2;scsi0. One qm start
returned zero. VM118 running; QEMU process PID 3008742 at observation
was verified against VMID 118. No pending configuration changes.
Configuration SHA256 before and after start:
799f6ec7d36bbf695c0310b392ba58dcc21be7dc95dd92f0b807d8e1ab1ff4bf.
Verified Debian ISO retained; original single 32 GiB disk retained.
No NIC or guest agent. No installer input sent.
No second start, shutdown, package installation or guest commands.

VM_START=PASS; INSTALLER_MENU_VISUAL_CONFIRMATION=OWNER_PENDING.
Running QEMU does not establish successful installer boot.
The VM is intentionally left running for owner console inspection.
Production healthy, same image, zero container restarts.
CT116 stopped with unchanged configuration digest.

Next gate: owner opens Proxmox VM118 Console and confirms the
Debian installer menu without selecting Install. A screenshot
without credentials may be supplied for verification.
A separate installation plan and approval are required.
