# Adaptive status handoff and release compatibility

## Evidence at a01b843 (2026-12-10)

- Exact push CI 48593676227: resolve and Python 3.11/3.12/3.13
  all successful. PR CI 48593776359 also completed successfully.
- Full local isolated regression: 2732 tests, exit 0, with required
  Inter/Noto font fixtures. No Telegram network access.
- Rebuilt unsigned source archives from exact v0.5.27-hw
  (33e30c2), v0.5.30-hw (8bb2543), and candidate a01b843.
  Candidate archive reproduced byte-for-byte:
  SHA256 05b40a2f2742b48c7c0b1babf342a15e3876f1bfc2dcebf8a9fca934c7d86263.
  The signed-source verifier's archive structure/privacy/version
  checks pass. This does not verify a signature or published image.
- The actual archived monitor-input guard finds 28 files in each
  archive. Only app.py differs from either published version.
  Strict manual signed rollback therefore remains blocked.
- Two synthetic database sequences (old -> candidate -> old ->
  candidate), each with four separate source processes and a writer
  lease, preserved schema 3, all three phases, outage closure, nine
  retained measurements, the exact PHOTO identity and pending keys.
  Eight stage checks pass, including failed status-edit baseline
  preservation. No live database or Telegram request was used.
  This does not establish signed Docker rollback compatibility.

## Incident mirror ownership

Read-only live observations found the original 0.5.27-hw runtime
healthy, all phases online, no open outage, SQLite quick_check OK.
However, the temporary mirror target differs from the persisted
status ID, graphic publication and recovery rotation remain pending,
and both known temporary editor timers are active. These observations
do not prove recipient-visible delivery or authorize reconciliation.

The separate incident-mirror timer and service must both be inactive
before the signed forward/rollback path or photo reconciliation.
The code now checks them without automatically stopping or disabling
them, including checks before freeze and candidate start. The existing
photo-refresh controls, writer fence, and strict rollback rules remain
unchanged. These are point-in-time checks, not a systemd interlock;
operator quiescence must persist for the full transaction.

## Remaining admission

1. Finish full regression and exact-head CI for the guard changes.
2. Obtain exact source/version/tag owner review; do not reuse v0.5.30-hw.
3. Resolve the current status identity and pending intent under a
   reviewed, explicitly authorized single-writer procedure. Never
   overwrite a mismatch or infer confirmation from a timer.
4. Verify the signed source/OCI pair and approved rollback policy.
   The cross-version SQLite observation does not waive the existing
   monitor-input match requirement.
5. Fresh backups, isolated supervised update/recovery acceptance,
   and separately authorized coordinated production activation.

## Independent editor identity audit

The status identity audit accepts the observed independent mirror target:

```bash
python3 scripts/telegram-status-identity-audit.py \
  --db /path/to/status.sqlite3 --mirror-target 123 --jsonl
```

The optional argument is a bounded, positive decimal message ID. The
audit compares it with the canonical channel status ID in the same
read-only SQLite snapshot, retains the pending count, and refuses a
mismatch. A matching ID is not evidence of recipient-visible delivery,
the absence of an outstanding send, or permission to perform a handoff.

Read-only field evidence on 2026-12-10 found two distinct, accessible
public PHOTO posts. Local incident-mirror creation and edit receipts
refer to the newer post; the stored identity and graphic pending intent
refer to the older post. Both temporary editor timers were active.
The updated audit returned exit 1, mirror_target_mismatch, pending_count
2, SQLite integrity OK, and handoff_authorized=false. The journal also
showed edit activity for both identities and a Telegram 429 marker.

### Required handoff review

- Retain the newer, recipient-visible monitoring post as the proposed
  canonical target; do not assume authorization from this proposal.
- Bind the exact old and proposed new identities to the same channel,
  prove the remote media and review outstanding publication uncertainty.
  Two accessible posts alone cannot settle an ambiguous send.
- Obtain a separate owner-reviewed transaction for quiescing all
  editors, fresh SQLite rescue, and exact guarded identity reconciliation.
  The existing reconciler deliberately refuses a different stored ID.
- Preserve measurement and outage history and unrelated metadata.
  Recheck the exact current identity and pending keys under the
  writer fence immediately before any future repair.
- Verify one authorized editor, acknowledged delivery to the proposed
  target and no duplicates. Any retirement or deletion of an older
  post must be separately authorized. Never replay a pending send
  just to resolve an uncertain outcome.

No rebinding, marker deletion, message deletion, posting, timer stop
or deployment was performed by this audit.

## State-bound handoff transaction (source-only)

The existing same-photo recovery path remains unchanged. The new
read-only handoff planning mode takes the old ID, proposed newer ID,
confirmed channel, all configured phases and a SHA256 digest of a
separately reviewed evidence packet:

```bash
python3 scripts/reconcile-status-photo.py --inspect \
  --db /path/to/status.sqlite3 --confirmed-photo 1222 \
  --proposed-photo 1223 --confirmed-channel=-101 \
  --phases L1 L2 L3 --review-evidence-sha256 "$EVIDENCE_SHA256"
```

The plan requires one consistent SQLite read transaction, the existing
settled-recovery and pending-photo checks, exact channel match, and a
newer positive message ID. Its fingerprint binds both recovery state
and the full intent, including the evidence digest. Output does not
include the channel identifier and explicitly reports
`evidence_authenticity_verified=false` and `handoff_authorized=false`.
A digest binds bytes; it does not authenticate their provenance or
establish that an uncertain remote publication was resolved.

The internal `commit_handoff` function is tested on disposable database
fixtures only. It rejects the configured production database (including
same-file aliases), requires the known writers to be stopped, opens
BEGIN IMMEDIATE with synchronous=FULL, checks the exact plan, creates
and validates a fresh exclusive rescue copy, rechecks the plan and
writer state, replaces the two bound identity keys and retires only the
existing recovery keys. A final writer check precedes commit; exceptions
roll back the entire SQL transaction. It never posts or edits Telegram.

No handoff write operation is exposed through the CLI. Combining the
new planning flags with the existing same-photo --apply mode fails
before touching SQLite. The disposable transaction does not establish
a persistent systemd interlock, authenticate a review packet, authorize
a production repair or waive the existing signed-rollback policy.

Before enabling a production handoff, review the exact evidence,
verify the pending publication disposition, obtain specific owner
authorization, and qualify persistent editor quiescence and the common
updater/writer-fence transaction on a disposable supervised installation.

## Independent periodic cadence concurrency review

The main monitoring loop and Telegram command thread can both enter
the periodic update path. Previously the cadence decision and phase
snapshot preceded the graphic publication lock, allowing two callers to
make decisions against the same acknowledged baseline. The periodic
path now holds the existing reentrant configuration lock from decision
through confirmed delivery and baseline update. Polling already uses
that lock, and graphic publication retains its existing lock order.

A deterministic networkless regression proved the old source allowed
another thread to acquire the configuration lock during an in-flight
delivery. The new source keeps the lock held and two concurrent
periodic refreshes produce one mocked delivery at a fixed monotonic
time. An already-held reentrant lock is also supported. Failed delivery
and graphic/text identity guards remain unchanged.

This serializes the periodic path only, not every independent recovery,
episode, or external editor path. It can extend configuration/poll
lock occupancy during text delivery and pin attempts; hardware timing
and real Telegram latency require subsequent measurement. It does not
enable or qualify a production handoff.

The independent worktree is based on the last CI-accepted checkpoint;
the unfinished persistent editor mask patch is deliberately excluded
and retained separately. No production changes.

## Production checkpoint and periodic delivery observations

Read-only inspection on 2026-12-12 confirmed the installed v0.5.30-hw
source version and the expected immutable image digest. The release
checker now reports success and its installed unit matches the
published credential-based unit. Both temporary editor timers are
inactive; the canonical PHOTO marker matches the current status ID,
and the public embed matches that ID. There are no pending graphic,
text or recovery intents in the observed database snapshot.

The old mirror target file remains present but is not the current
canonical binding. Earlier proposed handoff fingerprints and plans
are obsolete. This observation does not independently establish the
history of the previous cutover or how its pending intents were
resolved. No production changes were made by this inspection.

Meter TCP connection from LXC failed with errno 113; a direct route
exists and the neighbor entry was INCOMPLETE. Three open outages,
stale samples and readiness HTTP 503 block physical qualification,
although the monitor process and Telegram status delivery remain
healthy. Restore meter reachability before hardware acceptance.

The adaptive QA branch now exposes the configured cadence and the
last completed periodic render/upsert attempt in the existing
telegram_status_delivery health section and Prometheus metrics.
An immutable duration/outcome tuple records the observation without
requiring another configuration lock in the observation helper.
Unknown attempt data is null in JSON and NaN in metrics. Failed or
exceptional attempts do not advance the acknowledged baseline.
The elapsed time covers rendering and upsert, excludes subsequent
pinning, and is not a pure network round-trip or a hardware latency
guarantee. Recovery/event publication paths are not measured by this
periodic-attempt observation. No new delivery or retry policy is
introduced.

## Offline periodic mailbox scheduling contract

Polling currently performs recovery and alarm side effects synchronously,
not only periodic publication. Simply moving update_status to another
thread would not eliminate those delays. The periodic path also holds
the configuration lock through rendering and delivery. Reusing that
lock structure in a background worker would still block polling.

The new QA-only scripts/periodic_delivery_model.py models immutable
periodic frames and one pending slot plus one in-flight slot. Pending
periodic frames may be replaced by newer frames. An in-flight frame
cannot be replaced or claimed twice. Only its exact confirmed
completion advances the acknowledged sequence; an unambiguously
rejected result does not advance or replay it. An ambiguous result
quarantines the mailbox, clears queued work and rejects new offers.
There is deliberately no recovery or reset API. Closing discards
pending work but accepts the outstanding result.

The bound is on frame count, not on payload byte size. The model has no
external I/O, runtime worker or durable state. Its sequence numbers
are not Telegram message IDs or authorization tokens. It cannot
classify a Telegram failure as definite versus ambiguous. In particular,
a generic false return or transport timeout must not be mapped to
definite rejection without the existing publication evidence checks.

Virtual-clock acceptance with a synthetic 10-second producer and
30-second successful deliveries over 120 seconds (inclusive endpoints):
13 offers, 4 confirmations, 8 replaced queued frames and 1 outstanding
frame. The sample schedule remains 10 seconds and at most two frames
are outstanding. This does not establish hardware latency.

Integration prerequisites:

- Build an immutable, bounded-size status snapshot under the existing
  configuration lock; identify all graphic render dependencies and
  release the configuration lock before rendering or waiting on I/O.
- Preserve a single serialized owner of all channel mutations, including
  recovery, alarm, pin, cleanup and command-triggered status paths.
- Keep durable event transitions and pending send intents independent
  of periodic coalescing. No event loss or conversion of uncertain
  sends into automatic retries.
- Bind the acknowledged electrical baseline to the exact delivered
  snapshot and verify current configuration and status identity before
  each mutation. Retain existing backoff, minimum edit interval,
  pending publication, writer and shutdown protections.
- Qualify cancellation, process restart, queue saturation, producer
  progress, stale configuration, fault injection and recovery on
  disposable data before exposing a runtime option.

The mailbox is an independently tested building block only. The
production loop is unchanged and no asynchronous delivery option
has been added.

## Deferred sample freshness contract

The existing graphic snapshot can carry a stricter configured freshness
limit than the legacy 60-second renderer ceiling. Encode that limit as
optional per-phase max_age metadata for live values only. Older states
without the field retain the 60-second default. Invalid explicit limits
fail closed; no field can extend the upper bound. V4 and V5 renderers,
the widget caption and HTML widget consume the same limit. Integer
timestamps remain conservative. The wire schema stays at version 1.

Offline tests cover a 20-second limit at ages 20 and 21 seconds,
three independent phases, old states, upper cap and invalid inputs.
This addresses deferred graph/widget freshness only; full status text
and durable event delivery remain distinct integration prerequisites.
No production modification or worker activation.

## Shared clock for private graphic preview

The private administrator PNG preview now renders the image and caption
from the same immutable widget payload and explicit wall-clock value.
Immediately before starting the private upload, rebuild the caption
from that same payload at the current clock. Reject if its projection
changed or the clock moved backwards. This catches an expired voltage
or forecast while rendering. The existing private error path remains;
no public mutation or retry is introduced.

This is not a complete freshness guarantee during network transfer,
a configuration/identity revision check, or a full channel status
snapshot. A matching caption does not prove all chart details are
unchanged. It is a bounded first integration step on the private path.
The full text history and event snapshot contract remains open.

## Consistent bounded SQLite history capture

Storage.status_history_snapshot is a non-integrated read-only capture
primitive. It returns immutable per-phase daily aggregates and the
latest historical reading at or before one explicit capture time.
Only L1 or the canonical L1/L2/L3 tuple is accepted. The latest history
can predate the current day; it is not a live measurement. Future
measurements are excluded. Ties use the measurement row ID.

The helper uses the existing fenced connection for its entire lifetime,
enables query_only and begins one SQLite transaction. The initial
interleaving fixture exposed the exclusive writer fence: a concurrent
normal Storage.add call reports SVT_WRITER_LOCK_BUSY. The final test
verifies this existing guard and that writes resume after capture closes.
No change to fencing or connection ownership. No rendering, network
operation or wait belongs inside the read transaction in future wiring.
The helper is not used by production status rendering yet; full
configuration, events, identity and live-phase capture remain open.

## Combined measured and history inputs

StatusRenderInputs captures an immutable widget payload, phase labels,
language, freshness configuration and bounded SQLite history under
the existing configuration lock. The clock is shared by the history
query and widget serialization. The history transaction is closed
before returning. The structure deliberately excludes credentials,
destination identity, forecast data and event delivery authorization.
Historical values must never be substituted for stale live values.

Four disposable-fixture tests cover later sample/settings changes,
stale history separation, single-phase labels, and lock lifetime.
The initial single-phase fixture used an unsupported meter identifier;
it was corrected to pro_em50. Targeted 11/11 PASS, quality PASS.
The capture primitive is not wired to the runtime. Complete event,
forecast, destination identity and publisher ownership contracts
remain prerequisites for asynchronous delivery.

## Forecast capture with a shared observation clock

The non-integrated measured/history snapshot now obtains local YASNO
forecast data using the explicit capture clock and existing cache
validation. Cache reads and serialization take place after releasing
the configuration lock and closing the history transaction. This
does not establish atomicity between the independent provider cache
and meter history. The existing graphic-path YASNO-only policy is
retained; expired official emergency notices do not restore bars.

Three additional fixture tests verify fixed encoded observations,
expiry at the two-hour boundary, expired emergency behavior and
configuration lock release before reading the forecast. Existing
renderer expiry checks remain in force. The capture is not a send
intent, contains no destination credentials, and has not been
connected to the runtime. Event state, destination binding and
single-publisher ownership remain separate prerequisites.

## Persisted event context within history capture

The non-integrated status history snapshot now includes immutable
copies of the stored last voltage event, voltage episode and stable
recovery timestamp in the same fenced SQLite read transaction.
Each selected metadata value is capped at 65536 bytes. Oversized
values abort capture and the connection closes normally. Missing
values remain distinct from present values. This is raw persisted
context, not a validated event projection, an event journal, a
guarantee of current in-memory state or permission to publish.
Episode parsing, range statistics, recovery visibility and mutation
ownership still require a separate coherent runtime contract.

Two additional disposable database tests verify detached event
metadata and fence release after oversized UTF-8 context rejection.
Targeted 28/28 PASS and quality PASS. No runtime wiring.

## Validated finalized episode range in history snapshot

The previously standalone episode projection now lives in the existing
packaged notification_features module. The temporary scripts copy was
removed rather than introducing a second implementation. The existing
history snapshot captures its immutable result using the same fenced
query-only transaction and capture clock as the phase history and
persisted event metadata. Invalid or incomplete metadata retains its
raw representation but produces no projected episode statistics.

Two integration tests verify phase/range isolation, immutable counts
after subsequent writes and invalid metadata handling. Targeted
23/23 PASS and quality PASS. The live rendering and publisher remain
unchanged. Persisted episode validation is not proof of current event
state or a delivery receipt. The destination context and single-owner
event/runtime contract remain open.

## Observed live/persisted event coherence

The non-integrated StatusRenderInputs now reports whether the observed
in-memory event identity before and after the history read agrees with
the validated persisted event. Missing events agree only when both are
absent. Malformed, future, out-of-scope and invalid numeric stored
identities cannot qualify. Three tests cover matching/missing state,
observed changes during capture and malformed/future events.

The flag is diagnostic only. It does not detect all interleavings
(including ABA), establish consistency after capture, validate an
entire episode or authorize delivery. Existing recovery/event paths
can mutate outside the configuration lock. Do not use this flag as a
publication gate by itself. No live renderer or mutation changes.
Targeted 26/26 PASS; quality PASS.

## Local destination identity observation

The non-integrated history capture includes both local message IDs,
the media identity marker and presence of unresolved text/graphic
intents in the same fenced read transaction. The configured destination
and selected storage key are copied under config_lock. Identity values
are bounded to 256 bytes; pending values are not copied. Malformed
IDs and mismatched markers are classified as unknown. An empty
pending value still indicates presence. Private identifiers are
excluded from dataclass repr and widget serialization; this is not a
general-purpose redaction guarantee (e.g. asdict is not a public API).

Three additional tests cover primary/channel selection, detached
metadata, mismatch, pending presence and rejection of oversized
identity with fence release. Targeted 29/29 PASS, quality PASS.
The capture does not prove remote message existence, authorize
delivery or resolve pending intents. No live renderer or Telegram
mutation change. Single-owner and pre-send revalidation remain open.

## Observed render-context revalidation

Compare two independently captured render inputs without granting
publication permission. Report clock rollback, changed configuration,
destination identity, pending presence, unbound media, inconsistent
or changed persisted events, expiration of the previous caption
projection, and changed current visible caption projection. No
Telegram or SQLite mutation is performed by the comparison.

This is a conservative diagnostic, not a complete renderer comparison:
caption equality does not establish image/history equality. Frequent
new measurements can invalidate a visible caption. Configuration ABA,
post-capture races, maximum publication latency and single-owner
serialization remain open. Four additional tests; targeted 33/33
PASS and quality PASS. No runtime integration.

## Exclusive status operation ownership model

The offline StatusOwner model admits at most one active operation
across periodic, event, recovery, command and cleanup paths. Exact
object identity is required for completion; stale, foreign and
constructed claims cannot settle the active operation. Unknown
outcomes quarantine the model, and close prevents new claims without
discarding an outstanding operation. Five new tests cover concurrent
claimants, exact completion, quarantine, shutdown and invalid input.

Targeted 48/48 PASS and quality PASS. This model provides neither
runtime delivery authority nor a durable operation journal. It is
not a scheduler: callers must not discard event or recovery work
when a claim is unavailable. Durable event ordering, fairness,
pending intent reconciliation, rate limiting and integration with
the periodic mailbox and existing mutation locks remain open.

## Bounded scheduler coordination

The offline StatusScheduler owns its private StatusOwner and
PeriodicMailbox under one coordination lock. Only periodic frames
coalesce. Non-periodic work is FIFO and remains queued until exact
confirmed completion; definite rejection retains the head for a
subsequent caller-driven attempt. Unknown outcomes quarantine all
admission and retain ordered work, dropping queued periodic frames.
Close retains ordered work and permits settlement of an active claim.
No transport, persistent state or actual runtime authority is provided.

Initial bounds: 32 ordered payloads (including an active ordered head)
and 4096 bytes per payload, plus at most two periodic payloads.
Overflow returns false explicitly; caller must retain refused events.
Continuous ordered work can starve periodic frames. Rate limits,
fairness, durable restart recovery, event identity/deduplication and
pre-send revalidation remain open. Seven new tests; targeted 55/55
PASS and quality PASS. No changes to production publication.

## Durable ordered event journal model

The QA-only SQLite fixture schema retains stable caller-supplied
event IDs and immutable payloads. FIFO claims carry a persisted
attempt counter. Exact ID, attempt and payload must match a
claimed row for settlement. Definite rejection returns the row to
queued; unknown outcomes quarantine the head. Reopening a database
with an outstanding claim does not allow another claim. The explicit
fixture restart operation changes claimed to uncertain; no automatic
replay or reconciliation is provided.

The caller owns the explicit serialized write transaction and commit.
A returned claim is not durable before commit and is not remote
delivery evidence. Tests use disposable databases and BEGIN IMMEDIATE
with synchronous FULL. Duplicate IDs with identical payloads are
idempotent; conflicting payloads fail. New records may be retained
behind an uncertain head within the capacity limit, but cannot be
claimed. At most 32 unresolved and 128 total records, including
completed identities, with 4096-byte payloads. The model intentionally
has no tombstone pruning or uncertain-state reset.

Six new tests; targeted 61/61 PASS, quality PASS after SQL line
wrapping. No production schema migration or runtime wiring. Next:
atomic event/detector persistence contract, durable receipt identity,
retention policy and fault-injection qualification before integration.

## Atomic event capture and detector fixture

The independent QA capture model stores an immutable combined
phase/event/detector payload with a stable journal ID and updates
the fixture detector in the same caller-owned write transaction.
A savepoint rolls back admission if the detector update fails.
Identical replay does not rewind the detector; conflicting replay
fails. Capacity refusal leaves the detector unchanged. Input size
is bounded before hexadecimal serialization and the journal retains
its 4096-byte serialized payload bound.

Five tests cover replay, backpressure, detector failure, size bounds,
and abrupt child process exit before and after commit. The latter
uses disposable SQLite files and synchronous FULL. Both tables are
absent of rows before commit and contain the committed pair after
commit; quick_check passes. This is process-exit evidence, not
physical power-loss qualification. Targeted 66/66 PASS, quality PASS.
No production schema change, transport or runtime integration.
Next: claim/settlement crash fixtures, durable receipts and retention.

## Claim and settlement process-exit matrix

Two additional test methods cover sixteen independent disposable
SQLite process-exit cases in DELETE and WAL journal modes, with
synchronous FULL. The child exits abruptly before or after commit
of a claim or settlement (confirmed, definitely rejected, unknown).
The parent checks quick_check, exact persisted head/attempt and the
untouched FIFO successor, then verifies restart quarantine and the
next admissible claim. Committed confirmation advances the queue;
uncommitted settlement leaves the existing claim unresolved.

Targeted 68/68 PASS and quality PASS. No runtime changes, transport,
actual remote receipt or physical power-loss qualification. The
fixture's synthetic accepted flag is not evidence of Telegram
delivery. Next: durable receipt identity, bounded retention and
integration with the existing exact send-intent transaction.
