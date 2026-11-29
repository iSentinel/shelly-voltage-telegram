# Base image and Debian font artifact review

2026-11-28. QA evidence only; not a release lock.

Pinned Docker Hub base index:
sha256:2d44738ebf4ce5f63b9d9ea871e9c7cfdc0426f7b0c97cac915fd88ded1d86bb

Verified actual registry index, manifests and configs by digest.
Both configs advertise Linux, expected architecture and Python
3.13.18; four layers per platform. Layer bytes and actual ARM64
runtime glibc were not inspected in this review.

| Platform | Manifest SHA256 | Config SHA256 |
| --- | --- | --- |
| amd64 | aaf08c5490d52cd92bc27142a5215b1e47355a5eaf9adfad2a0fbc022d0b5490 | bdfc738a8a869292ec1b01f1b8e620db533e09d1fe68fe980a7118b22dae9cec |
| arm64 | 7b58e4266b99c869d2225c050345f7c7fec255d9e3baeca19ea7de9411411c91 | 03e07c1a31b1330bcca830eb9ca263608aef404b6581281e3e4b1ee401dcf4d4 |

Debian snapshot 20261027T000000Z (the timestamp in the historical
image's commented source) supplied three InRelease documents.
All three passed gpgv with the development host's installed Debian
archive keyring.

| Suite | InRelease SHA256 |
| --- | --- |
| trixie | 0584fba32e13e0ab8285fb16c27adea1ec03a73669c18702821094fd6ca86675 |
| trixie-updates | 3b036a4df7cfa529e65f718aaec07c6d126ccdfe6782db0df815d5d06ec7ea76 |
| trixie-security | dfab8e28ea58bbf3bc3840bbd099d3e52ed44f72e447220e0b1b7c12ab0c0baf |

The updates and security metadata expired on 2026-11-02.
Signature validity is not current freshness. No APT validity
check was disabled, and no host source or package was changed.

Downloaded both trixie main binary Packages.xz indexes and
verified exact length and SHA256 against the signed InRelease.
Both indexes list identical architecture-independent DEBs:
fonts-inter 4.1+ds-1 and fonts-noto-core 20201225-2.
Downloaded the two unique artifacts, verified exact size/hash
against those indexes and read package/version/architecture with
dpkg-deb -f (no installation or maintainer script execution).
The adjacent JSON records exact index hashes, package hashes,
paths and declared dependency fields.

Protected raw snapshot evidence:
 /var/tmp/svt-apt-snapshot-review.4DMrHi
font-index-review.json SHA256:
150cd039a7813d27b34bdbe7fb02166839ed1bd2ffde592cb172d85215f909c7

No complete APT dependency closure, current security assessment,
actual ARM64 base layer inventory or full reproducible build is
claimed. Next qualify complete base/package dependencies and
define an explicit reviewed snapshot freshness policy; do not
silently disable expiry checks. No release, signing, deployment
or repetition of blocked integrated trials.

## Base layer and declared font dependency closure

2026-11-28. Exact #512 and narrow #472 CI 8/8 PASS.

Downloaded all four compressed layers per platform from the
pinned Docker Hub manifests. Verified compressed lengths and
SHA256 and independently hashed the decompressed streams against
all eight config DiffIDs. Inspected dpkg status without extracting
or executing image contents. No relevant status whiteout was found.
Each base contains 87 installed Debian packages, with libc6
2.41-12+deb13u4 on both architectures. This confirms the base
package metadata satisfies the selected wheels' manylinux glibc
ceiling, not actual native imports or loader compatibility.

Base inventory SHA256:
07ec1919b3837db01452c6c56aa6ca0a69d16c6243782135d2d7ebf3ae47d555
Protected downloaded layer evidence:
 /var/tmp/svt-base-layer-review.1kaRJS

The historical signed trixie main indexes identify three font
packages: fonts-inter 4.1+ds-1, fonts-noto-core 20201225-2 and
fonts-noto-mono 20201225-2. The only declared Depends edge is
core -> mono. No Pre-Depends or Recommends in these records.
An initial conservative assertion rejected the presence of Breaks
fields; reviewed the actual five clauses per target against the
combined base and font versions using Debian version comparison.
No applicable conflict was found. All three exact DEBs match the
signed indexes' size and SHA256. New mono artifact SHA256:
7636f002caeb4a4082f69e2d9b8eb89da6c50b9c67f55db84e68638049b06006

Expected amd64 package name/version/architecture set (87 + 3)
exactly matches all 90 packages in the historical local image
inventory. No extras or omissions. Expected arm64 count is also
90, but no new arm64 runtime image has been built. This is the
declared font closure on the exact base, not a full APT solver
transaction, reverse dependency review, maintainer-script
execution or security upgrade qualification.

Font closure SHA256:
abc197289d5fe087675ca4c08702fe6df324b8445612ef0fd36b510ab6affe06

## Snapshot freshness decision boundary

Independently retrieved snapshot 20261127T000000Z on 2026-11-28.
Three InRelease signatures verified with the host Debian keyring.
Stable trixie has no Valid-Until; updates and security are
unexpired at observation, until 2026-12-03 20:15:07 UTC and
21:03:36 UTC respectively. This newer snapshot is a candidate
for further review, not an approved build input set.

Freshness evidence SHA256:
e353544439acde70de5875086cc2a78004b872195100b076e32aad85d67c3a32
Raw metadata and gpgv logs:
 /var/tmp/svt-apt-freshness-review.0jqKdx

Proposed admission rules: select an explicit immutable timestamp
and trusted archive keyring; verify signed codename, dates and
architecture/index hashes; require unexpired updates/security
metadata at build admission; for stable metadata without expiry,
require separately reviewed recency and upstream release identity.
Recheck freshness at use, reject missing or expired required
metadata, and do not disable validity checks to obtain a PASS.
Historical expired metadata can support archival artifact identity
only, not new release freshness. New snapshot index/package
resolution, comparison of base versions with security updates,
dependency artifact provenance, native execution and full release
build remain required. No vulnerability-clearance claim. No APT
configuration, package installation, image build, deployment,
or retry of blocked integrated qualification.

## Fresh snapshot version gaps and candidate upgrade artifacts

2026-11-28. Exact #513 and narrow #472 CI 8/8 PASS.
Reverified all three InRelease signatures and expiry and downloaded
six main package indexes for amd64/arm64 from snapshot
20261127T000000Z; all sizes and SHA256 match the signed indexes.

Compared the 87 exact base packages and three fonts per target
with the snapshot using Debian version ordering. Both targets:
77 current versions, 13 upgrades available, six packages with
newer versions in trixie-security, zero missing package names,
83 exact old versions still present. These are version gaps,
not CVE counts or proof of vulnerability clearance.

The six security-suite gaps are apt, libapt-pkg7.0, libzstd1,
login.defs, passwd and zlib1g. Seven additional upgrades are
base-files, libc-bin, libc6, libssl3t64, openssl,
openssl-provider-legacy and tzdata.

Downloaded the newest selected versions of all 13 packages
and the three font packages on each architecture: 32 platform
entries and 27 distinct DEB files. Verified actual sizes and
SHA256 against the signed index records, and Package, Version,
Architecture from dpkg-deb control metadata. No package scripts
executed and no installation.

Read the exact dpkg status from the previously verified base
layers, rechecked its hash, and overlaid the selected DEB
control metadata in memory. Using apt_pkg Debian relationship
parsing and version comparisons (including virtual Provides
and alternative dependencies), reviewed the proposed 90-package
final set on each architecture. All declared Depends and
Pre-Depends groups are satisfied, no applicable Breaks or
Conflicts found. AMD64: 144 Depends, 69 Pre-Depends, 131 Breaks,
23 Conflicts. ARM64: 144, 69, 134, 23 respectively. This is a
static final-set relationship review, not an APT solver plan,
package installation order, maintainer-script or runtime test.

Evidence:
- version-gap-review.json SHA256 aca09e6d3ff6c6c6ae076041cab09c866f66bf0ad3fab6449ef2ddfb0ed381ad
- upgrade-artifact-review.json SHA256 bc9ac82ce083b7eb559be0e3f11bd8323b5a57471d2032d8f189defa4a21fb83
- static-relationship-review.json SHA256 02f5ff815e4efccf890de4fd33bf8c2e86f260ef4b8b37dde9dc807f9a6c502b

Protected raw artifacts: /var/tmp/svt-apt-upgrade-artifacts.93liz9
The previous base is not current against this snapshot. The
reviewed newer set is a proposed build input, not an approved
release lock. Next review an isolated APT transaction plan
and complete immutable build inputs, freshness at use, native
multiarch runtime and security assessment. Dockerfile and
production remain unchanged. Earlier blocked integrated trials
were not repeated. Narrow .29 approval remains separate.

## Isolated APT transaction simulation

2026-11-28. Exact #514 and narrow #472 CI 8/8 PASS.
Host apt-get 3.0.4 simulated the exact local DEB inputs using
separate temporary APT configuration, empty sources and package
lists, and copies of the original base dpkg status for each
target. Explicit target architecture, no-download, no-remove,
no-install-recommends and simulation mode. No host package
installation, sources modification or maintainer-script execution.

Both targets independently resolved 13 upgrades and three new
font packages, zero removals. Parsed all 16 Inst and 16 Conf
records per target and matched package names, versions and
architectures against the verified artifact manifest. Base
status hashes remained unchanged. Negative simulation omitting
fonts-noto-mono refused on both targets with exit 100.

Transaction evidence SHA256:
1e0249e8950fcf64abc4593c1a53e2fc678269a4b1469470a3af4b0470a3fa58
Original isolated simulation directories and logs:
 /var/tmp/svt-apt-plan-review.S9KTaV
Retained positive and negative logs adjacent to this README.

build-input-review.json combines the reviewed base layer,
Debian artifact, Python wheel and evidence hashes. It is a
review-only input index, not a complete release lock or a
build authorization. No actual APT transaction, native ARM64
execution, full build, runtime acceptance or vulnerability
clearance is claimed. Host APT 3.0.4 differs from the base's
initial 3.0.3; solver compatibility inside each actual image
remains to be checked. Freshness must be rechecked at use.
No Dockerfile or production change; earlier blocked integrated
trials were not repeated.

Next: design the full build input consumption and provenance
review using the verified byte sets, recheck freshness, and
qualify native execution and full build before signing.

## Deterministic platform-specific build input staging

2026-11-28. Exact #515 and narrow #472 CI 8/8 PASS.
New QA CLI scripts/qa-stage-report-build-inputs.py stages local
reviewed bytes only, without Docker, package installation or
network access. It binds the fixed build-input manifest and
source-scope manifest hashes, verifies all ten linked evidence
files, checks the exact 29 original build inputs and retains
26 runtime files. Each platform bundle includes 16 DEBs, eight
wheels, a hash-pinned requirements lock and an input manifest.
The base layer identities are recorded, not embedded.

Usage on the development host (output must not already exist):

    python3 scripts/qa-stage-report-build-inputs.py --arch amd64 \
        --scope /var/tmp/svt-report-ack-scope.5Yic9k/scope-review.json \
        --debs /var/tmp/svt-apt-upgrade-artifacts.93liz9 \
        --wheels /var/tmp/svt-wheel-review.dpEiTf/wheels \
        --output /var/tmp/report-amd64-inputs.tar

Repeat with arm64 and a distinct output filename. Output is a
QA artifact, not an executable Docker build context: no Dockerfile
is included and no build or deployment permission is conveyed.
The fixed source scope is retained externally on the development
host; this CLI cannot qualify an arbitrary future source revision.

Eight focused unit tests PASS: exact bytes, changed content,
incorrect length, absent/symlink input, unsafe filename,
deterministic archive, long filename and existing output refusal.
An initial Ruff overlength error was corrected. First real
staging exposed the USTAR filename limit for a wheel; switched
to deterministic PAX with fixed metadata and added the long-name
regression. No partial published archive survived the failure.

Actual full sets staged twice per target, archives byte-identical
within each architecture. Independently inspected 52 regular
members per archive and matched all 51 manifest-listed file
hashes. Missing DEB directory refused without output.
AMD64 archive SHA256:
82a852e1ad112d0fb20b5d74372cb8f097201ff9dc2f4f00faba3ddf831b8ba6
ARM64 archive SHA256:
834d08430354578e9dd8db59748c1743dda1c2c52b601001e1b092299eb3765f
Staging review SHA256:
56d39da62e3e8d0e65087b9f67593e309cb05bcb6976eab3ccad613b416165f5
Protected raw archives:
 /var/tmp/svt-report-build-context.ThYU21

Next: review a separate offline QA build recipe consuming
only the verified platform bundle and exact base identity;
recheck snapshot freshness at use. Actual APT installation,
native runtime, full multiarchitecture build, security assessment
and signing remain open. No release Dockerfile, production,
historical START profile or frozen narrow .29 changes.
Previously blocked integrated trials were not repeated.

## Offline QA build recipe and exact contexts

2026-11-28. Exact #516 and narrow #472 CI 8/8 PASS.
Added a separate offline-Dockerfile.template, context preparation
CLI and before/after package inventory verifier. The production
Dockerfile and reviewed runtime source bytes are unchanged.

The preparation CLI checks the fixed staging review hash,
exact input archive size and SHA256, unique ordinary members,
platform, manifest and all 51 payload hashes. It renders the
exact per-platform base manifest digest, expected base status
hash and final 90 Debian name/version/architecture identities.
Both retained base layer sets contain pip 26.2.2 as their sole
Python distribution; the expected final Python metadata set is
eight application packages plus pip.

The recipe uses read-only BuildKit context mounts rather than
COPY layers for DEB and wheel inputs. It proposes network-none
RUN steps, empty APT sources/lists, local DEBs with no-download
and no-remove, binary-only pip with no-index and require-hashes,
pip check and exact installed metadata comparison. It retains
the non-root runtime user and command. The QA/source labels
identify this experimental recipe, not a signed release or
a full source/build provenance assertion. Native imports and
maintainer scripts have not been exercised. The network-none
RUN setting does not establish offline base/frontend resolution.

Six new focused tests and eight staging regressions PASS;
quality gate PASS after correcting two overlong digest lines.
Two contexts per platform generated byte-identically, each
55 regular members. All 51 original payload hashes independently
matched; incorrect platform bundle refused without output.

AMD64 context SHA256:
9d9ff61a6ae5db01e0ee13068f596c5cbf9402f282bfe9ff59addede2dc52001
ARM64 context SHA256:
3b8157c4fa4693e915b6aaaa110d8774fc782268eeaa2dfe827504e87c18d2de
Recipe review SHA256:
cbf6af836f6f7bb70c2b1fdfa3c1b09c53fede0f442e3985693a55f9b514dd06
Protected raw contexts: /var/tmp/svt-offline-recipe-review.6uTyjT

Preparation example (not a build command):

    python3 scripts/qa-prepare-offline-build-context.py --arch amd64 \
        --bundle /var/tmp/svt-report-build-context.ThYU21/amd64-a.tar \
        --output /var/tmp/report-amd64-qa-context.tar

Reverified three exact snapshot InRelease signatures, codenames
and dates. Updates/security remain unexpired at observation,
until 2026-12-03 20:15:07/21:03:36 UTC respectively. Stable
recency policy is still unapproved; recheck all freshness at use.

Read-only QA LXC114 discovery: Docker 26.1.5 amd64, Buildx
plugin absent, both exact pinned base config IDs not loaded
as standalone images, 1.1 GiB available, loopback only and no
running containers. No builder setup, load or execution was
attempted. Embedded BuildKit capability is not established.
Next qualify a separate isolated builder, exact local base
resolution and available space; then actual QA package
installation and image inventory checks before native/runtime
qualification. No production change, release, signing or
repetition of previously blocked integrated trials.

## Offline base OCI layout staging and builder readiness

2026-11-28. Exact #517 and narrow #472 CI 8/8 PASS.
Read-only QA114 discovery: Docker 26.1.5 amd64 overlay2,
legacy builder selected by the CLI, no Buildx or standalone
BuildKit binaries, no exact standalone base config IDs, and
no visible binfmt_misc registrations. Embedded BuildKit has
not been executed or qualified. Available space approximately
1.1 GiB; no running containers, loopback only. No builder
configuration or guest packages changed.

Added scripts/qa-stage-offline-base-layout.py, a non-executing
OCI archive preparation CLI. It binds the retained original
multiarch index digest, exact platform manifest, original
config, four compressed layers and four expanded DiffIDs.
Each output contains a newly generated single-platform index
and OCI layout marker, plus six original digest-addressed
blobs. The new index is not the upstream multiarch index;
the original platform manifest and config bytes are unchanged.

Four new focused tests and 14 existing context/staging tests
PASS; quality gate PASS. Both platform archives generated
twice with byte-identical output. Independent archive review
checked eight regular members per archive, all six descriptor
sizes and digests and all four expanded layer DiffIDs. Original
manifest, config and compressed layers match retained inputs
byte for byte.

AMD64 archive SHA256:
d72e07356e597f7f0511a7e6dc6d2edf5af0c240e4fbd514ca6704c176e1d9b7
ARM64 archive SHA256:
773a58e94acedd6799e0ff7ea135ed8587c73b568c1b97f9ab310bd9bea5db26
Review SHA256:
331cc242444a05568348b5f32d104bee798bfa739399c2656c0d7295bad32fbe
Protected raw archives: /var/tmp/svt-base-layout-review.AMtKZx

Next: qualify an isolated compatible builder with sufficient
storage, explicit offline local OCI resolution that preserves
platform manifest identity, and a reviewed native/emulated
platform strategy. Current recipe FROM still references the
registry digest; the layout is an input artifact, not proof
that the builder resolves this reference offline. No Docker
load, builder install, image build, runtime execution or
deployment was attempted. Earlier blocked integrated trials
were not repeated. Frozen narrow .29 remains separate.

## Actual embedded builder capability and OCI resolver probe

2026-11-28. Exact #518 and narrow #472 CI 8/8 PASS.
Verified docker-buildx 0.13.1+ds1-3 amd64 against the
previously signed trixie snapshot index; downloaded exact
DEB, checked size and SHA256, extracted without installing
the package or running its maintainer scripts. The verified
plugin binary was transferred to a private temporary
DOCKER_CONFIG on isolated QA114, not a system plugin path.

The temporary Buildx CLI works and inspect default reports
the Docker driver running with BuildKit v0.0.0+unknown.
Reported platforms: amd64, amd64/v2, amd64/v3 and 386;
ARM64 not advertised. The isolated QA has only loopback and
no running containers. No daemon configuration changed.

Executed one minimal independent resolver probe using the
verified AMD64 local OCI layout, exact platform manifest,
network-none, pull=false, and local output. Dockerfile:
FROM named context, FROM scratch, COPY one os-release file.
No RUN instruction, app source, package installation or
application launch. Probe refused with exit 1:
unknown scheme oci-layout: not found.
The intended output file is absent. The embedded backend
is therefore not qualified for the reviewed offline recipe.
No alternate resolution or integration trial was attempted.
The probe may have created ordinary builder cache; existing
historical artifacts were not removed. Available space fell
to approximately 914 MiB after staging and probe.

Evidence: builder-capability-review.json, original probe log
and backend inspection log adjacent to this README. Raw
DEB and extracted plugin: /var/tmp/svt-buildx-review.IjmtMS.
QA temporary plugin, OCI data and probe:
 /var/tmp/svt-buildx-cli-review.FASTLm

Next: qualify a compatible standalone BuildKit backend and
sufficient isolated storage, with reviewed artifact integrity
and explicit local OCI resolution. ARM64 needs a supported
native or emulated platform strategy. The stable snapshot
recency policy remains open. No actual application build,
runtime qualification, release, signing, production change
or repetition of earlier blocked integrated trials.

## Standalone BuildKit provenance and AMD64 OCI resolver qualification

2026-11-28. Exact #519 and narrow #472 CI 8/8 PASS.
Selected upstream BuildKit v0.35.1 (published 2026-11-19).
Downloaded four AMD64 assets: archive, SLSA provenance,
SBOM and Sigstore bundle. All exact sizes and SHA256 values
matched GitHub release metadata. Cosign 3.0.6 verified the
archive's SLSA v1 attestation with the exact reusable workflow
identity and issuer, source repository moby/buildkit, tag
refs/tags/v0.35.1 and commit 412cc86ad3c4252b82e929f9b1b1ad167376ded8.
The tag object a8968b7a0ed010b1db5a65e09f1b1990c205cbe3
resolves to that commit. The tagged upstream workflow pins
docker/github-builder bake.yml at cbc9d42f8c89a55623392aadd03600965b80e963.
The signed statement matches published provenance and binds
the archive digest. SBOM bytes were hash-verified, not
independently signed or assessed for vulnerability clearance.

Extracted only buildctl, buildkitd and buildkit-runc; verified
binary hashes after transfer into a private QA114 directory.
Both BuildKit binaries report the expected release and commit.
Standalone daemon used a private Unix socket and state directory,
native snapshotter, normal process sandbox and OCI worker; no
containerd worker. Worker network host is the isolated LXC
namespace (only loopback); the probe requested network-none.
No LXC or host security settings were changed.

First independent COPY-only resolver probe resolved the
original local AMD64 OCI manifest and loaded all four compressed
layers, then failed because /run/user/0 was absent. Corrected
only the temporary XDG_RUNTIME_DIR in the private QA directory.
Second probe resolved the same manifest, extracted all four
layers and copied one file to local output with exit 0.
Independent comparison against original layer 0 confirmed
the exact 286-byte /usr/lib/os-release, SHA256
e249e69c32d81350fdd6b05ac5575255f14e380ba14b8454acea14e49f088bfa.
Daemon stopped after both attempts; final no standalone
buildkitd process, no running Docker containers, loopback only.

Evidence under standalone-builder/: original first and retry
logs, Cosign result, final state and review.json. Protected
upstream assets: /var/tmp/svt-standalone-buildkit-review.RJavcN.
QA state: /var/tmp/svt-standalone-builder-qa.XW9PzV.
Native snapshotter consumed space; 346140672 bytes (331 MiB)
remain. No historical artifacts deleted. This is a storage
blocker for the full package-installation build, not a
resolver failure. ARM64 still not advertised. No RUN step,
app build, package installation, runtime, signing, release
or production change. Earlier blocked integrated trials
were not repeated. Next: provide adequate isolated storage
and review exact recipe binding to local OCI context, then
actual package installation and build checks, separately
from runtime acceptance. Recheck snapshot freshness at use.

## Exact local OCI recipe binding

2026-11-28. Exact #520 and narrow #472 CI 8/8 PASS.
New non-executing QA CLI qa-bind-offline-oci-context.py binds
the fixed recipe, OCI layout and standalone builder review
hashes. It accepts only the exact reviewed context and base
archive bytes for the selected platform. It replaces the
single original FROM line with FROM qa-reviewed-base and
adds a local-oci-binding.json record of the exact base
manifest, required OCI layout name and frontend option.
All other 54 original context members remain byte-identical.

Five focused tests and 18 related regressions PASS. Actual
contexts generated twice per platform and independently
compared: 56 regular members each, one changed recipe,
one added binding record, 54 unchanged original files.
Wrong-platform input refused without producing an archive.

AMD64 context SHA256:
64c8fc7750d89ae2c9df5164590a5e490c6ba95a43a03ab0b202fe4e7a42e5bf
ARM64 context SHA256:
6cdde0958520a7d26614f9f32134e6e2b39dab4275848948d30f6c9440050313
Binding review SHA256:
f688cc09f7c70ac4fd59ba1fb37078ab1455661ff023eafea0c35eb2559306e0
Protected archives: /var/tmp/svt-local-oci-binding.fczZOu

This is a recipe binding record, not an executable launch
authorization. A future builder invocation must explicitly
supply the recorded local OCI layout and exact frontend option
in an isolated offline environment; a bare named FROM may
otherwise resolve through a registry. Only the independent
AMD64 COPY-only resolver has been qualified. ARM64 execution,
actual RUN and inventory checks remain open.

Rechecked the three signed snapshot InRelease identities and
expiry; updates/security unexpired at observation. Stable
recency policy remains unapproved. Recheck at actual build use.

Read-only storage audit: QA114 4 GiB rootfs, 331 MiB available;
temporary standalone state 459 MiB. Proxmox local-lvm thin
pool approximately 1.02 TiB available (data 38.86%, metadata
1.58%). Proposed separate 8 GiB QA workspace or expansion
of QA114 rootfs to 12 GiB after owner authorization and
backup review. No storage changes or historical cache deletion
made. No app build or repetition of blocked integrated trials.

## Measured input sizes and QA capacity decision

2026-11-29. Exact #521 and narrow #472 CI 8/8 PASS.
Read the actual verified base tar regular-member sizes, DEB
Installed-Size control fields and wheel ZIP expanded sizes
for both architectures, rechecking compressed artifact hashes.
Capacity planning formula: four times the sum of those three
sizes, plus twice the bound context size, plus 1 GiB reserve.
This is a heuristic planning estimate, not a measured build
peak or guaranteed upper bound.

| Target | Base regular bytes | DEB installed-size bytes | Expanded wheel bytes | Estimated workspace bytes |
| --- | ---: | ---: | ---: | ---: |
| amd64 | 118351534 | 110192640 | 19890704 | 2142909176 |
| arm64 | 143551804 | 121759744 | 22991225 | 2300086996 |

The actual previous native COPY-only probe state occupied
480735232 allocated bytes. QA114 rootfs remains 4 GiB with
346140672 available bytes, 92% used. Thin pool has
1096108121 KiB available at observation (38.87% used).
Recommend a separate 8 GiB QA workspace rather than deleting
historical evidence or irreversibly expanding rootfs. This
requires owner authorization and a reviewed storage setup.
No capacity or guest configuration change performed.

Independently rechecked both 56-member bound context archives,
51 payload hashes per target, exact recipe and binding, and
all six original OCI descriptor sizes/hashes per target.
Reverified three snapshot InRelease signatures and expiry.
Updates/security remain unexpired; stable recency policy is
not approved. Previous AMD64 COPY-only resolver qualification
does not establish successful RUN or application installation.
ARM64 resolver/runtime remains unqualified.

Capacity review SHA256:
c06de78492d8d1adeb9a3d4bf0a35371fce886662215c3dd5aa8feb36c5ac643
Admission review SHA256:
44f281da6a7f8b6e1841174ed52f3a2c62a87911b80b1742c700629717755af5
Raw evidence: /var/tmp/svt-build-capacity-review.myr1Qx

Build admission BLOCKED_STORAGE_AND_APPROVAL. Next substantive
step is owner-authorized workspace provisioning, followed by
freshness and actual AMD64 offline build checks. Do not treat
additional static review as successful application build.
No build, production change, signing, release or repetition
of previously blocked integrated trials.
