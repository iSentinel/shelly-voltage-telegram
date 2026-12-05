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
