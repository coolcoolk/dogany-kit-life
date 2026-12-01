#!/usr/bin/env python3
"""Measure one complete directed course with the kit map driver, read-only.

usage: outing_routes.py plan.json measured.json [--db LDB] [--trip "<this trip's words>"]
Means: trip words > recorded travel_mode (--db) > MODE_UNKNOWN (exit 4, same ask as travel-leg).
Input: outing_course.py schema, stops already in a proposed geographic order.
Output: the same plan with measured legs and raw route_receipts; never a DB write.
No output file is created on failure. Every browser command is foreground.
"""
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
HOUR = '\uc2dc\uac04'
MINUTE = '\ubd84'
SECTIONS = {'car': '\uc790\ub3d9\ucc28', 'transit': '\ub300\uc911\uad50\ud1b5',
            'walk': '\ub3c4\ubcf4'}


class ModeUnknown(ValueError):
    """No trip words and no recorded travel_mode: ask once, config-set, rerun."""


# One-trip words -> means. Matching only; the owner-visible question is travel-leg's.
TRIP_WORDS = (('car', ('\ucc28\ub85c', '\uc790\uac00\uc6a9', '\uc6b4\uc804', 'car', 'drive')),
              ('transit', ('\ub300\uc911\uad50\ud1b5', '\uc9c0\ud558\ucca0', '\ubc84\uc2a4', 'transit')),
              ('walk', ('\ub3c4\ubcf4', '\uac78\uc5b4', 'walk')))


def trip_means(words):
    text = str(words or '').lower()
    if text in SECTIONS:
        return text
    for mode, keys in TRIP_WORDS:
        if any(k in text for k in keys):
            return mode
    return None


def recorded_travel_mode(db):
    """The kit config travel_mode, read-only, by the same reader travel-leg uses."""
    import sqlite3
    from outing_course import kit_module
    conn = sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True)
    try:
        return kit_module()._config_stored(conn, 'travel_mode')
    finally:
        conn.close()


def resolve_means(trip_words=None, db=None):
    """This trip's words (not stored) > recorded travel_mode > ModeUnknown.
    The means is never a code default."""
    mode = trip_means(trip_words)
    if mode:
        return mode
    recorded = recorded_travel_mode(db) if db else None
    recorded = str(recorded or '').strip().lower()
    if recorded:
        return recorded
    raise ModeUnknown('MODE_UNKNOWN')


def parse_receipt(raw, mode):
    urls = re.findall(r'^MAP-URL: (https://\S+)$', raw, re.M)
    if len(urls) != 1:
        raise ValueError('map did not commit both endpoints')
    url = urlsplit(urls[0])
    ends = url.path.split('/directions/', 1)[-1].split('/')
    if url.hostname != 'map.naver.com' or '/directions/' not in url.path or len(ends) < 2 or any(e == '-' for e in ends[:2]):
        raise ValueError('invalid directions receipt')
    marker = '=== ' + SECTIONS[mode] + ' ==='
    if marker not in raw:
        raise ValueError('map has no requested mode section')
    section = raw.split(marker, 1)[1].split('===', 1)[0]
    # The first displayed recommendation, not the first route with a minute
    # suffix: Naver also returns exact-hour routes without a minute component.
    line = next((s.strip() for s in section.splitlines() if s.strip()), '')
    match = re.search(r'(?:(\d+)\s*' + HOUR + r'\s*)?(?:(\d+)\s*' + MINUTE + ')', line)
    if not match:
        match = re.search(r'(\d+)\s*' + HOUR, line)
        if not match:
            raise ValueError('map recommendation has no duration')
        minutes = int(match[1]) * 60
    else:
        minutes = int(match[1] or 0) * 60 + int(match[2])
    return minutes, urls[0], line


def walk_only(line):
    """True only when a transit recommendation has walk segments and nothing else
    (no bus/subway segment). Anything unparseable is NOT walk-only."""
    rest = re.split(r'(?<![\uac00-\ud7a3])\ub3c4\ucc29(?!\uc815\ubcf4)', line.split('\ub3c4\ucc29\uc815\ubcf4')[0], 1)
    if len(rest) < 2:
        return False
    rest = re.sub(r'[\d,]+\uc6d0', ' ', rest[1])
    seg = r'(\S+)\s+(?:\d+\s*' + HOUR + r'\s*)?\d+\s*' + MINUTE
    names = re.findall(seg, rest)
    return bool(names) and all(n == '\ub3c4\ubcf4' for n in names) and not re.sub(seg, '', rest).strip()


def measure(plan, runner=subprocess.run):
    mode = plan.get('mode')
    if mode not in SECTIONS:
        raise ValueError('unsupported travel mode')
    nodes = [plan['origin']] + plan['stops'] + [plan['origin']]
    if not plan['stops'] or any(not n.get('address') for n in nodes):
        raise ValueError('every endpoint needs its existing or verified address')
    result = copy.deepcopy(plan)
    result['legs'], result['route_receipts'] = [], []
    route = HERE.parent / 'place-view/route.sh'
    for index, (a, b) in enumerate(zip(nodes, nodes[1:])):
        cmd = ['bash', str(route), a['address'], b['address'], mode]
        env = dict(os.environ, ROUTE_KEEP_BROWSER='1' if index < len(nodes) - 2 else '0')
        proc = runner(cmd, capture_output=True, text=True, timeout=120, env=env)
        if proc.returncode:
            raise ValueError('route %s -> %s failed: %s' % (
                a['id'], b['id'], proc.stderr.strip()))
        minutes, evidence, line = parse_receipt(proc.stdout, mode)
        leg_mode = 'walk' if mode == 'transit' and walk_only(line) else mode
        result['legs'].append(dict(**{'from': a['id'], 'to': b['id']},
                                   minutes=minutes, source='route', evidence=evidence,
                                   mode=leg_mode))
        result['route_receipts'].append(dict(command=cmd, stdout=proc.stdout,
                                             recommendation=line))
    return result


def main(argv):
    args, opts, i = [], {}, 1
    while i < len(argv):
        if argv[i] in ('--db', '--trip') and i + 1 < len(argv):
            opts[argv[i]] = argv[i + 1]
            i += 2
        else:
            args.append(argv[i])
            i += 1
    if len(args) != 2 or Path(args[0]).resolve() == Path(args[1]).resolve():
        print(__doc__, file=sys.stderr)
        return 2
    try:
        from outing_course import load_plan
        plan = load_plan(args[0])
        try:
            plan['mode'] = resolve_means(opts.get('--trip'), opts.get('--db'))
        except ModeUnknown:
            print('MODE_UNKNOWN', file=sys.stderr)
            return 4
        measured = measure(plan)
        Path(args[1]).write_text(json.dumps(measured, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(dict(measured_legs=len(measured['legs']), output=args[1])))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print('OUTING_ROUTE_BLOCKED: ' + str(error), file=sys.stderr)
        return 3


if __name__ == '__main__':
    sys.exit(main(sys.argv))
