# Dependency security review (2026-12-06)

OSV batch query job job_01M952MTN300BGGPBMZRWTFRT0 completed
for eight PyPI packages and six selected Debian source packages.
Counts represent advisory records, not unique vulnerabilities.

| Package | Version | OSV records |
| --- | --- | ---: |
| Pillow | 11.3.0 | 96 |
| Other seven locked Python packages | exact lock versions | 0 |
| docker.io | 26.1.5+dfsg1-9+deb13u1 (source) | 4 |
| containerd | 1.7.24~ds1-6+deb13u1 | 7 |
| runc | 1.1.15+ds1-2+deb13u1 | 2 |
| docker-compose | 2.26.1-4 | 0 |
| python3.13 | 3.13.5-2+deb13u5 | 26 |
| curl | 8.14.1-2+deb13u7 | 39 |

Debian tracker returned the same open-record counts for these
trixie source packages; none had urgency high in that response.
Unassigned urgency does not establish low risk. This is a targeted
review, not a complete audit of the guest, image or vendored code.
Applicability, fix availability and risk disposition remain open.

Candidate review job job_01M952P3GP00QP17Y9SEMYK48R queried
Pillow 13.0.0 and the Cosign v3 Go module at 3.0.6: zero matching
OSV records at observation time. Zero matches is not a safety claim.
Pillow 13.0.0 supports Python >=3.11. Its cp313 AMD64 wheel SHA256:
5f56499c1a74d2b862beb0c33b8016f99d095858455df9d21583bbbc1c15b582.

Sources: https://api.osv.dev/v1/querybatch
https://security-tracker.debian.org/tracker/data/json
https://pypi.org/pypi/Pillow/json

First local candidate attempt job job_01M952RPM600CEYFCZKB6WY47K:
hash-verified Pillow wheel installed; pip check and quality gate
passed. The V5 suite failed (26 tests, 28 errors including subtests)
with missing required Inter/Noto fonts (V5_FONT_MISSING). The job
stopped before PNG and lifecycle suites. This is an environment
failure, not a successful compatibility test. No system fonts were
installed. The normal GitHub CI installs both required font packages;
candidate compatibility is pending that complete matrix.

This QA-only branch proposes a Pillow 13.0.0 pin with matching
README and test contract. The signed 0.5.29-hw release and its
requirements remain immutable. Do not override the signed dependency
silently, or consider this branch a released update.
No release/tag, guest installation or production change authorized.

## Font-equipped CI result and dependency contract

Run 47621253617, Python 3.11 job 145992635712, ran 2722 tests.
Exactly one failure and one skip were reported. All executed graphic
tests passed. The sole failure was the existing requirement-format
contract test_runtime_dependencies_have_upper_bounds: the exact
Pillow pin lacked the explicit comma/upper-bound syntax. Python
3.12 and 3.13 were cancelled by matrix fail-fast.
The corrected requirement keeps the exact 13.0.0 pin and adds
,<13.0.1 without relaxing the permitted version set. The existing
workflow security test is unchanged. Repeat the complete CI matrix.
