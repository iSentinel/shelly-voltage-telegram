# 0.5.29-hw

This candidate fixes stale Telegram graphic status after an unresolved
publication and adds independent delivery diagnostics.

An exact-bound confirmed photo may be updated in place during an
unresolved send. No new post is created by that refresh, and the
pending intent is retained for owner reconciliation. Unknown media,
mismatched destinations and unresolved first publications remain
blocked.

The health JSON and Prometheus metrics report pending publication
flags and age of the last acknowledged normal status update. These
are not subscriber-visible delivery proof and do not change meter
readiness or Docker liveness.

The signed single-writer supervisor, source/image pairing and rollback
policy of 0.5.28-hw remain intact. Verify the exact signed source and
multi-platform image pair, then complete isolated update/rollback
acceptance before production deployment.

This is an untagged QA candidate until the protected release workflow
is separately approved. Production remains unchanged.
