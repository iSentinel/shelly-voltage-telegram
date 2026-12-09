# QA consolidation decision and production health observation

Owner agreed to reduce the project to CT110 production and one
QA VM (VM118), using GitHub Actions for CI and builds.
Do not create additional VM/CT instances for routine QA.

## Actual inventory and completed reduction

2026-12-09, Gateway jobs job_01M9DM0N1Z000V449Z7T640MDJ,
job_01M9DM2DBE00T9VGSKT235VPD6, job_01M9DM47BT00P360GKMM8P14MA,
job_01M9DM60AW00AREG90H28MPZDQ, job_01M9DM8E9000BH7VVYYRCH0Z0Q.

- CT110: production, unchanged.
- CT111: active supervised QA bot and unique rehearsal evidence;
  preserve until evidence and dependencies are reconciled.
- CT113: idle boot-replay QA, normal shutdown completed.
- CT114: idle Docker QA, no running containers or observed build
  jobs, normal shutdown completed. Retain root disk and the 8 GiB
  QA BuildKit volume; that volume has backup=0.
- CT116: stopped offline QA, preserve until retirement review.
- VM118: running offline installer; no installation or input
  sent by this operation. Owner screenshots show installer
  language selection. Final installation remains pending.

CT113 and CT114 configuration hashes unchanged after shutdown.
The local backup inventory contained no matching guest backups;
no cluster backup jobs were configured. No guest or disk deleted.

## Consolidation path

Finish the existing VM118 installation, not a new lab. Use one
QA guest for integration and Docker runtime checks. Prefer CI
and synthetic fixtures for ordinary unit and firmware testing.
Preserve unique QA evidence and required tools, do not migrate
production secrets or copy all historical scratch directories.
Before retiring CT111/113/114/116, obtain verified recoverable
backups and review external dependencies; explicitly include
CT114's excluded data volume. Do not delete evidence or storage
until the consolidated environment is usable. Avoid repetitive
micro-stages that do not improve release or product readiness.

## Production health

CT110 bot container healthy, running, zero restarts, unchanged
image. HTTP /health 200; /ready 503; ready=false, three unready
phases. Configured meter matches intended address. Meter TCP/80
failed with errno 113 and ICMP had 100 percent packet loss.
Telegram TCP/443 reachable, not a delivery or API authentication
test. No messages sent. Fresh voltage data is not confirmed.
The update-check service failed with exit 200/CHDIR and permission
denied. Working directory exists, root:shelly-yasno mode 0750.
Service uses a separate identity; check effective identity and
least-privilege traversal before proposing any correction.
No production changes made. Do not mark full readiness PASS.
