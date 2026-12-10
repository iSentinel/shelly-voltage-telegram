#!/usr/bin/env python3
"""Read-only retained SQLite history comparison for a disposable rehearsal.

Conservative: pruning or rollup replacement is HOLD, not silent data loss.
Only measurements, outage history and existing hourly aggregates are covered.
"""

import hashlib
import json
import math
import sqlite3
import stat
from contextlib import closing, contextmanager
from itertools import zip_longest

MEASURE = "SELECT id,ts,voltage,frequency,phase FROM measurements"
OUTAGE = "SELECT id,started_at,ended_at,phase FROM outages"
HOURLY = (
    "SELECT phase,hour_ts,samples,min_v,max_v,avg_v FROM hourly_aggregates"
)


@contextmanager
def snapshot(path):
    """Open an existing unlinked database, using one consistent snapshot."""
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("unsafe database path")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("BEGIN")
        if db.execute("PRAGMA quick_check").fetchall() != [("ok",)]:
            raise ValueError("database integrity failed")
        yield db
        linked = path.lstat()
        if (linked.st_dev, linked.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("database path replaced")


def append_row(digest, row):
    """Hash ordered typed rows without returning their contents."""
    raw = json.dumps(row, separators=(",", ":"), allow_nan=False).encode()
    digest.update(len(raw).to_bytes(8, "big"))
    digest.update(raw)


def prefix(before, after, query, ceiling, digest, compare):
    """Compare each original row and reject extra IDs inside its prefix."""
    sql = query + " WHERE id<=? ORDER BY id"
    count = 0
    for old, new in zip_longest(
        before.execute(sql, (ceiling,)), after.execute(sql, (ceiling,))
    ):
        if old is None or new is None or not compare(old, new):
            raise ValueError("retained history prefix changed")
        append_row(digest, old)
        count += 1
    return count


def outage_matches(old, new, bounds):
    """Allow only a previously open outage to close in the attempt window."""
    if old == new:
        return True
    if old[:2] != new[:2] or old[3] != new[3] or old[2] is not None:
        return False
    ended = new[2]
    return (
        type(ended) in (float, int)
        and math.isfinite(ended)
        and max(old[1], bounds[0]) <= ended <= bounds[1]
    )


def aggregates(before, after, digest):
    """Require every existing hourly aggregate to retain its exact values."""
    count = 0
    for row in before.execute(HOURLY + " ORDER BY phase,hour_ts"):
        current = after.execute(
            HOURLY + " WHERE phase=? AND hour_ts=?", row[:2]
        ).fetchall()
        if current != [row]:
            raise ValueError("retained hourly aggregate changed")
        append_row(digest, row)
        count += 1
    return count


def maximum(db, query):
    """Use the largest retained ID, not a mutable row count."""
    row = db.execute(
        "SELECT COALESCE(MAX(id),0) FROM (" + query + ")"
    ).fetchone()
    if type(row[0]) is not int or row[0] < 0:
        raise ValueError("invalid history boundary")
    return row[0]


def compare_history(before, after, bounds):
    """Return only retained-prefix digest and counts; never raw rows."""
    if (
        len(bounds) != 2
        or any(
            type(x) not in (int, float) or not math.isfinite(x) for x in bounds
        )
        or not 0 < bounds[0] <= bounds[1]
    ):
        raise ValueError("invalid closure window")
    digest = hashlib.sha256(b"svt-history-prefix-v1")
    counts = {}
    for query, name, compare in (
        (MEASURE, "measurements", lambda a, b: a == b),
        (OUTAGE, "outages", lambda a, b: outage_matches(a, b, bounds)),
    ):
        ceiling = maximum(before, query)
        append_row(digest, (name, ceiling))
        counts[name] = prefix(before, after, query, ceiling, digest, compare)
    append_row(digest, ("hourly_aggregates",))
    counts["hourly_aggregates"] = aggregates(before, after, digest)
    return dict(history_sha256=digest.hexdigest(), counts=counts)


def inspect(before, after, bounds):
    """Compare two read-only snapshots; caller establishes their provenance."""
    with snapshot(before) as old, snapshot(after) as new:
        return compare_history(old, new, bounds)
