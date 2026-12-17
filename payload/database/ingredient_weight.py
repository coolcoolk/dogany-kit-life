"""One ingredient weight converter shared by cooking, the diet log and stock.

Count / spoon / cup units resolve to grams from a default table of public
reference values plus the owner's own remembered values (remembered wins).
An unresolved ingredient returns None -- never zero, never a silent guess.
A typical-size estimate is stored only when the caller supplies it (estimate()),
is marked as an estimate, and is replaced by the owner's later correction.
"""
import json
from pathlib import Path

import ingredient_names

KEY = 'ingredient.weight.%s.%s'
NOTICE_KEY = 'ingredient.weight.notice.%s.%s'
_cache = {}


def _table():
    if not _cache:
        path = Path(__file__).resolve().parent.parent / 'service/kit_life/i18n/ingredient-weights.json'
        _cache['t'] = json.loads(path.read_text(encoding='utf-8'))
    return _cache['t']


def canonical_unit(unit):
    u = str(unit or '').strip().lower()
    for name, aliases in _table()['units'].items():
        if u == name or u in aliases:
            return name
    return None


def _keys(names):
    """Normalised names, widened to every alias of a table food (onion == yangpa)."""
    keys = [k for k in (ingredient_names.norm(n) for n in names if n) if k]
    for food in _table()['foods']:
        group = [ingredient_names.norm(n) for n in food['names']]
        if set(keys) & set(group):
            keys += [k for k in group if k not in keys]
    return keys


def remembered(c, names, unit):
    unit = canonical_unit(unit)
    for k in _keys(names):
        row = c.execute('SELECT value FROM config WHERE key=?', (KEY % (k, unit),)).fetchone()
        if row:
            v = json.loads(row[0])
            return None if v.get('estimated') else v['grams_per_unit']
    return None


def default(names, unit):
    unit = canonical_unit(unit)
    keys = set(_keys(names))
    for food in _table()['foods']:
        if keys & set(_keys(food['names'])) and unit in food:
            return float(food[unit])
    return None


def _stored(c, names, unit):
    unit = canonical_unit(unit)
    for k in _keys(names):
        row = c.execute('SELECT value FROM config WHERE key=?', (KEY % (k, unit),)).fetchone()
        if row:
            return json.loads(row[0])
    return None


def cached_piece(K, names):
    """A cached whole-food row (not the per-100g convention) read as one piece."""
    for n in names:
        hit = K.foodcache_lookup(n)
        base = hit.get('base_grams') if hit.get('found') else None
        if base and float(base) != 100.0:
            return float(base)
    return None


def resolve(c, names, unit, K=None):
    """-> dict(grams_per_unit, source) or None (explicitly unknown).
    source: remembered (owner said it), default (shipped table), cache (food
    cache row read as one piece), estimate (typical size, user may correct)."""
    if canonical_unit(unit) is None:
        return None
    mine = _stored(c, names, unit)
    if mine and not mine.get('estimated'):
        return dict(grams_per_unit=mine['grams_per_unit'], source='remembered')
    shipped = default(names, unit)
    if shipped:
        return dict(grams_per_unit=shipped, source='default')
    if K is not None and canonical_unit(unit) == 'piece':
        cached = cached_piece(K, names)
        if cached:
            return dict(grams_per_unit=cached, source='cache')
    if mine:
        return dict(grams_per_unit=mine['grams_per_unit'], source='estimate')
    return None


def estimate_line(lang, name, unit, grams):
    """The one user-visible line when a typical size was filled in."""
    table = _table()
    code = str(lang or 'en').split('_')[0].split('-')[0]
    msgs = table['estimate_line']
    if code not in msgs:
        code = 'en'
    labels = table.get('unit_labels', {}).get(code, {})
    label = labels.get(canonical_unit(unit) or '', unit)
    return msgs[code].format(name=name, unit=label, topic=_topic_particle(label),
                             grams=('%g' % float(grams)))


def _topic_particle(word):
    """Korean topic particle for the word's last syllable: 'eun' after a final consonant."""
    last = str(word or '')[-1:]
    if '\uac00' <= last <= '\ud7a3':
        return '\uc740' if (ord(last) - 0xAC00) % 28 else '\ub294'
    return '\ub294'


def remember(c, name, unit, grams_per_unit, estimated=False):
    gpu = float(grams_per_unit)
    if not gpu > 0 or gpu != gpu or gpu == float('inf'):
        raise ValueError('grams per unit must be a positive finite number')
    unit = canonical_unit(unit)
    if unit is None:
        raise ValueError('unit is not a count, spoon or cup unit')
    k = ingredient_names.norm(name)
    c.execute("INSERT INTO config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET "
              "value=excluded.value, updated_at=datetime('now','localtime')",
              (KEY % (k, unit), json.dumps(dict(grams_per_unit=gpu, name=name, **(dict(estimated=True) if estimated else {})))))


def grams(c, names, quantity, unit, K=None):
    """Grams for quantity of unit, or None when the weight is unknown."""
    r = resolve(c, names, unit, K)
    return None if r is None else float(quantity) * r['grams_per_unit']


def lang(K):
    return K.agent_conf.conf_str('AGENT_LANG', 'en')


def set_estimate(K, c, name, unit, grams_per_unit):
    """Store a typical-size estimate (marked) unless a real weight already exists.
    Returns the one line to tell the user, or None when nothing new was assumed."""
    if resolve(c, [name], unit, K) is not None:
        return None
    remember(c, name, unit, grams_per_unit, estimated=True)
    return estimate_line(lang(K), name, unit, grams_per_unit)


def meal_fill(K, c, name, quantity, unit, est_grams=None):
    """Diet-log entry by food name with a count/spoon/cup unit.

    -> dict(status='FILLED', grams, source, macros, line) or a NEEDS_* status.
    A missing weight is never a question: the agent reruns with a typical-size
    estimate (est_grams) and the owner hears one correctable line."""
    qty = float(quantity)
    if not qty > 0:
        raise ValueError('count must be positive')
    if canonical_unit(unit) is None:
        raise ValueError('unit is not a count, spoon or cup unit')
    line = None
    if resolve(c, [name], unit, K) is None:
        if est_grams is None:
            return dict(status='NEEDS_WEIGHT_ESTIMATE', ingredient=name, unit=unit,
                        next='No question to the owner: pick a typical-size grams-per-unit for this '
                             'ingredient and rerun meal-add with --est-grams GRAMS_PER_UNIT.')
        line = set_estimate(K, c, name, unit, est_grams)
    r = resolve(c, [name], unit, K)
    total = qty * r['grams_per_unit']
    notice_key = NOTICE_KEY % (ingredient_names.norm(name), canonical_unit(unit))
    hit = K.foodcache_lookup(name, total, conn=c)
    if not hit.get('found'):
        if line:
            # The estimate is stored now but the meal is not logged yet: keep the
            # one owner line until the rerun logs it, so it is never lost.
            c.execute("INSERT INTO config (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET "
                      "value=excluded.value, updated_at=datetime('now','localtime')", (notice_key, line))
        return dict(status='NEEDS_NUTRITION', ingredient=name, grams=total,
                    next='Look up this food, save it to the food cache, then rerun meal-add with the same count.')
    if line is None:
        row = c.execute('SELECT value FROM config WHERE key=?', (notice_key,)).fetchone()
        if row:
            line = row[0]
    c.execute('DELETE FROM config WHERE key=?', (notice_key,))
    macros = {k: hit.get(k) or 0 for k in ('carb', 'protein', 'fat', 'fiber', 'sugar')}
    return dict(status='FILLED', grams=total, source=r['source'], macros=macros, line=line,
                estimated=bool(hit.get('estimated')) or r['source'] in ('estimate', 'cache'))
