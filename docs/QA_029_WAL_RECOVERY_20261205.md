# v0.5.29-hw QA qualification checkpoint

2026-12-05, isolated LXC114. Exact published release commit
40b86d98664de3b8b84864d343c1771dfd0e74cd; signed tag unchanged.
No production cutover authorization.

- Independent signed Source + multiarch OCI verification PASS.
- AMD64 offline application smoke and signed 0.5.28 -> 0.5.29 ->
  0.5.28 database cycle PASS (9 synthetic rows, 3 closed outages).
- 93 update/rollback and 131 cutover source test executions PASS.
- Actual Compose create-only, supervisor start, pending block and
  subsequent start PASS, 3 -> 102 synthetic measurement rows.
- Real isolated WAL/PHOTO rescue, job_01M92F2R3K005RH0F5G627NRYD:
  exact 0.5.29 source read-only, previously verified 0.5.28 Python
  runtime. Four actual updater self-SIGKILL boundaries passed.
  Missing receipt recovery, modified L3/Telegram cleanup rejection,
  forged hash rejection and wrong token rejection passed.
  Pending blocked the supervisor until explicit QA fixture clear.
  Same-image restart retained original rows, PHOTO, pending text
  publication and cleanup intent; row counts 3 -> 6, two per phase.
- The original combined fixture expects Cosign absent. Admission
  stopped before creating resources because Cosign is installed.
  The independently scoped WAL/rescue test excluded synthetic pair
  and missing-Cosign sections. No verifier or security policy changed.

These results do not establish an end-to-end signed atomic source/image
cutover, actual systemd upgrade, ARM64 runtime or production readiness.
A disposable full-stack topology and exact-pair preflight are still
required. No real Telegram requests or production writes.

## Exact signed rollback admission (10:18 checkpoint)

Job job_01M92MN3NV00VC5J4Y69S4PM6N independently downloaded and
verified the original source bundle and OCI pair for all three releases:
0.5.27-hw (33e30c271a4e7e311ca8c01247b6fb82ff39197c),
0.5.28-hw (59588e38b9a7ae59f14ac056451fe3c20f8a69d2),
0.5.29-hw (40b86d98664de3b8b84864d343c1771dfd0e74cd).
All source/OCI signatures and both-platform attestations passed.
The actual v0.5.29-hw archived_monitor_inputs and
validate_rollback_target functions were invoked against a disposable
archive anchor. Both older releases differed only in app.py among
the monitored inputs. Both rollback targets were correctly refused:
"signed monitor sources or build inputs differ".

Old source archive SHA256:
- 0.5.27-hw: d55ea710cc4d619b5ec603707cc757ea95a56d15a7cbe8d43b6821abae73f6bc
- 0.5.28-hw: 5776c9e06bb18d32968b6b4a083904c28b802f75fc327c9b95b5edfd6ff68ba0

Production NO-GO: the previous database cycle is not evidence of
an admitted signed rollback. Keep the monitor-input guard intact.
A separately reviewed, exact-pair recovery design for changed monitor
code and isolated interruption tests are required before promotion.
Do not substitute a manual image change or old database restore.
The offline LXC114 also lacks GHCR DNS/default route and ARM64
execution support. The stock cutover stages with docker pull and
online signature verification; the local archive smoke route is not
equivalent. No network settings, production paths, release tags or
services were modified.

## Supervised forward preflight

The previous mount audit did not model the supervised fence mount.
An explicit QA-only supervisor profile now validates the exact fence
bind and retains all original restrictions. Read-only production
mount metadata and genuine signed 0.5.29 assets passed this advisory
preflight. It does not establish an available repair from 0.5.29,
an admitted rollback, or deployment approval. Production remains NO-GO.

## Native ARM64 published runtime

GitHub Actions run 47508574249 on exact QA workflow commit
d69af44ad7023ac35dbb36bce0647b3edbbf4531 completed successfully.
The native ubuntu-24.04-arm runner verified aarch64, the release
index Cosign signature, image provenance and SBOM, exact ARM64
child membership, loaded config identity and release revision.
The published image ran with network disabled, read-only rootfs,
UID/GID 10001, synthetic tmpfs data and no host application mounts.
SQLite three-phase history, writer exclusion, PNG rendering,
pending-photo refresh with mocked Telegram edits, no new send,
retained identity and SQLite integrity passed. Both identity and
runtime PASS markers were independently checked in the run log.

This is native ARM64 application runtime evidence, not ARM64
systemd cutover, a live Telegram test or production approval.
The earlier rollback admission blocker is unchanged.

## Native ARM64 database compatibility cycle

Run 47515532435 on QA workflow commit
bca440be532bb3b6171fc7b04ee7aedb55cc4597 completed successfully.
Both immutable signed ARM64 OCI images (0.5.28-hw and 0.5.29-hw)
passed signature, provenance, child and config identity checks.
The networkless, read-only-rootfs runtime sequence on one fresh
synthetic database passed with 3 -> 6 -> 9 measurement rows,
three outage records, preserved PHOTO identity and pending marker,
writer exclusion and SQLite integrity. Run logs independently
confirmed the three stage markers and final PASS.

This complements the AMD64 storage fixture. It does not execute the
signed atomic updater or authorize rollback after application code
changes. The exact rollback guard and production NO-GO remain.
