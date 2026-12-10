# Production Independent Boot Guard Installation Plan V1

Status: QA-qualified installation plan, not executed.
Scope: ONE_CT110_INDEPENDENT_BOOT_GUARD_INSTALL_ONLY.
Target: CT110, existing supervised v0.5.27-hw owner.
No release activation, restart, Telegram action or database mutation.

## Exact inputs

- QA source commit: 155e8d676e6bce4c97eceac3068adbeb93359e48
- Guard source: scripts/supervised-boot-guard.py
- Guard SHA256:
  3bd8bda64384ef4842ffbe0e50b34ea8df6f57da054a8034cbc9da090500ba6f
- Existing supervisor unit SHA256:
  cbce58cbc7753997055b06bce7a868ea15b246f3212835df401045e344a2bb46
- New root-owned regular file, mode 0644:
  /usr/local/libexec/shelly-voltage-boot-guard.py
- New root-owned drop-in directory, mode 0755:
  /etc/systemd/system/shelly-voltage-supervised.service.d
- New root-owned drop-in file, mode 0644:
  10-update-guard.conf
- Exact drop-in SHA256:
  87a17929c5f519e0cdbb8d76ace6dca9675eaf0025b6160bac11752e800ef612

Exact drop-in bytes (UTF-8/ASCII, LF, final newline):

```ini
[Service]
ExecCondition=/usr/bin/python3 -B /usr/local/libexec/shelly-voltage-boot-guard.py --updater-dir /var/lib/shelly-voltage-updater --fence-dir /var/lib/shelly-voltage-fence
```

## Preconditions

Independently reviewed approval for this exact plan; exact source and
base unit digests; no existing drop-ins or target guard file, including
dangling links. Recheck protected parent directories, active enabled
supervisor, disabled inactive legacy Compose, exact healthy old image
and receipt, no pending markers, no queued updater or supervisor job,
and stable container ID, PID and restart count. Acquire the existing
shared operator and updater lock namespace in that order with the
qualified sticky-directory helper; retain both locks throughout.
Missing locks may be created exclusively and must not be unlinked.
If any prerequisite is unknown or changes, HOLD without activation.

## Installation and readback

1. Stage exact guard and drop-in bytes in a private workspace, verify
   their digests and validate the effective unit syntax with
   systemd-analyze verify. Confirm current unit has no ExecCondition.
2. Publish the guard first, without overwriting any existing inode,
   then create the new drop-in directory and publish its exact file
   exclusively. Set reviewed ownership/modes and fsync data and
   parent directories. Verify exact bytes, owner and mode.
3. Recheck both locks and both absent markers. Run daemon-reload only.
   Do not start, stop, restart, reload or enable the Production service.
4. Verify effective ExecCondition and DropInPaths, unchanged base unit
   SHA256, unchanged active supervisor PID and exact running container
   ID, old version, health and restart count. Execute guard read-only
   against the actual marker directories: require BOOT_GUARD_CLEAR.
   Verify a subsequent existing-photo bridge edit acknowledgement.
5. Record installation evidence and release both locks. No other
   Production actions are included in this scope.

## Abort and recovery

Before any publication, discard only the private temporary workspace.
If installation fails, do not touch markers, writer fence, database,
signed tree, receipt or image. While retaining both locks, remove
only this attempt's newly created exact guard/drop-in files after
checking their identity; remove the new directory only if empty.
Reload the manager and verify the former effective unit and unchanged
runtime. If identity, pending state or runtime has changed, HOLD for
manual recovery rather than delete unknown files. Do not restart.
A partial installation must not be presented as qualified.

## Evidence and limitations

Actual temporary drop-in QA, Gateway job
job_01M9F589TV00JVWMS52WXX598F, exit 0: manager reload retained
the running test PID; effective drop-in was observed; both marker
paths independently blocked ExecStartPre; clear startup succeeded.
The Production PID/container ID and health were unchanged.
Previous actual signed startup-hook qualification:
job_01M9E9C9KG00H8MV328YAK9E2G, exit 0.
Read-only Production guard preflight:
job_01M9F52E0E0074DRAQQD1XVBF1, exit 0.

Manager reload affects systemd configuration globally, and an
incorrect condition could block a future automatic start.
This is not a runtime guard for already-running processes, nor a
held writer gate, reboot qualification or physical power-loss proof.
Never treat installation as authority to deploy 0.5.29-hw.
Local configuration qualification and the integrated Production
cutover operator remain open. Native Telegram delivery acceptance
is a separate future release deployment gate.
