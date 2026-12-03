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

## Delivery observability

The local health JSON includes telegram_status_delivery, independent
of the command polling watchdog. It reports graphic/text pending flags,
reconciliation required and monotonic age of the last acknowledged
normal status update in this process. A retry cadence reset does not
erase the success age. A bounded read-only SQLite connection does not
create the database; unreadable metadata produces unknown (null/NaN),
not a falsely clear marker. Prometheus exports the matching flags and
age without channel IDs, message IDs or marker values.

This does not change Docker liveness or meter readiness, and does not
prove subscriber-visible delivery. Monitoring can alert separately on
reconciliation_required=1 or an excessive status-success age.

The QA branch is based on main, not the separately signed production
source. Integrate and test against the signed release lineage before
deployment; never replace its writer-fence implementation.

## Release-line port

The two source changes were ported as a scoped patch onto the exact
v0.5.28-hw commit 59588e3. The writer fence, existing release version
and release workflows are unchanged. This is an untagged QA candidate,
not the signed v0.5.28-hw release. Production natural recovery after
manual reconciliation has been observed (all phases online, no open
outages, no restart); subscriber-visible delivery was not independently
verified. No production deployment or new tag is performed.
