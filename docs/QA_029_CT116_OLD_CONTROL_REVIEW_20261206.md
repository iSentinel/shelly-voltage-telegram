# CT116 old maintainer control and runtime hook review

2026-12-06. Prior CI 47702959420 completed successfully on
f8028309048b170c9dcd5bea4a12b3bd0923a4ab.

Gateway job job_01M96KN08Q00JGFDDND9NFY07R extracted and read
all 16 existing maintainer control files for the six upgrades from
the SHA256-verified template. No scripts were executed.
Normal Python upgrade paths remove package bytecode and compile
installed sources. The requests hooks use py3clean/py3compile.
CA certificate paths use debconf, update the local trust store,
and schedule certificate triggers. Removal/purge branches are not
part of the proposed transaction.

The Python minimal postinst also conditionally calls update-binfmts.
Job job_01M96KP5AS00CTDD6XGACAEFKR found no update-binfmts
executable in the inspected template paths and no binfmt-support
package record. It found a systemd binfmt declaration and three
Python runtime hooks. Job job_01M96KPZFV003Q3EYP1CMNW3MS
read the public_modules.rtinstall, public_modules.rtremove,
ifupdown2.rtupdate and python3.13.conf files: bytecode compilation,
cleanup and a Python interpreter registration declaration.

These are static observations about the template, not proof of
guest execution or shared-kernel isolation. Before any installation,
verify actual helper paths, effective hooks, new package controls
and trigger behavior. Abort if binfmt registration or uncontrolled
host-affecting actions cannot be excluded. Do not change host binfmt
or disable existing guest hooks to make the transaction pass.
Plan V1 and its approval requirement remain unchanged.
