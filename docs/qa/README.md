# QA reports

Evidence written while each feature was checked: what was tested,
how, and what remained blocked. These files are history; the
current behaviour is described in the documents one folder up and
in the README files.

`tests/test_docs_index.py` keeps this list complete. Put new QA
reports in this folder and add one line here.

## EM-50 release and recovery QA

- [EM50_0_5_14_CANDIDATE_QA.md](EM50_0_5_14_CANDIDATE_QA.md): Release candidate: EM-50 Telegram status + YASNO
- [EM50_CHANNEL_YASNO_RELEASE_QA.md](EM50_CHANNEL_YASNO_RELEASE_QA.md): Shelly Pro EM-50: standard Telegram channel status with YASNO
- [EM50_FRESH_ROOT_EXISTING_SQLITE_GUARD_QA.md](EM50_FRESH_ROOT_EXISTING_SQLITE_GUARD_QA.md): Reject unversioned new target when shared Shelly SQLite already exists
- [EM50_FULL_HISTORY_BACKUP_PARITY_QA.md](EM50_FULL_HISTORY_BACKUP_PARITY_QA.md): Full-history parity for EM-50 predeployment SQLite backups
- [EM50_INPLACE_INSTALL_SNAPSHOT_QA.md](EM50_INPLACE_INSTALL_SNAPSHOT_QA.md): Protect in-place reinstall with source and SQLite snapshot
- [EM50_INSTALL_BACKUP_BEFORE_DOCKER_QA.md](EM50_INSTALL_BACKUP_BEFORE_DOCKER_QA.md): Pre-upgrade recovery snapshot must precede Docker installation
- [EM50_INSTALL_DOCKER_UNKNOWN_FAIL_CLOSED_QA.md](EM50_INSTALL_DOCKER_UNKNOWN_FAIL_CLOSED_QA.md): Fresh install: distinguish Docker absence from inspection failure
- [EM50_INSTALL_EXISTING_WRITER_GUARD_QA.md](EM50_INSTALL_EXISTING_WRITER_GUARD_QA.md): Fail closed on direct installation over a running SQLite writer
- [EM50_INSTALL_FRESH_WRITER_GUARD_QA.md](EM50_INSTALL_FRESH_WRITER_GUARD_QA.md): Reject fresh-target installation while an existing Shelly writer runs
- [EM50_INSTALL_PROTECTED_FILES_GUARD_QA.md](EM50_INSTALL_PROTECTED_FILES_GUARD_QA.md): Fail closed on linked protected installation files
- [EM50_INSTALL_SAFE_TARGET_PATH_QA.md](EM50_INSTALL_SAFE_TARGET_PATH_QA.md): Validate installer source destination before any side effects
- [EM50_INSTALL_SNAPSHOT_FULL_HISTORY_PARITY_QA.md](EM50_INSTALL_SNAPSHOT_FULL_HISTORY_PARITY_QA.md): Require full-history SQLite parity before installing updated source
- [EM50_INSTALL_VERSION_MARKER_QA.md](EM50_INSTALL_VERSION_MARKER_QA.md): Require a trustworthy VERSION marker on existing Shelly deployments
- [EM50_INTEGRATED_BACKUP_PARITY_RELEASE_QA.md](EM50_INTEGRATED_BACKUP_PARITY_RELEASE_QA.md): Integrate strict predeployment backup parity into EM-50 release readiness
- [EM50_NATURAL_RECOVERY_AUDIT_QA.md](EM50_NATURAL_RECOVERY_AUDIT_QA.md): Natural Shelly recovery audit — source-only EM-50 QA
- [EM50_NIGHTLY_BACKUP_UNIQUENESS_QA.md](EM50_NIGHTLY_BACKUP_UNIQUENESS_QA.md): Nightly and rollback-rescue SQLite backup uniqueness
- [EM50_OFFLINE_HTTP_CONTRACT_QA.md](EM50_OFFLINE_HTTP_CONTRACT_QA.md): Real HTTP offline contract: no stale voltage treated as live
- [EM50_OFFLINE_YASNO_ACCEPTANCE_QA.md](EM50_OFFLINE_YASNO_ACCEPTANCE_QA.md): EM-50 offline + YASNO Telegram status acceptance (QA)
- [EM50_OUTAGE32_FIELD_ACCEPTANCE_20261116.md](EM50_OUTAGE32_FIELD_ACCEPTANCE_20261116.md): EM-50 natural outage #32 — field acceptance evidence
- [EM50_POSTHOC_RECOVERY_QA.md](EM50_POSTHOC_RECOVERY_QA.md): Post-hoc EM-50 recovery telemetry audit (QA only)
- [EM50_PREDEPLOY_BACKUP_PARITY_QA.md](EM50_PREDEPLOY_BACKUP_PARITY_QA.md): EM-50 predeployment SQLite backup parity — fail-closed QA
- [EM50_PREDEPLOY_SNAPSHOT_WINDOW_QA.md](EM50_PREDEPLOY_SNAPSHOT_WINDOW_QA.md): EM-50 protected predeployment snapshot window — QA only
- [EM50_PRIVATE_CLIENT_EVIDENCE_QA.md](EM50_PRIVATE_CLIENT_EVIDENCE_QA.md): Read-only private Telegram client acceptance evidence gate
- [EM50_PRIVATE_TELEGRAM_ACCEPTANCE_QA.md](EM50_PRIVATE_TELEGRAM_ACCEPTANCE_QA.md): EM-50 Telegram private-client acceptance — gated QA
- [EM50_RECOVERY_PHASE_BASELINE_FRESHNESS_QA.md](EM50_RECOVERY_PHASE_BASELINE_FRESHNESS_QA.md): Require an actual new same-phase sample to accept outage recovery
- [EM50_RECOVERY_STABILITY_QA.md](EM50_RECOVERY_STABILITY_QA.md): 15-minute real Shelly recovery stability QA
- [EM50_RELEASE_HARDLINK_QA.md](EM50_RELEASE_HARDLINK_QA.md): Hard-linked source files and private-data containment
- [EM50_RELEASE_NESTED_PRIVACY_QA.md](EM50_RELEASE_NESTED_PRIVACY_QA.md): Nested private-directory containment in public releases
- [EM50_RELEASE_PREFLIGHT_QA.md](EM50_RELEASE_PREFLIGHT_QA.md): EM-50 0.5.14-hw read-only release preflight
- [EM50_RELEASE_SCOPE_REVIEW_QA.md](EM50_RELEASE_SCOPE_REVIEW_QA.md): EM-50 0.5.14-hw source scope audit (QA-only)
- [EM50_RELEASE_SYMLINK_QA.md](EM50_RELEASE_SYMLINK_QA.md): Release source symbolic-link containment
- [EM50_RELEASE_TEMPLATE_SOURCE_QA.md](EM50_RELEASE_TEMPLATE_SOURCE_QA.md): Validate the public `.env.example` template before staging
- [EM50_ROLLBACK_HARDLINKED_ARTIFACT_QA.md](EM50_ROLLBACK_HARDLINKED_ARTIFACT_QA.md): Rollback rejects aliased source and SQLite artifacts
- [EM50_ROLLBACK_LINKED_SNAPSHOT_PATH_QA.md](EM50_ROLLBACK_LINKED_SNAPSHOT_PATH_QA.md): Snapshot-directory ancestry checks in EM-50 rollback
- [EM50_ROLLBACK_RESCUE_COMPLETE_PARITY_QA.md](EM50_ROLLBACK_RESCUE_COMPLETE_PARITY_QA.md): Enforce full-history parity for a new rollback rescue
- [EM50_ROLLBACK_RESCUE_PREFLIGHT_QA.md](EM50_ROLLBACK_RESCUE_PREFLIGHT_QA.md): Preflight rollback rescue and live SQLite paths before writer stop
- [EM50_ROLLBACK_RESCUE_RESTORE_GUARD_QA.md](EM50_ROLLBACK_RESCUE_RESTORE_GUARD_QA.md): Verify new rescue SQLite can restore before destructive rollback
- [EM50_ROLLBACK_SAFE_APPLICATION_TARGET_QA.md](EM50_ROLLBACK_SAFE_APPLICATION_TARGET_QA.md): Validate rollback application target before stopping the writer
- [EM50_ROLLBACK_SQLITE_DIRECTORY_PREFLIGHT_QA.md](EM50_ROLLBACK_SQLITE_DIRECTORY_PREFLIGHT_QA.md): Preflight SQLite restore destination before Docker stop
- [EM50_ROLLBACK_UNIQUE_RESCUE_QA.md](EM50_ROLLBACK_UNIQUE_RESCUE_QA.md): Preserve independent rollback rescue copies
- [EM50_ROLLBACK_WRITER_STOP_QA.md](EM50_ROLLBACK_WRITER_STOP_QA.md): EM-50 rollback writer-stop prerequisite (QA)
- [EM50_ROTATION_RESTORABLE_TAR_CONTENT_QA.md](EM50_ROTATION_RESTORABLE_TAR_CONTENT_QA.md): Count only restorable source archives in upgrade retention
- [EM50_ROTATION_TRUSTED_SNAPSHOTS_QA.md](EM50_ROTATION_TRUSTED_SNAPSHOTS_QA.md): Rotate only verified recovery snapshots
- [EM50_RUNTIME_RELEASE_DRIFT_AUDIT.md](EM50_RUNTIME_RELEASE_DRIFT_AUDIT.md): EM-50 runtime release identity drift audit
- [EM50_UI_ONLY_DIAGNOSTIC_QA.md](EM50_UI_ONLY_DIAGNOSTIC_QA.md): EM-50 UI-only read-only readiness diagnostic
- [EM50_UPGRADE_ROTATION_SCOPE_QA.md](EM50_UPGRADE_ROTATION_SCOPE_QA.md): Upgrade snapshot rotation must preserve unrelated recovery data
- [EM50_UPGRADE_SNAPSHOT_UNIQUENESS_QA.md](EM50_UPGRADE_SNAPSHOT_UNIQUENESS_QA.md): Preserve independent source and SQLite upgrade snapshots
- [EM50_UPGRADE_SOURCE_ARCHIVE_GUARD_QA.md](EM50_UPGRADE_SOURCE_ARCHIVE_GUARD_QA.md): Verify source restore compatibility before installer changes

## Boot ownership and single-writer QA (issue 340)

- [ISSUE340_422_431_ANONYMOUS_OCI_COSIGN_VERIFY_GATE_20261119.md](ISSUE340_422_431_ANONYMOUS_OCI_COSIGN_VERIFY_GATE_20261119.md): Issues 340/422/431: verify public OCI signature after tagged signing
- [ISSUE340_422_431_BLOCK_LEGACY_PRODUCTION_DB_REWIND_20261120.md](ISSUE340_422_431_BLOCK_LEGACY_PRODUCTION_DB_REWIND_20261120.md): Issues 340/422/431: block legacy production SQLite rewind
- [ISSUE340_422_431_BLOCK_LEGACY_PRODUCTION_ROLLBACK_20261120.md](ISSUE340_422_431_BLOCK_LEGACY_PRODUCTION_ROLLBACK_20261120.md): Issue 340/422/431: refuse destructive legacy production rollback
- [ISSUE340_422_431_BOUNDED_ANONYMOUS_COSIGN_RETRY_20261119.md](ISSUE340_422_431_BOUNDED_ANONYMOUS_COSIGN_RETRY_20261119.md): Issues 340/422/431: bounded public OCI signature verification retry
- [ISSUE340_422_431_CI_FONT_MIRROR_RETRY_20261119.md](ISSUE340_422_431_CI_FONT_MIRROR_RETRY_20261119.md): Issues 340/422/431: bounded CI font-mirror retry
- [ISSUE340_422_431_COMBINED_QA_PAIR_RESCUE_PROOF_20261119.md](ISSUE340_422_431_COMBINED_QA_PAIR_RESCUE_PROOF_20261119.md): Issues 340/422/431: combined rollback identity and latest WAL proof
- [ISSUE340_422_431_COMPOSE_SINGLE_OWNER_CANDIDATE_20261119.md](ISSUE340_422_431_COMPOSE_SINGLE_OWNER_CANDIDATE_20261119.md): Issues 340/422/431: sole-owner Compose startup candidate
- [ISSUE340_422_431_CURRENT_OCI_CONTENT_VS_SIGNATURE_20261119.md](ISSUE340_422_431_CURRENT_OCI_CONTENT_VS_SIGNATURE_20261119.md): Issues 340/422/431: separate real OCI content from signed release proof
- [ISSUE340_422_431_CUTOVER_COHERENCE_QA_20261119.md](ISSUE340_422_431_CUTOVER_COHERENCE_QA_20261119.md): Issues 340/422/431: read-only old/new cutover coherence
- [ISSUE340_422_431_DIRECT_DOCKER_PENDING_WRITER_GUARD_20261119.md](ISSUE340_422_431_DIRECT_DOCKER_PENDING_WRITER_GUARD_20261119.md): Issues 340/422/431: direct Docker start during a pending update
- [ISSUE340_422_431_DRAFT_SOURCE_PUBLICATION_BYTE_PARITY_20261120.md](ISSUE340_422_431_DRAFT_SOURCE_PUBLICATION_BYTE_PARITY_20261120.md): Issues 340/422/431: source release draft asset byte parity
- [ISSUE340_422_431_DUAL_COSIGN_QA_20261119.md](ISSUE340_422_431_DUAL_COSIGN_QA_20261119.md): Issues 340/422/431: explicit dual OCI Cosign preflight
- [ISSUE340_422_431_EXACT_OCI_CERT_CLAIMS_20261119.md](ISSUE340_422_431_EXACT_OCI_CERT_CLAIMS_20261119.md): Issues 340/422/431: exact OCI certificate claims in signed pair preflight
- [ISSUE340_422_431_EXACT_SHA_CI_IMAGE_RELEASE_20261119.md](ISSUE340_422_431_EXACT_SHA_CI_IMAGE_RELEASE_20261119.md): Issues 340/422/431: exact-SHA CI gate for signed image builds
- [ISSUE340_422_431_EXACT_SIGNED_SOURCE_OCI_SHA_PAIR_20261119.md](ISSUE340_422_431_EXACT_SIGNED_SOURCE_OCI_SHA_PAIR_20261119.md): Issues 340/422/431: exact-SHA signed source and OCI pair preflight
- [ISSUE340_422_431_FULL_DISCOVERY_DIAGNOSTICS_20261119.md](ISSUE340_422_431_FULL_DISCOVERY_DIAGNOSTICS_20261119.md): Issues 340/422/431: full Python discovery QA diagnostics
- [ISSUE340_422_431_JOINED_PENDING_SIGNED_SOURCE_RECEIPT_20261119.md](ISSUE340_422_431_JOINED_PENDING_SIGNED_SOURCE_RECEIPT_20261119.md): Issues 340/422/431: join pending rescue and signed-pair receipt
- [ISSUE340_422_431_JOINED_RUNTIME_FENCE_CHECKPOINT.md](ISSUE340_422_431_JOINED_RUNTIME_FENCE_CHECKPOINT.md): Issue 340 + 422 + 431: joined source-only runtime checkpoint
- [ISSUE340_422_431_LEGACY_PRIVILEGE_GATE_TESTS_20261120.md](ISSUE340_422_431_LEGACY_PRIVILEGE_GATE_TESTS_20261120.md): Issues 340/422/431: retain root guard in non-root QA
- [ISSUE340_422_431_OFFLINE_COORDINATOR_SIGKILL_SWITCH_20261119.md](ISSUE340_422_431_OFFLINE_COORDINATOR_SIGKILL_SWITCH_20261119.md): Issues 340/422/431: real coordinator SIGKILL during local image change
- [ISSUE340_422_431_OFFLINE_LOCAL_IMAGE_SWITCH_20261119.md](ISSUE340_422_431_OFFLINE_LOCAL_IMAGE_SWITCH_20261119.md): Issues 340/422/431: actual local Docker image-ID switch and reverse
- [ISSUE340_422_431_OLD_ROLLBACK_COSIGN_TRUST_20261119.md](ISSUE340_422_431_OLD_ROLLBACK_COSIGN_TRUST_20261119.md): Issues 340/422/431: trust the old rollback Cosign binary
- [ISSUE340_422_431_OLD_SOURCE_SIGSTORE_QA_GATE_20261120.md](ISSUE340_422_431_OLD_SOURCE_SIGSTORE_QA_GATE_20261120.md): Issues 340/422/431: require old source Sigstore before signed cutover QA
- [ISSUE340_422_431_POST_SIGNATURE_SEALED_PENDING_RECHECK_20261120.md](ISSUE340_422_431_POST_SIGNATURE_SEALED_PENDING_RECHECK_20261120.md): Issues 340/422/431: recheck newest WAL after remote signature verification
- [ISSUE340_422_431_PUBLIC_RELEASE_ASSET_INVENTORY_20261119.md](ISSUE340_422_431_PUBLIC_RELEASE_ASSET_INVENTORY_20261119.md): Issue 340/422/431: public release and exact tag asset inventory
- [ISSUE340_422_431_PUBLIC_SIGNED_OCI_BEFORE_SOURCE_RELEASE_20261119.md](ISSUE340_422_431_PUBLIC_SIGNED_OCI_BEFORE_SOURCE_RELEASE_20261119.md): Issues 340/422/431: block partial public signed-source releases
- [ISSUE340_422_431_PUBLIC_SIGNED_OCI_RELEASE_TIMEOUTS_20261119.md](ISSUE340_422_431_PUBLIC_SIGNED_OCI_RELEASE_TIMEOUTS_20261119.md): Issues 340/422/431: bounded external public-OCI checks
- [ISSUE340_422_431_QA_ATOMIC_SIGNED_PAIR_RECEIPT_20261119.md](ISSUE340_422_431_QA_ATOMIC_SIGNED_PAIR_RECEIPT_20261119.md): Issues 340/422/431: QA-only atomic signed-pair receipt staging
- [ISSUE340_422_431_QA_CUTOVER_EXACT_OLD_NEW_OCI_SIGNATURES_20261120.md](ISSUE340_422_431_QA_CUTOVER_EXACT_OLD_NEW_OCI_SIGNATURES_20261120.md): Issue 340/422/431: strict old/new OCI signatures in QA cutover readiness
- [ISSUE340_422_431_QA_CUTOVER_SOURCE_SIGSTORE_REVERIFY_20261120.md](ISSUE340_422_431_QA_CUTOVER_SOURCE_SIGSTORE_REVERIFY_20261120.md): Issue 340/422/431: reverify full source Sigstore/OCI at cutover QA gate
- [ISSUE340_422_431_QA_ENV_ISOLATION_20261119.md](ISSUE340_422_431_QA_ENV_ISOLATION_20261119.md): Issues 340/422/431: isolate QA fence env between unittest cases
- [ISSUE340_422_431_QA_ONLY_STAGED_UPDATE_20261119.md](ISSUE340_422_431_QA_ONLY_STAGED_UPDATE_20261119.md): Issue340/422/431: QA-only fenced update preparation
- [ISSUE340_422_431_REAL_QA_GUEST_REBOOT_TELEGRAM_RECEIPT_20261119.md](ISSUE340_422_431_REAL_QA_GUEST_REBOOT_TELEGRAM_RECEIPT_20261119.md): Issues 340/422/431: full WAL and Telegram intents after QA guest reboot
- [ISSUE340_422_431_REAL_TWO_IMAGE_REBOOTS_20261119.md](ISSUE340_422_431_REAL_TWO_IMAGE_REBOOTS_20261119.md): Issues 340/422/431: two distinct Docker image IDs across two real QA reboots
- [ISSUE340_422_431_RELEASE_TAG_SWAP_RECHECK_20261120.md](ISSUE340_422_431_RELEASE_TAG_SWAP_RECHECK_20261120.md): Issues 340/422/431: reject OCI tag movement before source publication
- [ISSUE340_422_431_ROLLBACK_EXACT_SHA_CERT_CLAIMS_20261119.md](ISSUE340_422_431_ROLLBACK_EXACT_SHA_CERT_CLAIMS_20261119.md): Issues 340/422/431: exact old/new OCI certificate claims for rollback QA
- [ISSUE340_422_431_SEALED_PENDING_RECEIPT_COMMIT_20261119.md](ISSUE340_422_431_SEALED_PENDING_RECEIPT_COMMIT_20261119.md): Issues 340/422/431: sealed pending-marker receipt commit
- [ISSUE340_422_431_SIGKILL_QA_STAGE_RESUME_20261119.md](ISSUE340_422_431_SIGKILL_QA_STAGE_RESUME_20261119.md): Issues 340/422/431: updater SIGKILL rescue and same-image replay
- [ISSUE340_422_431_SIGNED_ROLLBACK_DISPOSABLE_EXACT_SHA_20261120.md](ISSUE340_422_431_SIGNED_ROLLBACK_DISPOSABLE_EXACT_SHA_20261120.md): Issues 340/422/431: bind disposable signed rollback to exact old Git SHA
- [ISSUE340_422_431_SIGNED_SOURCE_BLOB_GATE_20261119.md](ISSUE340_422_431_SIGNED_SOURCE_BLOB_GATE_20261119.md): Issues 340/422/431: signed source blob gate
- [ISSUE340_422_431_SOURCE_RELEASE_CI_AND_ROLLBACK_20261119.md](ISSUE340_422_431_SOURCE_RELEASE_CI_AND_ROLLBACK_20261119.md): Issues 340/422/431: Source Release exact-head CI and rollback fixture
- [ISSUE340_422_431_SQLITE_RESOURCE_WARNING_QA_20261119.md](ISSUE340_422_431_SQLITE_RESOURCE_WARNING_QA_20261119.md): Issues 340/422/431: close QA SQLite fixtures before CI checks
- [ISSUE340_422_431_SUPERVISOR_PAIRED_RECEIPT_QA_20261119.md](ISSUE340_422_431_SUPERVISOR_PAIRED_RECEIPT_QA_20261119.md): Issues 340/422/431: paired receipt guard for candidate supervisor
- [ISSUE340_422_431_TELEGRAM_INTENT_WAL_RESCUE_QA_20261119.md](ISSUE340_422_431_TELEGRAM_INTENT_WAL_RESCUE_QA_20261119.md): Issues 340/422/431: preserve Telegram send and cleanup intent during WAL rescue
- [ISSUE340_422_LEGACY_UPDATER_SUPERVISOR_FAIL_CLOSED_20261119.md](ISSUE340_422_LEGACY_UPDATER_SUPERVISOR_FAIL_CLOSED_20261119.md): Issues 340/422: block old updater while sole-owner fencing is active
- [ISSUE340_BOOT_RESTART_OWNERS_QA.md](ISSUE340_BOOT_RESTART_OWNERS_QA.md): Issue #340 — Read-only boot and restart ownership QA
- [ISSUE340_PRODUCTION_SINGLE_WRITER_INTEGRATION_CONTRACT.md](ISSUE340_PRODUCTION_SINGLE_WRITER_INTEGRATION_CONTRACT.md): Issue 340: production single-writer integration contract
- [ISSUE340_ROOT_PROTECTED_FENCE_20261119.md](ISSUE340_ROOT_PROTECTED_FENCE_20261119.md): Issue340: root-owned shared fence directory acceptance
- [ISSUE340_SUPERVISED_DOCKER_RESTART_QA_20261119.md](ISSUE340_SUPERVISED_DOCKER_RESTART_QA_20261119.md): Issue340: sole Docker restart owner — source-only QA
- [ISSUE340_SUPERVISOR_ATOMIC_PENDING_DOCKER_START_QA_20261120.md](ISSUE340_SUPERVISOR_ATOMIC_PENDING_DOCKER_START_QA_20261120.md): Issue 340: hold update gate through Docker supervisor start
- [ISSUE340_SUPERVISOR_CANDIDATE_NO_RELOAD_20261119.md](ISSUE340_SUPERVISOR_CANDIDATE_NO_RELOAD_20261119.md): Issue 340: candidate supervisor cannot reintroduce legacy reload
- [ISSUE340_SUPERVISOR_CUTOVER_RELOAD_ENTRYPOINT_20261119.md](ISSUE340_SUPERVISOR_CUTOVER_RELOAD_ENTRYPOINT_20261119.md): Issue 340: audit the legacy ExecReload boot-owner bypass
- [ISSUE340_SUPERVISOR_CUTOVER_STRICT_BOOT_AUDIT_20261119.md](ISSUE340_SUPERVISOR_CUTOVER_STRICT_BOOT_AUDIT_20261119.md): Issue 340: strict read-only supervisor cutover audit

## Signed release cutover (issue 402)

- [ISSUE402_BACKUP_FAMILIES_READONLY_INVENTORY_20261117.md](ISSUE402_BACKUP_FAMILIES_READONLY_INVENTORY_20261117.md): Issue #402 — read-only backup-family inventory
- [ISSUE402_BACKUP_FAULT_INJECTION_SANDBOX.md](ISSUE402_BACKUP_FAULT_INJECTION_SANDBOX.md): Issue #402 — backup fault-injection QA sandbox
- [ISSUE402_GRAPHIC_STYLE_TEST_ISOLATION_20261117.md](ISSUE402_GRAPHIC_STYLE_TEST_ISOLATION_20261117.md): Issue #402 — Explicit graphic renderer selection in offline acceptance
- [ISSUE402_INSTALLER_HEALTH_AND_YASNO_QA_20261117.md](ISSUE402_INSTALLER_HEALTH_AND_YASNO_QA_20261117.md): Issue #402: signed installer health and YASNO access regression
- [ISSUE402_OCI_SIGNATURE_SOURCE_BASELINE_20261117.md](ISSUE402_OCI_SIGNATURE_SOURCE_BASELINE_20261117.md): Issue #402 — signed OCI trust baseline and candidate isolation
- [ISSUE402_OFFHOST_SQLITE_RECOVERY_ACCEPTANCE.md](ISSUE402_OFFHOST_SQLITE_RECOVERY_ACCEPTANCE.md): Issue #402 — independent off-host SQLite recovery acceptance
- [ISSUE402_OWNER_GATED_SIGNED_CUTOVER.md](ISSUE402_OWNER_GATED_SIGNED_CUTOVER.md): Issue #402 — owner-gated signed release cutover plan
- [ISSUE402_OWNER_RISK_AUDIT.md](ISSUE402_OWNER_RISK_AUDIT.md): Issue #402 — read-only sole-owner NVMe risk audit
- [ISSUE402_PREFLIGHT_DEPLOYED_VERSION_PARITY.md](ISSUE402_PREFLIGHT_DEPLOYED_VERSION_PARITY.md): Issue #402 — release preflight host version parity
- [ISSUE402_READY_WAIT_QA_SHELL_FIXTURE.md](ISSUE402_READY_WAIT_QA_SHELL_FIXTURE.md): Issue #402 — deterministic updater readiness test fixture
- [ISSUE402_RECOVERY_GRACE_BOUNDARY_20261117.md](ISSUE402_RECOVERY_GRACE_BOUNDARY_20261117.md): Issue #402 — natural recovery audit: exact and grace-window samples
- [ISSUE402_SOLE_OWNER_SINGLE_NVME_RELEASE_POLICY.md](ISSUE402_SOLE_OWNER_SINGLE_NVME_RELEASE_POLICY.md): Issue #402 — sole-owner single-NVMe release governance
- [ISSUE402_TELEGRAM_ORPHAN_SEND_GAP_20261117.md](ISSUE402_TELEGRAM_ORPHAN_SEND_GAP_20261117.md): Issue #402 — durable text-send intent (QA-only prototype)
- [ISSUE402_TELEGRAM_TRANSIENT_20261117.md](ISSUE402_TELEGRAM_TRANSIENT_20261117.md): Issue #402 — transient Telegram API recovery, 2026-11-17
- [ISSUE402_TELEGRAM_UNKNOWN_SEND_TRIAGE.md](ISSUE402_TELEGRAM_UNKNOWN_SEND_TRIAGE.md): Issue #402 — read-only Telegram unknown-send intent triage
- [ISSUE402_V0522_PROVISIONAL_STAGING.md](ISSUE402_V0522_PROVISIONAL_STAGING.md): Issue #402 — provisional 0.5.22-hw candidate (NOT RELEASED)

## Other issue checkpoints

- [ISSUE422_FENCED_NEWEST_WAL_RESCUE_20261119.md](ISSUE422_FENCED_NEWEST_WAL_RESCUE_20261119.md): Issue422: stopped-owner newest SQLite/WAL rescue
- [ISSUE422_SIGNED_ROLLBACK_PAIR_PREFLIGHT.md](ISSUE422_SIGNED_ROLLBACK_PAIR_PREFLIGHT.md): Issue #422 — signed rollback pair identity preflight
- [ISSUE422_SIGNED_SOURCE_MEMBER_POLICY_20261119.md](ISSUE422_SIGNED_SOURCE_MEMBER_POLICY_20261119.md): Issue422: reject unsafe old signed source TAR members
- [ISSUE431_ATOMIC_PRO3EM_POLL_QA.md](ISSUE431_ATOMIC_PRO3EM_POLL_QA.md): Issue #431 — atomic Pro3EM polling-cycle persistence

## YASNO schedule QA

- [YASNO_BOOTSTRAP_LIVE_QA.md](YASNO_BOOTSTRAP_LIVE_QA.md): YASNO bootstrap/live systemd preflight — QA only
- [YASNO_DOCKER_HEALTH_NNP_GUARD_QA.md](YASNO_DOCKER_HEALTH_NNP_GUARD_QA.md): YASNO staging and active readiness: Docker health and privilege guard
- [YASNO_DOCKER_OVERLAPPING_MOUNT_QA.md](YASNO_DOCKER_OVERLAPPING_MOUNT_QA.md): Reject overlapping YASNO Docker mounts in prerelease preflight
- [YASNO_DOCKER_READER_PREFLIGHT_QA.md](YASNO_DOCKER_READER_PREFLIGHT_QA.md): YASNO Docker reader mount: read-only release gate (QA only)
- [YASNO_DOCKER_RUNNING_GATE_QA.md](YASNO_DOCKER_RUNNING_GATE_QA.md): YASNO reader: only a running container satisfies staging or active QA
- [YASNO_KYIV_PROVIDER_QA.md](YASNO_KYIV_PROVIDER_QA.md): YASNO Kyiv / DTEK group schedule — independent QA adapter
- [YASNO_METER_TRANSITION_QA.md](YASNO_METER_TRANSITION_QA.md): Verified YASNO vs. physical Shelly boundary audit
- [YASNO_PERSISTENT_COMPOSE_ROLLOUT_QA.md](YASNO_PERSISTENT_COMPOSE_ROLLOUT_QA.md): Secure YASNO opt-in preserved across restarts (0.5.15 candidate)
- [YASNO_REFRESH_RELEASE_QA.md](YASNO_REFRESH_RELEASE_QA.md): YASNO controlled refresh: QA release-preparation gate
- [YASNO_ROLE_ISOLATION_QA.md](YASNO_ROLE_ISOLATION_QA.md): YASNO Linux identity handoff acceptance — QA only
- [YASNO_SECURE_HANDOFF_QA.md](YASNO_SECURE_HANDOFF_QA.md): Secure YASNO producer-to-Telegram reader handoff (QA only)
- [YASNO_SYSTEMD_ACCOUNT_PREFLIGHT_QA.md](YASNO_SYSTEMD_ACCOUNT_PREFLIGHT_QA.md): Clean first-install commissioning phases
- [YASNO_TRUSTED_CACHE_QA.md](YASNO_TRUSTED_CACHE_QA.md): Atomic YASNO cache — private QA workflow
- [YASNO_WIDGET_PREVIEW_QA.md](YASNO_WIDGET_PREVIEW_QA.md): YASNO-aware private Telegram preview — opt-in QA

## Telegram QA

- [TELEGRAM_MULTIPHASE_WIDGET_QA.md](TELEGRAM_MULTIPHASE_WIDGET_QA.md): Three-phase widget and private preview — QA

## Other QA reports

- [CONTAINER_RELEASE_PACKAGING_QA.md](CONTAINER_RELEASE_PACKAGING_QA.md): Docker image and source release acceptance — QA
- [HARDWARE_MODEL_IDENTITY_QA.md](HARDWARE_MODEL_IDENTITY_QA.md): Shelly hardware identity verification — QA only
- [OLD_OCI_ONLY_RECOVERY_QA.md](OLD_OCI_ONLY_RECOVERY_QA.md): Old OCI image-only recovery — non-authorizing QA evidence
- [PRIVATE_WIDGET_PREVIEW_QA.md](PRIVATE_WIDGET_PREVIEW_QA.md): Private widget fallback command — QA only
- [QA_0526_SOURCE_PUBLICATION_MANIFEST.md](QA_0526_SOURCE_PUBLICATION_MANIFEST.md): QA-only exact-source publication manifest for 0.5.26-hw
- [QA_FORWARD_0526_CANDIDATE.md](QA_FORWARD_0526_CANDIDATE.md): 0.5.26-hw forward-repair candidate — QA branch only
- [QA_INTEGRATION_20261108.md](QA_INTEGRATION_20261108.md): Combined QA source-level acceptance — 2026-11-08
- [QA_OWNER_RELEASE_REVIEW_0526.md](QA_OWNER_RELEASE_REVIEW_0526.md): Owner release review packet — no authorization implied
- [QA_POSTSIGN_PUBLIC_RELEASE_ACCEPTANCE.md](QA_POSTSIGN_PUBLIC_RELEASE_ACCEPTANCE.md): Signed source + OCI independent post-publication QA
- [QA_RELEASE_TAG_GUARD_0526.md](QA_RELEASE_TAG_GUARD_0526.md): GitHub tag protection / release environment — QA-only evidence
- [QA_RELEASE_WORKFLOW_PATCH_0526.md](QA_RELEASE_WORKFLOW_PATCH_0526.md): Proposed owner-gated release workflows — QA-only branch
- [QA_SIGNED_FORWARD_REPAIR.md](QA_SIGNED_FORWARD_REPAIR.md): Signed forward-only repair — QA-only alternative to old unsigned rollback
- [QA_YASNO_EMERGENCY_SHUTDOWNS.md](QA_YASNO_EMERGENCY_SHUTDOWNS.md): QA: authoritative YASNO emergency shutdown status
- [ROLLBACK_HISTORY_GUARD_QA.md](ROLLBACK_HISTORY_GUARD_QA.md): Prevent accidental SQLite history loss on rollback — QA
