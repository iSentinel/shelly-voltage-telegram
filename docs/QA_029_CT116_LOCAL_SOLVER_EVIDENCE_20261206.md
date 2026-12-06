# CT116 exact local-path solver evidence

2026-12-06. Maintainer preflight CI 47680772359 passed all four jobs.
First host simulation job job_01M96AC58S00YK4CJZEQR9QA8Q downloaded
and verified all 31 payloads. APT simulation returned successfully,
but the review parser failed on the optional trailing [] in an
upgrade line. No installation was attempted.

Corrected simulation job job_01M96ADJMB00Y5B26RT2B1K65Q succeeded.
The exact template and dpkg status hash were verified. All 31 local
payload names, versions, architectures, sizes and SHA256 hashes
matched manifest V2. APT used empty source and package-list
locations and explicit local .deb paths with -s, --no-download,
--no-install-recommends and --no-remove. All Inst records reported
local-deb, with the exact manifest name/version/architecture set.
The parser accepted optional bracketed trailing dependency diagnostics.
25 newly installed, six upgrades, zero removals in simulation.
Host dpkg and copied baseline hashes were unchanged, CT116 stopped.
All temporary payloads were discarded.

This is a host-side solver rehearsal against a previously confirmed
byte-identical guest baseline. It does not prove guest installation
or startup prevention; actual guest baseline, complete maintainer
script review, service-mask preflight and exact local solver checks
remain mandatory within the approved transaction. Plan V1 hash
unchanged. No installation approval or residual-risk acceptance
has been received.

Production read-only follow-up job job_01M96AAAV000GSC07JTQ0BN0WY:
same image, healthy, zero Docker restarts, readiness HTTP 200 and
Shelly Pro 3EM RPC successful following the separately requested
address change. No production mutation in this iteration.
