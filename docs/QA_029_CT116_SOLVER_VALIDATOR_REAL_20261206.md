# CT116 exact solver validator rehearsal

2026-12-06. Baseline binding CI 47690965797 passed all four jobs
on cdb1e5a0d8f062bc25ef11b86e3d9b0624adfcc6.
Gateway job job_01M96E4TMP0010K6RBMDZGQR6Z succeeded.

Reacquired 31/31 exact Debian payloads from authenticated indexes,
verified package identities, versions, architectures, sizes and
SHA256 against manifest V2. Verified template and dpkg baseline.
Ran host-side APT simulation with empty repository source and list
locations, explicit local paths, no downloads, no recommendations
or removals, and LC_ALL=C. The committed validator accepted the
actual output, including the six exact old package versions.
Validator SHA256:
284a40d788c1823b31bc84e1d70e87f09da907c1a04ca00a31cac3d8b9410be4.

Four negative variants of the actual output were rejected with
exit 1 and the stable FAIL marker: wrong prior CA certificate
version, nonlocal source, appended removal, truncated output.
Host and copied dpkg status hashes were unchanged; CT116 stopped.
All temporary payloads and fixtures were discarded.

This qualifies the host-side reviewer against real solver output,
not a guest installation or authorization. Existing plan V1 hash
unchanged. Actual guest and maintainer-script checks remain required.
