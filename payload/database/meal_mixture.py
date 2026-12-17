"""Water mixed into food is swallowed mass, separate from nutrient weight.

No food or product name decides mixing here: volume comes from the owner's
stated answer, a stored per-food context, or the agent's directed call.
Plain side water has no metadata and never enters an eating occasion. Milk is
logged as its own food; choosing milk here must not add another liquid mass.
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
import math

ATTR = 'satiety_mix_water'


def volume(value):
    result = float(value)
    if not math.isfinite(result) or result < 0:
        raise ValueError('mix water ml must be finite and nonnegative')
    return result


def prepare(life, conn, name, grams, shake=False, water_ml=None,
            liquid=None, reference=None, default_ml=None, source=None):
    if liquid is not None and liquid not in ('water', 'milk', 'none'):
        raise ValueError('mix liquid must be water, milk or none')
    if liquid in ('milk', 'none'):
        if water_ml is not None and volume(water_ml) > 0:
            raise ValueError('milk/none cannot also have mix water; log milk as food')
        return None
    if water_ml is not None:
        return dict(ml=volume(water_ml), origin='stated', source='owner stated mix water')
    if not shake and liquid != 'water':
        return None
    if default_ml is not None:
        if not source:
            raise ValueError('directed mix volume requires its label/source')
        return dict(ml=volume(default_ml), origin='estimated', source=source)
    # Preserve unknown volume, so a dry powder cannot become an exact sample.
    return dict(ml=None, origin='unknown', source='directed mix volume needed')


def read(conn, mid):
    row = conn.execute('SELECT value FROM block_attr WHERE block_id=? '
                       'AND attr_token=? AND source=?', (mid, ATTR, 'module:diet')).fetchone()
    return json.loads(row[0]) if row else None


def save(conn, mid, mixture):
    if mixture is not None:
        conn.execute('INSERT OR REPLACE INTO block_attr(block_id,attr_token,value,source) '
                     'VALUES(?,?,?,?)', (mid, ATTR, json.dumps(mixture, ensure_ascii=False), 'module:diet'))


def water(conn, mid):
    return float((read(conn, mid) or {}).get('ml') or 0)


def mass(life, conn, mid, name, dry_grams):
    grade = life.satiety_weight_grade(conn, name, dry_grams, mid=mid)
    mixture = read(conn, mid)
    if not mixture:
        return dry_grams, grade
    if mixture['ml'] is None:
        return None, None
    # Assumed mixing water cannot teach exact-weight calibration, and cannot
    # authorize changing a label-measured powder serving's nutrients.
    if grade == 'exact' and mixture['origin'] != 'stated':
        grade = None
    return (None if dry_grams is None else dry_grams+mixture['ml']), grade


# Owner answers about one meal in generic fields. Code never reads food names
# here: the agent decides what was added, how much was eaten and which state
# the stated amount refers to. Added components are fixed mass, never rescaled.
CONTEXT_ATTR = 'meal_context'
CONTEXT_KEYS = ('added', 'eaten_fraction', 'reference_state', 'food_key')


def context_clean(value):
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict) or not value:
        raise ValueError('meal context must be a non-empty object')
    extra = set(value) - set(CONTEXT_KEYS)
    if extra:
        raise ValueError('meal context keys: ' + ', '.join(CONTEXT_KEYS))
    out = {}
    if 'added' in value:
        items = []
        for item in value['added']:
            what = str((item or {}).get('what') or '').strip()
            if not what or item.get('grams') is None:
                raise ValueError('added component needs what and grams')
            grams = float(item['grams'])
            if not math.isfinite(grams) or grams < 0:
                raise ValueError('added grams must be finite and nonnegative')
            items.append(dict(what=what, grams=grams))
        out['added'] = items
    if 'eaten_fraction' in value:
        fraction = float(value['eaten_fraction'])
        if not 0 < fraction <= 1:
            raise ValueError('eaten_fraction must be in (0,1]')
        out['eaten_fraction'] = fraction
    if 'food_key' in value:
        out['food_key'] = food_key(value['food_key'])
    if 'reference_state' in value:
        state = str(value['reference_state']).strip()
        if not state:
            raise ValueError('reference_state must not be empty')
        out['reference_state'] = state
    return out


def food_key(value):
    """The agent's own stable key for a food. Stored and matched verbatim
    (surrounding blanks aside); the kit never derives it from a title."""
    key = str(value or '').strip()
    if not key:
        raise ValueError('food_key must not be empty')
    return key


def context_save(conn, mid, value, count=None):
    if value is None:
        return
    clean = context_clean(value)
    conn.execute('INSERT OR REPLACE INTO block_attr(block_id,attr_token,value,source) '
                 'VALUES(?,?,?,?)', (mid, CONTEXT_ATTR,
                 json.dumps(clean, ensure_ascii=False), 'module:diet'))


def context_read(conn, mid):
    row = conn.execute('SELECT value FROM block_attr WHERE block_id=? '
                       'AND attr_token=?', (mid, CONTEXT_ATTR)).fetchone()
    return json.loads(row[0]) if row else None


# What belongs to the food (how the owner makes it) is a default; what was
# eaten today (eaten_fraction) belongs to that one row and is never one.
DEFAULT_KEYS = ('added', 'reference_state')


def context_default(conn, key, before_id=None, count=None):
    """The owner's last answers for the food the agent keyed as `key`: asked
    once, then reused exactly as answered (never scaled by a count). Each field
    comes from the latest row that carries it, so a day with only a half does
    not erase the water answer. `count` is accepted and ignored."""
    want = food_key(key)
    sql = 'SELECT a.value FROM block_attr a WHERE a.attr_token=?'
    args = [CONTEXT_ATTR]
    if before_id is not None:
        sql += ' AND a.block_id<?'
        args.append(before_id)
    out = {}
    for (value,) in conn.execute(sql + ' ORDER BY a.block_id DESC', args):
        found = json.loads(value)
        if found.get('food_key') != want:
            continue
        for k in DEFAULT_KEYS:
            if k in found and k not in out:
                out[k] = found[k]
    if not out:
        return None
    out['food_key'] = want
    return out


def added_ml(context):
    return sum(i['grams'] for i in (context or {}).get('added', []))


# The owner-approved mix line (2026-11-23 09:00). A shake whose mixing volume
# is unknown (no stated water, no stored default under its food_key) returns
# this one marker; the agent asks exactly this line and nothing else.
# The caller passes the line for the instance language (key meal.mix.ask).
MIX_ASK = _ct('database/meal_mixture.py#11')
MIX_RELAY = ('MEAL_CONTEXT_RELAY Ask the MEAL_CONTEXT_ASK line verbatim, once, in the '
             'same reply (after RESOLVED, before any meal-time options). Store the '
             'answer with: kit_life.sh meal-upd <id> mix_water_ml=<ml> (water/soy '
             'milk volume); milk is logged as its own food. Ask nothing else. '
             + __import__('meal_time').SPEAK)


def ask_lines(conn, mid, text=None):
    mixture = read(conn, mid)
    if not mixture or mixture.get('ml') is not None:
        return []
    return ['MEAL_CONTEXT_ASK\t%s\tmix\t%s' % (mid, text or MIX_ASK), MIX_RELAY]
