#!/usr/bin/env python3
"""db_backup.py -- kit-owned local backup of the kit DB (verb `backup`).

Owner data stays on the owner's machine: copies live in
<crew dir>/backups/kit_life-YYYYMMDD-HHMMSS.db (local time; -2, -3 on a
name clash; legacy kit_life-YYYYMMDD.db still listed/restorable), nothing
leaves the host. A copy is never overwritten by a later one.
Every copy goes through SQLite's online backup API (WAL-safe; see
db_snapshot.py for why a file copy is never used), lands in a temp file,
passes PRAGMA integrity_check, then is renamed into place atomically.

  backup run [--force]             copy; skip when DB unchanged
  backup list                      date, size, integrity of each copy
  backup restore <YYYYMMDD-HHMMSS | YYYYMMDD> [--allow-version-change]

No timer: the agent calls it before hand repair / bulk edits, and the kit
calls require_copy() right before its own data-losing verbs.
Sidecar backups/state.json: last fingerprint (size+mtime of db and -wal).
Retention: newest 30 copies + newest copy of each of the last 8 Sundays
+ every copy younger than 24h; restore-pre-*.db newest 5.
stdlib only. ASCII source.
"""

import datetime
import json
import os
import re
import sqlite3
import sys
import time

import db_snapshot as S

KEEP_NEWEST = 30
KEEP_WEEKLY = 8
KEEP_HOURS = 24
KEEP_RESTORE_PRE = 5
NAME_RE = re.compile(r"^kit_life-(\d{8})(?:-(\d{6}))?(?:-(\d+))?\.db$")


def crew_dir(db_path):
    return os.path.dirname(os.path.realpath(db_path))


def backups_dir(db_path):
    return os.path.join(crew_dir(db_path), "backups")


def _now():
    """Local now. KIT_BACKUP_NOW=YYYYMMDD-HHMMSS / KIT_BACKUP_TODAY=YYYYMMDD
    (date only, real clock time) are test hooks."""
    v = os.environ.get("KIT_BACKUP_NOW")
    if v:
        return datetime.datetime.strptime(v, "%Y%m%d-%H%M%S")
    n = datetime.datetime.now()
    t = os.environ.get("KIT_BACKUP_TODAY")
    if t:
        d = datetime.datetime.strptime(t, "%Y%m%d")
        n = n.replace(year=d.year, month=d.month, day=d.day)
    return n


def _fingerprint(db_path):
    real = os.path.realpath(db_path)
    out = {}
    for tag, p in (("db", real), ("wal", real + "-wal")):
        try:
            st = os.stat(p)
            out[tag] = [st.st_size, st.st_mtime_ns]
        except OSError:
            out[tag] = None
    return out


def _state_path(bdir):
    return os.path.join(bdir, "state.json")


def _load_state(bdir):
    try:
        with open(_state_path(bdir), encoding="utf-8") as fh:
            d = json.load(fh)
            return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(bdir, st):
    os.makedirs(bdir, exist_ok=True)
    tmp = _state_path(bdir) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(st, fh, sort_keys=True)
    os.replace(tmp, _state_path(bdir))


def _stamp_of(name):
    return name[len("kit_life-"):-len(".db")]


def _sortkey(m):
    return (m.group(1), m.group(2) or "000000", int(m.group(3) or 1))


def copies(bdir):
    """[(stamp, path)] newest first; stamp is YYYYMMDD[-HHMMSS[-N]]."""
    try:
        names = os.listdir(bdir)
    except OSError:
        return []
    found = []
    for n in names:
        m = NAME_RE.match(n)
        if m:
            found.append((_sortkey(m), _stamp_of(n), os.path.join(bdir, n)))
    found.sort(reverse=True)
    return [(st, p) for _, st, p in found]


def _when(stamp):
    m = NAME_RE.match("kit_life-%s.db" % stamp)
    try:
        return datetime.datetime.strptime(m.group(1) + (m.group(2) or "000000"),
                                          "%Y%m%d%H%M%S")
    except (ValueError, AttributeError):
        return None


def prune(bdir, db_path, now=None):
    """Keep newest KEEP_NEWEST copies, the newest copy of each of the last
    KEEP_WEEKLY Sundays that has one, and every copy younger than KEEP_HOURS.
    Returns the pruned stamps. trash/ if the crew has one, else unlink."""
    now = now or _now()
    items = copies(bdir)
    keep = set(st for st, _ in items[:KEEP_NEWEST])
    last_sun = now.date() - datetime.timedelta(days=(now.weekday() + 1) % 7)
    for k in range(KEEP_WEEKLY):
        ymd = (last_sun - datetime.timedelta(days=7 * k)).strftime("%Y%m%d")
        for st, _ in items:                 # newest first
            if st[:8] == ymd:
                keep.add(st)
                break
    cutoff = now - datetime.timedelta(hours=KEEP_HOURS)
    for st, _ in items:
        w = _when(st)
        if w is not None and w > cutoff:
            keep.add(st)
    trash = os.path.join(crew_dir(db_path), "trash")
    pruned = []
    for st, p in items:
        if st in keep:
            continue
        if os.path.isdir(trash):
            dest = os.path.join(trash, "%s.%d" % (os.path.basename(p), int(time.time())))
            os.replace(p, dest)
        else:
            os.unlink(p)
        pruned.append(st)
    pre = sorted(n for n in os.listdir(bdir) if re.match(r"^restore-pre-[\d-]+\.db$", n))
    for n in pre[:-KEEP_RESTORE_PRE]:
        os.unlink(os.path.join(bdir, n))
    return pruned


def _new_path(bdir, now):
    base = "kit_life-%s" % now.strftime("%Y%m%d-%H%M%S")
    p = os.path.join(bdir, base + ".db")
    n = 2
    while os.path.lexists(p):
        p = os.path.join(bdir, "%s-%d.db" % (base, n))
        n += 1
    return p


def _make_copy(db_path, final):
    """backup API -> temp file -> integrity_check == ok -> atomic rename."""
    bdir = os.path.dirname(final)
    os.makedirs(bdir, exist_ok=True)
    tmp = final + ".partial"
    for p in (tmp, tmp + "-wal", tmp + "-shm", tmp + "-journal"):
        if os.path.lexists(p):
            os.unlink(p)
    src = S._ro_conn(db_path)
    try:
        dst = sqlite3.connect(tmp)
        try:
            S._backup(src, dst)
            dst.execute("PRAGMA journal_mode=DELETE;")
            ok = S.integrity(dst)
        finally:
            dst.close()
    except Exception:
        for p in (tmp, tmp + "-wal", tmp + "-shm", tmp + "-journal"):
            if os.path.lexists(p):
                os.unlink(p)
        raise
    finally:
        src.close()
    if ok != "ok":
        os.unlink(tmp)
        raise S.SnapshotError("copy failed integrity_check: %s" % ok)
    os.replace(tmp, final)


def run(db_path, force=False):
    """Returns (status, detail): status in ok | skip. Raises on failure."""
    real = os.path.realpath(db_path)
    if not os.path.isfile(real):
        raise S.SnapshotError("no database at %s" % real)
    bdir = backups_dir(db_path)
    st = _load_state(bdir)
    fp = _fingerprint(db_path)          # taken BEFORE the copy: a write during
    have = copies(bdir)                 # the copy makes the next run copy again
    if (not force and have and st.get("fingerprint") == fp
            and st.get("newest") == have[0][0]):
        return "skip", have[0][0]
    now = _now()
    os.makedirs(bdir, exist_ok=True)
    final = _new_path(bdir, now)
    _make_copy(db_path, final)
    st = _load_state(bdir)
    st.update({"fingerprint": fp, "newest": _stamp_of(os.path.basename(final)),
               "last_ok": time.strftime("%Y-%m-%dT%H:%M:%S")})
    _save_state(bdir, st)
    pruned = prune(bdir, db_path, now)
    return "ok", "%s pruned=%s" % (os.path.basename(final), ",".join(pruned) or "-")


class BackupRequired(ValueError):
    """The safety copy could not be made; the guarded operation must stop."""


def require_copy(db_path, what):
    """Fresh forced copy right before a data-losing kit operation. Raises
    BackupRequired (a ValueError, so the verbs' own error path reports it)
    when the copy cannot be made: nothing is changed and the caller stops."""
    try:
        run(db_path, force=True)
    except (S.SnapshotError, sqlite3.DatabaseError, OSError) as e:
        raise BackupRequired("%s refused: could not take a safety backup first (%s); "
                             "nothing was changed" % (what, e))


def list_copies(db_path):
    rows = []
    for d, p in reversed(copies(backups_dir(db_path))):
        try:
            c = S._ro_conn(p)
            try:
                ok = S.integrity(c)
            finally:
                c.close()
        except (sqlite3.DatabaseError, S.SnapshotError) as e:
            ok = "ERR: %s" % e
        rows.append((d, os.path.getsize(p), ok))
    return rows


def restore(db_path, ymd, allow_version_change=False):
    if not re.match(r"^\d{8}(-\d{6}(-\d+)?)?$", ymd):
        raise S.SnapshotError("expected YYYYMMDD-HHMMSS or YYYYMMDD")
    bdir = backups_dir(db_path)
    snap = os.path.join(bdir, "kit_life-%s.db" % ymd)
    if not os.path.isfile(snap):
        snap = None
        if len(ymd) == 8:                   # newest copy of that day
            for st, p in copies(bdir):
                if st[:8] == ymd:
                    snap = p
                    break
        if snap is None:
            raise S.SnapshotError("no copy for %s" % ymd)
    base = "restore-pre-%s" % time.strftime("%Y%m%d-%H%M%S")
    pre = os.path.join(bdir, base + ".db")
    n = 2
    while os.path.lexists(pre):             # two restores in one second
        pre = os.path.join(bdir, "%s-%d.db" % (base, n))
        n += 1
    r = S.restore(snap, os.path.realpath(db_path), pre,
                  allow_version_change=allow_version_change)
    # Leave no stale side files: the destination was written through SQLite,
    # so after the last connection closed a clean close removes -wal/-shm; a
    # truncating checkpoint makes that explicit.
    c = sqlite3.connect(os.path.realpath(db_path), timeout=5)
    try:
        c.execute("PRAGMA wal_checkpoint(TRUNCATE);")
    finally:
        c.close()
    prune(bdir, db_path)
    return r


def cli(db_path, argv):
    sub = argv[0] if argv else "run"
    if sub in ("--help", "-h", "help"):
        print("usage: kit_life.sh backup run [--force] | list | restore <YYYYMMDD-HHMMSS|YYYYMMDD>")
        return 0
    rest = argv[1:]
    if sub == "run":
        force = "--force" in rest
        try:
            status, detail = run(db_path, force=force)
        except (S.SnapshotError, sqlite3.DatabaseError, OSError) as e:
            print("backup=FAIL (%s)" % e, file=sys.stderr)
            return 1
        print("backup=%s %s" % (status, detail))
        return 0
    if sub == "list":
        for d, size, ok in list_copies(db_path):
            print("%s\t%d\t%s" % (d, size, ok))
        return 0
    if sub == "restore":
        if not rest or rest[0].startswith("-"):
            print("usage: kit_life.sh backup restore <YYYYMMDD-HHMMSS|YYYYMMDD> [--allow-version-change]",
                  file=sys.stderr)
            return 2
        try:
            r = restore(db_path, rest[0], "--allow-version-change" in rest)
        except (S.SnapshotError, sqlite3.DatabaseError, OSError) as e:
            print("restore=FAIL (%s)" % e, file=sys.stderr)
            return 1
        print("restore=ok")
        print("integrity=%s" % r["integrity"])
        print("safety=%s" % r["safety"])
        return 0
    print("usage: kit_life.sh backup run [--force] | list | restore <YYYYMMDD-HHMMSS|YYYYMMDD>",
          file=sys.stderr)
    return 2


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(2)
    sys.exit(cli(sys.argv[1], sys.argv[2:]))
