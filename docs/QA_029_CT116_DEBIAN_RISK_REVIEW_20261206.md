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

## Authenticated alternatives inventory (19:09)

Job job_01M965ARW5007QHCRYYCCMQE5Z retrieved signed trixie,
trixie-updates, trixie-security and trixie-backports indexes in an
isolated temporary APT configuration. All 31 manifest V2 payload
metadata records matched exact hashes and sizes. No newer indexed
candidate for docker.io/docker-cli, containerd, runc, compose or
python3.13 was found. Curl 8.23.0-2~bpo13+1 is available in backports,
but job job_01M965CACZ00CSCVBBZJB0NF0W returned 39 OSV records for
both that version and the current 8.14.1-2+deb13u7. Tracker data
did not expose a separate backports release key for curl. This does
not prove equivalent risk; there is no demonstrated security benefit
from substituting it in this review. Retain manifest V2 unchanged.

Pillow candidate full CI 47646806109 and risk evidence CI 47646950383
both passed all four jobs. The signed release remains unchanged.
Proposed bounded offline Debian provisioning plan:
QA_029_CT116_OFFLINE_PROVISION_PLAN_V1.md. Explicit acceptance of
residual risk and precise owner approval required. No guest mutation
performed by this review.
