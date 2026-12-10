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

## Public version projection and fallback

The actual old checker state directory is a symlink to
private/shelly-voltage-update-check, with resolved owner/group
64750:64750 and mode 0750. Its deployed.json is owned by that
same DynamicUser and has mode 0644. The signed candidate checker
uses a separate StateDirectory but still names the old directory
for its deployed.json input. The released apply-update.sh
publication helper explicitly rejects a symlink public directory.
These facts require a separate reviewed publication contract;
do not broaden source-tree permissions or invoke legacy recovery.

Recommended cutover design: a dedicated root-controlled version
projection directory, containing only version and immutable image
digest derived from the independently verified signed private
receipt and matching override. Publish atomically after candidate
acceptance, verify root ownership and exact contents, and point
the checker at that projection with a reviewed unit configuration.
The checker output remains in its own DynamicUser StateDirectory.
This is a proposed design, not an installed or qualified publisher.

Gateway job job_01M9F6NG4R00KTQCGZ2F0M75WH passed three actual
systemd credential fallback scenarios with the exact signed checker
in a network-isolated temporary DynamicUser unit. Synthetic deployed
0.5.29-hw overrode release 0.5.28-hw and VERSION 0.5.27-hw.
Removing deployed selected 0.5.28-hw; removing release as well
selected 0.5.27-hw. A mocked latest release 0.5.29-hw returned
the corresponding availability and auto_install=false in every
case. No production version inputs or service were changed.
Temporary unit and files removed. External lookup and actual
publication remain unqualified.

## Independent version projection integration

The QA-only module scripts/supervised-version-projection.py
publishes exactly a validated version and immutable digest.
Five root-only filesystem test groups and 91 supervisor tests
passed, as did the quality gate. Tested diff SHA256
bd7592d73d9513b6f0a7c2c805e72f96fd52cfab8a255cb366805d0b7399587a.
Published commit 31a8718f84b82614dda1462a0ec583033b08f96b.

Gateway job job_01M9F70SZN003279HCN5E8HYSD exit 0: a temporary
systemd DynamicUser consumed two sequential synthetic projections
through LoadCredential, using the exact signed 0.5.29 checker and
a mocked release lookup. Old 0.5.27 reported available=true;
new 0.5.29 reported available=false. No automatic installation.
The temporary namespace and unit were removed. Production
remained healthy with zero restarts; bridge message 1807 was
acknowledged at 07:32:06 Kyiv. No live metadata was changed.
The publisher still depends on caller serialization, independent
signature verification and accepted-pair evidence. Its QA namespace
restriction is intentional. Real checker deployment and actual
GitHub lookup remain unqualified.
