# VM118 offline installation preparation

Status: preparation only, not authorization to install.
Prerequisite: actual installer screen confirmed by owner.

Proposed minimal Debian 13 installation in the dedicated VM:
use only the verified netinst ISO, no network mirror, no NIC,
no external package downloads, no desktop environment, no SSH
server or optional services unless explicitly required and approved.
Use the single identified 32 GiB virtual disk only. Confirm the
installer's disk inventory before any partitioning; stop on any
additional disk or unexpected device. Propose guided whole-disk
partitioning with all files in one partition. This is destructive
only to the dedicated QA disk and needs explicit approval.

Account credentials must be entered privately by the owner;
do not record passwords in repository, chat transcripts or logs.
Confirm the installer permits an offline base installation before
committing changes. If it requests network access or a missing
package, stop rather than connecting a NIC or adding an unverified
source. No production credentials or production data.

An exact installation plan must establish console control method,
locale, accounts, disk selection, partitioning, bootloader target,
installation completion, and transition to disk boot. Do not
automatically reboot into the ISO after installation. Obtain
separate approval for any media or boot-order changes not covered
by the final approved plan.

After an approved installation, collect actual package inventory
and re-resolve dependencies against the installed VM baseline.
Do not reuse CT116's package manifest as an exact VM manifest.
No runtime Docker start or production migration is authorized.
