# Independent-kernel QA VM118 base creation plan V1

Scope: ONE_SVT_VM118_OFFLINE_BASE_CREATION_ONLY.
Proposal only. CT116 provisioning stays NO-GO. Prefer a dedicated
QEMU guest with its own kernel over weakening LXC confinement.
This is a separate QA route, not a production migration or a
substitute for full-stack signed cutover admission.

## Read-only feasibility (2026-12-07)

Gateway jobs job_01M970VQMT00K5A1RQZA6J9TAK and
job_01M970WREY006C21P1XENZHJZ6: CT116 stopped, production healthy,
next available ID 118, KVM device present, 22073692 KiB available
host memory, local-lvm available 1101128737 KiB, thin pool
data/metadata utilization 38.59/1.58 percent. No VM created.
Local Debian 13.8.0 AMD64 netinst ISO size 794820608 bytes,
SHA256 3770c7a54890f7574a68a8b402e553806a81d6bccfb379554caad3a9a857931e.
Local hash is identification only, not publisher authenticity.

## Exact proposed creation

Require owner approval of this plan hash and exact successful CI,
VMID 118 unused across cluster VM/CT inventory and all storage,
at least 8 GiB host available RAM, 64 GiB local-lvm free,
thin pool data and metadata below 80 percent, KVM available,
healthy unchanged production and stopped unchanged CT116.
Create a single stopped VM named shelly-cutover-kernel-qa,
2 vCPU, 4096 MiB fixed memory, SeaBIOS, standard VGA,
32 GiB local-lvm SCSI disk with virtio-scsi-single, no NIC,
no CD/DVD, no extra devices, no passthrough, no shared folders,
no agent, no startup automation. Boot order scsi0.
No start, media attachment, download, OS installation or guest
command. Verify resulting configuration, one owned disk of exactly
32 GiB, stopped state and unchanged production/CT116.
No retry or automatic destruction on partial failure; record
exact residue for review. Remove only owned temporary files.

## Subsequent gates (not authorized here)

Authenticate installer using publisher-signed checksums before
separate read-only ISO attachment/boot/install approval. Offline
netinst capability must be checked; no network access assumed.
Capture the actual clean VM package baseline and resolve a new
exact authenticated dependency payload against it. Do not reuse
CT116's manifest or upgrade assumptions without requalification.
Retain service startup controls and full script/trigger review.
Then qualify offline install, runtime, signed image/source pair,
synthetic database and recovery, isolated network if needed.
No production credentials, production database, live Telegram
or Shelly access. Independent kernel reduces shared-kernel risk;
does not by itself establish secure runtime or cutover acceptance.
