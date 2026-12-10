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
