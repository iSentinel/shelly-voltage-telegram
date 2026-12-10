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
