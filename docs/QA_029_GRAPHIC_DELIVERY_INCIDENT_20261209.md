# December 9 graphic delivery incident

Priority: restore subscriber-visible status before further infrastructure work.

Production v0.5.27-hw remains running and healthy, zero restarts.
Readiness 503, Shelly offline, all three phases unready. The live
database contains three open outages beginning 16:34:45 local.
This corresponds to the owner's report of a power outage; network
unreachability alone is not independent proof of mains failure.

Gateway jobs job_01M9DNGYK600ZFTTNG36XC01E2,
job_01M9DNJVEE00MS9P0CSH67XDJT and
job_01M9DNKXDP002CK6G57PPGE4Y5 confirmed a persistent
telegram_graphic_publish_pending after the 03:13 Telegram failure.
The deployed _update_graphic_status_locked refuses all edits
while that key exists. Telegram getMe succeeded.

Job job_01M9DNYB4Q000XMHJBP6C61QZG checked the correct marker
format photo:<channel>:<stored-id>. The stored photo identity and
pending target match exactly. No legacy confirmation pending.
The getChat pinned photo is older and distinct from the stored
status, and the bot has channel edit permission. This does not
prove either photo is the one currently watched by the owner.
Job job_01M9DP2FNC00JAX2H3P6DRF2VV observed exact public embed
wrappers and photo markup for both messages. This is provisional
media evidence, not authorship or subscriber-visible freshness.
Never rebind to the pin merely because it is pinned.

The signed v0.5.29-hw app.py is byte-identical to the current
QA source (SHA256 4edbc6e2a32aee9345d37779438db3ea2b179b990fc98662905b2bd5f6f1d780).
It already permits edits of the exact stored photo while preserving
the matching pending intent; new publications remain blocked.
Existing regression tests cover matching and mismatched intents,
and CI 48328043917 passed 4/4. No additional runtime patch is
necessary to establish this specific defect's source-level fix.
The existing release admission constraints still apply; no update
or rollback of production is approved by this report.

The existing reconcile-status-photo.py requires settled recovery
and refuses an open outage. Do not run its apply path now.
The old incident refresh unit is inactive and references a missing
run.sh; it is not an available recovery mechanism.

## Immediate recovery approach (proposal only)

Obtain recipient-side confirmation of which existing photo is the
actual status card, ideally the last status post rather than an
unrelated pin. Use the confirmed existing stored target only if
its exact channel, ID, photo marker and pending intent still agree
and the recipient confirms it is the intended status. Do not
automatically edit or rebind the distinct pinned post.

Prepare and test a bounded one-shot rendering from current
read-only state, preserving actual open outage timestamps and
explicit offline/unknown readings. Do not instantiate a second
production writer. Review the rendered image, exact input
fingerprint, API target and receipt checks before separate approval.
One editMessageMedia of the independently confirmed existing
photo only, no new send, pin, delete, retry, DB write, marker
clearing, restart or release deployment. On ambiguity stop.
A one-shot edit does not fix the v0.5.27 periodic guard.

Then qualify the signed fix for durable automatic edits in the
existing unified QA path. Do not create additional test guests.
If a short-term repeated refresh is needed, separately qualify
its writer/Telegram serialization, ownership and shutdown bounds.

Production database and Telegram messages were not changed during
this investigation. CT113/114/116 remain stopped; CT111 and VM118
remain available. Consolidation must preserve unique evidence.

## Independent updater issue

Installed v0.5.27 update-check fails 200/CHDIR; DynamicUser has
no supplementary group and WorkingDirectory points to a restricted
0750 root:shelly-yasno directory. The current candidate service
uses systemd LoadCredential and no WorkingDirectory override.
Review a minimal service-only correction separately; do not grant
broad directory access or restart production to mask the error.
