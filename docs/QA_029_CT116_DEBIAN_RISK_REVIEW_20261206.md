# CT116 Debian source-package risk review

Observation: 2026-12-06. Gateway job job_01M95KMVBF000D102PA4WDNWF3
completed. Source: https://security-tracker.debian.org/tracker/data/json

Selected source versions from the verified V2 package candidate were
compared with tracker records for trixie using dpkg version semantics.
docker.io uses the source version without the binary-only +b1 suffix.

| Source | Open | Urgency unassigned | Unimportant | Resolved |
| --- | ---: | ---: | ---: | ---: |
| docker.io | 4 | 4 | 0 | 63 |
| containerd | 7 | 7 | 0 | 21 |
| runc | 2 | 2 | 0 | 17 |
| docker-compose | 0 | 0 | 0 | 1 |
| python3.13 | 26 | 23 | 3 | 54 |
| curl | 39 | 32 | 7 | 202 |
| Total records | 78 | 68 | 10 | 358 |

No open record in this selected set specified a nonzero fixed version.
No resolved record with a nonzero fixed version exceeded the candidate
source version. Counts are per-source records, not deduplicated CVEs.
This does not establish that no upstream fixes exist, or that every
record applies to the proposed deployment. Unassigned urgency is
unknown, not low severity. No exploitability assessment was performed.

## Admission disposition

Do not approve provisioning based on package signatures or counts alone.
Retain CT116 stopped, without a NIC or production data. The current
candidate is not admitted for online use or production. Review individual
runtime findings and current authenticated package alternatives before
requesting an installation scope. An offline-only disposable rehearsal
would need explicit residual-risk acceptance and a separate exact plan;
it would not authorize networking, live credentials, untrusted workloads,
or signed release modification. Do not silently substitute a different
Docker distribution or weaken host confinement.

This scan covers only six selected source packages, not all 31 candidate
payloads, the 250-record guest baseline, kernel, image or host.
The Pillow candidate is separately pending full CI. No package was
installed, no network setting changed, and no new release was issued.
