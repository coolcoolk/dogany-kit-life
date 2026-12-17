"""Where a number came from decides what it is -- one component, no text.

The agent names the source of a value (it found the brand's official page, it
read the package label, the owner said the amount, the owner measured it, or
the agent estimated it). The kit computes reliability from that token alone:
fixed vs estimate and the weight. No free-text parsing, no regex over a cache
source string; every caller that grades a value goes through here.
"""

SOURCES = ('brand_official', 'package_label', 'owner_stated', 'owner_measured',
           'agent_estimate')
WEIGHTS = dict(brand_official=1.0, package_label=1.0, owner_stated=1.0,
               owner_measured=1.0, agent_estimate=0.0)
FIXED = frozenset(s for s, w in WEIGHTS.items() if w >= 1.0)

# Older declarations that already ARE one source token (closed vocabularies
# chosen by the agent, never text): caffeine_origin, --portion-basis /
# --portion-source and --packaged. One table, one mapping each.
ALIASES = {
    'published': 'brand_official', 'official': 'brand_official',
    'label': 'package_label', 'package': 'package_label',
    'packaged': 'package_label',
    'stated': 'owner_stated', 'exact': 'owner_stated',
    'measured': 'owner_measured',
    'estimated': 'agent_estimate', 'estimate': 'agent_estimate',
    'standard': 'agent_estimate',
}

ATTR = 'meal_value_source'

# Migration 123 only: every meal row written before sources existed carries
# this marker instead of a source. Such a row grades exactly as the
# pre-upgrade kit graded it (meal_legacy_grade) -- no mapping, no guess.
# Never an agent token: check() refuses it.
LEGACY = 'legacy_m1'


def of(token):
    """The canonical source for a token, or None when it names none."""
    if token is None:
        return None
    token = str(token).strip()
    if token == LEGACY:
        return LEGACY
    return token if token in WEIGHTS else ALIASES.get(token)


def _declared(token):
    """of(token), but never the migration-only LEGACY marker."""
    found = of(token)
    return None if found == LEGACY else found


def check(token):
    """Canonical source or ValueError (agent-facing; never owner copy)."""
    found = of(token)
    if found is None or found == LEGACY:
        raise ValueError('value source must be one of ' + '|'.join(SOURCES) +
                         ' (where the number came from)')
    return found


def fixed(token):
    return of(token) in FIXED


def grade(token):
    """'exact' | 'estimate' | None (no source, or a pre-upgrade row, which
    meal_legacy_grade grades)."""
    found = of(token)
    if found is None or found == LEGACY:
        return None
    return 'exact' if found in FIXED else 'estimate'


def weight(token):
    found = of(token)
    return WEIGHTS.get(found)


def truthy(flag):
    return flag in (True, 1, '1', 'true', 'True')


# cache-add's own closed `macro_origin` vocabulary (never free text).
ORIGINS = {'label': 'package_label', 'official': 'brand_official',
           'db': 'brand_official'}


def of_payload(payload):
    """The source a cache-add payload declares, or None (undeclared).

    In order: an explicit `value_source` token; the `estimated` flag; the
    closed `macro_origin` vocabulary; a `source` that IS a token. A `source`
    of free text names a place, not a grade: it is never searched or
    guessed from, so a payload with only text declares nothing (the writer
    refuses it).
    """
    found = _declared(payload.get('value_source'))
    if found:
        return found
    if truthy(payload.get('estimated')):
        return 'agent_estimate'
    found = ORIGINS.get(str(payload.get('macro_origin') or '').lower())
    if found:
        return found
    return _declared(str(payload.get('source') or '').strip())


def of_row(row):
    """The source a resolved meal_food cache row carries: its estimated flag
    and its source column graded as a cache-add payload is. An estimated or
    free-text ("LLM estimate") row names none of the label sources."""
    return of_payload(dict(estimated=row.get('estimated'), source=row.get('source'),
                           value_source=row.get('value_source')))


# A label's serving is a fixed amount: grams that disagree with serving x
# count are not what the label says, whatever the source token claims.
LABELED = frozenset(('brand_official', 'package_label'))


def grade_amount(token, grams, serving, count=None, tol=0.02):
    """grade(token), except a label source whose grams disagree with
    serving x count (count 1 when none) is an estimate."""
    found = grade(token)
    if (found == 'exact' and of(token) in LABELED and serving and grams
            and abs(float(grams) - float(serving) * float(count or 1))
            > tol * float(serving)):
        return 'estimate'
    return found


def save(conn, block_id, token):
    conn.execute('DELETE FROM block_attr WHERE block_id=? AND attr_token=?',
                 (block_id, ATTR))
    if token is not None:
        conn.execute("INSERT INTO block_attr VALUES(?,?,?,'module:diet')",
                     (block_id, ATTR, check(token)))


def read(conn, block_id):
    """The item's source: its own token, else the one older declaration
    (portion basis/source, --packaged) that maps to exactly one source."""
    rows = dict(conn.execute(
        "SELECT attr_token, value FROM block_attr WHERE block_id=? AND attr_token IN "
        "(?, 'meal_portion_basis', 'meal_portion_source', 'meal_portion_packaged')",
        (block_id, ATTR)).fetchall())
    for token in (rows.get(ATTR),
                  'package_label' if rows.get('meal_portion_packaged') else None,
                  rows.get('meal_portion_basis'), rows.get('meal_portion_source')):
        if of(token):
            return of(token)
    return None
