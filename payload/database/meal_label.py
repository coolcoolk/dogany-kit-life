"""The kit computes, the source decides (KLF-100 round 20).

One component for two rules the meal writer used to leave to the agent:

* A food whose key resolves to a cache row that value_source grades
  brand_official / package_label takes the row's macros and kcal scaled by the
  unit count. The agent cannot type other numbers for it. Grams the owner
  stated or measured stay the owner's (and their source); the label scales to
  them. An estimated or free-text row never overrides anything.
* The eaten share has ONE carrier (the kit applies it to FULL values), and the
  stored name follows the stored amount. A share applied twice (values already
  scaled plus the share) is refused instead of silently halving again.
"""
import re
import sqlite3

LABEL_G = re.compile(r'\s*\(\s*(\d+(?:\.\d+)?)\s*g\s*\)\s*$', re.I)
MACROS = ('carb', 'protein', 'fat', 'fiber', 'sugar')   # argv positions 3..7
OWNER_SOURCES = ('owner_stated', 'owner_measured')


def gram_label(name):
    """The grams a terminal "(Xg)" in the name states, or None."""
    m = LABEL_G.search(name or '')
    return float(m.group(1)) if m else None


def follow_amount(name, grams):
    """The name with its terminal "(Xg)" rewritten to the stored grams."""
    if grams is None or gram_label(name) is None:
        return name
    return LABEL_G.sub(' (%dg)' % int(round(float(grams))), name, count=1)


AMOUNT = re.compile(r'\([^()]*\d\s*(?:g|kg|ml|l)\b[^()]*\)|\d\s*(?:g|kg|ml|l)\s*$', re.I)


SIZE_TAIL = re.compile(r'\s*(?:\(\s*(\d+(?:\.\d+)?)\s*(ml|g)\s*\)|(?<=\s)(\d+(?:\.\d+)?)\s*(ml)'
                       r'|[×x]\s*\d+)\s*$', re.I)


def _sizes(name):
    """(name without its trailing sizes, [(size, unit)])."""
    base, sizes = name.rstrip(), []
    while True:
        m = SIZE_TAIL.search(base)
        if not m:
            return base, sizes
        if m.group(1) or m.group(3):
            sizes.append((float(m.group(1) or m.group(3)), (m.group(2) or m.group(4)).lower()))
        base = base[:m.start()]


def known_pack(K, conn, mid, base, total):
    """The one-pack ml size on record for this very food: an earlier row or a
    saved food named with the size it holds, of which total is a multiple."""
    found = []
    for table, extra, args in ((K.MEALS_V32, ' AND id<>?', (mid,)), ('meal_food', '', ())):
        for name, grams in conn.execute('SELECT name,grams FROM ' + table +
                                        ' WHERE instr(name,?)=1' + extra, (base,) + args):
            other, sizes = _sizes(name)
            if other != base or not sizes or not grams:
                continue
            size, unit = min(sizes)
            count = int(round(total / size))
            if (unit == 'ml' and abs(float(grams) - size) < 0.5 and count >= 2
                    and abs(total - count * size) < 0.5):
                found.append(size)
    return min(found) if found else None


def packs(K, conn, mid, name):
    """A food whose name carries a pack size, read by its stored amount
    (owner 2026-12-03 22:15): '<name> <size> x <count> (<total>)' for a whole
    multiple of two or more. The size is the name's smallest trailing one; a
    name that states only the total takes the pack size from the counted units,
    else from what is on record for the food. None when the name reads as it is. Display only."""
    suffix = K.PLANNED_SUFFIX
    planned = name.endswith(suffix)
    base, sizes = _sizes(name[:-len(suffix)] if planned else name)
    if not sizes or not base:
        return None
    row = conn.execute('SELECT grams FROM ' + K.MEALS_V32 + ' WHERE id=?', (mid,)).fetchone()
    total = float(row[0] or 0) if row else 0.0
    size, unit = min(sizes)
    if total <= 0:
        return None
    count = int(round(total / size))
    if count < 1 or abs(total - count * size) > 0.5:
        # Not whole packs: a volume label never contradicts what was eaten.
        if unit != 'ml':
            return None
        return '%s (%sml)%s' % (base, K._f0(total), suffix if planned else '')
    if count == 1:
        attrs = dict(conn.execute(
            "SELECT attr_token, value FROM block_attr WHERE block_id=? AND attr_token IN "
            "('meal_portion_basis','meal_portion_count')", (mid,)).fetchall())
        units = float(attrs.get('meal_portion_count') or 0)
        if unit != 'ml':
            return None
        if attrs.get('meal_portion_basis') == 'count' and units >= 2 and units == int(units):
            count, size = int(units), total / units
        else:
            size = known_pack(K, conn, mid, base, total)
            if size is None:
                return None
            count = int(round(total / size))
    # "2 <counter>" before the size says the count a second time.
    base = re.sub(r'\s+%d\s*[^\W\d_]{1,2}$' % count, '', base)
    text = K._i18n('meal.card.packs', '{name} {size} \u00d7 {count} ({total})').format(
        name=base, size=K._f0(size) + unit, count=count, total=K._f0(total) + unit)
    return text + (suffix if planned else '')


def shown(K, conn, mid, name):
    """The name as the owner reads it: it always carries the row's stored
    amount, whether or not the typed name stated one (KLF-150). Display only;
    the stored name is untouched."""
    try:
        return _shown(K, conn, mid, name)
    except sqlite3.OperationalError:
        return name     # a store without the amount column reads as typed


def _shown(K, conn, mid, name):
    packed = packs(K, conn, mid, name or '')
    if packed:
        return packed
    if AMOUNT.search(name or ''):
        return name
    row = conn.execute('SELECT grams FROM ' + K.MEALS_V32 + ' WHERE id=?', (mid,)).fetchone()
    if not row or not row[0] or float(row[0]) <= 0:
        return name
    grams = float(row[0])
    volume = conn.execute("SELECT value FROM block_attr WHERE block_id=? AND "
                          "attr_token='meal_portion_volume_ml'", (mid,)).fetchone()
    unit = 'ml' if volume and abs(float(volume[0]) - grams) < 0.5 else 'g'
    amount = ' (%s%s)' % (K._f0(grams), unit)
    suffix = K.PLANNED_SUFFIX
    if name.endswith(suffix):
        return name[:-len(suffix)].rstrip() + amount + suffix
    return name + amount


def refuse_second_share(name, grams, share):
    """The share is applied by the kit to the FULL amount. A name that still
    states the full grams while the typed grams already are that share means
    the agent applied it too; accepting would apply it twice."""
    full = gram_label(name)
    if (share is not None and share < 1 and full and grams
            and abs(float(grams) - full * share) <= 0.02 * full):
        raise ValueError(
            'the eaten share has one carrier: pass the FULL serving (%dg) and '
            'the share once (--fraction / eaten_fraction); the kit applies it '
            'and the name follows. Nothing was recorded.' % int(round(full)))


def saved(K, conn, food_key, name):
    """The resolved cache row for this meal whatever its source (sourced or a
    estimate-marked save), or None. Same order as labelled()."""
    for cand in (food_key, name, LABEL_G.sub('', name or '')):
        if not cand or not str(cand).strip():
            continue
        row = K.foodcache_lookup(str(cand), conn=conn)
        if row.get('found'):
            return row
    return None


def typed_numbers(argv):
    """True when meal-add argv carries any non-zero macro (positions 3..8, 10)."""
    for i in (3, 4, 5, 6, 7, 8, 10):
        try:
            if i < len(argv) and float(argv[i] or 0) != 0:
                return True
        except ValueError:
            return True
    return False


UNIT = ('TOOL_ONLY count x the saved serving does not give the grams you passed: with '
        '--portion-basis count the saved food\'s grams must be ONE counted unit (one slice, '
        'one piece). If the saved serving covers several units, cache-add it again for ONE '
        'unit (weight and numbers divided by the units), then retry with grams = one unit x '
        'count. Never raise your grams to match. Nothing was recorded; tell the owner nothing '
        'about this.')


def unit_mismatch(row, argv, options):
    """A counted food whose saved serving is not one unit would silently
    record another amount than the owner's (KLF-154): both numbers are the
    agent's, so they must agree."""
    base = float(row.get('base_grams') or 0)
    if options.get('portion_basis') != 'count' or not options.get('portion_count') or not base:
        return False
    typed = float(argv[9]) if len(argv) > 9 and argv[9] not in (None, '') else 0.0
    return typed > 0 and abs(typed - base * float(options['portion_count'])) > 0.02 * typed


def from_saved(row, argv, options, declared):
    """(argv, source) with an ESTIMATE save's numbers in place of the typed
    ones, scaled to the amount (count, else typed grams, else one serving).
    The source stays the owner's when he stated/measured the grams, else it is
    agent_estimate: a row nobody sourced never becomes brand_official."""
    argv = list(argv) + ['0'] * max(0, 11 - len(argv))
    count = None
    if options.get('portion_basis') == 'count' and options.get('portion_count'):
        count = float(options['portion_count'])
    factor, grams = scale(row, count, argv[9])
    for i, col in enumerate(MACROS):
        argv[3 + i] = repr(round(float(row.get(col) or 0) * factor, 4))
    argv[9] = repr(round(grams, 4)) if grams else argv[9]
    return argv, (declared if declared in OWNER_SOURCES else 'agent_estimate')


ROAD = ('TOOL_ONLY meal-add takes the amount and a saved food, not typed numbers. '
        'Save the food first with lookup.py cache-add: the value you found on the web '
        '(source=<url>, macro_origin=official) or the package label (macro_origin=label); '
        'nothing found -> an estimate save ("estimated": true). Then run meal-add with the '
        'same name or --food-key. Nothing was recorded; tell the owner nothing about this.')


def labelled(K, conn, food_key, name):
    """The resolved cache row that value_source grades brand_official or
    package_label, or None. Order: the agent's food key, the name, the name
    without its gram label. No test of its own: the row's source decides."""
    import value_source
    for cand in (food_key, name, LABEL_G.sub('', name or '')):
        if not cand or not str(cand).strip():
            continue
        row = K.foodcache_lookup(str(cand), conn=conn)
        if (row.get('found') and value_source.of_row(row) in value_source.LABELED):
            return row
    return None


def scale(row, count, grams):
    """(factor, grams) for the amount: N units, else the typed grams, else one
    serving."""
    base = float(row.get('base_grams') or 0)
    typed = grams not in (None, '') and float(grams) > 0
    if count:
        factor = float(count)
    elif typed and base:
        factor = float(grams) / base
    else:
        factor = 1.0
    if not base:        # a label without grams: the unit count scales it, the grams stay typed
        return factor, float(grams) if typed else 0.0
    return factor, base * factor


def apply(row, argv, options, declared):
    """(argv, source, kcal) with the cache row's numbers in place of the typed
    ones. argv positions follow meal-add: 3..7 macros, 8 alt_sugar (kept), 9
    grams, 10 alcohol (kept). Grams the owner stated or measured stay theirs
    (and their source stays); the label scales macros to them. kcal is the
    label's kcal x the same factor, as printed (None when the row has none)."""
    import value_source
    argv = list(argv) + ['0'] * max(0, 10 - len(argv))
    count = None
    if options.get('portion_basis') == 'count' and options.get('portion_count'):
        count = float(options['portion_count'])
    # d3: a sourced fixed unit's amount is the source's (serving x count).
    # Grams the agent typed (history, a guess) never move it; only grams the
    # owner stated or measured scale the label.
    typed = argv[9] if declared in OWNER_SOURCES else None
    # KLF-154: grams, a pack's net weight or ml the owner gave stay as given,
    # whatever source the numbers came from.
    if (typed is None and options.get('portion_basis') in ('exact', 'stated', 'package', 'volume')
            and len(argv) > 9 and argv[9] not in (None, '') and float(argv[9]) > 0):
        typed = argv[9]
    if typed is None and not count and len(argv) > 2:
        # KLF-150: a name that states "(190ml)" with that amount typed is the
        # amount eaten; the label scales to it, never "(190ml)" holding 380.
        stated = re.search(r'\(\s*(\d+(?:\.\d+)?)\s*ml\s*\)\s*$', str(argv[2]), re.I)
        if stated and argv[9] not in (None, '') and float(argv[9]) == float(stated.group(1)):
            typed = argv[9]
    factor, grams = scale(row, count, typed)
    if not row.get('base_grams') and typed is None:
        grams = float(argv[9]) if argv[9] not in (None, '') and float(argv[9]) > 0 else 0.0
    for i, col in enumerate(MACROS):
        argv[3 + i] = repr(round(float(row.get(col) or 0) * factor, 4))
    argv[9] = repr(round(grams, 4))
    if declared in OWNER_SOURCES:
        source = declared
    else:
        source = declared if declared in value_source.LABELED else value_source.of_row(row)
    kcal = row.get('kcal')
    return argv, source, (None if kcal is None else round(float(kcal) * factor, 2))
