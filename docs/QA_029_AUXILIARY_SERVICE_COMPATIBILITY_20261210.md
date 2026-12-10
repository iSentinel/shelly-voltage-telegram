# Signed auxiliary service compatibility, 2026-12-10

## Read-only source and unit audit

Gateway job job_01M9F68M81006WBRKW65CYE5N4 verified the exact
signed candidate archive SHA256
d8611bbcc4e899fc176e3d565c108df72f1280bbba0d1594718a55acc45e7bdf.

YASNO refresh, handoff and backup scripts are present and byte-identical.
The supervisor preparation, create-only and supervisor scripts also
match. The updater checker and legacy apply scripts differ. The
temporary incident editor is not part of the candidate archive.
Independent guard and emergency boot executable paths exist outside
the source tree. This is direct-path coverage, not a full dependency
closure or activation test.

The first inventory attempt failed because systemctl show does not
accept the uninstantiated updater template. The successful audit
read the template definition instead.

## Release-check service

Read-only observations jobs job_01M9F69GS200GGCJQBDNNRWD0N and
job_01M9F6AGXC003BNREAMNK7M24N: live check service failed at CHDIR,
status 200, Permission denied, on 2026-12-09 21:22:19 Kyiv.
The source root is root:shelly-yasno mode 0750 and scripts directory
0710. The separate DynamicUser has no supplementary groups.
The existing timer remains enabled and active.

The signed candidate unit (archive observation
job_01M9F6BJX200Y9JAXTS5CEZRBP) instead uses systemd-managed program
and version metadata inputs, a dedicated release-check StateDirectory,
and no WorkingDirectory in the protected source tree. Its check
function returns release availability and never installs an update.

Actual QA job job_01M9F6DR0000GMAB1C36NBETQB passed in a disposable
systemd DynamicUser unit with the exact signed checker, synthetic
VERSION/RELEASE_VERSION/deployed version metadata, no external
network, and mocked published_release. Deployed version precedence
selected 0.5.29-hw over 0.5.28-hw and 0.5.27-hw; atomic status write
and auto_install=false were verified. The first test harness failed
before starting the unit because of premature shell interpolation
of the systemd variable; corrected fixture passed. The temporary
unit and state were removed. No production credential files were
copied and no production units, permissions or scheduler state
were changed.

Production adoption still requires a separately reviewed complete
cutover contract, exact public metadata input, effective candidate
unit review and actual read-only checker acceptance. This test is
not an actual external GitHub release lookup or a production repair.
