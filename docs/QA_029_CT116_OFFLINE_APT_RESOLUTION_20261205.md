# CT116 offline package resolution

Date: 2026-12-05. Evidence only. No package installation.
Gateway job job_01M936S3E7002HJ71GQYMMV1PJ succeeded.

The host runs Debian 13 AMD64 with APT 3.0.4. The reviewed local
template was verified against its exact SHA256 before extracting
only ./var/lib/dpkg/status. Status SHA256:
bdfebab85e14a0d2c545496a90014d02defb769356572f83ab429c7e907a90c2.
This is the template baseline, not a captured post-boot CT116 database.

APT used a temporary state/cache/status/config tree, no host source
fragments, HTTPS Debian trixie/trixie-updates/trixie-security main,
the installed Debian archive keyring, valid-until checks and
unauthenticated packages disabled. Signed index retrieval succeeded
(10.2 MB). Only apt-get -s install was used for resolution, with
recommendations/suggestions disabled. No packages were installed.

| Selected package | Candidate version |
| --- | --- |
| docker.io | 26.1.5+dfsg1-9+deb13u1+b1 |
| docker-compose | 2.26.1-4 |
| containerd | 1.7.24~ds1-6+deb13u1 |
| runc | 1.1.15+ds1-2+deb13u1 |
| python3-venv | 3.13.5-1 |
| python3-loguru | 0.7.3-1 |
| python3-requests | 2.32.3+dfsg-5+deb13u1 |
| python3-dotenv | 1.0.1-1 |
| ca-certificates | 20250419+deb13u1 |
| curl | 8.14.1-2+deb13u7 |

Simulation: 24 new packages, 6 upgrades, 0 removals; 90 packages
not upgraded. These are time-specific candidates, not a locked
installation manifest. Security and baseline compatibility review
is required before admitting an actual package bundle.
Cosign and application-specific Python/Pillow requirements are not
qualified by this simulation. No .deb payload bundle was retained.

IPv4 and IPv6 forwarding are disabled on the host; no SDN
configuration files were found in the inspected locations.
Prefer staged offline provisioning before considering a dedicated
QA egress boundary. Do not enable global host forwarding, copy
a production NIC or modify firewalls as a side effect of provisioning.
The released online signature verification and full-stack cutover
still require separate isolated network admission.

Next: capture the actual guest package baseline under a separately
admitted operation, resolve and hash an exact offline dependency
bundle from signed indexes, qualify Cosign and Python requirements,
then review transfer/install/startup scope. CT116 remains stopped.

## Payload verification

Gateway job job_01M9375G4H00NBA4PT7261333E succeeded.
A new isolated signed-index resolution returned the same 30 install
or upgrade candidates, with zero removals. apt-get --download-only
retrieved all 30 .deb payloads, 83239904 bytes. Each package metadata,
architecture, version, byte length and SHA256 matched its authenticated
APT index record. Exact canonical manifest:
QA_029_CT116_APT_PAYLOAD_MANIFEST.json, SHA256
b83abcb8b65c9533368c8b51f80088eff74e90eed9960044339e139fee2cfba2.

The host dpkg status hash and stopped CT116 configuration remained
unchanged. Temporary package payloads and indexes were deleted.
The manifest records observed verified versions, not an install
authorization or guaranteed future mirror availability. Reacquire
and verify before installation. Guest baseline capture, security
review, Cosign and remaining Python dependencies are still open.
