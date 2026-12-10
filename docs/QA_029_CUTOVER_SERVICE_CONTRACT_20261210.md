# Retained-supervisor cutover service contract

Status: reviewed design inputs and qualified QA components; not an
executable cutover plan or authority to activate Production.

## Exact release-check configuration

Signed release commit 40b86d98664de3b8b84864d343c1771dfd0e74cd.
Archive SHA256 d8611bbcc4e899fc176e3d565c108df72f1280bbba0d1594718a55acc45e7bdf.
Candidate checker unit SHA256: b83d42dcf756ddafe749b1e28c82a19e41afb9478f358fa0da0423097bf57904.
Proposed derived unit SHA256: 692cee432aa6f3e8bacf9277ad1133fb9698872870cb82ff09395ae311e4bdf5.

The only proposed byte change to the signed checker unit is:
```ini
LoadCredential=deployed.json:/var/lib/shelly-voltage-version/deployed.json
```
The old input path is the symlink-backed old DynamicUser state;
it is not a trusted publication namespace. The new proposed
namespace /var/lib/shelly-voltage-version is absent on CT110.
Create it only during a separately reviewed operator transaction,
root:root 0755, with a canonical root-owned 0644 deployed.json
containing only version and immutable digest. Keep the actual
signed private receipt private. Independently verify the running
image, source markers, private receipt, override and acceptance
before projecting the pair. Compare the previous projection,
serialize writers, sync data and directory, and verify readback.
The existing QA publisher is intentionally not a live publisher.

The derived unit retains DynamicUser, hardening, independent
StateDirectory and version fallback behavior. The checker must
not run during the exchange or before accepted projection.
Verify exact effective unit, exact reported installed version,
successful actual HTTPS check and auto_install=false before
resuming the update-check timer. No legacy apply/recovery command.
Do not reuse the old DynamicUser-owned directory as a root
publication target. Preserve it until separately reviewed cleanup.

## Source directory permissions

Actual CT110 observations, Gateway job
job_01M9F7SFZ5001GXQ0P494CEN98:
- /opt/shelly-voltage root:991 (shelly-yasno), 0750.
- /opt/shelly-voltage/scripts root:991, 0710.
- scripts/yasno-refresh.py and yasno_handoff.py root:root, 0644.
- VERSION and RELEASE_VERSION root:root, 0644.
- Signed archive root and scripts directories are root:root 0755.
- YASNO refresh runs as shelly-yasno with no supplementary groups,
  source WorkingDirectory, ProtectSystem=strict; handoff is root.

The staged source must preserve the reviewed live directory
access contract, not blindly adopt archive directory metadata.
Validate source-tree traversal and required module reads as the
actual auxiliary identities before activation. Do not broaden
private configuration permissions. Exact local configuration
preservation remains unqualified and is an independent HOLD.

## Service lifecycle and ordering

Before any live mutation, independently review and bind the
exact current unit bytes, drop-ins, scheduler baseline, signed
candidate unit bytes, old/new version projection disposition,
container identity and recovery journal to the complete plan.

Hold both shared operator/updater locks. Preserve the already
installed independent startup guard outside the source tree.
Stop scheduling the incident editor, forecast, backup and
release-check timers; allow in-flight work to finish naturally.
Verify no queued jobs, active Docker execs, new service failures
or active handoff/emergency units. Keep legacy Compose retired.

With both exact owned pending markers and the old writer drained,
perform only the reviewed signed-pair transaction. Auxiliary
services remain stopped across source exchange and boot boundary.
If the old pair is restored before candidate-may-have-run, verify
exact old runtime and original service configurations before
restoring the saved active timer set. Do not alter the original
timer enablement. Preserve the prior failed checker evidence.

After candidate-may-have-run, repair forward only. No old database
restore, signed-image rollback or temporary editor restart.
Require native monitor readiness and exact accepted Telegram
delivery, history continuity and accepted signed pair before
marking verified. Publish and verify the new version projection
and checker configuration, then restore previously active forecast
and backup schedules. Run the reviewed checker in read-only mode;
resume its timer only after success. Do not resume the incident
editor: it is absent from the signed release. Keep an explicit
HOLD disposition for any auxiliary failure instead of calling
the overall operation complete. If the publication/checker fails
after candidate boot, keep the accepted writer and repair the
auxiliary configuration forward; never revert the signed pair
on the basis of a checker failure.

The canonical Telegram binding remains 1807. 1819 was a standalone
snapshot and its restoration is unresolved. A native acknowledgement
of 1807 does not prove 1819 delivery. No rebind, new post or intent
reset is included in this contract.

## Actual external checker qualification

Gateway job job_01M9F7QZ5A00DHDVG7ZTD5CJK3 exited zero.
The exact signed 0.5.29 checker ran its original check CLI under
a disposable systemd DynamicUser with a separate StateDirectory,
synthetic VERSION=0.5.29-hw and absent-file fallback markers.
The actual HTTPS GitHub response reported latest 0.5.29-hw,
available=false, auto_install=false. No mocked release response,
no installation, no live version input or service change.
This qualifies real release lookup but not the proposed derived
unit, root-owned live publisher, or full production operator.

Prior projection integration CI 48480242843 and 48480445754
completed successfully. Complete cutover admission is still HOLD.
