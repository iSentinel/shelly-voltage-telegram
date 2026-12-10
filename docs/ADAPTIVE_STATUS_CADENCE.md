# Native adaptive Telegram status cadence

The policy is source-only until the candidate passes release and deployment
admission. It changes the periodic status edit scheduler, not device polling,
outage alerts, message ownership, or the SQLite writer fence.

## Configuration

Existing timing settings remain in force unless the adaptive mode is enabled.
For the intended 10/15/60-second policy:

```dotenv
TELEGRAM_ADAPTIVE_STATUS_ENABLED=true
TELEGRAM_MIN_EDIT_INTERVAL_SEC=10
TELEGRAM_UPDATE_INTERVAL_SEC=60
```

| Condition relative to the last acknowledged status | Target interval |
| --- | ---: |
| Phase connectivity or voltage quality changes, or voltage changes >= 5 V | 10 s |
| Voltage changes >= 2 V, below 5 V | 15 s |
| No significant change | 60 s or configured interval, whichever is greater |

The fastest phase determines the target. The configured minimum edit interval
is always a floor. Voltage from an offline phase is not treated as a live
sample. The next successful status edit advances the comparison baseline;
a failed or deferred edit does not. The existing photo rate-limit handling
and publication reconciliation guards are unchanged.

Actual refresh latency includes polling cadence, rendering time and Telegram
availability. The table does not promise end-to-end delivery at those times.

## Rollout

- Keep the default disabled until isolated acceptance.
- Validate exact-revision CI and signed release/update/rollback admission.
- Confirm the existing status identity and a single authorized delivery path.
- Coordinate removal of the temporary incident mirror with native activation.
- Verify L1/L2/L3 changes, recovery, retry delays and recipient-visible edits.
- Do not restart production or change Telegram state from source-only QA.
