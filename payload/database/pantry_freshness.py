"""Storage deadline (bogwan-gihan) of home food. Computed, never stored.

Per item: the package date when the owner gave one, else the day it entered its
current storage (purchase / freezing / thaw) plus typical days for the food type
and storage method; an opened item is also capped by opened-day + opened days.
Thawing from frozen restarts the count from the thaw day (fridge rules).
Leftover dishes (made_dish.remaining > 0) are refrigerated cooked food.

An item whose food type is not recognised and that has no package date has NO
deadline (nothing is invented). Staples without a count never carry one.
"""
import datetime
import json
import os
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


def food_type(name, aliases=()):
    names = [str(name or '')] + [str(a) for a in aliases]
    for key in ORDER:
        if any(w in n for n in names for w in RULES[key]['words']):
            return key
    return None


def has_columns(c):
    return any(r[1] == 'storage' for r in c.execute('PRAGMA table_info(owned_stock)'))


def deadline(row, kind=None):
    """-> (date, storage) or None. row: bought_on, name, aliases(list), storage,
    stored_on, opened_on, thawed_on, expires_on."""
    kind = kind or food_type(row.get('name'), row.get('aliases') or ())
    rule = RULES.get(kind) if kind else None
    storage = row.get('storage') or ('fridge' if rule else None)
    if row.get('thawed_on') and rule is not None:
        storage = 'fridge'
    package = _d(row.get('expires_on'))
    cands = [package] if package else []
    if rule is not None and storage in rule:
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
    return (min(cands), storage or 'fridge') if cands else None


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


def _tracked(c):
    """In-use counted items with their storage facts (empty before migration 119)."""
    cur = c.execute(
        "SELECT o.id AS owned_id,o.bought_on,i.name,i.aliases,s.quantity,s.unit,s.unit_size,s.size_unit,"
        "s.storage,s.stored_on,s.opened_on,s.thawed_on,s.expires_on "
        "FROM owned_item o JOIN shop_item i ON i.id=o.item_id JOIN owned_stock s ON s.owned_id=o.id "
        "WHERE o.status='in_use' AND s.quantity IS NOT NULL AND s.quantity>0 ORDER BY o.id")
    rows = [dict(zip([d[0] for d in cur.description], r)) for r in cur]
    for r in rows:
        r['aliases'] = S._json_list(r['aliases'])
    return rows


def dish_rows(c):
    if not S._table_exists(c, 'made_dish'):
        return []
    out = []
    for name, done, remaining in c.execute('SELECT name,completed_at,remaining FROM made_dish WHERE remaining>0 ORDER BY id'):
        day = datetime.datetime.fromtimestamp(done, datetime.timezone.utc)
        from zoneinfo import ZoneInfo
        day = day.astimezone(ZoneInfo(S.TZ_LOCAL)).date()
        out.append(dict(name=name, due=day + datetime.timedelta(days=DISH_DAYS), storage='fridge', amount=''))
    return out


def entries(c, today=None):
    """Live (not past-deadline) entries, nearest deadline first."""
    today = today or datetime.date.fromisoformat(S._today())
    out = []
    if S._table_exists(c, 'owned_stock') and has_columns(c):
        for r in _tracked(c):
            got = deadline(r)
            if got:
                out.append(dict(name=r['name'], due=got[0], storage=got[1], amount=amount(r), owned_id=r['owned_id']))
    out += dish_rows(c)
    out = [e for e in out if e['due'] >= today]
    out.sort(key=lambda e: (e['due'], e['name']))
    return out


def expired_item_ids(c, today=None):
    """Owned ids past their storage deadline (kept in the DB, never suggested)."""
    today = today or datetime.date.fromisoformat(S._today())
    if not (S._table_exists(c, 'owned_stock') and has_columns(c)):
        return set()
    return {r['owned_id'] for r in _tracked(c)
            if (deadline(r) or (today, ''))[0] < today}


def _line(e, text):
    # item names often carry their size already ('pork leg 300g')
    shown = e['amount'] and e['amount'].replace(' ', '') not in e['name'].replace(' ', '')
    head = e['name'] + (' ' + e['amount'] if shown else '')
    return ' · '.join((head, say('pantry.storage.' + e['storage']), text))


def pin_lines(c, today=None):
    today = today or datetime.date.fromisoformat(S._today())
    rows = []
    for e in entries(c, today):
        tail = label(e['due'], today)
        rows.append(_line(e, say('pantry.deadline', date=md(e['due'])) + (' ' + tail if tail else '')))
    return rows


def brief_lines(c, today=None):
    today = today or datetime.date.fromisoformat(S._today())
    tomorrow = today + datetime.timedelta(days=1)
    return [_line(e, say('pantry.brief.until', date=md(e['due']))) for e in entries(c, today) if e['due'] == tomorrow]


def brief_block(K, c, today=None):
    return K.pin_format_block(brief_lines(c, today), say('pantry.brief.title'))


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
    c.execute('UPDATE owned_stock SET storage=?,stored_on=?,opened_on=?,thawed_on=?,expires_on=? WHERE owned_id=?',
              (cur['storage'], cur['stored_on'], cur['opened_on'], cur['thawed_on'], cur['expires_on'], owned['id']))
    return owned


def cli(K, c, argv):
    opts, pos = S._opt(argv, {'--storage': True, '--on': True, '--expires': True, '--date': True,
                              '--opened': False, '--thawed': False, '--brief': False})
    today = datetime.date.fromisoformat(opts['--date']) if opts.get('--date') else None
    if pos:
        keep(c, pos[0], opts)
        return ['KEPT\t%s' % pos[0]], 0
    if opts.get('--brief'):
        block = brief_block(K, c, today)
        return ([block] if block else []), 0
    return pin_lines(c, today) or ['NONE\tfreshness'], 0
