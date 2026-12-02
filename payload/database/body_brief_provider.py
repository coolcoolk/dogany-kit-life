#!/usr/bin/env python3
"""body_brief_provider.py -- the body target's read provider (base_contract
target `life-body`, binding slot `constraint`).

The owner's recorded body facts (active safety constraints, training facts,
latest measures) live only in the kit DB. This adapter reads them, read-only,
and renders the same BODY_BRIEF text as `kit_life.sh body-brief`.

Verbs:
  body_brief_provider.py lookup
      print the brief to stdout (rc 0), or `BODY_BRIEF read_failed` (rc 1).
  body_brief_provider.py snapshot [ROOT]
      write the brief to ROOT/database/kit_life.turn-body-brief.md (temp file
      + os.replace, only when the text changed). That file is the local
      snapshot the base_contract declares as the second source of the body
      target, so the turn that loads the body module also gets the recorded
      constraints. It is runtime state derived from the DB on every refresh;
      the DB stays the one home of the facts. ROOT defaults to the instance
      that holds this file.

Never writes the kit DB. Stdlib + the kit's own modules only.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SNAPSHOT = os.path.join("database", "kit_life.turn-body-brief.md")
HEADER = ("<!-- kit_life body brief: generated from the kit DB by "
          "database/body_brief_provider.py; never edit by hand. -->\n")
FAILED = "BODY_BRIEF read_failed"


def render(db_path=None):
    """(ok, text). Read-only; any failure -> (False, FAILED line)."""
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    try:
        import kit_life
        import record_provider
        path = db_path or kit_life.DB_PATH
        if not os.path.isfile(path):
            return False, FAILED + " (kit database not found)"
        conn = record_provider.open_read(path)
        try:
            text = kit_life._body_brief_text(kit_life.body_brief(conn))
        finally:
            conn.close()
        return True, text
    except Exception as e:  # a failed read stays unknown, never empty
        return False, "%s (%s)" % (FAILED, type(e).__name__)


def snapshot(root, db_path=None):
    """Refresh the snapshot under `root`; returns (ok, changed)."""
    ok, text = render(db_path)
    body = HEADER + text + "\n"
    dest = os.path.join(root, SNAPSHOT)
    try:
        with open(dest, encoding="utf-8") as fh:
            if fh.read() == body:
                return ok, False
    except OSError:
        pass
    d = os.path.dirname(dest)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".body-brief.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(body)
        os.chmod(tmp, 0o600)
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return ok, True


def main(argv):
    if argv[:1] == ["lookup"] and len(argv) == 1:
        ok, text = render()
        print(text)
        return 0 if ok else 1
    if argv[:1] == ["snapshot"] and len(argv) <= 2:
        root = argv[1] if len(argv) == 2 else os.path.dirname(HERE)
        ok, changed = snapshot(root)
        print("BODY_BRIEF_SNAPSHOT\t%s\t%s" % ("ok" if ok else "read_failed",
                                               "written" if changed else "unchanged"))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
