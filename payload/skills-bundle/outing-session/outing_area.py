#!/usr/bin/env python3
"""outing_area.py -- date outings start by choosing the area together.

usage: outing_area.py decide  <ask> [--partner] [--event-place <area>] [--known-area <area>] [--reject <area>[,<area>]]
       outing_area.py screen  <plan.json> [--db <kit_life.db>]   (renders the area-choice screen)
       outing_area.py reject-shown <plan.json>   (owner says "none of these": every place of the shown areas -> "excluded")
       outing_area.py visited <kit_life.db> <person>             (places the kit records with that person, one per line)

decide prints one line: AREA_SCREEN | COURSE <area> | COURSE (no area, non-date: ask/derive as before)
plan.json: {"person": "<name>", "areas": [{"name": "Seochon", "stops": ["a","b","c"],
            "visited": false}, x3], "rejected": ["Seongsu"],
            "excluded": ["COEX Aquarium"]}
A stop is a name or {"name": "...", "naver_id": "<place page id>"}. With --db every stop is
printed as a link in the owner's map app (map_provider_<CC>): the place page when naver_id is
given, else the provider's search link.   excluded = places the owner said "been there" / turned down
screen prints the text, then BUTTONS <json rows> (one button per row) for
push.sh --buttons-json.

An area may be derived ONLY from the owner's words in this conversation or a
related calendar event -- never from a memory of a past visit.
"""

def _ct(_key, _c={}):
    """Shipped owner text / recognition vocab: database/code_text.json
    (code stays ASCII; a missing file or key raises, never blank copy)."""
    if not _c:
        import json as _j, os as _o
        _d = _o.path.dirname(_o.path.abspath(__file__))
        while True:
            _p = next((_x for _x in (_o.path.join(_d, 'code_text.json'),
                                     _o.path.join(_d, 'database', 'code_text.json'))
                       if _o.path.isfile(_x)), None)
            if _p:
                break
            _n = _o.path.dirname(_d)
            if _n == _d:
                raise FileNotFoundError('code_text.json')
            _d = _n
        with open(_p, encoding='utf-8') as _f:
            _c.update(_j.load(_f))
    return _c[_key]

import json
from pathlib import Path
import re
import sqlite3
import sys

DATE_WORDS = (_ct('skills-bundle/outing-session/outing_area.py#01'), "date")
OTHER = _ct('skills-bundle/outing-session/outing_area.py#02')


def is_date(ask, partner=False):
    """date outing = date words in the ask OR the party is the owner's partner."""
    low = (ask or "").lower()
    return bool(partner) or any(w in low for w in DATE_WORDS)


def derive_area(ask, event_place=None, known_area=None):
    """--known-area (the area the agent read from the owner's words), else a related
    calendar event's place (--event-place). The ask text is never pattern-matched. Never memory."""
    return known_area or event_place or None


def split_rejected(rejected):
    if isinstance(rejected, str):
        rejected = rejected.split(",")
    return [r.strip() for r in (rejected or []) if r and r.strip()]


def decide(ask, partner=False, event_place=None, known_area=None, rejected=None):
    """rejected = area(s) the owner just turned down (e.g. "not X", "somewhere else"). A rejected area is never
    the area again: on a date that is "no area" -> AREA_SCREEN (same shape, rejected left out)."""
    rej = split_rejected(rejected)
    area = derive_area(ask, event_place, known_area)
    if area in rej:
        area = None
    if rej and not area and is_date(ask, partner):
        return "AREA_SCREEN", None
    if area:
        return "COURSE", area
    if is_date(ask, partner):
        return "AREA_SCREEN", None
    return "COURSE", None


UNVERIFIED = (_ct('skills-bundle/outing-session/outing_area.py#03'), _ct('skills-bundle/outing-session/outing_area.py#04'), _ct('skills-bundle/outing-session/outing_area.py#05'), _ct('skills-bundle/outing-session/outing_area.py#06'))


def _kit():
    """The kit's own person resolver (kit_life.py), found next to the DB or in the payload tree."""
    import importlib
    for d in (_DB_DIR, Path(__file__).resolve().parents[2] / "database"):
        if d and (Path(d) / "kit_life.py").is_file():
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
            return importlib.import_module("kit_life")
    return None


_DB_DIR = None


def _kit_buttons():
    """kit_buttons (the keyboard emission point), found like the kit module."""
    import importlib
    for d in (_DB_DIR, Path(__file__).resolve().parents[2] / "database"):
        if d and (Path(d) / "kit_buttons.py").is_file():
            if str(d) not in sys.path:
                sys.path.insert(0, str(d))
            return importlib.import_module("kit_buttons")
    raise RuntimeError("kit_buttons.py not found")


def resolve_person(conn, query):
    """person-resolve semantics (exact name / alias / display_name, then LIKE name/alias).
    Returns the person id on RESOLVED, else None (AMBIGUOUS / NEAR / ABSENT) with a stderr line."""
    kit = _kit()
    if kit is None:
        print("PERSON_UNRESOLVED kit_life.py not found; no places returned", file=sys.stderr)
        return None
    rows = kit._person_exact_matches(conn, query) or kit.person_find(query, conn=conn)
    if len(rows) == 1:
        return rows[0][0]
    print("PERSON_%s %s -- no places returned, ask the owner which person"
          % ("AMBIGUOUS" if rows else "UNRESOLVED", query), file=sys.stderr)
    return None


def visited_places(db, person):
    """Names of the places the kit already records for outings with `person` (read-only):
    past blocks that carry that person and a non-base place. `person` is the name the owner uses;
    it is resolved like person-resolve (RESOLVED only) and matched by person id."""
    global _DB_DIR
    _DB_DIR = Path(db).resolve().parent
    conn = sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        pid = resolve_person(conn, person)
        if pid is None:
            return []
        rows = conn.execute(
            "SELECT DISTINCT p.name FROM block b JOIN event_persons ep ON ep.event_id=b.id "
            "JOIN place p ON p.id=b.place_id "
            "WHERE ep.person_id=? AND p.is_base=0 AND p.status='active' "
            "ORDER BY p.name;", (pid,)).fetchall()
    finally:
        conn.close()
    return [r[0] for r in rows]


def _hit(text, names):
    return [n for n in names if n and n in text]


def excluded_hits(text, excluded):
    """Excluded places named in `text` (shared by the area screen and the course plan)."""
    return _hit(text, split_rejected(excluded))


def reject_shown(plan):
    """Owner says "none of these": every place of the last-shown list joins plan "excluded" (returns the plan)."""
    ex = split_rejected(plan.get("excluded"))
    for a in plan.get("areas") or []:
        for s in a.get("stops") or []:
            n = stop_name(s)
            if n and n not in ex:
                ex.append(n)
    plan["excluded"] = ex
    return plan


def honorific(name):
    return _ct('skills-bundle/outing-session/outing_area.py#07') % name


def stop_name(stop):
    return str(stop.get("name") if isinstance(stop, dict) else stop).strip()


def stop_link(stop, provider):
    """Markdown link of one candidate stop in the owner's map app: the place page
    when the agent resolved its id (naver_id), else the provider's search link."""
    from urllib.parse import quote
    kit = _kit()
    name = stop_name(stop)
    nid = str(stop.get("naver_id") or "").strip() if isinstance(stop, dict) else ""
    if not nid and isinstance(stop, dict):  # a Naver Place page the agent read: .../place/<id>
        m = re.search(r"naver\.com/(?:p/entry/)?place/(\d+)", str(stop.get("link") or ""))
        nid = m.group(1) if m else ""
    if provider == "naver" and nid.isdigit():
        url = kit.MAP_PLACE_LINKS["naver"][0].format(naver_id=nid)
    else:
        url = kit.MAP_PLACE_LINKS[provider][1].format(q=quote(name, safe=""))
    return "[%s](%s)" % (name, url)


def map_provider(db):
    """The owner's map app for candidate links: the one configured regional pick
    (map_provider_<CC>), never Google over a stored pick; None when none is stored."""
    global _DB_DIR
    _DB_DIR = Path(db).resolve().parent
    kit = _kit()
    conn = sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        picks = [r[0][-2:] for r in conn.execute(
            "SELECT key FROM config WHERE key GLOB 'map_provider_[A-Z][A-Z]' ORDER BY key;")
            if kit.map_provider_pick(conn, r[0][-2:])]
        return kit.map_providers_for_leg(conn, picks[0] if len(picks) == 1 else None)[0]
    finally:
        conn.close()


def render_screen(person, areas, rejected=None, excluded=None, visited=None, provider=None,
                  indoor_max_c=None):
    """excluded = owner-rejected / "been there" places: never rendered, a plan containing one is refused.
    visited = places the kit records with this person: the area keeps its place, tagged " (went last time)"."""
    if len(areas) != 3:
        raise ValueError("exactly 3 areas")
    rej = split_rejected(rejected)
    for a in areas:
        if a.get("name") in rej:
            raise ValueError("area %s was rejected by the owner" % a.get("name"))
    head = _ct('skills-bundle/outing-session/outing_area.py#08') % honorific(person)
    # Owner 2026-11-21 12:28 pick "1. at the very top of the neighborhood screen": when the forecast's cold made the
    # candidates indoor-weighted, the reason rides the header line. Cold only (the copy the
    # owner picked); rain / dust reasons have no approved copy yet, so no line.
    if indoor_max_c is not None:
        head += _ct('skills-bundle/outing-session/outing_area.py#09') % round(float(indoor_max_c))
    lines = [head]
    names = []
    for i, a in enumerate(areas, 1):
        stops = a.get("stops") or []
        if len(stops) != 3 or not all(stop_name(s) for s in stops):
            raise ValueError("area %s needs 3 named stops" % a.get("name"))
        stops = [stop_name(s) if not provider else stop_link(s, provider) for s in stops]
        names_only = [stop_name(s) for s in a["stops"]]
        label = "%s %s" % (a["name"], " ".join(names_only))
        if excluded_hits(label, excluded):
            raise ValueError("area %s holds an excluded place: %s" % (a["name"], ", ".join(excluded_hits(label, excluded))))
        if any(u in label for u in UNVERIFIED):
            raise ValueError("area %s has an unverified stop; replace it" % a["name"])
        tag = _ct('skills-bundle/outing-session/outing_area.py#10') if a.get("visited") or _hit(label, visited or []) else ""
        lines.append("%d. %s%s: %s" % (i, a["name"], tag, " → ".join(stops)))
        names.append(a["name"])
    buttons = [[dict(text=n, callback_data="opt:outing-area:%s" % n)] for n in names]
    buttons.append([dict(text=OTHER, callback_data="opt:outing-area:other")])
    return "\n".join(lines), buttons


def main(argv):
    if len(argv) >= 3 and argv[1] == "decide":
        ask = argv[2]
        opt = lambda f: argv[argv.index(f) + 1] if f in argv else None
        kind, area = decide(ask, "--partner" in argv, opt("--event-place"), opt("--known-area"), opt("--reject"))
        print(kind + (" " + area if area else ""))
        return 0
    if len(argv) >= 3 and argv[1] == "visited":
        print("\n".join(visited_places(argv[2], argv[3])))
        return 0
    if len(argv) >= 3 and argv[1] == "reject-shown":
        plan = reject_shown(json.load(open(argv[2])))
        Path(argv[2]).write_text(json.dumps(plan, ensure_ascii=False, indent=1))
        print("EXCLUDED " + ", ".join(plan["excluded"]))
        return 0
    if len(argv) >= 3 and argv[1] == "screen":
        plan = json.load(open(argv[2]))
        vis = visited_places(argv[argv.index("--db") + 1], plan["person"]) if "--db" in argv else None
        try:
            provider = map_provider(argv[argv.index("--db") + 1]) if "--db" in argv else None
            text, buttons = render_screen(plan["person"], plan["areas"], plan.get("rejected"), plan.get("excluded"), vis, provider,
                                         plan.get("indoor_max_c"))
        except ValueError as e:
            print("REFUSE " + str(e))
            return 3
        print(text)
        print("BUTTONS\t" + _kit_buttons().buttons_json(buttons))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
