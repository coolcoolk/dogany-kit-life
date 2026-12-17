"""Storage deadline (bogwan-gihan) of home food. Computed, never stored.

Per item: the package date when the owner gave one, else the day it entered its
current storage (purchase / freezing / thaw) plus typical days for the food type
and storage method; an opened item is also capped by opened-day + opened days.
Thawing from frozen restarts the count from the thaw day (fridge rules).
Leftover dishes (made_dish.remaining > 0) are refrigerated cooked food.

An item with no recorded storage (the agent records it when adding the item)
has NO deadline and never ages. An item whose food type is not recognised and
that has no package date has NO deadline (nothing is invented). Staples without a count never carry one.
"""
import datetime
import json
import os
import re
import sys

import shop as S

# The data table lives in pantry_freshness_rules.json beside this module:
# per food type the name keywords, days per storage as [sealed, opened]
# ('fridge'/'freezer'/'room'; a missing key = not supported, no deadline;
# a null day = package date only), 'thawed' = fridge days after thaw, and
# the public source rows it was read from (URL + the quoted range). Days are
# the SHORTER end of each quoted range (a missed warning costs more than an
# early one). Package dates always win over the table.
# Keywords are deliberately specific: a short word that is a substring of other
# foods (tomato inside a tomato pasta sauce name, radish, pear) is left out;
# unmatched food has no deadline.
_RULES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'i18n', 'pantry_freshness_rules.json')
with open(_RULES_FILE, encoding='utf-8') as _fh:
    _DOC = json.load(_fh)
RULES = {k: dict(v, words=tuple(v['words']),
                 **{s: tuple(v[s]) for s in ('fridge', 'freezer', 'room') if s in v})
         for k, v in _DOC['rules'].items()}
ORDER = tuple(_DOC['order'])
USE = _DOC['use']
STORAGES = ('fridge', 'freezer', 'room')
SOON_DAYS = 7          # "(N days left)" is shown up to this many days ahead
DISH_DAYS = RULES['cooked']['fridge'][0]

# Visible copy: i18n keys (ko/en bundles); English fallback only.
COPY = {
    'pantry.pin.title': '\U0001f9ca **Food at home**',
    'pantry.brief.title': '\U0001f9ca **Use-by soon**',
    'pantry.storage.fridge': 'fridge',
    'pantry.storage.freezer': 'freezer',
    'pantry.storage.room': 'room temp',
    'pantry.deadline': 'use by {date}',
    'pantry.left.today': '(today)',
    'pantry.left.tomorrow': '(by tomorrow)',
    'pantry.left.days': '({n} days left)',
    'pantry.brief.until': 'by tomorrow ({date})',
    'pantry.left.expired': '(expired)',
    'pantry.expired.title': '\U0001f9ca **Past use-by**',
    'pantry.expired.line': '{name} · ended {date}',
    'pantry.discard.button': '{name} thrown out',
    'pantry.discard.button_dated': '{name} {date} thrown out',
}


def _kit():
    # the running kit (kit_life.py as __main__, or imported); never a second copy
    for name in ('kit_life', '__main__'):
        mod = sys.modules.get(name)
        if mod is not None and hasattr(mod, '_i18n'):
            return mod
    import kit_life
    return kit_life


def say(key, **kw):
    text = _kit()._i18n(key, COPY[key])
    try:
        return text.format(**kw) if kw else text
    except (KeyError, IndexError, ValueError):
        return COPY[key].format(**kw)


def _d(text):
    return datetime.date.fromisoformat(text) if text else None


def _compact(text):
    return ''.join(ch for ch in str(text or '').casefold() if ch.isalnum())


_SIZE = re.compile(r'\s*(\d+(?:\.\d+)?)\s*(kg|g|ml|l)\s*$', re.I)


def strip_size(name):
    """A pack size written after a name ("lemon juice 500ml") is not part of what it is."""
    return _SIZE.sub('', str(name or '')).strip() or str(name or '')


def _meat(n):
    return any(w in n for w in USE['meat_words']) or any(
        w in n for k in ('red_meat', 'poultry', 'fish') for w in RULES[k]['words'])


def kept_form(names):
    """A seasoning / processed / dry-goods form, read from the compound's head
    (its last word) or a 'minced' prefix on a non-meat name: used a little at a time."""
    for n in (_compact(strip_size(x)) for x in names):
        if n and (any(n.endswith(h) for h in USE['kept_heads'])
                  or (any(n.startswith(p) for p in USE['kept_prefixes']) and not _meat(n))):
            return True
    return False


def food_type(name, aliases=()):
    names = [strip_size(name)] + [strip_size(a) for a in aliases]
    if kept_form(names):
        return None   # lemon juice is not a lemon, minced garlic is not ground meat
    for key in ORDER:
        hit = [n for n in names if any(w in n for w in RULES[key]['words'])]
        if key == 'ground_meat':
            hit = [n for n in hit if _meat(_compact(n)) or any(w in n for w in ('\uac04\uace0\uae30', '\ubbfc\uc2a4'))]
        if hit:
            return key
    return None


def has_columns(c):
    return any(r[1] == 'storage' for r in c.execute('PRAGMA table_info(owned_stock)'))


def has_shelf(c):
    return any(r[1] == 'shelf_days' for r in c.execute('PRAGMA table_info(owned_stock)'))


def shelf_days(c, owned_id):
    """The agent's own judgement of how long this item keeps (days), as stored on its stock row; None = never judged."""
    if not has_shelf(c):
        return None
    row = c.execute('SELECT shelf_days FROM owned_stock WHERE owned_id=?', (owned_id,)).fetchone()
    return row[0] if row and row[0] else None


def set_shelf(c, owned_id, days):
    """Store the shelf life the agent judged for a perishable (raw meat, fish, fresh produce)."""
    try:
        days = int(days)
    except (TypeError, ValueError):
        raise ValueError('--shelf-days N (whole days, 1 or more)')
    if days < 1:
        raise ValueError('--shelf-days N (whole days, 1 or more)')
    if not has_shelf(c):
        raise ValueError('shelf judgement requires migration 120')
    owned = S._owned_must(c, owned_id)
    if c.execute('UPDATE owned_stock SET shelf_days=? WHERE owned_id=?', (days, owned['id'])).rowcount != 1:
        raise ValueError('no stock row for this item (shop-stock-set first)')


def judge(c, owned_id, shelf_days=None):
    """Intake-time judgement: store the agent's shelf days on the stock row if there is one
    (a non-consumable has no stock row and needs none)."""
    if not shelf_days or not has_shelf(c):
        return
    if c.execute('SELECT 1 FROM owned_stock WHERE owned_id=?', (owned_id,)).fetchone():
        set_shelf(c, owned_id, shelf_days)


def reflect_judgement(c, lines, owned_id):
    """An intake reply is built before the judgement is written: re-state this item's STOCK line from the
    stored judgement (shelf_days shown, no needs_shelf_judgement), so the agent never re-judges or asks."""
    days = shelf_days(c, owned_id)
    out = []
    for line in lines:
        if days and line.startswith('STOCK\t'):
            try:
                doc = json.loads(line.split('\t', 1)[1])
            except ValueError:
                doc = None
            if isinstance(doc, dict) and doc.get('owned_id') == owned_id:
                doc.pop('needs_shelf_judgement', None)
                doc['shelf_days'] = days
                line = 'STOCK\t' + json.dumps(doc, ensure_ascii=False, sort_keys=True)
        out.append(line)
    return out


def take(argv):
    """Pop --perishable / --shelf-days from an intake verb's argv -> (argv, shelf_days|None).
    --perishable without --shelf-days is refused before anything is written."""
    out, days, perishable, i = [], None, False, 0
    argv = list(argv)
    while i < len(argv):
        if argv[i] == '--perishable':
            perishable = True
            i += 1
        elif argv[i] == '--shelf-days':
            if i + 1 >= len(argv):
                raise ValueError('--shelf-days N (whole days, 1 or more)')
            days = argv[i + 1]
            i += 2
        else:
            out.append(argv[i])
            i += 1
    need_shelf({'--perishable': perishable, '--shelf-days': days})
    if days is not None:
        try:
            if int(days) < 1:
                raise ValueError
        except ValueError:
            raise ValueError('--shelf-days N (whole days, 1 or more)')
    return out, days


def need_shelf(opts, have=None):
    """--perishable: the agent names this item a fresh kind; it must pass the days it keeps."""
    if opts.get('--perishable') and not opts.get('--shelf-days') and not have:
        raise ValueError('SHELF_DAYS_NEEDED: --perishable item: add --shelf-days N (whole days you judge it keeps at home; a shelf-stable one gets a long span)')


def deadline(row, kind=None):
    """-> (date, storage) or None. row: bought_on, name, aliases(list), storage,
    stored_on, opened_on, thawed_on, expires_on, shelf_days (agent judgement)."""
    kind = kind or food_type(row.get('name'), row.get('aliases') or ())
    rule = RULES.get(kind) if kind else None
    storage = row.get('storage')
    if row.get('thawed_on') and rule is not None:
        storage = 'fridge'
    judged = row.get('shelf_days')
    if not storage and not judged:
        return None   # no recorded storage and no judged shelf life: never aged, nothing guessed
    package = _d(row.get('expires_on'))
    cands = [package] if package else []
    if judged and package is None:
        base = _d(row.get('thawed_on') or row.get('stored_on') or row.get('bought_on'))
        if base is not None:
            cands.append(base + datetime.timedelta(days=int(judged)))
    if rule is not None and storage in rule and not (judged and package is None):
        # the keyword rule is only the fallback for an item the agent has not judged
        sealed, opened = rule[storage]
        if package is None:
            if row.get('thawed_on'):
                base, days = _d(row['thawed_on']), rule.get('thawed')
            else:
                base, days = _d(row.get('stored_on') or row.get('bought_on')), sealed
            if days is not None and base is not None:
                cands.append(base + datetime.timedelta(days=days))
        if row.get('opened_on'):
            cands.append(_d(row['opened_on']) + datetime.timedelta(days=opened))
    return (min(cands), storage) if cands else None


def days_left(due, today):
    return (due - today).days


def label(due, today):
    n = days_left(due, today)
    if n == 0:
        return say('pantry.left.today')
    if n == 1:
        return say('pantry.left.tomorrow')
    if 2 <= n <= SOON_DAYS:
        return say('pantry.left.days', n=n)
    if n < 0:
        return say('pantry.left.expired')
    return ''


def md(d):
    return '%d/%d' % (d.month, d.day)


def amount(row):
    q, u, size, su = row.get('quantity'), row.get('unit'), row.get('unit_size'), row.get('size_unit')
    if q is None:
        return ''
    if size and su in ('g', 'ml'):
        total = q * size
        if total >= 1000 and su == 'g':
            return ('%g' % (total / 1000)) + 'kg'
        if total >= 1000:
            return ('%g' % (total / 1000)) + 'l'
        return ('%g' % total) + su
    if u and u != 'pack':
        return '%g%s' % (q, u)
    return ''


def _SHELF_COL(c):
    return 's.shelf_days' if has_shelf(c) else 'NULL AS shelf_days'


def unjudged_ids(c, today=None):
    """Owned ids in stock with no shelf judgement, no package date and no deadline of any kind:
    the agent judges these the next time stock is read for a menu or plan (never assumed fresh)."""
    if not (S._table_exists(c, 'owned_stock') and has_columns(c)):
        return set()
    cur = c.execute(
        "SELECT o.id AS owned_id,o.bought_on,i.name,i.aliases,s.storage,s.stored_on,s.opened_on,s.thawed_on,s.expires_on," + _SHELF_COL(c) + " "
        "FROM owned_item o JOIN shop_item i ON i.id=o.item_id JOIN owned_stock s ON s.owned_id=o.id "
        "WHERE o.status='in_use'")
    out = set()
    for r in cur:
        r = dict(zip([d[0] for d in cur.description], r))
        r['aliases'] = S._json_list(r['aliases'])
        if not r['shelf_days'] and deadline(r) is None:
            out.add(r['owned_id'])
    return out


def dish_rows(c):
    """Leftover dishes of THIS agent only (the same scope as made_dish.dishes / find): pin, brief,
    buttons and the tap all read here, so a tap never reaches another agent's dish."""
    if not S._table_exists(c, 'made_dish'):
        return []
    out = []
    for dish_id, name, done, remaining in c.execute('SELECT id,name,completed_at,remaining FROM made_dish WHERE remaining>0 AND owning_agent=? ORDER BY id', (_kit()._pin_agent(),)):
        day = datetime.datetime.fromtimestamp(done, datetime.timezone.utc)
        from zoneinfo import ZoneInfo
        day = day.astimezone(ZoneInfo(S.TZ_LOCAL)).date()
        out.append(dict(name=name, due=day + datetime.timedelta(days=DISH_DAYS), storage='fridge', amount='', dish_id=dish_id))
    return out


def _at_home_rows(c):
    """Every in-use lot with its storage facts, counted or not (an uncounted lot is an owner-stated
    "I have it" or a pack with no count): the one place the at-home set is read."""
    cur = c.execute(
        "SELECT o.id AS owned_id,o.bought_on,i.name,i.aliases,s.quantity,s.unit,s.unit_size,s.size_unit,"
        "s.storage,s.stored_on,s.opened_on,s.thawed_on,s.expires_on," + _SHELF_COL(c) + " "
        "FROM owned_item o JOIN shop_item i ON i.id=o.item_id JOIN owned_stock s ON s.owned_id=o.id "
        "WHERE o.status='in_use' AND (s.quantity IS NULL OR s.quantity>0) ORDER BY o.id")
    rows = [dict(zip([d[0] for d in cur.description], r)) for r in cur]
    for r in rows:
        r['aliases'] = S._json_list(r['aliases'])
    return rows


def home(c, today=None):
    """The ONE at-home reader: pin, brief, find and the expired block all read this.
    Each lot ages by its own judgement; one past its deadline is at home-but-expired
    (expired=True) until the owner says it is gone, never silently dropped."""
    today = today or datetime.date.fromisoformat(S._today())
    if not (S._table_exists(c, 'owned_stock') and has_columns(c)):
        return []
    out = []
    for r in _at_home_rows(c):
        got = deadline(r)
        out.append(dict(name=r['name'], due=got[0] if got else None, storage=got[1] if got else None,
                        amount=amount(r), owned_id=r['owned_id'], counted=r['quantity'] is not None,
                        expired=bool(got and got[0] < today)))
    return out


def entries(c, today=None, expired=False):
    """Counted at-home items (and leftover dishes) with a live deadline or none, nearest first;
    expired=True also lists every at-home lot past its deadline (the pin keeps it until the owner taps)."""
    today = today or datetime.date.fromisoformat(S._today())
    out = [e for e in home(c, today) if (e['counted'] and not e['expired']) or (expired and e['expired'])]
    out += [dict(e, expired=e['due'] < today) for e in dish_rows(c)]
    out = [e for e in out if not e.get('dish_id') or not e['expired'] or expired]
    out.sort(key=lambda e: (e['due'] is None, e['due'] or today, e['name']))
    return out


def expired_entries(c, today=None):
    return [e for e in entries(c, today, expired=True) if e['expired']]


def expired_item_ids(c, today=None):
    """Owned ids past their storage deadline (kept in the DB, never suggested)."""
    return {e['owned_id'] for e in home(c, today) if e['expired']}


def _line(e, text):
    # item names often carry their size already ('pork leg 300g')
    shown = e['amount'] and e['amount'].replace(' ', '') not in e['name'].replace(' ', '')
    head = e['name'] + (' ' + e['amount'] if shown else '')
    if e['storage'] is None:
        return ' · '.join((head, text)) if text else head
    return ' · '.join((head, say('pantry.storage.' + e['storage']), text))


def pin_lines(c, today=None):
    today = today or datetime.date.fromisoformat(S._today())
    rows = []
    for e in entries(c, today, expired=True):
        if e['due'] is None:
            rows.append(_line(e, ''))
            continue
        tail = label(e['due'], today)
        date = md(e['due'])
        rows.append(_line(e, say('pantry.deadline', date=date) + (' ' + tail if tail else '')))
    return rows


def brief_lines(c, today=None):
    today = today or datetime.date.fromisoformat(S._today())
    tomorrow = today + datetime.timedelta(days=1)
    return [_line(e, say('pantry.brief.until', date=md(e['due']))) for e in entries(c, today) if e['due'] == tomorrow]


def brief_block(K, c, today=None):
    return K.pin_format_block(brief_lines(c, today), say('pantry.brief.title'))


def expired_block(K, c, today=None):
    """Morning brief: every at-home item past its deadline, one line each, until the owner says it is gone."""
    today = today or datetime.date.fromisoformat(S._today())
    rows = []
    for e in expired_entries(c, today):
        shown = e['amount'] and e['amount'].replace(' ', '') not in e['name'].replace(' ', '')
        rows.append(say('pantry.expired.line', name=e['name'] + (' ' + e['amount'] if shown else ''), date=md(e['due'])))
    return K.pin_format_block(rows, say('pantry.expired.title'))


TAP = 'opt:pantry-discard:'


def entry_token(e):
    """The identity a tap is bound to: o<owned lot id> or d<dish id>."""
    return 'd%d' % e['dish_id'] if e.get('dish_id') else 'o%d' % e['owned_id']


def expired_buttons(c, today=None):
    """One button per expired line, stacked vertically: "<name> thrown out". The tap is bound to that
    line's identity (callback_data 'opt:pantry-discard:<o|d><id>', the kit's tap path as the meal and
    cooking cards); the label is never replayed as the owner's words, so it never needs cutting.
    Two lines sharing a name carry their date in the label ("<name> <M/D> thrown out")."""
    rows = expired_entries(c, today)
    names = [e['name'] for e in rows]
    out = []
    for e in rows:
        if names.count(e['name']) > 1:
            text = say('pantry.discard.button_dated', name=e['name'], date=md(e['due']))
        else:
            text = say('pantry.discard.button', name=e['name'])
        out.append([{'text': text, 'callback_data': TAP + entry_token(e)}])
    return out


def tap_token(ctx):
    """The pantry-discard token a bridge tap context names, or None."""
    data = (ctx or {}).get('callback_data') if (ctx or {}).get('source') == 'callback' else None
    return data[len(TAP):] if isinstance(data, str) and data.startswith(TAP) else None


def discard(c, target, today=None):
    """The owner tapped "<name> thrown out" (token o<id>/d<id>) or named an expired item: it leaves stock,
    pin and brief. Exactly one entry goes: a token names it, a bare owned id names it, a name must be
    unambiguous. Only an item past its deadline can be removed this way."""
    today = today or datetime.date.fromisoformat(S._today())
    target = str(target or '').strip()
    rows = expired_entries(c, today)
    hit = [e for e in rows if target == entry_token(e) or (e.get('dish_id') is None and target == str(e['owned_id']))]
    if not hit:
        key = _compact(target)
        hit = [e for e in rows if key and _compact(e['name']) == key]
        if len(hit) > 1:
            raise ValueError('"%s" names %d past-deadline items; tap the one (%s)' % (target, len(hit), ', '.join(entry_token(e) for e in hit)))
    if not hit:
        raise ValueError('no past-deadline item "%s" at home (shop-stock-fresh --expired lists them)' % target)
    for e in hit:
        if e.get('dish_id'):
            c.execute('UPDATE made_dish SET remaining=0 WHERE id=?', (e['dish_id'],))
        else:
            c.execute("UPDATE owned_item SET status='gone',status_on=? WHERE id=?", (today.isoformat(), e['owned_id']))
    return ['DISCARDED\t%s\t%s' % (e['owned_id'] if e.get('dish_id') is None else 'dish%d' % e['dish_id'], e['name']) for e in hit]


def pin_block(K, rows):
    return K.pin_format_block(rows, say('pantry.pin.title'))


def keep(c, owned_id, opts):
    """Record how an item is stored: --storage fridge|freezer|room, --opened,
    --thawed, --expires DATE, --on DATE (default today)."""
    if not has_columns(c):
        raise ValueError('storage facts require migration 119')
    owned = S._owned_must(c, owned_id)
    on = opts.get('--on') or S._today()
    datetime.date.fromisoformat(on)
    row = c.execute('SELECT storage,stored_on,opened_on,thawed_on,expires_on FROM owned_stock WHERE owned_id=?',
                    (owned['id'],)).fetchone()
    if row is None:
        raise ValueError('no stock row for this item (shop-stock-set first)')
    cur = dict(zip(('storage', 'stored_on', 'opened_on', 'thawed_on', 'expires_on'), row))
    st = opts.get('--storage')
    if st:
        if st not in STORAGES:
            raise ValueError('--storage fridge|freezer|room')
        cur.update(storage=st, stored_on=on, thawed_on=None)
    if opts.get('--thawed'):
        cur.update(storage='fridge', thawed_on=on)
    if opts.get('--opened'):
        cur['opened_on'] = on
    if opts.get('--expires'):
        datetime.date.fromisoformat(opts['--expires'])
        cur['expires_on'] = opts['--expires']
    need_shelf(opts, shelf_days(c, owned['id']))
    c.execute('UPDATE owned_stock SET storage=?,stored_on=?,opened_on=?,thawed_on=?,expires_on=? WHERE owned_id=?',
              (cur['storage'], cur['stored_on'], cur['opened_on'], cur['thawed_on'], cur['expires_on'], owned['id']))
    if opts.get('--shelf-days'):
        set_shelf(c, owned['id'], opts['--shelf-days'])
    return owned


def cli(K, c, argv, verb='shop-stock-fresh'):
    opts, pos = S._opt(argv, {'--storage': True, '--on': True, '--expires': True, '--date': True, '--shelf-days': True,
                              '--perishable': False, '--opened': False, '--thawed': False, '--brief': False,
                              '--expired': False, '--expired-buttons': False, '--discard': True, '--tap': False})
    today = datetime.date.fromisoformat(opts['--date']) if opts.get('--date') else None
    if verb == 'shop-stock-discard':
        if opts.get('--tap'):
            token = tap_token(K._inbound_context())
            if not token or pos:
                raise ValueError('shop-stock-discard --tap needs a pantry-discard tap (opt:pantry-discard:<id>)')
            return discard(c, token, today), 0
        if len(pos) != 1:
            raise ValueError('shop-stock-discard NAME|OWNED_ID (an item past its deadline the owner threw out)')
        return discard(c, pos[0], today), 0
    if opts.get('--expired'):
        block = expired_block(K, c, today)
        return ([block] if block else []), 0
    if opts.get('--expired-buttons'):
        buttons = expired_buttons(c, today)
        return ([json.dumps(buttons, ensure_ascii=False)] if buttons else []), 0
    if pos:
        keep(c, pos[0], opts)
        return ['KEPT\t%s' % pos[0]], 0
    if opts.get('--brief'):
        block = brief_block(K, c, today)
        return ([block] if block else []), 0
    return pin_lines(c, today) or ['NONE\tfreshness'], 0
