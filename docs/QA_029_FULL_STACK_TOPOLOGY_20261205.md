# Full-stack QA topology admission — 2026-12-05

Read-only inventory: Gateway jobs job_01M92SCRSW00P83K426E05E1G2
and job_01M92SDPBS00JN7RT15XAAD9Z5. No configuration changes.

| Environment | Free root space | Runtime | Network | Admission |
| --- | --- | --- | --- | --- |
| CT111 | 3.6 GiB | Docker, Cosign, active supervised QA bot | Default route, GHCR DNS | Occupied; preserve existing QA |
| CT113 | 2.1 GiB | No Docker or Cosign found | No default route, no GHCR DNS | Not ready |
| CT114 | 789 MiB | Docker, Cosign; no active containers | No default route, no GHCR DNS | Offline smoke only |

CT114 has an existing 8 GiB QA-only volume with 6.6 GiB free.
No production-like Shelly fixed paths exist in CT113/114; CT111
already has them and must not be reset or reused without review.
No ARM64 user emulator was found on the host PATH; all inspected
containers are AMD64. DNS resolution alone does not establish
registry reachability or signature-service connectivity.

Host local-lvm had approximately 1 TiB free and available RAM was
approximately 21.6 GiB at the inventory instant. These are snapshots,
not a reservation or proof that a new guest can be safely provisioned.

## Recommended next admission

Prefer a separate disposable guest, rather than enabling networking on
CT114 or replacing CT111. Initial planning envelope: 2 vCPU, 2 GiB RAM,
16 GiB disk; verify pressure, storage policy, guest image and exact
network topology before allocation. These are proposed values only.
Use a fresh test-only database and credentials, approved synthetic
Shelly and Telegram endpoints, no production mounts, and access to
the genuine registry and signature verification services. Confirm
the actual released scripts can run in that topology without changing
signature or writer-fence checks. No real user channel traffic.

Separate admission is necessary for guest allocation, network and
installation changes. The current inventory authorizes none of them.
The existing offline smoke and WAL fixture remain useful but cannot
stand in for this topology. The signed rollback incompatibility
remains unresolved and production remains NO-GO.
