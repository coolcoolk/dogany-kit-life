#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weekly_brief.py -- the Sunday weekly briefing, its own owner message.

Owner 2026-11-15 21:55 ("1. Confirm as is"): the briefing is never held hostage
by the weekly retro, never mixed into it, and never opens with a greeting.

WHEN (one briefing per ISO week, idempotent):
  * retro finished (weekly-retro-done)              -> right after its CLOSING
    owner message: done only records "closing pending"; the Stop hook
    (weekly-brief-after-turn.py) sends after the agent's final reply
  * retro not started, or no owner reply for 15+min -> at the 22:00 trigger
  * 22:00 with an owner reply in the last 15 min    -> wait, re-check, send
    right after the retro ends (or once it has been quiet for 15 min)
WHAT (deterministic, no model-written sentence, no greeting, no well-wish):
    Weekly briefing: week {iso_week} of {year}.
    {m}/{d}({weekday}) ~ {m}/{d}({weekday})
    <blank>
    (calendar) This week's schedule
    - 11/17(Tue) 19:00 Gangnam Station dinner appointment        (one line per event of the week)
The week covered is the Monday-Sunday right after the reviewed Sunday.

Empty week (owner 2026-11-15 22:06): still sent; the schedule block is the
"(calendar) This week's schedule" header plus one line "- No scheduled events".

CLI:
  weekly_brief.py retro-on|brief-on|pending --root R --push X   (on|off / pending week end)
  weekly_brief.py run --root R --push PUSH --tz-offset H [--mode trigger|after-retro]
                      [--week-end YYYY-MM-DD] [--dry]
Clock seam (scratch kits only): WEEKLY_BRIEF_FAKE_NOW=YYYY-MM-DDTHH:MM:SSZ is
honoured only when files/tmp/.weekly-brief-fake-clock-ok exists in the root.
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

import sys as _sys, os as _os; _sys.dont_write_bytecode = True; _os.environ["PYTHONDONTWRITEBYTECODE"] = "1"   # C4b: residue under payload/ makes pack_install refuse the pack
import argparse
import datetime
import json
import os
import subprocess
import sys
import time

# Empty week (owner 2026-11-15 22:06 "1. send it and show 'none'"): still send, with
# EMPTY_WEEK_LINE under the schedule header.
EMPTY_WEEK_SEND = True
EMPTY_WEEK_LINE = _ct('database/weekly_brief.py#01')
STALL_MIN = 15
WEEKDAYS = _ct('database/weekly_brief.py#02')
SENT_PREFIX = "weekly_brief.sent."
PENDING_KEY = "weekly_brief.pending"
ACTIVITY_FILE = "weekly-owner-activity.json"
FAKE_OK = ".weekly-brief-fake-clock-ok"


# -- pure parts ---------------------------------------------------------------
def iso_utc(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s):
    try:
        return datetime.datetime.strptime(str(s), "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except (ValueError, TypeError):
        return None


def brief_week(reviewed_sunday):
    """(monday, sunday) of the week right after the reviewed Sunday."""
    mon = reviewed_sunday + datetime.timedelta(days=1)
    return mon, mon + datetime.timedelta(days=6)


def week_key(monday):
    y, w, _ = monday.isocalendar()
    return "%dW%02d" % (y, w)


def _md(d):
    return _ct('database/weekly_brief.py#03') % (d.month, d.day, WEEKDAYS[d.weekday()])


def render(monday, events):
    """events: [(local datetime, title)] of that Monday-Sunday, any order."""
    y, w, _ = monday.isocalendar()
    sunday = monday + datetime.timedelta(days=6)
    lines = [_ct('database/weekly_brief.py#04') % (y, w),
             "%s ~ %s" % (_md(monday), _md(sunday)),
             "",
             _ct('database/weekly_brief.py#05')]
    for dt, title in sorted(events, key=lambda e: (e[0], e[1])):
        lines.append("• %02d/%02d(%s) %02d:%02d %s" % (
            dt.month, dt.day, WEEKDAYS[dt.weekday()], dt.hour, dt.minute, title))
    if not events:
        lines.append(EMPTY_WEEK_LINE)
    return "\n".join(lines)


def decide(trigger, now, state, started_utc, last_owner_utc, sent, pending_utc=None):
    """-> 'skip' | 'send' | 'wait'. trigger: 'after-retro' | 'timer'.
    pending_utc: the retro is done but its closing message may not be out yet;
    the after-turn hook owns the send, the timer only steps in once that hook
    has been silent for STALL_MIN."""
    if sent:
        return "skip"
    if state == "done":
        if (trigger != "after-retro" and pending_utc
                and now - pending_utc < datetime.timedelta(minutes=STALL_MIN)):
            return "skip"
        return "send"
    if trigger == "after-retro":
        return "skip"                       # retro not finished: nothing to follow
    if state != "started":
        return "send"                       # retro not started
    seen = [t for t in (started_utc, last_owner_utc) if t]
    if not seen:
        return "send"
    if now - max(seen) >= datetime.timedelta(minutes=STALL_MIN):
        return "send"                       # started but stalled
    return "wait"                           # still active


# -- kit access ---------------------------------------------------------------
def _life(root, *args):
    p = subprocess.run(["bash", os.path.join(root, "database", "kit_life.sh")] + list(args),
                       cwd=root, capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout


def _conf(root, name, key):
    try:
        with open(os.path.join(root, "config", name), encoding="utf-8") as fh:
            for ln in fh:
                if ln.startswith(key + "="):
                    return ln.split("=", 1)[1].strip().strip("\"'")
    except OSError:
        pass
    return ""


def _kit_conf(root, key):
    return _conf(root, "kit_life.conf", key) or _conf(root, "lifekit.conf", key)


def now_utc(root):
    fake = os.environ.get("WEEKLY_BRIEF_FAKE_NOW")
    if fake and os.path.isfile(os.path.join(root, "files", "tmp", FAKE_OK)):
        got = parse_utc(fake)
        if got:
            return got, True
    return datetime.datetime.now(datetime.timezone.utc), False


def retro_fact(root, week_end):
    rc, out = _life(root, "weekly-retro-status", week_end, "--json")
    try:
        fact = json.loads(out) if rc == 0 else {}
    except ValueError:
        fact = {}
    return fact if isinstance(fact, dict) else {}


def last_owner(root):
    try:
        with open(os.path.join(root, "files", "tmp", ACTIVITY_FILE), encoding="utf-8") as fh:
            return parse_utc(json.load(fh).get("last_owner_utc"))
    except (OSError, ValueError, AttributeError):
        return None


def pending_info(root):
    """-> (week_end 'YYYY-MM-DD', utc) of a done-but-closing-pending retro, or (None, None)."""
    rc, out = _life(root, "config-get", PENDING_KEY)
    parts = out.split() if rc == 0 else []
    if len(parts) == 2:
        return parts[0], parse_utc(parts[1])
    return None, None


def retro_on(root):
    """The weekly retro is on here: BUNDLE_WEEKLY_REVIEW=on or a weekly slot time."""
    return (_kit_conf(root, "BUNDLE_WEEKLY_REVIEW").lower() == "on"
            or bool(_conf(root, "agent.conf", "BRIEF_TIME_WEEKLY")))


def brief_on(root):
    """Zero setup: on wherever the weekly retro is on; BUNDLE_WEEKLY_BRIEF=off wins."""
    flag = _kit_conf(root, "BUNDLE_WEEKLY_BRIEF").lower()
    return flag != "off" and (flag == "on" or retro_on(root))


def sent_key(monday):
    return SENT_PREFIX + week_key(monday)


def already_sent(root, monday):
    rc, out = _life(root, "config-get", sent_key(monday))
    return rc == 0 and out.strip().startswith("sent")


def gather_events(root, monday, tz):
    lo = datetime.datetime.combine(monday, datetime.time(0, 0), tzinfo=tz)
    hi = lo + datetime.timedelta(days=7)
    rc, out = _life(root, "event-window", iso_utc(lo), iso_utc(hi), "appointment")
    excl = [p.strip() for p in _agent_conf_list(root, "BRIEF_EXCLUDE_TITLE_PREFIXES")]
    events = []
    for line in out.splitlines():
        c = line.split("\t")
        if len(c) < 4 or not c[2].strip():
            continue
        title = c[2].strip()
        if any(p and title.startswith(p) for p in excl):
            continue
        start = parse_utc(c[3])
        if start is None:
            continue
        events.append((start.astimezone(tz).replace(tzinfo=None), title))
    return events


def _agent_conf_list(root, key):
    raw = _conf(root, "agent.conf", key)
    return raw.split(",") if raw else []


class Lock:
    def __init__(self, root):
        self.path = os.path.join(root, "files", "tmp", "weekly-brief.lock")

    def __enter__(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        for _ in range(2):
            try:
                os.mkdir(self.path)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.path) > 600:
                        os.rmdir(self.path)     # stale
                        continue
                except OSError:
                    pass
                raise
        raise FileExistsError(self.path)

    def __exit__(self, *a):
        try:
            os.rmdir(self.path)
        except OSError:
            pass


# -- one evaluation -----------------------------------------------------------
def evaluate(root, push, tz_h, mode, week_end_arg, dry):
    """-> (outcome, text). outcome: sent|skip|wait|dry|failed|silent."""
    tz = datetime.timezone(datetime.timedelta(hours=tz_h))
    now, _fake = now_utc(root)
    local = now.astimezone(tz)
    if week_end_arg:
        sunday = datetime.date.fromisoformat(week_end_arg)
    else:
        sunday = local.date() - datetime.timedelta(days=local.date().isoweekday() % 7)
    monday, _ = brief_week(sunday)
    if not brief_on(root) and not dry:
        return "skip", "weekly briefing is off (no weekly retro here, or BUNDLE_WEEKLY_BRIEF=off)"
    rc, scope = _life(root, "scope-self")
    role = next((ln.split("=", 1)[1] for ln in scope.splitlines() if ln.startswith("role=")), "main")
    if role == "domain":
        return "skip", "domain agent: no weekly briefing"
    fact = retro_fact(root, sunday.isoformat())
    trig = "after-retro" if mode == "after-retro" else "timer"
    verdict = decide(trig, now, fact.get("state", ""), parse_utc(fact.get("started_utc")),
                     last_owner(root), already_sent(root, monday),
                     pending_info(root)[1] if pending_info(root)[0] == sunday.isoformat() else None)
    if verdict != "send":
        return verdict, ""
    events = gather_events(root, monday, tz)
    if not events and not EMPTY_WEEK_SEND:
        return "silent", ""
    text = render(monday, events)
    if dry:
        return "dry", text
    try:
        lock = Lock(root).__enter__()
    except FileExistsError:
        return "skip", "another run holds the lock"
    try:
        if already_sent(root, monday):      # re-check under the lock
            return "skip", ""
        p = subprocess.run([push, "--text", text], capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            return "failed", p.stderr
        _life(root, "config-set", "%s=sent %s" % (sent_key(monday), iso_utc(now)))
        return "sent", text
    finally:
        lock.__exit__()


def main(argv):
    ap = argparse.ArgumentParser(prog="weekly_brief.py")
    ap.add_argument("cmd", choices=("run", "retro-on", "brief-on", "pending"))
    ap.add_argument("--root", required=True)
    ap.add_argument("--push", required=True)
    ap.add_argument("--tz-offset", type=int, default=0)
    ap.add_argument("--mode", choices=("trigger", "after-retro"), default="trigger")
    ap.add_argument("--week-end")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd in ("retro-on", "brief-on"):
        print("on" if (retro_on if a.cmd == "retro-on" else brief_on)(a.root) else "off")
        return 0
    if a.cmd == "pending":
        print(pending_info(a.root)[0] or "")
        return 0
    while True:
        outcome, text = evaluate(a.root, a.push, a.tz_offset, a.mode, a.week_end, a.dry)
        if outcome != "wait":
            break
        if now_utc(a.root)[1]:              # fake clock: one evaluation, never sleep
            break
        time.sleep(int(os.environ.get("WEEKLY_BRIEF_POLL_SECONDS", "60")))
    print("%s\t%s" % (outcome.upper(), "" if outcome in ("sent", "dry") else text))
    if outcome in ("sent", "dry"):
        print(text)
    return 1 if outcome == "failed" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
