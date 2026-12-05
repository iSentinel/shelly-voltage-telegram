# CT116 offline package baseline capture result

2026-12-05 18:04 Europe/Kyiv. V1 approved scope completed.
Gateway job job_01M93F51C1006QFT48B7EYN9X9 succeeded.
Plan SHA256 564b5f756b8fbbff0bb29b1c8e12f65a60874122ef683e41e9f806bec13b4ef3.
Both plan and network checker hashes matched; prior CI passed.
The guest booted once with Debian 13 x86_64, systemd running,
empty dpkg audit and successful loopback-only inventory. The actual
dpkg status and verified template were byte-identical, 250 package
records each, no package differences:
bdfebab85e14a0d2c545496a90014d02defb769356572f83ab429c7e907a90c2.
Raw status files remained private and were deleted. Normal shutdown
succeeded, configuration unchanged, production healthy with unchanged
image and zero restarts. No package installation or network change.

## Docker CLI completeness review

Gateway job job_01M93F7HMB001N1Y1BAT6J0VF5: authenticated APT indexes
confirm docker.io Recommends docker-cli; it is not a dependency.
The previous --no-install-recommends candidate omitted the CLI.
An explicit docker-cli request produced 25 new packages, 6 upgrades,
0 removals. The original 30 package versions were unchanged.
The additional package was downloaded separately, checked against
the authenticated index SHA256 and size, and inspected with dpkg-deb
to confirm the /usr/bin/docker executable entry. No execution or install.
The original manifest remains historical evidence; V2 is the 31-package
candidate for subsequent review. All 31 payloads have been checked,
in separate jobs, not retained as one installation bundle.
Further security review, re-acquisition, exact guest simulation and
explicit provisioning approval remain required.
