# VM118 boot order reconciliation result

2026-12-07. One explicit owner-approved attempt consumed.
Scope: ONE_SVT_VM118_BOOT_ORDER_RECONCILIATION_ONLY.
Approved plan SHA256:
acd3362a209f7f23ee933d4b516cbf1fe703537b5c1b17df6b85a6d58482a1f7.
CI 47732242060 passed 4/4 on 8a7b1f1411d303c22de2946f7c1580fa1aa0aa65.
Gateway job job_01M974BEPS00SB11HDG07ZHB7X succeeded.
One qm set 118 --boot order=scsi0 returned zero.
ONLY_BOOT_ORDER_CHANGED=PASS.
EXACT_DISK_ISO_AND_NO_PENDING=PASS.
VM118_BOOT_ORDER_RECONCILIATION=PASS.

VM118 stopped; original boot order scsi0 restored.
ide2 retains the exact verified Debian 13.8 AMD64 netinst CD-ROM.
Original single 32 GiB raw disk unchanged in configuration and volume inventory.
No NIC, pending configuration changes or VM start.
New qm config SHA256:
8657f8d1145c97ad23d5a3a69a7eb13b69b8d0a5fd503190d68d2c22b2818130.
The preceding ISO attachment remains historically FAIL_POSTCONDITION,
but its residual configuration is now reconciled and the intended
combined stopped configuration is verified. No retry of attachment.

Production healthy, same image, zero container restarts.
CT116 stopped, configuration digest unchanged.
No package installation or guest commands.
