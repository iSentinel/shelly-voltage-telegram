# CT116 payload and registered trigger overlap

2026-12-06. Prior CI 47703449143 passed all four jobs.
Gateway job job_01M96M0WKA00E00160240QK19C read 113 trigger
control files and the registered trigger state from the verified
Debian template. Unincorp was empty; 21 file-trigger rules existed.

Job job_01M96M260X00PA4HQ92GVAA6ZT reacquired and verified all
31 exact V2 packages from authenticated indexes. Streaming the
data archives without extracting or executing their contents found
two registered path overlaps:

- /usr/lib/binfmt.d: python3.13-minimal; systemd/noawait.
- /usr/share/man: ten packages; man-db/noawait.

This compares non-directory payload paths only. It is not a full
dpkg trigger simulation; old file removal and explicit activation
from maintainer scripts require separate review.

Job job_01M96M4EV300P20GH9P65PX28Y read the template
systemd.postinst (SHA256
7a95419baad7f5e6cfa7a422ae8965e67a5b25f9c74fa6cb6596090c1c236793)
and the binfmt service and mount units. The binfmt trigger invokes
systemctl restart directly when the unit is not masked.
The policy-rc.d gate does not mediate that call. The service
requires /proc/sys/fs/binfmt_misc to be a mount point; its stop
action unregisters formats. The mount unit can mount binfmt_misc.

This is a concrete potential side effect and an unresolved
admission blocker, not evidence that the host was changed.
The template condition is not proof of guest namespace isolation.
Do not proceed with V1 installation until effective guest unit,
mount, namespace and trigger behavior are independently established.
A separate read-only guest inspection would need its own approval.
Do not mask or restart binfmt, change kernel registration, modify
host confinement or suppress triggers to make a test pass.
The original plan V1 remains immutable and unexecuted.
CT116 stayed stopped; host dpkg hash unchanged; scratch discarded.
