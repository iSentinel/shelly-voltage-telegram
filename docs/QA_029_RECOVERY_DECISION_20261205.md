# Changed monitor recovery decision — v0.5.29-hw

Status: production NO-GO. Advisory design, not operator authorization.
The published 0.5.29 source/OCI pair is unchanged. Actual signed archive
comparison rejects both 0.5.27 and 0.5.28 as rollback targets because
app.py differs. The successful isolated SQLite image cycle does not
override this guard.

## Recovery boundary in the released implementation

| Transaction phase | Existing recovery rule | Required QA |
| --- | --- | --- |
| staged | Recovery refuses; no writer switch | Reject recovery before mutation |
| preboot | Restore exact previous pair, retaining live SQLite | Real interruption at source/receipt changes |
| previous-pair-restored | Verify and restart previous owner | Idempotent restart with exact markers |
| candidate-may-have-run | Resume only the installed candidate | Real interruption after gate opening; retain all new rows |
| verified | Normal forward repair needs a separate signed transaction | New exact-pair preflight and approval |
| foreign or inconsistent state | Fail closed; preserve evidence | Negative tests, no marker removal |

The gate is conservative: the journal is advanced to
candidate-may-have-run before opening the candidate startup gate.
Once that state is recorded, absence of observed writes is not proof
that the candidate never ran. Do not reset the phase or clear a
foreign pending marker. Recovery must not install an older database.

The existing source tests already cover source renames, preboot
restoration, postboot recovery, foreign pending markers and public
receipt failure. The isolated WAL/PHOTO fixture covers actual
updater SIGKILL but does not execute the full signed cutover.
The supervised mount audit is advisory only.

## Proposed next qualification

1. Review a disposable full-stack topology with working access to
   GitHub/GHCR/Sigstore, exact signed baseline, synthetic Shelly and
   non-production Telegram fixture, no production mounts or credentials.
   Existing offline LXC114 cannot run the unmodified online verifier
   and docker pull. Do not alter its routing or host services implicitly.
2. Verify original source and OCI signatures, image/config identity,
   current receipt, single writer, expected mounts and clean transaction
   boundary. Record a new test-only dataset with all three phases and
   exact PHOTO identity; retain its latest logical digest.
3. Exercise the released full transaction at preboot, gate-opening
   and candidate-start boundaries with real systemd/containers. Confirm
   journal/receipt/fence binding, old-history prefix, all new measurements,
   Telegram metadata, no duplicate sender, and exactly one owner.
4. Separately qualify a recovery path for an unhealthy candidate after
   possible writes. A newer signed forward repair is a candidate strategy,
   not a currently available recovery guarantee. It must preserve the
   latest database, pass the same acceptance gates and receive separate
   publication/deployment approval. Do not weaken the released rollback
   input-equality rule, retrofit the signed tag or assume a same-image
   restart cures an application defect.
5. Production remains NO-GO until the recovery strategy is reviewed
   and demonstrated in isolation, ARM64 runtime is qualified and a
   separate exact deployment approval exists.

No network change, new release, rollback activation, production write or
Telegram action is implied by this document.
