#!/usr/bin/env python3
"""seed_labels.py -- the one idempotent seeding step the kit runs after migrate.

Owner-facing seed rows (spend categories, axis and gate labels, provenance and
resource labels, pay-purpose tags, the base place) live in
database/seed_labels.json, not in schema.sql or the migrations (code and SQL
stay ASCII). Each row is inserted only when its stable key is missing: an
existing store keeps every row it holds, byte for byte, and a fresh install
ends with the same rows the old inline seeds produced.

Usage: seed_labels.py [db-path]   (default: $KIT_LIFE_DB or <here>/kit_life.db; prints "seeded=<n>")
"""
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLE = os.path.join(HERE, "seed_labels.json")


def load(path=BUNDLE):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["tables"]


def seed(conn, tables=None):
    """Insert every missing seed row; return how many rows were inserted."""
    n = 0
    for spec in (tables if tables is not None else load()):
        t, cols, key = spec["table"], spec["columns"], spec["key"]
        have = {r[1] for r in conn.execute('PRAGMA table_info("%s")' % t)}
        if not have or not set(cols) <= have:
            continue  # table (or column) not there yet: nothing to seed
        where = " AND ".join('"%s" IS ?' % k for k in key)
        extra = ""
        req = spec.get("requires")  # [table, column]: row's first-key value must exist there
        if req:
            extra = ' AND EXISTS (SELECT 1 FROM "%s" WHERE "%s" = ?)' % tuple(req)
        sql = ('INSERT OR IGNORE INTO "%s" (%s) SELECT %s WHERE NOT EXISTS '
               '(SELECT 1 FROM "%s" WHERE %s)%s'
               % (t, ",".join('"%s"' % c for c in cols),
                  ",".join("?" * len(cols)), t, where, extra))
        for row in spec["rows"]:
            kv = [row[cols.index(k)] for k in key]
            if req:
                kv.append(row[0])
            n += conn.execute(sql, list(row) + kv).rowcount
    return n


def _lit(v):
    if v is None:
        return "NULL"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def sql_text(tables=None):
    """The same seed rows as plain INSERT statements (for fixtures that build a
    database from schema.sql text instead of running the seeding step)."""
    out = []
    for spec in (tables if tables is not None else load()):
        cols = ",".join('"%s"' % c for c in spec["columns"])
        req = spec.get("requires")
        for row in spec["rows"]:
            vals = ",".join(_lit(v) for v in row)
            if req:
                out.append('INSERT OR IGNORE INTO "%s" (%s) SELECT %s WHERE EXISTS '
                           '(SELECT 1 FROM "%s" WHERE "%s" = %s);'
                           % (spec["table"], cols, vals, req[0], req[1], _lit(row[0])))
            else:
                out.append('INSERT OR IGNORE INTO "%s" (%s) VALUES (%s);'
                           % (spec["table"], cols, vals))
    return "\n".join(out) + "\n"


def with_seeds(schema_text):
    """schema.sql text plus the seed rows, for fixtures that build a database by
    running the schema text directly (a real install runs the seeding step)."""
    return schema_text + "\n" + sql_text()


def main(argv):
    if len(argv) > 2:
        print("usage: seed_labels.py [db-path]", file=sys.stderr)
        return 2
    path = argv[1] if len(argv) == 2 else (
        os.environ.get("KIT_LIFE_DB") or os.path.join(HERE, "kit_life.db"))
    if not os.path.isfile(path):
        print("seed_labels: no database at %s" % path, file=sys.stderr)
        return 1
    conn = sqlite3.connect(path)
    try:
        n = seed(conn)
        conn.commit()
    finally:
        conn.close()
    print("seeded=%d" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
