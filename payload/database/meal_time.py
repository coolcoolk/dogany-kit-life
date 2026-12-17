"""Clock continuation for captured meals, using the shared ask/reminder lane.

No inferred occurrence clocks. State lives in config and satiety_answer.state;
the record's declared instant is a block attribute (date-only block invariant).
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

import datetime as dt
import json
import re
import sqlite3
import sys
from contextlib import closing
from zoneinfo import ZoneInfo

import meal_label
import meal_slots
import tap_answer

# One sentence every meal relay carries (rehearsal D3): the owner reads only
# approved copy the kit printed. Progress and step talk never reach them.
SPEAK = ('SPEAK_ONLY The owner-facing reply is only the approved lines printed here '
         '(the plain confirmation sentence, the asks, the card), verbatim, with no tag or label. Nothing before or after: '
         'no progress, no step or tool talk, no paths, no paraphrase, no sentence of your own.')

QUESTION = _ct('database/meal_time.py#01')
CHOICES = [('now', _ct('database/meal_time.py#02')),
           ('ago30', _ct('database/meal_time.py#16')),
           ('ago60', _ct('database/meal_time.py#17')),
           ('ago120', _ct('database/meal_time.py#18')),
           ('manual', _ct('database/meal_time.py#03'))]
# Buttons that name an eating time as "this long before now" (KLF-159).
AGO_MINUTES = {'ago30': 30, 'ago60': 60, 'ago120': 120}
CARD_RELAY = ('MEAL_TIME_CARD_RELAY For a time answer, send only the printed card, '
              'VERBATIM, as ONE '
              'code block (```), preserving every space and line. Then relay '
              'any printed SATIETY_ASK with its options last. '
              'When TARGET_OFFER is present, end with its text and two '
              'TARGET_BUTTON labels in order; '
              'do not repeat the previous recording confirmation. No fullness '
              'question printed means do not invent one. Never print machine tags. '
              'This overrides generic MEAL_CARD_RELAY/SATIETY_RELAY order.'
         ' ' + SPEAK)
SENT_RELAY = ('MEAL_TIME_CARD_SENT The code-block card and any fullness question '
              'with buttons were delivered together. Reply exactly NO_PUSH; '
              'do not repeat the card, question, options or confirmation.'
         ' ' + SPEAK)
# KLF-161: the kit delivered the card itself, so the one-time offer is all that
# is left for the reply and can never stand in for the card.
OFFER_RELAY = ('MEAL_TIME_CARD_SENT The code-block card was delivered already. Reply with only '
               'the TARGET_OFFER text and the two TARGET_BUTTON labels as its options, in order; '
               'do not repeat the card or the confirmation. Never print machine tags.'
          ' ' + SPEAK)
RELAY = ('MEAL_TIME_RELAY Relay the confirmation sentence then the MEAL_TIME_ASK question verbatim in ONE reply; '
         'put its [[OPTIONS]] last. No card or fullness yet. Multiple items in '
         'this event: combine the recorded foods and ask once after the last item. '
         'A tap, or a typed message that is a button label (spacing aside): run the printed '
         'answer command with that button\'s choice key (no clock arithmetic, no --said). '
         'A typed answer in any other wording ("a while ago"): YOU work out '
         'the clock and run meal-time <ASK id> <HH:MM|now> --said "<their message '
         'verbatim>"; never ask them to retype it. A clock they already wrote in a recent '
         'message: run meal-time <that eating\'s id> <HH:MM> --said "<those clock words '
         'copied from it>" for each eating, and never ask again. Manual waits for the typed answer. '
         'Never print machine tags.'
         ' ' + SPEAK)


def zone(K):
    return ZoneInfo(K.agent_conf.conf_str('AGENT_TIMEZONE', 'Asia/Seoul'))


def instant(K, value):
    return K._satiety_instant(value)


def iso(value):
    return value.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def load(conn, eid):
    row = conn.execute('SELECT value FROM config WHERE key=?', ('meal_time.'+str(eid),)).fetchone()
    return json.loads(row[0]) if row else {}


def save(conn, eid, state):
    conn.execute('INSERT OR REPLACE INTO config(key,value) VALUES(?,?)',
                 ('meal_time.'+str(eid), json.dumps(state, ensure_ascii=False)))


def foods(K, conn, eid):
    return conn.execute('SELECT DISTINCT m.id,m.date,m.meal,m.name FROM '+K.MEALS_V32+
        " m JOIN record r ON r.source_table='block' AND r.source_id=m.id "
        'JOIN record_event re ON re.record_id=r.id WHERE re.event_id=? ORDER BY m.id', (eid,)).fetchall()


def parse(K, day, value, slot=None):
    value = str(value).strip()
    if value in AGO_MINUTES:
        # The day rule below applies: a result on another day is refused.
        value = iso(instant(K, K.now_utc()) - dt.timedelta(minutes=AGO_MINUTES[value]))
    if value in ('now', _ct('database/meal_time.py#04'), _ct('database/meal_time.py#05')):
        at = instant(K, K.now_utc())
        if at.astimezone(zone(K)).date().isoformat() != day:
            raise ValueError('now does not match the meal day')
        return at, 'current'
    match = re.fullmatch(_ct('database/meal_time.py#06'), value)
    if match:
        period, hour, colon, minute, half = match.groups()
        hour, minute = int(hour), 30 if half else int(colon or minute or 0)
        if period:
            if not 1 <= hour <= 12:
                raise ValueError(_ct('database/meal_time.py#07'))
            hour = hour % 12 + (12 if period == _ct('database/meal_time.py#08') else 0)
        elif (not colon and 1 <= hour <= 6 and slot is not None
                and meal_slots.stored(slot) in [meal_slots.stored(s) for s in meal_slots.LABELS[1:4]]):
            # KLF-150: "3:40 o'clock" said of a lunch, dinner or snack is the
            # afternoon, when that is not still to come.
            later = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hour + 12, minute), zone(K))
            if later <= instant(K, K.now_utc()):
                hour += 12
        value = day+'T%02d:%02d:00' % (hour, minute)
    try:
        at = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
        if at.tzinfo is None:
            at = at.replace(tzinfo=zone(K))
    except ValueError:
        raise ValueError(_ct('database/meal_time.py#09'))
    if at.astimezone(zone(K)).date().isoformat() != day:
        raise ValueError('meal clock and occurrence day disagree')
    if at > instant(K, K.now_utc()):
        raise ValueError('eaten meal cannot be in the future')
    return at, 'recalled'


def stated(K, day, note, occurred_at):
    # Capture supplies an occurrence instant explicitly. Notes are audit text.
    return (instant(K, occurred_at), 'recalled') if occurred_at else None


def resolved(K, conn, eid):
    rows = foods(K, conn, eid)
    slot = meal_slots.label(rows[0][2])
    particle = _ct('database/meal_time.py#10') if slot and 0xAC00 <= ord(slot[-1]) <= 0xD7A3 and (ord(slot[-1])-0xAC00) % 28 else _ct('database/meal_time.py#11')
    names = ', '.join(meal_label.shown(K, conn, r[0], r[3]) for r in rows)
    # An amount in parentheses is read with its unit and keeps the shipped particle.
    ro = (_ct('database/meal_time.py#12') if names.endswith(')')
          else K._josa(names, 'ro') + ' ')
    return names+ro+slot+particle+_ct('database/meal_time.py#13')


def question(K, eid, manual=False):
    choices = [] if manual else CHOICES
    return ['MEAL_TIME_ASK\t%s\t%s\t%s' % (eid, QUESTION, K._ask_choices().choices_field(choices)),
            K._ask_choices().options_line('MEAL_TIME_ASK', eid, choices), RELAY]


def sibling(K, conn, eid, rows):
    """Another event of the same eating occasion that already owns the clock
    question (pending/open/manual) or its answer. Each food may open its own event,
    so a meal logged in pieces must share one question and one answer."""
    mine = {r[0] for r in rows}
    ids, captured_ids = set(), set()
    # An answered recalled clock may be hours before capture. The next food
    # entered alongside it still belongs to that capture occasion.
    for capture in (False, True):
        group = next((g for g in K._satiety_occasions(conn, rows[0][1], capture=capture)
                      if mine & {r[0] for r in g}), [])
        ids.update(r[0] for r in group)
        if capture:
            captured_ids.update(r[0] for r in group)
    candidates, captured = [], []
    for key, value in conn.execute("SELECT key,value FROM config WHERE key LIKE 'meal_time.%'"):
        other = int(key.split('.', 1)[1])
        state = json.loads(value)
        if other == eid or state.get('join') or not state.get('status'):
            continue
        other_ids = {r[0] for r in foods(K, conn, other)}
        if ids & other_ids:
            candidates.append((other, state))
            if captured_ids & other_ids:
                captured.append((other, state))
    # A recalled clock can bridge a prior, separately captured meal in the
    # declared-time groups. Prefer this capture occasion's clock owners.
    candidates = captured or candidates
    if len({state['at'] for _, state in candidates if state.get('at')}) > 1:
        return None  # Distinct declared meals logged together are ambiguous.
    return min(candidates, key=lambda item: (not bool(item[1].get('at')), item[0]),
               default=None)


def pending_question(K, conn, eid, *, once=False):
    state = load(conn, eid)
    if state.get('status') == 'pending':
        # A reservation is not an output receipt (including legacy state).
        return question(K, eid)
    if state.get('status') == 'open' and not once:
        turn = K._inbound_request_id()
        if not turn or turn == state.get('ask_turn'):
            # The agent relays once AFTER its last tool call in this turn.
            # Keep that final output self-contained; without turn context we
            # cannot establish that the owner has seen the earlier output.
            return question(K, eid)
    return []


def begin(K, conn, eid, join=True, once=False):
    rows = foods(K, conn, eid)
    if not rows:
        return []
    state = load(conn, eid)
    if state.get('join'):
        return pending_question(K, conn, state['join'], once=once)
    event = conn.execute('SELECT note,occurred_at FROM event WHERE id=?', (eid,)).fetchone()
    clock = stated(K, rows[0][1], event[0], event[1])
    if clock and not state.get('at'):
        # An explicitly supplied occurrence clock remains authoritative.
        set_clock(K, conn, eid, *clock)
        return finish(K, conn, eid, once=once)
    if join and not state.get('at'):
        found = sibling(K, conn, eid, rows)
        if found and found[1].get('at'):
            state = dict(found[1])
            save(conn, eid, state)
        elif found:
            save(conn, eid, dict(status='pending', join=found[0]))
            conn.commit()
            return pending_question(K, conn, found[0], once=once)
    if state.get('at'):
        # A later food in the same meal inherits the exact answered clock.
        set_clock(K, conn, eid, instant(K, state['at']), state['basis'], schedule=False)
        return finish(K, conn, eid, once=once)
    if state.get('status') in ('pending', 'open', 'manual'):
        return pending_question(K, conn, eid, once=once)
    turn = K._inbound_request_id()
    save(conn, eid, dict(status='pending', **({'ask_turn': turn} if turn else {})))
    conn.commit()
    return question(K, eid)


def emit_begin(K, conn, eid, *, once=False):
    lines = begin(K, conn, eid, once=once)
    if (any(line.startswith('MEAL_TIME_ASK\t') for line in lines)
            and queue(K, conn).get('turn') == turn_id(K)):
        lines = offer(K, conn, lines, None, None, timing=True)[0]
    for line in lines:
        print(line)
    asked = next((int(line.split('\t')[1]) for line in lines
                  if line.startswith('MEAL_TIME_ASK\t')), None)
    if asked is not None:
        # Do not suppress a retry if building/printing/flushing the question
        # failed. OPEN means the complete relay reached stdout, not merely
        # that begin() reserved it. No notification carrier is needed here.
        sys.stdout.flush()
        if not conn.in_transaction:
            conn.execute('BEGIN IMMEDIATE')
        state = load(conn, asked)
        if state.get('status') in ('pending', 'open') and not state.get('join'):
            state.update(status='open', ask_turn=K._inbound_request_id())
            save(conn, asked, state)
        conn.commit()
    hold_said(K, conn)


def set_clock(K, conn, eid, at, basis, schedule=True):
    rows = foods(K, conn, eid)
    if not rows:
        raise ValueError('meal event has no recorded food')
    day, slot = rows[0][1:3]
    stamp = iso(at)
    conn.execute('UPDATE event SET occurred_on=?,occurred_at=? WHERE id=?', (day, at.astimezone(zone(K)).isoformat(), eid))
    for bid, *_ in rows:
        conn.execute("INSERT OR REPLACE INTO block_attr VALUES(?,'meal_occurred_at',?,'user')", (bid, stamp))
        conn.execute("UPDATE record SET ts=? WHERE source_table='block' AND source_id=?", (stamp, bid))
        conn.execute('UPDATE measure SET observed_at=? WHERE block_id=?', (stamp, bid))
    data = K._satiety_state_load(conn=conn)
    eaten = {r[0] for g in K._satiety_occasions(conn, day) for r in g}
    own = next((r[0] for r in rows if r[0] in eaten), None)
    if own is None:
        # No food here is one the kit asks about (e.g. no energy).
        save(conn, eid, dict(status='answered', at=stamp, basis=basis, occasion=None))
        conn.commit()
        return
    key, ids = K._satiety_context_of(conn, data, day, slot, own)
    entry = data['meal_times'].setdefault(key, {})
    entry['occasion_ids'] = ids
    if entry.get('fullness') not in K.SATIETY_LEVELS:
        entry.update(basis=basis, eaten_at=stamp, time_event_id=eid)
        entry['minutes_since_meal'] = max(0, round((instant(K, K.now_utc())-at).total_seconds()/60, 1))
    if schedule and entry.get('fullness') not in K.SATIETY_LEVELS:
        entry.pop('asked_ids', None)
        entry.pop('reminder_due', None)
    K._satiety_state_save(data, conn=conn, commit=False)
    save(conn, eid, dict(status='answered', at=stamp, basis=basis, occasion=key))
    conn.commit()


def ask(K, date, slot, key, entry, required=True):
    slot = meal_slots.label(slot)
    question = (K._i18n('meal.satiety.ask_current',
                'After you finish {slot}, take your time and tell me how full you felt.').format(slot=slot)
                if entry['basis'] == 'current'
                else slot+_ct('database/meal_time.py#14'))
    return K.satiety_ask_lines(date, slot, required, question=question, occasion=key)


def send_card(K, conn, day, eid, lines):
    """Bypass prose regeneration using the existing strict text carrier.

    Card fences/spaces and the question travel in one message. A missing or
    failed carrier falls back to the explicit fenced relay contract.
    """
    import start_card
    push = K._photo_push_sh()
    if not push:
        return False
    text = '```\n'+K.meal_card_render(conn, day)+'\n```'
    args = ['--strict', '--text', text]
    if lines:
        args[2] += '\n\n'+lines[0].split('\t')[4]
        choices = [(token, K.satiety_label(token)) for token in K.SATIETY_LEVELS]
        if lines[0].split('\t')[3] == 'optional':
            choices.append((K.SATIETY_SKIP, K._i18n('meal.satiety.skip', 'Skip')))
        buttons = [[dict(text=label,
                        callback_data='opt:meal-fullness:%s:%s' % (eid, token))]
                   for token, label in choices]
        args += ['--buttons-json', json.dumps(buttons, ensure_ascii=False)]
    rc, ack = start_card._push(push, args)
    return not rc and bool(ack.get('message_id'))


CLOCKS_RELAY = ('MEAL_CLOCKS_LINE The MEAL_CLOCKS line is the one confirmation of this message: start '
                'the reply with its text verbatim as a plain line (no code block, no backticks), INSTEAD of every plain confirmation sentence and '
                'estimate note printed for these foods, then the card and the SATIETY_ASK as '
                'told. The last one printed replaces earlier ones. Never print the tag.')


def clocks_line(K, conn):
    """KLF-163: one line naming each eating time of this message with its
    foods, when it recorded two or more; else nothing."""
    turn = turn_id(K)
    ids = sorted(K._satiety_turn_ids(conn, turn)) if turn else []
    if not ids:
        return []
    marks = ','.join('?' for _ in ids)
    rows = conn.execute(
        'SELECT a.value,m.meal,m.name,m.id,m.date FROM ' + K.MEALS_V32 + ' m JOIN block_attr a '
        "ON a.block_id=m.id AND a.attr_token='meal_occurred_at' WHERE m.id IN (" + marks +
        ') ORDER BY a.value,m.id', ids).fetchall()
    eatings = {}
    for stamp, slot, name, mid, day in rows:
        name = re.sub(r'\s*\([^()]*\)\s*$', '', meal_label.shown(K, conn, mid, name)).strip()
        at = instant(K, stamp).astimezone(zone(K)).strftime('%H:%M')
        eatings.setdefault((day, stamp, meal_slots.label(slot), at), []).append(name)
    if len(eatings) < 2:
        return []
    parts = ['%s %s %s' % (slot, at, _ct('database/meal_time.py#38').join(names))
             for (_, _, slot, at), names in eatings.items()]
    return ['MEAL_CLOCKS\t' + ', '.join(parts) + _ct('database/meal_time.py#37'), CLOCKS_RELAY]


def finish(K, conn, eid, *, push_card=False, once=False):
    # once: plain (non-experience) foods keep the one-ask-per-occasion rule of
    # the satiety store; a captured event re-asks after its last added item.
    rows = foods(K, conn, eid)
    day, slot = rows[0][1:3]
    state = load(conn, eid)
    data = K._satiety_state_load(conn=conn)
    key = state['occasion']
    entry = data['meal_times'][key] if key else None
    manage = K._manage_on(conn, 'module_meal')
    if (manage and not K.meal_targets_set(conn)
            and K._config_stored(conn, K._MEAL_TARGET_OFFERED_KEY) is None):
        # The one-time offer owns this turn's buttons. Leave asked_ids unset
        # so the next eligible write can ask about fullness as before.
        if push_card and send_card(K, conn, day, None, []):
            K._emit_target_offer(conn)
            return [OFFER_RELAY]
        K._emit_meal_card(conn, day, offer=True)
        return [CARD_RELAY]
    lines = []
    if (manage and entry is not None
            and entry.get('fullness') not in K.SATIETY_LEVELS
            and (not set(entry.get('asked_ids') or []).intersection(entry['occasion_ids']) if once
                 else set(entry.get('asked_ids') or []) != set(entry['occasion_ids']))):
        # An estimated food keeps the REQUIRED ask (no skip); exact ones stay optional.
        required = any(K.meal_ask_grade(conn, r[3], r[0]) == 'estimate' for r in rows)
        lines = ask(K, day, slot, key, entry, required)
        entry['asked_ids'] = entry['occasion_ids']
        K._satiety_mark_asked(entry, slot)
        entry.pop('reminder_due', None)
        K._satiety_state_save(data, conn=conn)
    lines, ask_eid = offer(K, conn, lines, key, eid, day=day)
    if push_card and send_card(K, conn, day, ask_eid,
                               [l for l in lines if l.startswith('SATIETY_ASK\t')]):
        return [SENT_RELAY]
    K._emit_meal_card(conn, day)
    return lines+[CARD_RELAY]+clocks_line(K, conn)


ONE_RELAY = ('MEAL_FULLNESS_ONE One fullness question at a time. End your reply, after the card, '
             'with ONLY the SATIETY_ASK printed last (this one) and its [[OPTIONS]] marker; it '
             'replaces any SATIETY_ASK printed earlier in this message. The kit posts the next '
             'question itself after this one is answered: never write it, mention it or add words.')
LATER_RELAY = ('MEAL_FULLNESS_LATER No fullness question in this reply, not even one printed earlier '
               'in this message: the time question comes first. The kit asks fullness after it.')
NOW_ASKING = ('TOOL_ONLY The kit just posted this fullness question, with buttons: "%s". The '
              'owner\'s next fullness words or tap answer THIS eating, not an earlier one: run '
              '`%s <token>` (add --also when their message says anything else too). Never repeat or announce the question.')
QUEUE_KEY = 'meal_ask_queue'


def queue(K, conn):
    """The owed fullness questions, one queue across owner messages (KLF-150):
    wait / shown / done items, and what was on screen when this turn began."""
    row = conn.execute('SELECT value FROM config WHERE key=?', (QUEUE_KEY,)).fetchone()
    state = json.loads(row[0]) if row else None
    if not isinstance(state, dict):
        state = {}
    floor = (instant(K, K.now_utc()) - dt.timedelta(days=2)).date().isoformat()
    state['wait'] = [i for i in state.get('wait') or [] if i['date'] >= floor]
    state['done'] = [i for i in state.get('done') or [] if i['date'] >= floor]
    shown = state.get('shown')
    state['shown'] = shown if shown and shown['date'] >= floor else None
    return state


def save_queue(conn, state):
    conn.execute('INSERT OR REPLACE INTO config(key,value) VALUES(?,?)',
                 (QUEUE_KEY, json.dumps(state, ensure_ascii=False)))


def turn_id(K):
    ctx = K._inbound_context()
    turn = ctx.get('request_id') or ctx.get('text_sha')
    return str(turn) if turn else None


def enter_turn(state, turn):
    if turn and state.get('turn') != turn:
        state.update(turn=turn, before=state['shown'], answered=None)


def ids_of(data, item):
    return (data['meal_times'].get(item['key']) or {}).get('occasion_ids') or []


def owed_item(K, conn, data, item):
    entry = data['meal_times'].get(item['key']) or {}
    return (entry.get('fullness') not in K.SATIETY_LEVELS and not entry.get('retired')
            and bool(first_food(K, conn, data, item)[1]))


def first_food(K, conn, data, item):
    """(eating instant or None, first food name) of a queued question."""
    entry = data['meal_times'].get(item['key']) or {}
    ids = entry.get('occasion_ids') or []
    if not ids:
        return None, None
    marks = ','.join('?' for _ in ids)
    row = conn.execute('SELECT name FROM ' + K.MEALS_V32 + ' WHERE id IN (' + marks +
                       ') ORDER BY id LIMIT 1', ids).fetchone()
    if not row:
        return None, None
    stamp = next((v for v, in conn.execute(
        "SELECT value FROM block_attr WHERE attr_token='meal_occurred_at' AND block_id IN (" +
        marks + ') ORDER BY value', ids)), None) or entry.get('eaten_at')
    return (instant(K, stamp) if stamp else None,
            re.sub(r'\s*\([^()]*\)\s*$', '', row[0]).strip())


def order(K, conn, data, item):
    at = first_food(K, conn, data, item)[0]
    ids = (data['meal_times'].get(item['key']) or {}).get('occasion_ids') or [0]
    return (item['date'], iso(at) if at else '9999', min(ids))


def same_name(K, data, state, item):
    """True when that day has another eating of this meal name: owed, shown,
    or already answered."""
    name = (item['date'], meal_slots.stored(item['slot']))
    every = state['done'] + state['wait'] + ([state['shown']] if state['shown'] else [])
    if any(i['key'] != item['key'] and (i['date'], meal_slots.stored(i['slot'])) == name
           for i in every):
        return True
    ids = set(ids_of(data, item))
    return any(key != item['key'] and (key[:10], meal_slots.stored(key[11:].split('@')[0])) == name
               and e.get('fullness') in K.SATIETY_LEVELS and e.get('occasion_ids')
               and not ids.intersection(e['occasion_ids'])
               for key, e in data['meal_times'].items())


def question_lines(K, conn, data, state, item):
    """The existing question; when that day has another eating of the same
    meal name owed or already shown, the language file's wording naming the time and first food."""
    entry = data['meal_times'].get(item['key']) or {}
    at, food = first_food(K, conn, data, item)
    if not same_name(K, data, state, item) or not food:
        if entry.get('basis') in ('current', 'recalled'):
            return ask(K, item['date'], item['slot'], item['key'], entry, item['required'])
        return K.satiety_ask_lines(item['date'], item['slot'], item['required'], occasion=item['key'])
    if at:
        local = at.astimezone(zone(K))
        clock = K._i18n('meal.satiety.clock_minute' if local.minute else 'meal.satiety.clock_hour').format(
            h12=local.hour % 12 or 12, h24=local.hour, minute='%02d' % local.minute)
        text = K._i18n('meal.satiety.ask_named').format(time=clock, food=food)
    else:
        text = K._i18n('meal.satiety.ask_food').format(food=food)
    return K.satiety_ask_lines(item['date'], item['slot'], item['required'], question=text,
                               occasion=item['key'])


def mark(K, data, item, shown):
    """asked_at binds a typed answer: only the question on screen carries it."""
    entry = data['meal_times'].get(item['key'])
    if entry is None:
        return
    entry['asked_ids'] = entry.get('occasion_ids') or []
    entry.pop('reminder_due', None)
    if shown:
        K._satiety_mark_asked(entry, item['slot'])
    else:
        entry.pop('asked_at', None)
        entry.pop('asked_slot', None)


def time_open(K, conn, turn):
    """A meal-time question of this owner message is still open."""
    for key, value in conn.execute("SELECT key,value FROM config WHERE key LIKE 'meal_time.%'").fetchall():
        state = json.loads(value)
        if state.get('ask_turn') == turn and state.get('status') in ('open', 'manual') and not state.get('at'):
            return True
    return False


def offer(K, conn, lines, key, eid, *, timing=False, day=None):
    """(lines to print, event id of the question on screen). After a new meal
    the question shown is the day's oldest owed one; none is shown beside a
    time question. A day's only question passes through untouched."""
    turn = turn_id(K)
    ask_line = next((l for l in lines if l.startswith('SATIETY_ASK\t')), None)
    state = queue(K, conn)
    if not turn or not (ask_line or state['wait'] or state['shown']):
        return lines, eid
    enter_turn(state, turn)
    data = K._satiety_state_load(conn=conn)
    pool = state['wait'] + ([state['shown']] if state['shown'] else [])
    if ask_line:
        fields = ask_line.split('\t')
        item = dict(key=key, eid=eid, date=fields[1], slot=fields[2],
                    required=fields[3] == 'required')
        ids = set(ids_of(data, item))
        pool = [i for i in pool if i['key'] != key and not ids.intersection(ids_of(data, i))]
        pool.append(item)
        state['done'] = [i for i in state['done'] if i['key'] != key]
        day = item['date']
    day = day or state.get('date')
    pool = sorted((i for i in pool if owed_item(K, conn, data, i)),
                  key=lambda i: order(K, conn, data, i))
    today = [i for i in pool if i['date'] == day]
    held = timing or time_open(K, conn, turn)
    shown = None if held or not today else today[0]
    state.update(date=day, held=turn if held else None, owed=False, shown=shown,
                 wait=[i for i in pool if i is not shown])
    for item in pool:
        mark(K, data, item, item is shown)
    out = lines
    if held:
        if pool:
            # Beside a time question the whole reply is that question.
            out = lines + [LATER_RELAY] if timing else [LATER_RELAY]
    elif shown:
        eid = shown['eid']
        alone = len(today) + sum(i['date'] == day for i in state['done']) < 2
        if not (alone and ask_line and shown['key'] == key
                and not same_name(K, data, state, shown)):
            out = [ONE_RELAY] + question_lines(K, conn, data, state, shown)
    K._satiety_state_save(data, conn=conn, commit=False)
    save_queue(conn, state)
    conn.commit()
    return out, eid


# The tap order of SATIETY_LEVELS is not assumed: level -> recognition vocab.
FULLNESS_WORDS = (
    ('just_right', _ct('database/meal_time.py#24')),
    ('too_full', _ct('database/meal_time.py#25')),
    ('slightly_heavy', _ct('database/meal_time.py#26')),
    ('slightly_light', _ct('database/meal_time.py#27')),
    ('too_little', _ct('database/meal_time.py#28')),
    ('snack', _ct('database/meal_time.py#29')),
    ('stuffed', _ct('database/meal_time.py#30')),)


def said_words(K):
    """The owner's typed words of this turn, from the receipt the prompt hook
    wrote for it (never from a CLI argument). None on a tap or outside one."""
    import cooking_owner
    if K._inbound_context().get('source') == 'callback':
        return None
    words = cooking_owner.latest(K)
    return None if words is None else re.sub(r'^\s*\[[^\]\n]*\]\s*', '', words)


def fullness_said(words):
    """The one fullness level the words state, else None (none, or several)."""
    found = set()
    for sentence in re.findall(r'[^.!?\n,]+[.!?]?', words or ''):
        if not sentence.endswith('?'):
            found.update(level for level, pattern in FULLNESS_WORDS
                         if re.search(pattern, sentence))
    return found.pop() if len(found) == 1 else None


def bare_fullness(words):
    """True when the message is a fullness answer and nothing else."""
    level = fullness_said(words)
    if not level:
        return False
    rest = re.sub(dict(FULLNESS_WORDS)[level], '', words)
    rest = re.sub(r'[\s.!~,^]+', '', rest)
    return bool(re.fullmatch(_ct('database/meal_time.py#33'), rest))


def only_fullness(words):
    """True when the message is a fullness word and nothing it could be a
    report of: fillers and a meal name aside, in either language."""
    filler = _ct('database/meal_time.py#34')
    rest = ' '.join(w for w in re.split(r'[\s.!~,^]+', (words or '').lower())
                    if w and not re.fullmatch(filler, w))
    return bool(rest) and (bare_fullness(rest) or
                           bool(re.fullmatch(_ct('database/meal_time.py#35'), rest)))


def last_answered(K, conn, token, date, slot, occasion):
    """A fullness word typed with no question on screen corrects the eating
    whose question the owner answered last today (KLF-150). Returns that
    eating's queue item, False when none was answered today (nothing may be
    stored), or None when this is not such a message."""
    words = said_words(K)
    turn = turn_id(K)
    if token not in K.SATIETY_LEVELS or not turn or not only_fullness(words):
        return None
    data = K._satiety_state_load(conn=conn)
    state = queue(K, conn)
    same_turn = state.get('turn') == turn
    shown = state.get('before') if same_turn else state['shown']
    if ((shown and owed_item(K, conn, data, shown)) or state.get('owed')
            or (same_turn and state.get('answered') == turn)):
        return None
    target = data['meal_times'].get(occasion or K._satiety_asked_occasion(data, date, slot)) or {}
    if target.get('asked_at') and target.get('fullness') not in K.SATIETY_LEVELS:
        return None
    if K._satiety_turn_ids(conn, turn):
        return None
    today = instant(K, K.now_utc()).astimezone(zone(K)).date()
    for key, value in conn.execute("SELECT key,value FROM config WHERE key LIKE 'meal_time.%'").fetchall():
        each = json.loads(value)
        if (each.get('status') in ('open', 'manual') and not each.get('at') and
                any(r[1] >= (today - dt.timedelta(days=1)).isoformat()
                    for r in foods(K, conn, int(key.split('.', 1)[1])))):
            return None   # a meal-time question is open: the word is that eating's
    named = {meal_slots.stored(w) for w in re.findall(
        '|'.join(meal_slots.LABELS[:4] + tuple(k for k, _ in meal_slots.SLOTS[:4])), words.lower())}
    found = []
    for key, entry in data['meal_times'].items():
        if (entry.get('fullness') not in K.SATIETY_LEVELS or entry.get('retired')
                or not entry.get('recorded_at') or not entry.get('occasion_ids')
                or instant(K, entry['recorded_at']).astimezone(zone(K)).date() != today):
            continue
        item = dict(key=key, date=key[:10], slot=meal_slots.stored(key[11:].split('@')[0]))
        if (not named or item['slot'] in named) and first_food(K, conn, data, item)[1]:
            found.append((instant(K, entry['recorded_at']), key, item))
    if found:
        return max(found)[2]
    return None if named else False


def _item(key):
    return dict(key=key, date=key[:10], slot=meal_slots.stored(key[11:].split('@')[0]))


def unstored_ask(K, conn, token, key):
    """The owner line for a typed fullness word that was stored nowhere, when
    nothing else was delivered for this message (KLF-150): it offers to change
    an earlier answer, or asks which meal is meant. None otherwise. Without a
    key, or when that eating has nothing to change, the eating answered last."""
    turn = turn_id(K)
    if token not in K.SATIETY_LEVELS or not turn or said_words(K) is None:
        return None
    state = queue(K, conn)
    if state.get('answered') == turn or K._satiety_turn_ids(conn, turn):
        return None
    entries = K._satiety_state_load(conn=conn)['meal_times']

    def changes(k):
        old = (entries.get(k) or {}).get('fullness')
        return old in K.SATIETY_LEVELS and old != token and not entries[k].get('retired')

    if not (key and changes(key)):
        floor = (instant(K, K.now_utc()) - dt.timedelta(days=2)).date().isoformat()
        found = [(entry.get('recorded_at') or '', k) for k, entry in entries.items()
                 if k[:10] >= floor and changes(k) and entry.get('occasion_ids')]
        if not found:
            return K._i18n('meal.satiety.ask_which')
        key = max(found)[1]
    item = _item(key)
    state['offer'] = dict(key=key, token=token, turn=turn)
    save_queue(conn, state)
    conn.commit()
    return K._i18n('meal.satiety.change_ask').format(
        day=K._retro_date_label(dt.date.fromisoformat(item['date'])),
        slot=eating_name(K, conn, item),
        old=K._i18n('meal.satiety.recorded.' + entries[key]['fullness']),
        new=K._i18n('meal.satiety.recorded.' + token))


def offer_command(conn):
    """The command that applies the change just offered."""
    row = conn.execute('SELECT value FROM config WHERE key=?', (QUEUE_KEY,)).fetchone()
    offer = (json.loads(row[0]) if row else {}).get('offer')
    if not offer:
        return None
    item = _item(offer['key'])
    return 'database/kit_life.sh meal-satiety %s %s %s --occasion %s' % (
        item['date'], item['slot'], offer['token'], item['key'])


def offered(K, conn, token):
    """The eating whose offered change this later message takes up, once."""
    state = queue(K, conn)
    offer = state.get('offer') or {}
    turn = turn_id(K)
    if not turn or offer.get('token') != token or offer.get('turn') == turn:
        return None
    state.pop('offer')
    save_queue(conn, state)
    conn.commit()
    return _item(offer['key'])


MOVED_KEY = 'meal_satiety.moved'


def _moved(conn):
    row = conn.execute('SELECT value FROM config WHERE key=?', (MOVED_KEY,)).fetchone()
    return json.loads(row[0]) if row else []


def note_moved(conn, key, entry):
    """An unanswered eating every food has left, remembered for its old buttons."""
    note = dict(key=key, slot=entry.get('asked_slot'), asked_at=entry.get('asked_at'))
    conn.execute('INSERT OR REPLACE INTO config(key,value) VALUES(?,?)',
                 (MOVED_KEY, json.dumps((_moved(conn) + [note])[-20:], ensure_ascii=False)))


def was_moved(conn, key):
    return any(n['key'] == key for n in _moved(conn))


def moved_last(K, conn, data, date, slot):
    """True when the question asked last for this slot is one every food left."""
    def asked(items):
        return max((e['asked_at'] for k, e in items
                    if k.startswith(date + '_') and e.get('asked_at')
                    and meal_slots.stored(e.get('slot') or e.get('asked_slot'))
                    == meal_slots.stored(slot)), default=None)
    gone = asked((n['key'], n) for n in _moved(conn))
    live = asked(data['meal_times'].items())
    return bool(gone) and (not live or gone >= live)


def eating_name(K, conn, item):
    """'<time> <food>' when that day has another eating of the same meal name,
    as its question would name it; else the meal name."""
    data = K._satiety_state_load(conn=conn)
    at, food = first_food(K, conn, data, item)
    if not food or not same_name(K, data, queue(K, conn), item):
        return meal_slots.label(item['slot'])
    if not at:
        return food
    local = at.astimezone(zone(K))
    clock = K._i18n('meal.satiety.clock_minute' if local.minute else 'meal.satiety.clock_hour').format(
        h12=local.hour % 12 or 12, h24=local.hour, minute='%02d' % local.minute)
    return clock + ' ' + food


def names_food(K, conn, words, ids):
    """True when the words name one of these foods."""
    if not words or not ids:
        return False
    text = ''.join(words.split())
    marks = ','.join('?' for _ in ids)
    for name, in conn.execute('SELECT name FROM ' + K.MEALS_V32 +
                              ' WHERE id IN (' + marks + ')', list(ids)):
        name = re.sub(r'\([^()]*\)', '', name).strip()
        if any(len(part) > 1 and part in text for part in [''.join(name.split())] + name.split()):
            return True
    return False


def ties(K, conn, words, mid):
    """True when the words tie an added food to the eating that holds food mid:
    they name its food, say it went with it, state its own clock, or are the
    very message that reported it."""
    if mid in K._satiety_turn_ids(conn, turn_id(K)):
        return True
    day = conn.execute('SELECT date FROM ' + K.MEALS_V32 + ' WHERE id=?', (mid,)).fetchone()[0]
    ids = next(([r[0] for r in g] for g in K._satiety_occasions(conn, day)
                if mid in [r[0] for r in g]), [mid])
    if re.search(_ct('database/meal_time.py#31'), words) or names_food(K, conn, words, ids):
        return True
    stamp = conn.execute("SELECT value FROM block_attr WHERE block_id=? AND "
                         "attr_token='meal_occurred_at'", (mid,)).fetchone()
    return bool(stamp) and any(
        int(h) % 12 == instant(K, stamp[0]).astimezone(zone(K)).hour % 12
        for h in re.findall(_ct('database/meal_time.py#32'), words))


def keeps(K, conn, token, key, ids, entry):
    """True when a typed answer must not be stored on this eating (KLF-150):
    it is already answered and the owner does not name it, or no question is on
    screen for it and the message is neither its report nor names it."""
    words = said_words(K)
    if words is None or names_food(K, conn, words, ids):
        return False
    turn = turn_id(K)
    if entry.get('fullness') in K.SATIETY_LEVELS:
        return token != entry['fullness']
    if entry.get('asked_at') or set(ids or []) & K._satiety_turn_ids(conn, turn):
        return False
    if not ids:
        return bare_fullness(words)
    roots = {r[0] for r in conn.execute(
        'SELECT re.event_id FROM record r JOIN record_event re ON re.record_id=r.id '
        "WHERE r.source_table='block' AND r.source_id IN (" + ','.join('?' for _ in ids) + ')', ids)}
    states = [load(conn, e) for e in roots]
    # Its time question is open: the answer is this eating's own.
    return not any(s.get('join') or (s.get('status') and not s.get('at')) for s in states)


def hold_said(K, conn):
    """A fullness answer in the message that opened a meal-time question is the
    kit's to hold, whether or not the agent passes it on. Only when it can mean
    that one eating: no question was on screen, nothing else was answered, and
    every food of this message waits on that one clock."""
    turn = turn_id(K)
    token = fullness_said(said_words(K)) if turn else None
    if not token:
        return
    state = queue(K, conn)
    before = state.get('before') if state.get('turn') == turn else state['shown']
    if state.get('turn') == turn and state.get('answered') == turn:
        before = True
    data = K._satiety_state_load(conn=conn)
    if before and (before is True or
                   (data['meal_times'].get(before['key']) or {}).get('fullness') not in K.SATIETY_LEVELS):
        return
    open_roots = {}
    for key, value in conn.execute("SELECT key,value FROM config WHERE key LIKE 'meal_time.%'").fetchall():
        each = json.loads(value)
        if (each.get('ask_turn') == turn and not each.get('at') and not each.get('join')
                and each.get('status') in ('open', 'manual')):
            open_roots[int(key.split('.', 1)[1])] = each
    covered = set()
    for key, value in conn.execute("SELECT key,value FROM config WHERE key LIKE 'meal_time.%'").fetchall():
        eid = int(key.split('.', 1)[1])
        if eid in open_roots or json.loads(value).get('join') in open_roots:
            covered.update(r[0] for r in foods(K, conn, eid))
    single = len(open_roots) == 1 and K._satiety_turn_ids(conn, turn) <= covered
    for eid, each in open_roots.items():
        if single and not each.get('fullness_pending'):
            each.update(fullness_pending=token, held_by_kit=turn)
        elif not single and each.get('held_by_kit') == turn:
            each.pop('fullness_pending', None)
            each.pop('held_by_kit', None)
        save(conn, eid, each)
    conn.commit()


def typed_target(K, conn, token, occasion=None):
    """The queued question a TYPED fullness answer belongs to: the one shown
    last before this message. None for taps, outside an owner turn, or when
    the answer is about food this very message reported."""
    ctx = K._inbound_context()
    turn = turn_id(K)
    if token not in K.SATIETY_LEVELS or not turn or ctx.get('source') == 'callback':
        return None
    state = queue(K, conn)
    same_turn = state.get('turn') == turn
    item = state.get('before') if same_turn else state['shown']
    if not item:
        return None
    data = K._satiety_state_load(conn=conn)
    if not first_food(K, conn, data, item)[1]:
        return None
    entry = data['meal_times'].get(item['key']) or {}
    if entry.get('fullness') in K.SATIETY_LEVELS:
        # Answered in this message already: a second, different answer is the
        # owner speaking about the next eating too; a repeat stays put.
        if not (same_turn and state.get('answered') == turn) or token != entry['fullness']:
            return None
    if occasion and occasion != item['key']:
        named = data['meal_times'].get(occasion) or {}
        words = said_words(K)
        if (named.get('fullness') in K.SATIETY_LEVELS
                and names_food(K, conn, words, named.get('occasion_ids'))
                and not names_food(K, conn, words, entry.get('occasion_ids'))):
            return None
        ids = (data['meal_times'].get(occasion) or {}).get('occasion_ids') or []
        if ids and set(ids) <= K._satiety_turn_ids(conn, turn):
            return None
    return item


def push_ask(K, eid, line):
    """The question, alone, with its own buttons."""
    import start_card
    push = K._photo_push_sh()
    if not push:
        return False
    fields = line.split('\t')
    choices = [(token, K.satiety_label(token)) for token in K.SATIETY_LEVELS]
    if fields[3] == 'optional':
        choices.append((K.SATIETY_SKIP, K._i18n('meal.satiety.skip', 'Skip')))
    buttons = [[dict(text=label, callback_data='opt:meal-fullness:%s:%s' % (eid, token)
                     if eid else 'opt:' + label)] for token, label in choices]
    rc, ack = start_card._push(push, ['--strict', '--text', fields[4],
                                      '--buttons-json', json.dumps(buttons, ensure_ascii=False)])
    return not rc and bool(ack.get('message_id'))


ACK_SENT = ('MEAL_FULLNESS_ACK_SENT The kit already posted this answer\'s reply and then the next '
            'fullness question; the owner is reading both. Your whole final reply is the single word '
            'NO_PUSH. No Korean or English sentence about what was recorded or delivered, before or '
            'after it.')


def push_text(K, text):
    import start_card
    push = K._photo_push_sh()
    if not push:
        return False
    rc, ack = start_card._push(push, ['--strict', '--text', text])
    return not rc and bool(ack.get('message_id'))


ALSO_RELAY = ('MEAL_FULLNESS_ALSO Nothing was posted: this one reply carries everything. First '
              'the SATIETY_REPLY verbatim (and the card, if one is printed here). Then handle the '
              'REST of the owner\'s message as you would any message (record new food, answer '
              'their question); never skip it. If a SATIETY_ASK is printed (here, or by a later '
              'meal-add in this turn), END the reply with the LAST one printed and its '
              '[[OPTIONS]] marker, nothing after it. A MEAL_TIME_ASK printed later ends the '
              'reply instead, with no fullness question.')


def advance(K, conn, answered=None, lead=None, also=False):
    """Post the next question once the one on screen is answered. Returns the
    owner line saying it is still owed when it cannot be posted, else None.
    lead() delivers the answer's acknowledgement first; the question is never
    posted before it. also: the message has more to handle, so nothing is
    posted; the next question is printed to end the model's own reply."""
    state = queue(K, conn)
    if not (state['wait'] or state['shown']):
        return None
    turn = turn_id(K)
    if answered:
        enter_turn(state, turn)
    data = K._satiety_state_load(conn=conn)
    due = state.get('owed') or (state.get('held') and not time_open(K, conn, state['held']))
    item = next((i for i in state['wait'] + [state['shown']] if i and i['key'] == answered), None)
    if item:
        state['done'].append(item)
        state.update(date=item['date'], answered=turn)
        if state['shown'] is item:
            state['shown'], due = None, True
        else:
            state['wait'].remove(item)
    owed = None
    if due:
        pool = state['wait'] + ([state['shown']] if state['shown'] else [])
        pool = sorted((i for i in pool if owed_item(K, conn, data, i)),
                      key=lambda i: order(K, conn, data, i))
        state.update(wait=pool, shown=None, owed=False, held=None)
        for each in pool:
            mark(K, data, each, False)
        nxt = next((i for i in pool if i['date'] == state.get('date')), None)
        if nxt and also and turn and time_open(K, conn, turn):
            state['held'] = turn
            print(LATER_RELAY)
        elif nxt:
            line = question_lines(K, conn, data, state, nxt)[0]
            sent = True
            if not (also and turn):
                sent = (lead() if lead else True) and push_ask(K, nxt['eid'], line)
            if not sent:
                state['owed'] = True
                owed = K._i18n('meal.satiety.owed').format(question=line.split('\t')[4])
            else:
                state['wait'].remove(nxt)
                state['shown'] = nxt
                mark(K, data, nxt, True)
                if also and turn:
                    print(line)
                else:
                    print(NOW_ASKING % (line.split('\t')[4], 'database/kit_life.sh ' + (
                        'meal-fullness %s' % nxt['eid'] if nxt['eid'] else
                        'meal-satiety %s %s --occasion %s' % (nxt['date'], nxt['slot'], nxt['key']))))
    K._satiety_state_save(data, conn=conn, commit=False)
    save_queue(conn, state)
    conn.commit()
    return owed


def ask_next(K):
    """The next turn's retry of an owed question (UserPromptSubmit)."""
    with closing(K.get_conn()) as conn:
        advance(K, conn)


def on_screen(K, conn, date, slot):
    """The eating whose queued question is on screen for this meal name."""
    state = queue(K, conn)
    item = state['shown']
    if (item and (state['wait'] or state['done']) and item['date'] == date
            and meal_slots.stored(item['slot']) == meal_slots.stored(slot)):
        return item['key']
    return None


HELD_RELAY = ('MEAL_FULLNESS_HELD The fullness answer is kept and applies once the meal '
              'time lands. The open meal-time question stays as it is: reply exactly '
              'NO_PUSH, no sentence of your own, never ask the time again.'
         ' ' + SPEAK)


def hold_fullness(K, conn, eid, token):
    """A fullness answer given while the meal-time ask is open: stored on the
    clock root and applied once the time lands (never dropped, never re-asked)."""
    if token not in K.SATIETY_LEVELS:
        raise ValueError('fullness must be one of %s' % '|'.join(K.SATIETY_LEVELS))
    state = load(conn, eid)
    if state.get('join'):
        eid = state['join']
        state = load(conn, eid)
    state['fullness_pending'] = token
    save(conn, eid, state)
    conn.commit()
    print('MEAL_FULLNESS_HELD\t%s\t%s' % (eid, token))
    print(HELD_RELAY)


NOW_WORDS = ('now', _ct('database/meal_time.py#21'), _ct('database/meal_time.py#22'))


def tapped_ask(K, ctx):
    """True when the tapped bubble is recorded as asking the meal time."""
    return tap_answer.asks(K._instance_root(), ctx, QUESTION)


def now_evidence(K, said=None):
    """True when the owner themselves answered "now" in this turn: a tap on the
    "now" button of a bubble the bridge recorded as this ask (whatever its text
    shows), or a message turn the owner answered (answered_this_turn)."""
    ctx = K._inbound_context()
    if ctx and ctx.get('source') == 'callback':
        if not tapped_ask(K, ctx):
            return False
        # On this ask: the first button is "now" (CHOICES order; a bubble sent
        # before the offset buttons has two). The label only tells which button
        # it is when the model reordered them.
        label = tap_answer.bare(K._tap_confirm_tag(ctx)[0] or K._tap_label(ctx))
        first = 1 in (tap_answer.position(ctx, len(CHOICES)), tap_answer.position(ctx, 2))
        return label in NOW_WORDS or (first and label not in [c[1] for c in CHOICES[1:]])
    return answered_this_turn(K, said)


def text_sha(text):
    """The bridge's inbound text_sha: sha256 of the NFC text, spaces kept."""
    import hashlib
    import unicodedata
    return hashlib.sha256(unicodedata.normalize('NFC', str(text)).encode('utf-8')).hexdigest()


def answered_this_turn(K, said):
    """The one rule for an owner-supplied value (KLF-159): the agent reads the
    words and supplies the value; the kit only checks that the owner really
    answered in this turn: a tap on this ask, or a message turn where --said is
    the whole message verbatim (its sha is the turn's). The words are never
    parsed here. Outside an owner turn (SDK, nightly, tests) there is nobody to
    ask."""
    ctx = K._inbound_context()
    if not ctx:
        return True
    if ctx.get('source') == 'callback':
        return tapped_ask(K, ctx)
    sha = ctx.get('text_sha') or (ctx.get('text') and text_sha(ctx['text']))
    return said is not None and bool(sha) and text_sha(said) == sha


def clock_written(K, day, value, said, slot=None):
    """KLF-163: the agent reads the clock, the kit only confirms it. True when
    said is copied from a message the owner really sent recently and holds a
    clock written there that is the value's (hour, and minutes as written).
    "now" and the offset buttons are never a written clock."""
    import unicodedata
    import cooking_owner
    if not said or value in NOW_WORDS or value in AGO_MINUTES:
        return False
    try:
        local = parse(K, day, value, slot)[0].astimezone(zone(K))
    except ValueError:
        return False

    def tight(text):
        return ''.join(unicodedata.normalize('NFC', str(text)).split())

    quote = tight(said)
    for words in cooking_owner.recent(K):
        words = unicodedata.normalize('NFC', words)
        if quote not in tight(words):
            continue
        for match in re.finditer(_ct('database/meal_time.py#06'), words):
            period, hour, colon, minute, half = match.groups()
            # "3 hours" is a length of time, not three o'clock.
            if words[match.end():].startswith(_ct('database/meal_time.py#36')):
                continue
            hour, minute = int(hour), 30 if half else int(colon or minute or 0)
            if period:
                fits = local.hour == hour % 12 + (12 if period == _ct('database/meal_time.py#08') else 0)
            else:
                fits = local.hour == hour or (hour <= 12 and local.hour % 12 == hour % 12)
            if fits and local.minute == minute and tight(match.group(0)) in quote:
                return True
    return False


def asked_this_turn(K, state):
    """True while the open time ask was raised by the message turn in progress:
    the owner has not seen it, so nothing in this turn answers it. A time the
    message itself states goes in at capture (experience-capture --at)."""
    ctx = K._inbound_context()
    return bool(ctx and ctx.get('source') != 'callback' and not state.get('at')
                and state.get('ask_turn') and state['ask_turn'] == K._inbound_request_id())


UNSEEN_ASK = ('MEAL_TIME_REFUSED: the time ask was raised in this turn and the owner has not '
              'seen it. Nothing was recorded. Send the printed MEAL_TIME_ASK reply and stop; '
              'their next message or tap answers it. Say nothing about this refusal.')


def typed_label(K):
    """The button label the owner typed as their whole message, spaces or not,
    else None (sha compare only: the words are not read). Returned as typed, so
    it hashes to the turn."""
    ctx = K._inbound_context()
    if not ctx or ctx.get('source') == 'callback':
        return None
    return next((form for _, label in CHOICES for form in (label, ''.join(label.split()))
                 if text_sha(form) == ctx.get('text_sha')), None)


def answer(K, args):
    args = list(args)
    said = None
    if len(args) == 4 and args[2] == '--said':
        said, args = args[3], args[:2]
    if len(args) != 2:
        raise ValueError('meal-time <event id> <now|manual|clock> [--said <owner message verbatim>]')
    eid, value = int(args[0]), args[1].strip()
    pending = None
    with closing(K.get_conn()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        state = load(conn, eid)
        if not state:
            raise ValueError('no pending meal clock')
        if state.get('at'):
            if said is not None and value not in K.SATIETY_LEVELS:
                for bid, *_ in foods(K, conn, eid):
                    print('TOOL_ONLY This food already has an eating time; nothing changed. '
                          'If the owner gives another time: meal-upd %s --eaten-at <their clock> '
                          '--said <their message>. Never delete and re-add.' % bid)
            return  # A duplicate/stale button never moves the meal or resets its timer.
        if value in K.SATIETY_LEVELS:
            # A fullness token is never a clock: keep it for the time to come.
            return hold_fullness(K, conn, eid, value)
        if state.get('join'):
            eid = state['join']  # Stale button from a joined food: the root owns the answer.
            state = load(conn, eid)
            if state.get('at'):
                return
        # KLF-163: a clock the owner wrote needs no new answer from them.
        rows = foods(K, conn, int(args[0]))
        written = bool(rows) and clock_written(K, rows[0][1], value, said, rows[0][2])
        if asked_this_turn(K, state) and not written:
            raise ValueError(UNSEEN_ASK)
        # A typed button label arrives without --said (the printed answer command).
        said = said if said is not None else typed_label(K)
        rows = foods(K, conn, eid)
        value = next((key for key, label in CHOICES[1:-1] if value == label), value)
        if value in ('manual', _ct('database/meal_time.py#15')):
            save(conn, eid, dict(status='manual', **{k: state[k] for k in ('fullness_pending',) if k in state}))
            for line in question(K, eid, manual=True):
                print(line)
            return
        if value in NOW_WORDS and not now_evidence(K, said):
            raise ValueError('MEAL_TIME_REFUSED: "now" is the owner\'s answer, not the agent\'s. '
                             'The meal clock stays open and a held fullness answer stays held; '
                             'only a tap on the ask or the owner\'s own message in this turn answers it '
                             '(pass their message verbatim with --said). '
                             'Nothing was recorded. Send nothing about this refusal.')
        if value not in NOW_WORDS and not written and not answered_this_turn(K, said):
            raise ValueError('MEAL_TIME_REFUSED: no owner answer for this clock. Pass with --said '
                             'the clock words copied from the owner\'s recent message, or their '
                             'whole message of this turn verbatim, with the clock you worked out '
                             'from it. The meal clock stays open and a held '
                             'fullness answer stays held. Nothing was recorded. '
                             'Send nothing about this refusal.')
        try:
            at, basis = parse(K, rows[0][1], value, rows[0][2])
        except ValueError as e:
            raise ValueError('%s (a fullness answer goes to meal-fullness %s <token>, '
                             'never here)' % (e, eid))
        pending = state.get('fullness_pending')
        if pending is None:
            current = queue(K, conn)
            if not current['shown'] and not (current.get('turn') == turn_id(K) and current.get('before')):
                pending = fullness_said(said_words(K))
        set_clock(K, conn, eid, at, basis)
        for other, in conn.execute("SELECT key FROM config WHERE key LIKE 'meal_time.%'").fetchall():
            joined = int(other.split('.', 1)[1])
            if load(conn, joined).get('join') == eid and foods(K, conn, joined):
                set_clock(K, conn, joined, at, basis, schedule=False)
        if pending is None:
            for line in finish(K, conn, eid, push_card=True):
                print(line)
            return
        day, slot = rows[0][1:3]
        occasion = load(conn, eid)['occasion']
        if not occasion:
            for line in finish(K, conn, eid, push_card=True):
                print(line)
            return
    # The held fullness lands now, after the clock: the card, then its reply.
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        K.cli_meal_satiety([day, slot, pending, '--occasion', occasion], ack_first=False, held=True)
    text = buf.getvalue()
    if 'MEAL_CARD_BEGIN' not in text:
        with closing(K.get_conn()) as conn:
            K._emit_meal_card(conn, day)
    print(text, end='')
    print(CARD_RELAY)


def alerts(K, conn, now_ts, scope):
    import satiety_store
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='satiety_answer'").fetchone():
        return []
    if not scope.accepts(K._health_agent(conn)) or not K._manage_on(conn, 'module_meal'):
        return []
    now = dt.datetime.fromtimestamp(now_ts, dt.timezone.utc)
    out = []
    for key, entry in satiety_store.load(conn)['meal_times'].items():
        due = instant(K, entry.get('reminder_due'))
        if not due or now < due or entry.get('fullness') in K.SATIETY_LEVELS or entry.get('asked_ids'):
            continue
        eid = entry.get('time_event_id')
        if not eid or not foods(K, conn, eid):
            continue
        day, slot = foods(K, conn, eid)[0][1:3]
        lines = ask(K, day, slot, key, entry)
        text = lines[0].split('\t')[4]
        choices = [(t, K.satiety_label(t)) for t in K.SATIETY_LEVELS]
        buttons = [[dict(text=label, callback_data='opt:meal-fullness:%s:%s' % (eid, token))]
                   for token, label in choices]
        out.append(dict(key='meal-satiety:'+key, kind='meal_satiety', alert='start',
            header_time=0, lead_min=0, hhmm='', title=text, lines=[text],
            links=[], helper=True, buttons=buttons, occasion=key, event_id=eid))
    return out


def deliver(K, db_path, alert, now, push=None):
    """Existing strict reminder carrier; a failed send remains due for retry."""
    import start_card
    push = push if push is not None else K._photo_push_sh()
    if not push:
        return False
    with sqlite3.connect(db_path, timeout=5) as conn:
        conn.execute('BEGIN IMMEDIATE')
        data = K._satiety_state_load(conn=conn)
        entry = data['meal_times'].get(alert['occasion'], {})
        if (not K._manage_on(conn, 'module_meal') or entry.get('fullness') in K.SATIETY_LEVELS
                or entry.get('asked_ids') or not entry.get('reminder_due')):
            return True
        if instant(K, entry['reminder_due']) > instant(K, now):
            return False
        state = queue(K, conn)
        if state['shown'] and state['shown']['key'] != alert['occasion']:
            day = alert['occasion'][:10]
            if state['shown']['date'] == day:
                # Another question is on screen: this one waits its turn.
                state['wait'].append(dict(key=alert['occasion'], eid=alert.get('event_id'), date=day,
                                          slot=alert['occasion'][11:].split('@')[0], required=True))
                entry['asked_ids'] = entry['occasion_ids']
                entry.pop('reminder_due', None)
                save_queue(conn, state)
                K._satiety_state_save(data, conn=conn, commit=False)
                return True
        rc, ack = start_card._push(push, ['--strict', '--text', alert['title'],
            '--buttons-json', json.dumps(alert['buttons'], ensure_ascii=False)])
        if rc or not ack.get('message_id'):
            return False
        entry['asked_ids'] = entry['occasion_ids']
        K._satiety_mark_asked(entry, alert['occasion'][11:].split('@')[0])
        entry.pop('reminder_due', None)
        K._satiety_state_save(data, conn=conn, commit=False)
        day = alert['occasion'][:10]
        item = dict(key=alert['occasion'], eid=alert.get('event_id'), date=day,
                    slot=alert['occasion'][11:].split('@')[0], required=True)
        state['wait'] = [i for i in state['wait'] if i['key'] != item['key']]
        if state['shown'] and state['shown']['key'] != item['key']:
            state['wait'].append(state['shown'])
        state.update(shown=item, date=day)
        save_queue(conn, state)
    return True


def retime(K, mid, value, said=None):
    """The owner's eating time for one recorded food (KLF-150): the row stays,
    leaves foods eaten at another time, and its eating is asked if unanswered."""
    answered = answered_this_turn(K, said)
    with closing(K.get_conn()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT date,meal,name FROM '+K.MEALS_V32+' WHERE id=?', (mid,)).fetchone()
        link = conn.execute(
            'SELECT re.event_id,r.id FROM record r JOIN record_event re ON re.record_id=r.id '
            "WHERE r.source_table='block' AND r.source_id=? AND re.role='primary' "
            'ORDER BY re.event_id DESC LIMIT 1', (mid,)).fetchone()
        if not row or not link:
            raise ValueError('no recorded meal food with that id')
        day, slot = row[0], row[1]
        written = clock_written(K, day, value, said, slot)
        if not (answered or written):
            raise ValueError('MEAL_TIME_REFUSED: pass with --said the clock words copied from the '
                             'owner\'s recent message, or their whole message of this turn '
                             'verbatim, with the clock you worked out from it. Nothing was '
                             'changed. Send nothing about this refusal.')
        at, basis = parse(K, day, value, slot)
        eid, record = link
        state = load(conn, eid)
        if state.get('join'):
            state = load(conn, state['join'])
        if asked_this_turn(K, state) and not written:
            raise ValueError(UNSEEN_ASK)
        stamp = iso(at)
        data = K._satiety_state_load(conn=conn)
        group = next((g for g in K._satiety_occasions(conn, day)
                      if mid in [r[0] for r in g]), [])
        old = conn.execute("SELECT value FROM block_attr WHERE block_id=? AND "
                           "attr_token='meal_occurred_at'", (mid,)).fetchone()
        shared = ({r[0] for r in group} | {r[0] for r in foods(K, conn, eid)}) - {mid}
        split = bool(shared) and (not old or old[0] != stamp)
        if split:
            title = conn.execute('SELECT title FROM event WHERE id=?', (eid,)).fetchone()[0]
            new = K._meal_event_new(conn, title, day)
            conn.execute('DELETE FROM record_event WHERE record_id=? AND event_id=?', (record, eid))
            conn.execute('DELETE FROM event_timeblock WHERE event_id=? AND timeblock_id=?', (eid, mid))
            conn.execute("INSERT INTO record_event(record_id,event_id,role,source) "
                         "VALUES(?,?,'primary','capture')", (record, new))
            conn.execute('INSERT INTO event_timeblock(event_id,timeblock_id) VALUES(?,?)', (new, mid))
            conn.execute("DELETE FROM config WHERE key=? AND NOT EXISTS(SELECT 1 FROM record_event "
                         "WHERE event_id=?)", ('meal_time.'+str(eid), eid))
            eid = new
        if split:
            # Its own eating time: no longer "with" any food of the old eating.
            conn.execute("DELETE FROM block_attr WHERE attr_token='meal_with' AND "
                         "(block_id=? OR value=?)", (mid, str(mid)))
        conn.commit()
        if split and any(mid in (e.get('occasion_ids') or []) for e in data['meal_times'].values()):
            conn.execute("INSERT OR REPLACE INTO block_attr VALUES(?,'meal_occurred_at',?,'user')",
                         (mid, stamp))
            conn.commit()
            K._meal_leave_occasion(conn, mid, slot)
        if load(conn, eid).get('join'):
            save(conn, eid, {})
        set_clock(K, conn, eid, at, basis)
        # KLF-161: this answered an open time question, so the kit posts the card.
        answering = state.get('status') in ('pending', 'open', 'manual') and not state.get('at')
        for line in finish(K, conn, eid, push_card=answering):
            print(line)


def fullness(K, args):
    also = [a for a in args if a == '--also']
    args = [a for a in args if a != '--also']
    if len(args) != 2:
        raise ValueError('meal-fullness <event id> <satiety token> [--also]')
    with closing(K.get_conn()) as conn, conn:
        state = load(conn, int(args[0]))
        if not state.get('occasion'):
            shown = typed_target(K, conn, args[1])
            if shown:
                # A question is on screen: the typed answer is its answer.
                state = dict(status='answered', at=True, occasion=shown['key'])
                args = [str(shown['eid'] or args[0]), args[1]]
        rows = foods(K, conn, int(args[0]))
        if rows and state.get('status') in ('pending', 'open', 'manual') and not state.get('at'):
            # The meal-time ask is still open: keep the answer for the clock.
            return hold_fullness(K, conn, int(args[0]), args[1])
        if not state.get('occasion') or not rows:
            raise ValueError('meal time is unresolved')
        day, slot = rows[0][1:3]
    K.cli_meal_satiety([day, slot, args[1], '--occasion', state['occasion']] + also)
