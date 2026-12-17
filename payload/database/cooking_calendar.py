"""A target cooking plan lands on today's schedule, bound to its session.

One entry per local day for the meal (a silent timed task: the cooking stage
alerts stay the only timing source, so no reminder is added), plus ONE
appointment with the companion when the eaters include a person. Both go
through the existing schedule verbs (task-add / appt-add / appt-upd), so the
day card renders them like any other entry. The task id is stored on the
staged meal (`block_id`), so finishing the last stage settles it through the
existing session-close path. Titles are the dish names, never a new template.

Best effort: a refusal never blocks the plan; it comes back as a typed status
for the agent (an unknown companion goes through the existing person
resolution path: person-resolve / person-add, then appt-person).
"""
import contextlib
import datetime as dt
import io
import json
from zoneinfo import ZoneInfo

KEY = 'cooking.calendar.'


def _run(K, verb, argv):
    """Existing verb in-process: (rc, stdout). A refusal is data, not a crash."""
    out, err = io.StringIO(), io.StringIO()
    rc = 0
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            K._DISPATCH[verb](list(argv))
    except SystemExit as exc:
        rc = exc.code if isinstance(exc.code, int) else (1 if exc.code else 0)
    return rc, (out.getvalue() + err.getvalue()).strip()


def _keep_clash(K, text):
    """The owner stated this time themselves: keep both, as the clash ask offers.

    Resolves only the clash the cooking entry itself raised, with the existing
    clash-answer verb and the choice that cancels nothing (`keep`).
    """
    import shlex
    for line in text.splitlines():
        if line.startswith('ASK_OPTIONS\tCLASH_ASK'):
            for field in line.split('\t'):
                if field.startswith('answer=kit_life.sh '):
                    parts = shlex.split(field[len('answer=kit_life.sh '):].replace('{value}', 'keep'))
                    if parts and parts[0] == 'clash-answer' and parts[0] in K._DISPATCH:
                        return _run(K, parts[0], parts[1:])[0] == 0
    return False


def _first_id(text):
    for line in text.splitlines():
        head = line.split('\t', 1)[0].strip()
        if head.isdigit():
            return int(head)
    return None


def _clock(ts, zone):
    return dt.datetime.fromtimestamp(ts, zone)


def _window(K, conn, source, target, zone):
    """(start, end) local datetimes of the cooking work, ending at the target."""
    start = None
    try:
        import cooking_stages
        staged = cooking_stages.load(K, conn)
        if staged and staged.get('stages'):
            start = _clock(min(s['at'] for s in staged['stages']), zone)
    except Exception:
        start = None
    midnight = dt.datetime.combine(target.date(), dt.time(), zone)
    if start is None or start >= target:
        start = target - dt.timedelta(minutes=30)
    return max(start, midnight), target


def sync(K, conn, source):
    """Create or update today's cooking entry (+ companion appointment).

    Returns a small typed dict, or None when the plan has no owner target.
    """
    if not source.get('target_at'):
        return None
    import cooking_pending
    agent = K._pin_agent()
    zone = ZoneInfo(source.get('timezone') or 'Asia/Seoul')
    target = source['target_at']
    target = (dt.datetime.fromtimestamp(target, zone) if isinstance(target, (int, float))
              else dt.datetime.fromisoformat(str(target).replace('Z', '+00:00')).astimezone(zone))
    day = target.date().isoformat()
    names = [r['name'] for r in source['recipes']]
    title = ' · '.join(names)
    pending = cooking_pending.load(conn, agent) or {}
    eaters = source.get('eaters') or pending.get('eaters') or ['owner']
    companions = [e for e in eaters if e and e != 'owner']
    start, end = _window(K, conn, source, target, zone)
    minutes = max(1, int((end - start).total_seconds() // 60))
    raw = K._config_stored(conn, KEY + agent)
    rec = json.loads(raw) if raw else {}
    if rec.get('day') != day:
        rec = dict(day=day)
    result = {}

    # ---- the cooking entry: one silent timed task ------------------------
    tid = rec.get('task_id')
    if tid:
        rc, text = 0, ''
        if title != rec.get('title'):
            rc, text = _run(K, 'task-retitle', [str(tid), title])
        if rc == 0:
            rc, text = _run(K, 'task-reschedule', [str(tid), day, '--at', start.strftime('%H:%M'),
                                                   '--end', end.strftime('%H:%M')])
        result['entry'] = dict(status='UPDATED' if rc == 0 else 'ENTRY_RETRY', id=tid, **({} if rc == 0 else dict(detail=text[:200])))
    else:
        rc, text = _run(K, 'task-add', [title, day, '', '--at', start.strftime('%H:%M'), '--dur', str(minutes),
                                        '--notify', 'silent', '--new', '--portable'])
        tid = _first_id(text) if rc == 0 else None
        if tid:
            rec['task_id'] = tid
            if 'CLASH_ASK' in text and _keep_clash(K, text):
                result['clash'] = 'kept'
        result['entry'] = dict(status='CREATED' if tid else 'ENTRY_RETRY', id=tid, **({} if tid else dict(detail=text[:200])))
    if tid:
        rec['title'] = title
        _bind(K, conn, source, tid)

    # ---- the companion meal: one appointment with that person -------------
    if companions:
        refs, unresolved = [], []
        for name in companions:
            rc, text = _run(K, 'person-resolve', [name])
            parts = text.splitlines()[0].split('\t') if text else []
            if rc == 0 and parts[:1] == ['RESOLVED'] and len(parts) > 1 and parts[1].isdigit():
                refs.append('person:' + parts[1])
            else:
                unresolved.append(name)
        people = ','.join(refs)
        aid = rec.get('appt_id')
        if unresolved:
            result['appointment'] = dict(status='PERSON_UNRESOLVED', detail=', '.join(unresolved),
                                         next='Resolve the companion through the existing person path '
                                              '(person-resolve, person-add), then appt-add with people=.')
        elif aid:
            rc, text = _run(K, 'appt-upd', [str(aid), 'title=' + title,
                                            'start_at=%s %s' % (day, target.strftime('%H:%M'))])
            rc = 0 if rc == 0 or 'no change' in text.lower() else rc
            if rc == 0 and people != rec.get('people'):
                rc, text = _run(K, 'appt-person', [str(aid), people])
            result['appointment'] = dict(status='UPDATED' if rc == 0 else 'APPT_RETRY', id=aid,
                                         **({} if rc == 0 else dict(detail=text[:200])))
        else:
            rc, text = _run(K, 'appt-add', [title, '%s %s' % (day, target.strftime('%H:%M')), '', '', '', '',
                                            '--kind', 'appointment', '--notify', 'silent', '--new',
                                            'people=' + people])
            aid = _first_id(text) if rc == 0 else None
            if aid:
                rec['appt_id'] = aid
                if 'CLASH_ASK' in text and _keep_clash(K, text):
                    result['clash'] = 'kept'
            result['appointment'] = (dict(status='CREATED', id=aid) if aid else
                                     dict(status='APPT_RETRY', detail=text[:200],
                                          next='Retry appt-add with people= through the existing schedule path.'))
        if aid or rec.get('appt_id'):
            rec['people'] = people
    K._config_put(conn, KEY + agent, json.dumps(rec, ensure_ascii=False))
    conn.commit()
    return result


def _bind(K, conn, source, task_id):
    """Attach the entry to the staged meal: the last stage's session settles it."""
    import cooking_stages
    staged = cooking_stages.load(K, conn)
    if staged and staged.get('block_id') != task_id and staged['meal'] == cooking_stages.identity(source):
        staged['block_id'] = task_id
        cooking_stages.save(K, conn, staged)
        conn.commit()
