"""Meal rows written before value sources existed grade exactly as the
pre-upgrade kit (31b63736) graded them -- one frozen copy of that grader.

Migration 123 marks each such row (value_source.LEGACY); every grader goes
through here for it, so the day card mark, the ESTIMATE line, the satiety
weight grade and calibration samples read as they did on the owner's screen
before the upgrade, whatever the cache holds (PO ruling KLF-100 r18). Rows
recorded after the upgrade never come here. K is the kit module (its cache
lookup and receipt reader are the pre-upgrade ones, unchanged). Migration 124
archived the token-less cache rows out of lookup; this grader reads the archived
row first, so a past row grades as it did even after the food is cached fresh.
"""
import math
import re
import sqlite3


def receipt_grade(K, conn, name):
    """The recorded branch for this name: 'exact' | 'estimate' | None.

    None covers all three ways the answer can be absent -- no live receipt, a
    pre-048 row, or a lane fault -- because the gate treats them identically:
    unknown is permission."""
    try:
        row = K._lookup_receipt_read(conn, name)
        return row[1] if row and row[1] in K.RESOLVED_GRADES else None
    except sqlite3.Error:
        # Silent on purpose: lookup_receipt_check already narrates this exact
        # fault on the same call path, and saying it twice reads as two faults.
        return None


def estimate_reason(K, conn, name):
    """(code, text) when the numbers recorded under `name` are an estimate,
    else None. From recorded facts only:
      receipt graded 'estimate'  -> lookup_miss (name lookup found nothing),
                                    barcode_miss, or estimated_entry (the
                                    cache-add that supplied them was an estimate)
      graded 'exact' by a cache hit on a row itself stored estimated
                                 -> cached_estimate
    No live receipt (--no-lookup, pre-043 name) or a lane fault -> None: an
    unknown reason is not spoken, never guessed."""
    try:
        row = K._lookup_receipt_read(conn, name)
    except sqlite3.Error:
        return None
    if row is None:
        return None
    receipt_name, grade, mode = row
    code = None
    if grade == 'estimate':
        code = {'barcode': 'barcode_miss',
                'cache-add': 'estimated_entry'}.get(mode, 'lookup_miss')
        if code == 'lookup_miss':
            # 2026-10-11: a name hit on a row stored estimated grades
            # 'estimate' too (lookup.py) -- that is a cached estimate, not
            # a miss.
            try:
                fc = K.foodcache_lookup(receipt_name, conn=conn, archived=True)
            except Exception:    # noqa: BLE001 -- a reason is never worth a failed write
                fc = {}
            if fc.get('found') and fc.get('estimated'):
                code = 'cached_estimate'
    elif grade == 'exact':
        try:
            fc = K.foodcache_lookup(receipt_name, conn=conn, archived=True)
        except Exception:        # noqa: BLE001 -- a reason is never worth a failed write
            fc = {}
        if fc.get('found') and fc.get('estimated'):
            code = 'cached_estimate'
    return (code, K.ESTIMATE_REASONS[code]) if code else None


def _historical_grade(K, conn, name):
    """Receipts expire for write authorization, not historical evidence."""
    try:
        row = K._lookup_receipt_read(conn, name, fresh=False)
        return row[1] if row and row[1] in K.RESOLVED_GRADES else None
    except sqlite3.Error:
        return None


def weight_grade(K, conn, name, grams, mid=None):
    """Grade consumed weight independently of the nutrient lookup grade.

    Cache source text can establish a labelled/official serving, or an
    explicitly corroborated published weight. Generic LLM values, official
    kcal alone, missing provenance and arbitrary portions cannot establish
    weight. A numeric suffix is identity, never proof of measurement.
    """
    import math
    if grams is None or not math.isfinite(float(grams)) or grams <= 0:
        return None
    unit_count = None
    if mid is not None:
        typed = conn.execute("SELECT value FROM block_attr WHERE block_id=? "
                             "AND attr_token='meal_portion_basis'", (mid,)).fetchone()
        # Only known grams pin mass. Counts, fractions and volumes retain
        # their reliability weights but still estimate their mass in grams.
        if typed and typed[0] == 'count':
            # A counted labelled unit (1 scoop, 1 piece) is the label serving
            # times that count: fixed, whatever the macros' grade.
            unit_count = conn.execute("SELECT value FROM block_attr WHERE block_id=? "
                                      "AND attr_token='meal_portion_count'", (mid,)).fetchone()
            unit_count = float(unit_count[0]) if unit_count else None
            if unit_count:
                import meal_mixture
                eaten = (meal_mixture.context_read(conn, mid) or {}).get('eaten_fraction')
                unit_count *= float(eaten or 1)
        elif typed and typed[0] in K.PORTION_BASES:
            return 'exact' if typed[0] in ('exact', 'package') else 'estimate'
        portion = conn.execute("SELECT value FROM block_attr WHERE block_id=? "
                               "AND attr_token='meal_portion_source'", (mid,)).fetchone()
        if portion and not unit_count:
            return {'estimate': 'estimate', 'stated': 'exact',
                    'package': 'exact'}.get(portion[0])
    grade = _historical_grade(K, conn, name)
    fc = K.foodcache_lookup(name, conn=conn, archived=True)
    if not fc.get('found'):
        # The original lookup may have used the bare food before meal-add
        # added its consumed amount. Only strip a terminal amount, not a
        # recipe or product qualifier; alias resolution remains SDK-owned.
        bare = re.sub(r'\s*\(\d+(?:\.\d+)?\s*g\)\s*$', '', name or '')
        if bare != name:
            fc = K.foodcache_lookup(bare, conn=conn, archived=True)
    if not fc.get('found'):
        return 'estimate' if unit_count else grade
    source = str(fc.get('source') or '').lower()
    base = fc.get('base_grams')
    if not base or not math.isfinite(float(base)) or base <= 0:
        return 'estimate' if unit_count else None
    # Negation must win over a keyword such as "official" or "label".
    weight_claim = re.sub(
        r'(?:macros?|nutrients?|kcal|calories) (?:are )?'
        r'(?:unknown|unavailable|not found)', '', source)
    weight_estimate = re.search(
        r'(?:weight|grams|mass)\s*(?:is\s*)?(?:estimat|approx|unknown)'
        r'|(?:estimated|approximate)\s+(?:weight|grams|mass)'
        r'|(?:\ubb34\uac8c|\uc911\ub7c9)\s*(?:\ucd94\uc815|\ubbf8\ud655\uc778)', source)
    denied = weight_estimate or re.search(
        r'no (?:official|public|published)|not (?:found|published)|unpublished'
        r'|unavailable|unverified|conflict'
        r'|\b(?:unknown|approx(?:imate)?|rough)\b|~'
        r'|\ubbf8(?:\ud655\uc778|\uacf5\uac1c|\uc81c\uacf5|\ubc1c\uacac)|\uc5c6', weight_claim)
    labelled = bool(re.search(r'\blabel\b|\ub77c\ubca8|\uc601\uc591\uc131\ubd84\ud45c', source))
    official = bool(re.search(r'\bofficial\b|\uacf5\uc2dd', source))
    stated = [float(v) for v in re.findall(r'(\d+(?:\.\d+)?)\s*g\b', source)]
    stated_weight = any(abs(v - base) < 0.05 for v in stated)
    # A packaged serving's mass is independent of a similar product's
    # nutrient estimate. Neither a numeric suffix alone nor a generic
    # photo estimate establishes a package weight. Preserve the cache's
    # documented serving when the consumed amount matches it.
    packaged = bool(re.search(r'\b(?:package|packaged|product|label)\b'
                             r'|\uc81c\ud488|\ud3ec\uc7a5|\ub77c\ubca8', source))
    named_weight = re.search(r'\((\d+(?:\.\d+)?)\s*g\)\s*$',
                             fc.get('name') or '')
    package_weight = stated_weight or (named_weight and
                                       abs(float(named_weight[1]) - base) < 0.05)
    generic_label = re.search(r'generic\s+label|label\s+values', source)
    if (packaged and package_weight and not denied and not generic_label and
            abs(float(grams) - float(base)) < 0.05):
        return 'exact'
    # Legacy source text explicitly separates a cross-checked published
    # serving weight from the LLM macros. Do not accept a bare web search,
    # a kcal-only reference, or the mention of another food's weight.
    corroborated = (bool(re.search(r'web search|web cross.check', source))
                    and bool(re.search(r'consistent|agree|corroborat|'
                                       r'\uc77c\uce58', source))
                    and stated_weight)
    # A published serving mass is independent of estimated nutrients, even
    # when the source starts with "LLM estimate" for those nutrients.
    published_claim = bool(re.search(
        r'\bpublished\s+(?:serving\s+)?(?:weight|mass)\b'
        r'|\b(?:weight|mass)\s+published\b', source))
    published_weight = published_claim and stated_weight
    explicit_weight = stated_weight and (official or corroborated or published_weight)
    llm_only = (re.match(r'llm[ -]*(?:estimat|\ucd94\uc815)', source)
                and not explicit_weight)
    has_weight_source = (not denied and not llm_only and
                         (labelled or (official and (stated_weight or
                          (not fc.get('estimated') and not re.search(
                              r'llm|estimat|\ucd94\uc815', source))))
                          or corroborated or published_weight))
    # A user-stated count of a branded/packaged serving unit (the agent says so
    # with --packaged) is fixed even when the cached text came from the model: the row is the cached serving times the count
    # and its weight is not denied. The skill looks the label serving up first.
    packaged_unit = mid is not None and conn.execute(
        "SELECT 1 FROM block_attr WHERE block_id=? AND attr_token='meal_portion_packaged'",
        (mid,)).fetchone()
    # The unit weight's own uncertainty ("approx", "unpublished", a web-search
    # source that never says label) never turns a named-unit count into an
    # estimate: the count is what the owner said, the row is serving x count.
    if (unit_count and packaged_unit and
            abs(float(grams) / float(base) - unit_count) < 1e-6):
        return 'exact'
    if has_weight_source:
        ratio = float(grams) / float(base)
        # A whole labelled serving is known. Multiples require a stated
        # unit count, rather than treating every multiple as measured.
        counted = re.search(r'\((\d+)\s*(?:scoops?|pieces?|packs?|'
                            r'\uc2a4\ucff1|\uac1c|\uc7a5)\)', name or '', re.I)
        count = unit_count or (int(counted.group(1)) if counted else 1)
        return 'exact' if abs(ratio - count) < 1e-6 else 'estimate'
    # A cached LLM estimate overrides a stale or incorrect exact receipt.
    if (fc.get('estimated') or denied or published_claim or
            re.search(r'\bllm\b|estimat|\ucd94\uc815', source)):
        return 'estimate'
    return 'estimate' if unit_count else grade
