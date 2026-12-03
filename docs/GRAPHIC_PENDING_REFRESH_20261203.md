# Confirmed-photo refresh while a new publication is unresolved

Production incident: an ambiguous graphic publication on December 2
left a persistent send marker. On December 3, all three Shelly phases
became offline, but the previous status stopped updating. A verified
edit of the existing photo and owner reconciliation restored service.

The fix permits an in-place graphic refresh only if the old positive
message ID, configured destination, verified photo marker and pending
send intent agree exactly. Empty, malformed or mismatched markers,
unknown media, unresolved first sends and legacy text confirmation
remain denied. New sends remain blocked; no marker is cleared, no
message ID is replaced and no cleanup is enqueued by the edit.
An unresolved recovery rotation may update the same photo and advance
the normal status cadence without acknowledging the uncertain send.
The ordinary periodic update avoids pinning while that marker exists.

This does not prove an ambiguous upload never reached Telegram.
Reconciliation still requires independent evidence and owner review.
The code is source-only QA; no production deployment is authorized.
