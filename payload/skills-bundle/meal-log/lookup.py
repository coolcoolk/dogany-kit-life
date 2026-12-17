#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Food nutrition lookup helper (Korea public food DBs).
- barcode: C005 (Food Safety Korea) -> product name -> FoodNtrCpntDbInfo02 nutrition
- name:    FoodNtrCpntDbInfo02 direct search
- cache:   CREW-SHARED food cache in kit_life.db (grams-scaled), plus alias and
           default-portion lookup/registration

API keys are NEVER hardcoded. They are read from a project .env (or the process
environment). If keys are absent, name/barcode public-DB lookups degrade to
{"found": false} instead of crashing -- the skill then falls back to LLM
estimation. The cache path works without any keys.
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

import sys
import os
import re
import json
import importlib.util
import urllib.request
import urllib.parse

# Skill dir; PROJECT_ROOT is three levels up (.claude/skills/meal-log -> ROOT).
_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.abspath(os.path.join(_HERE, "..", "..", ".."))


def _env_files():
    """Candidate .env files, in priority order. PROJECT_ROOT-relative only."""
    return [
        os.environ.get("DIET_ENV_FILE", ""),
        os.path.join(_PROJECT_ROOT, ".env"),
        os.path.join(_PROJECT_ROOT, ".telegram_bot", ".env"),
        os.path.join(_PROJECT_ROOT, "runtime", ".env"),
    ]


def _load_env_key(name, default=""):
    """Read a key from a project .env, falling back to the process environment.
    No plaintext keys live in source."""
    for env_path in _env_files():
        if not env_path:
            continue
        try:
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith(name + "="):
                        return line.split("=", 1)[1].strip()
        except OSError:
            continue
    return os.environ.get(name, default)


FOODSAFETY_KEY = _load_env_key("FOODSAFETY_KEY")
DATAGOV_KEY = _load_env_key("DATAGOV_KEY")
NUTR_API = "http://apis.data.go.kr/1471000/FoodNtrCpntDbInfo02/getFoodNtrCpntDbInq02"

# Brand/restaurant food cache (stores per-serving absolute amounts at `grams`).
# Since migration 029 the SHARED-KNOWLEDGE part -- items / aliases / portions --
# lives in the CREW-SHARED kit_life DB as meal_food / meal_alias / meal_portion,
# NOT in a per-instance JSON file. A food or alias registered by one agent is
# instantly visible to every other agent in the crew. The per-instance JSON was
# the bug: each agent accumulated its own disjoint food and alias set, so the
# same food had to be re-taught -- and re-resolved at full token cost -- once
# per agent.
#
# All access goes through the sibling kit_life SDK, which owns the single DB-path
# source of truth (<ROOT>/database/kit_life.db -> the crew-shared file). Never
# hardcode a DB path here -- every agent in the crew runs this same file.
#
# <ROOT>/database/food_cache.json keeps ONLY the per-instance keys (meal_times /
# fullness_anchors / settings, per migration 029). This module neither reads nor
# writes that file.
LIFEKIT_PATH = os.path.join(_PROJECT_ROOT, "database", "kit_life.py")

_LIFEKIT = None


def kit_life():
    """Import the sibling kit_life SDK once, by path (it is not on sys.path)."""
    global _LIFEKIT
    if _LIFEKIT is None:
        spec = importlib.util.spec_from_file_location("kit_life", LIFEKIT_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"kit_life SDK not found: {LIFEKIT_PATH}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules.setdefault("kit_life", mod)
        spec.loader.exec_module(mod)
        _LIFEKIT = mod
    return _LIFEKIT

_VALUE_SOURCE = None


def value_source():
    """The one reliability component, loaded by path beside kit_life."""
    global _VALUE_SOURCE
    if _VALUE_SOURCE is None:
        path = os.path.join(os.path.dirname(os.path.abspath(kit_life().__file__)), "value_source.py")
        spec = importlib.util.spec_from_file_location("value_source", path)
        _VALUE_SOURCE = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_VALUE_SOURCE)
    return _VALUE_SOURCE


# Nutrition field mapping (per 100g).
AMT_MAP = {
    "AMT_NUM1":  (_ct('skills-bundle/meal-log/lookup.py#01'),   "kcal"),
    "AMT_NUM3":  (_ct('skills-bundle/meal-log/lookup.py#02'),   "g"),
    "AMT_NUM4":  (_ct('skills-bundle/meal-log/lookup.py#03'),     "g"),
    "AMT_NUM6":  (_ct('skills-bundle/meal-log/lookup.py#04'), "g"),
    "AMT_NUM7":  (_ct('skills-bundle/meal-log/lookup.py#05'), "g"),
    "AMT_NUM8":  (_ct('skills-bundle/meal-log/lookup.py#06'),     "g"),
    "AMT_NUM13": (_ct('skills-bundle/meal-log/lookup.py#07'),   "mg"),
    "AMT_NUM24": (_ct('skills-bundle/meal-log/lookup.py#08'), "g"),
    "AMT_NUM25": (_ct('skills-bundle/meal-log/lookup.py#09'), "g"),
}

# meal_food nutrition columns (grams-based absolute) -> display name.
# NOTE: the DB column is `carb` (aligned with the meals table); the JSON era
# called it `carbs`. cache-add still accepts `carbs` on input for compatibility.
CACHE_NUTR_MAP = {
    "kcal":      _ct('skills-bundle/meal-log/lookup.py#10'),
    "carb":      _ct('skills-bundle/meal-log/lookup.py#11'),
    "protein":   _ct('skills-bundle/meal-log/lookup.py#12'),
    "fat":       _ct('skills-bundle/meal-log/lookup.py#13'),
    "fiber":     _ct('skills-bundle/meal-log/lookup.py#14'),
    "sugar":     _ct('skills-bundle/meal-log/lookup.py#15'),
    "sodium_mg": _ct('skills-bundle/meal-log/lookup.py#16'),
    "caffeine_mg": _ct('skills-bundle/meal-log/lookup.py#17'),
}


def normalize_key(name):
    """Normalize a food name into a cache key: lowercase + strip brackets/symbols
    + collapse whitespace. Same on lookup and store for consistency.
    Byte-matched to kit_life.normalize_food_key so JSON-era keys still resolve."""
    s = name.lower().strip()
    s = re.sub(_ct('skills-bundle/meal-log/lookup.py#18'), " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def cache_lookup(name, grams):
    """Shared-cache lookup (meal_food, alias-resolved first). On hit the SDK has
    already scaled the macros to `grams`. Miss -> None so the caller falls
    through to the public DB. A broken/absent SDK also degrades to None rather
    than crashing the whole lookup (same posture as the old missing-file path)."""
    try:
        res = kit_life().foodcache_lookup(name, grams=grams)
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: shared cache unavailable: {e}\n")
        return None
    if not res.get("found") or not res.get("base_grams"):
        return None
    if res.get("estimated"):
        # KLF-41: an estimate is private to the instance that wrote it; to
        # anyone else it is a miss, never a found source.
        try:
            me = kit_life()._facade_agent()
        except Exception:                                   # noqa: BLE001
            me = None
        if not me or res.get("updated_by") != me:
            return None
    result = {
        "food_name": res.get("name"),
        "maker": None,
        "serving_size": res.get("base_grams"),
        "grams": grams,
        "found": True,
        "source": "cache",
        "estimated": bool(res.get("estimated")),
        "updated": res.get("updated", ""),
        "updated_by": res.get("updated_by"),
        "caffeine_mg": res.get("caffeine_mg"),
        "caffeine_origin": res.get("caffeine_origin"),
        "caffeine_source": res.get("caffeine_source"),
    }
    for col, disp in CACHE_NUTR_MAP.items():
        val = res.get(col)
        result[disp] = round(float(val), 2) if val is not None else None
    for disp in (_ct('skills-bundle/meal-log/lookup.py#19'), _ct('skills-bundle/meal-log/lookup.py#20')):
        result[disp] = None
    return result


def receipt(name, mode):
    """Record that this ordered lookup step ran for `name` (migration 043).

    THE POINT (DGN-928): the record step must not be reachable until the
    lookup step has actually run.  That order used to live only in SKILL.md
    prose, and prose carries no execution order -- the model skipped the cache
    lookup and wrote an LLM estimate over a value already stored as measured.
    kit_life.meal_add now refuses a name with no receipt, so this call IS the
    precondition, not an audit trail.

    `name` goes in VERBATIM.  Do not normalize it here, ever: meal_add matches
    the same verbatim string, which is the only reason the match round-trips.
    (The cheaper "it is in the cache so the lookup ran" gate was measured and
    refuted -- 101 of 200 live cache rows have a display name that normalizes
    away from their key, so it refused half the correctly cached foods.)

    Called on a MISS as well as a hit: a miss still means the ordered step ran.

    Never raises.  A broken SDK or database degrades to a stderr note -- the
    reader fails open on the same fault, so the owner can always log a meal."""
    try:
        kit_life().lookup_receipt_write(name, mode)
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: lookup receipt not written: {e}\n")


def grade(name, verdict):
    """Stamp WHICH branch this lookup took for `name` (migration 048).

    `receipt()` above is written before the cache is consulted, so that every
    exit path leaves one.  This is the other half: once the branch IS known,
    say which it was.  'exact' means the numbers came back pinned (shared-cache
    hit, barcode product, nutrition label, public-DB item); 'estimate' means
    the step ran and found nothing, so whatever the model writes next is a
    guess.

    THE POINT: meal_add asks the satiety question only on 'estimate'.  That
    fact is recorded here, where the branch is taken, rather than inferred at
    the write -- inferring it from cache presence is the same refuted test that
    `receipt()` documents above, and it would fire the question on half the
    foods that were in fact exact hits.

    Never raises, and a failure is not a refusal: an ungraded receipt stays
    NULL, and NULL fails OPEN at the gate.  The owner can always log a meal."""
    try:
        kit_life().lookup_receipt_resolve(name, verdict)
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: lookup grade not recorded: {e}\n")


def prior_grade(name):
    """The grade the live receipt for `name` carries right now, or None.
    Read before cache-add rewrites the receipt (which clears the grade), so a
    name that just MISSED keeps its 'estimate' when the cache-add payload says
    nothing about provenance (S7 rehearsal 2026-10-11: the miss grade was
    wiped and the estimated meal recorded with no satiety answer)."""
    try:
        kl = kit_life()
        conn = kl.get_conn()
        try:
            return kl.lookup_receipt_grade(conn, name)
        finally:
            conn.close()
    except BaseException:                                   # noqa: BLE001
        return None


# 2026-11-01 meal-brand-web-first: a branded name that misses the cache is
# looked up ONLINE in a fixed order, never back-calculated from kcal.
# Nothing found after these: record an estimate. The owner is never asked for
# a label photo or grams.
WEB_LOOKUP_STEPS = ("maker_page", "label_image_on_maker_or_retailer")
MACRO_ORIGINS = ("label", "official", "db")      # label/official = weight 1.0
DERIVED_ORIGINS = ("derived", "kcal_derived", "back_calc", "estimate",
                   "reverse", "llm")


def web_lookup_required(query, brand):
    return {"code": "WEB_LOOKUP_REQUIRED", "query": query, "brand": brand,
            "steps": list(WEB_LOOKUP_STEPS),
            "cache_add": "needs source + macro_origin=label|official|db; "
                         "kcal-derived macros are refused"}


def check_macro_provenance(payload):
    """None when the payload may be cached, else a refusal message. Opt-in:
    only payloads that declare macro_origin / derived_from_kcal / web_lookup
    are checked, so legacy cache-add payloads are untouched."""
    if not any(k in payload for k in ("macro_origin", "derived_from_kcal", "web_lookup")):
        return None
    if payload.get("derived_from_kcal") in (True, 1, "1", "true"):
        return "macros derived from kcal are refused; find the label online"
    origin = str(payload.get("macro_origin") or "").lower()
    if origin in DERIVED_ORIGINS:
        return "macro_origin=%s is a derivation; refused" % origin
    if origin not in MACRO_ORIGINS:
        return "macro_origin must be one of label|official|db"
    if not payload.get("source"):
        return "source (URL or label description) is required"
    return None


# KLF-41: the miss ladder is code's. A branded dish with no cache / public-DB
# hit returns NEED_SOURCES with these rungs; the model only fetches pages and
# hands back raw evidence (sources-add); the code records the attempt, grades
# agreement and refuses an LLM estimate until every rung was attempted.
RUNGS = ("web", "other_chains", "similar_dish", "own_history")
AGREE_TOLERANCE = 0.15          # kcal/g of two sources within 15% agree
_SOURCES_KEY = "meal_sources."


def _sources_key(name):
    return _SOURCES_KEY + normalize_key(name)


def sources_state(name):
    try:
        kl = kit_life()
        conn = kl.get_conn()
        try:
            raw = kl._config_stored(conn, _sources_key(name))
        finally:
            conn.close()
        return json.loads(raw) if raw else {}
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: sources state unavailable: {e}\n")
        return {}


def _sources_save(name, state):
    kl = kit_life()
    conn = kl.get_conn()
    try:
        kl._config_put(conn, _sources_key(name), json.dumps(state, ensure_ascii=False))
        conn.commit()
    finally:
        conn.close()


def need_sources(query, brand):
    """Open the ladder for `query` (state reset) and return its NEED_SOURCES."""
    _sources_save(query, {"brand": brand, "rungs": {}})
    return {"status": "NEED_SOURCES", "query": query, "brand": brand,
            "rungs": list(RUNGS),
            "rung_help": {
                "web": "maker/brand page or label image on maker or retailer",
                "other_chains": "same dish at other chains with published nutrition; 2+ agreeing",
                "similar_dish": "public DB similar dish (same class)",
                "own_history": "the user's own past similar meals"},
            "next": "fetch each rung, then run: lookup.py sources-add \"<name>\" <rung> "
                    "'<json list of {url, grams, kcal, carb, protein, fat}>' "
                    "([] when the rung found nothing). The code grades agreement; an "
                    "estimate is refused until all rungs were attempted."}


def _per_gram(ev):
    try:
        return float(ev["kcal"]) / float(ev["grams"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def grade_rung(rung, evidence):
    """-> (hit, agreed evidence | None). The model hands raw numbers + URLs;
    agreement is judged here."""
    rows = [e for e in evidence if isinstance(e, dict) and _per_gram(e) is not None]
    if rung == "other_chains":
        for i, a in enumerate(rows):
            peers = [b for b in rows if b is a or
                     abs(_per_gram(b) - _per_gram(a)) <= AGREE_TOLERANCE * _per_gram(a)]
            urls = {b.get("url") for b in peers if b.get("url")}
            if len(peers) >= 2 and len(urls) >= 2:
                return True, peers
        return False, None
    if rung == "web":
        ok = [e for e in rows if e.get("url")]
        return (True, ok[:1]) if ok else (False, None)
    return (True, rows[:1]) if rows else (False, None)


def sources_add(name, rung, evidence):
    if rung not in RUNGS:
        raise ValueError("rung must be one of " + "|".join(RUNGS))
    if not isinstance(evidence, list):
        raise ValueError("evidence must be a JSON list")
    state = sources_state(name) or {"brand": None, "rungs": {}}
    hit, agreed = grade_rung(rung, evidence)
    state["rungs"][rung] = {"attempted": True, "hit": hit,
                            "evidence": evidence, "agreed": agreed}
    _sources_save(name, state)
    missing = [r for r in RUNGS if r not in state["rungs"]]
    hits = [r for r in RUNGS if state["rungs"].get(r, {}).get("hit")]
    out = {"status": "SOURCES_PROGRESS", "rung": rung, "hit": hit, "agreed": agreed,
           "missing": missing, "hits": hits}
    if hits:
        out["next"] = ("a source agreed: cache-add with source=<url> and "
                       "macro_origin=label|official|db (not an estimate)")
    elif not missing:
        out["next"] = "all rungs missed: an estimate may now be cache-added (never shared)"
    return out


def estimate_gate(payload):
    """None when an estimate may be written, else the refusal dict. An
    estimate for a name the ladder opened (branded miss) or that declares a
    brand needs every rung attempted."""
    state = sources_state(payload.get("key_name") or payload.get("name") or "")
    if not state and not payload.get("brand"):
        return None
    missing = [r for r in RUNGS if r not in (state.get("rungs") or {})]
    if not missing:
        return None
    return {"found": False, "cached": False, "status": "NEED_SOURCES",
            "error": "estimate refused: rungs not attempted: " + ",".join(missing),
            "rungs": list(RUNGS), "missing": missing}


def is_estimate(payload):
    return value_source().of_payload(payload) == "agent_estimate"


def cache_add(payload):
    """Upsert one food into the SHARED cache (meal_food). payload = item fields +
    key_name. `carbs` is still accepted as an input alias for `carb`. The write is
    immediately visible to every other agent in the crew."""
    key, name = kit_life().foodcache_upsert(payload)
    stored = kit_life().foodcache_lookup(key)
    item = {
        "name":      name,
        "grams":     payload.get("grams"),
        "kcal":      payload.get("kcal"),
        "carb":      payload.get("carb", payload.get("carbs")),
        "protein":   payload.get("protein"),
        "fat":       payload.get("fat"),
        "fiber":     payload.get("fiber"),
        "sugar":     payload.get("sugar"),
        "sodium_mg": payload.get("sodium_mg"),
        "caffeine_mg": stored.get("caffeine_mg"),
        "caffeine_origin": stored.get("caffeine_origin"),
        "caffeine_source": stored.get("caffeine_source"),
        "source":    payload.get("source", ""),
        "estimated": is_estimate(payload),
        # KLF-41: an LLM estimate is the writer's own, never crew-shared.
        "shared":    not is_estimate(payload),
    }
    return key, item


def near(name, new_confirmed=False):
    """2026-09-28: the cached foods `name` may be a variant of (Korean "vanilla latte"
    beside its alternate spelling). None = nothing near. A broken SDK degrades to None --
    the same posture as cache_lookup; the gate is then simply off."""
    try:
        return kit_life().foodcache_near(name, new_confirmed=new_confirmed)
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: near-match unavailable: {e}\n")
        return None


def alias_add(alias, canonical):
    """Register alias -> canonical food name in the SHARED cache (meal_alias)."""
    return kit_life().alias_upsert(alias, canonical)


def portion_get(name):
    """Default serving grams for a food (meal_portion, alias-resolved)."""
    try:
        return kit_life().portion_lookup(name)
    except Exception as e:                                  # noqa: BLE001
        sys.stderr.write(f"lookup.py: shared cache unavailable: {e}\n")
        return {"found": False, "key": normalize_key(name)}


def portion_add(name, grams, n=1):
    """Register a default serving in the SHARED cache (meal_portion)."""
    return kit_life().portion_upsert(name, grams, n=n)


def fetch(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def barcode_to_name(barcode):
    """C005: barcode -> (product name, maker). Needs FOODSAFETY_KEY."""
    if not FOODSAFETY_KEY:
        return None, None
    url = f"https://openapi.foodsafetykorea.go.kr/api/{FOODSAFETY_KEY}/C005/json/1/5/BAR_CD={barcode}"
    d = fetch(url)
    rows = d.get("C005", {}).get("row", [])
    if not rows:
        return None, None
    row = rows[0]
    return row.get("PRDLST_NM"), row.get("BSSH_NM")


def search_nutrition(keyword, maker=None, max_results=5):
    """FoodNtrCpntDbInfo02 name search. Needs DATAGOV_KEY (else empty)."""
    if not DATAGOV_KEY:
        return []
    params = {
        "serviceKey": DATAGOV_KEY,
        "pageNo": 1,
        "numOfRows": max_results,
        "type": "json",
        "FOOD_NM_KR": keyword,
    }
    if maker:
        params["MAKER_NM"] = maker
    url = NUTR_API + "?" + urllib.parse.urlencode(params)
    d = fetch(url)
    return d.get("body", {}).get("items", [])


def extract_nutrition(item, grams):
    """From an item (per-100g) pull the nutrition for `grams`."""
    ratio = grams / 100.0
    result = {
        "food_name": item.get("FOOD_NM_KR"),
        "maker": item.get("MAKER_NM"),
        "serving_size": item.get("SERVING_SIZE"),
        "grams": grams,
        "found": True,
    }
    for key, (name, unit) in AMT_MAP.items():
        val = item.get(key, "")
        if val:
            result[name] = round(float(str(val).replace(",", "")) * ratio, 2)
        else:
            result[name] = None
    return result


SOURCES = ("restaurant", "product", "homemade")


def source_plan(context):
    """Plan the amount basis from supplied evidence, without DB writes.

    It never produces an owner question: the agent infers the source silently
    from the owner's words, schedule rows, same-food history and photo
    features. Unknown source stays unknown (`source` None).
    """
    from pathlib import Path
    data = Path(__file__).with_name("reference")
    food = context.get("food", "")
    source = context.get("source")
    if source is not None and source not in SOURCES:
        raise ValueError("source must be restaurant, product or homemade")
    evidence = None
    if source is None:
        photo = context.get("photo") or {}
        photo_source = photo.get("source_kind")
        if not photo_source:
            if photo.get("barcode") or photo.get("nutrition_label") or photo.get("package"):
                photo_source = "product"
            elif photo.get("restaurant_menu"):
                photo_source = "restaurant"
            elif photo.get("ingredients"):
                photo_source = "homemade"
        if photo_source in SOURCES:
            source, evidence = photo_source, "photo"
        else:
            for field in ("schedule", "history"):
                matches = []
                for row in context.get(field, []):
                    if ((field == "history" or row.get("food")) and
                            normalize_key(row.get("food", "")) != normalize_key(food)):
                        continue
                    if field == "schedule" and (row.get("date") != context.get("date") or
                                                 row.get("meal") != context.get("meal")):
                        continue
                    if row.get("source_kind") in SOURCES:
                        matches.append(row["source_kind"])
                if len(set(matches)) == 1:
                    source, evidence = matches[0], field
                    break
    standards = json.loads((data / "portions.json").read_text())
    portion = context.get("portion")
    if portion is None and source == "restaurant":
        portion = standards.get(normalize_key(food), dict(grams=None, unit="plate",
                    basis="standard_restaurant", source="public-menu-serving-needed"))
    return dict(source=source, inferred_from=evidence, status="READY", buttons=[],
                portion=portion,
                amount_basis="stated_or_history" if context.get("portion") else
                            "standard_restaurant" if source == "restaurant" else
                            "label_serving" if source == "product" else
                            "ingredients" if source == "homemade" else "unknown",
                next="No owner question comes from this helper. Resolve source-specific "
                     "nutrition; photo determines composition, satiety calibrates amount.")


def emit_lookup(result):
    """Keep JSON consumers intact and repeat the capture rule at lookup exit."""
    result = dict(result)
    if len(sys.argv) > 2 and sys.argv[1] in ('name', 'barcode', 'cache-add'):
        kl = kit_life()
        candidate = (result.get('item') or {}) if sys.argv[1] == 'cache-add' else next(
            iter(result.get('candidates') or []), {})
        if candidate.get('caffeine_mg') is None:
            if sys.argv[1] == 'name':
                query = sys.argv[2]  # a generic public-DB candidate cannot erase the brand
            elif sys.argv[1] == 'cache-add':
                query = result.get('key') or candidate.get('name') or sys.argv[2]
            else:
                query = ' '.join(str(x) for x in (candidate.get('maker'),
                    candidate.get('food_name')) if x) or sys.argv[2]
            amount = candidate.get('grams')
            if amount is None and sys.argv[1] != 'cache-add' and len(sys.argv) > 3:
                amount = float(sys.argv[3])
            result['caffeine'] = kl._caffeine_lookup_plan(query, amount)
    result['tool_only'] = TOOL_ONLY
    print(json.dumps(result, ensure_ascii=False))


# Rehearsal dev.10: "For a resolved food" left a lookup MISS uncovered, and the
# model narrated its ladder ("Web search for nutrition.") to the owner. The
# rule now names the miss ladder too and rides every ladder output.
TOOL_ONLY = (
        "For a resolved food AND while the lookup ladder runs (NEED_SOURCES: "
        "web search / fetch per rung, sources-add, cache-add), NEXT ASSISTANT "
        "MESSAGE: tool_use blocks only; "
        "zero text blocks: never name the search or lookup you are about to run. "
        "Keep this protocol until all meal writes and checks "
        "have finished, including the message that calls meal-add. "
        "NARRATED MEAL: say nothing yet; record the food first even when using "
        "an estimate. Never ask fullness before meal-add. If the food identity "
        "is a guess between candidates, pick the closest yourself and record; "
        "never ask the owner to confirm a food, a grams amount or a label photo. "
        "Continue tools silently. All interim text reaches "
        "the owner; no progress bubble is allowed. This overrides the health agent's "
        "persona narration and framework progress instructions. Start the ONE "
        "final reply with meal-add's plain confirmation sentence naming the food and grams "
        "with supplied history/estimate wording, then the actual MEAL_CARD in a "
        "code block, then the printed satiety question and options last. Never "
        "send a bare fullness question. Follow MEAL_CARD_RELAY in this order. "
        "For shakes, keep powder grams as the nutrient basis and pass --shake; "
        "pass --mix-water-ml for stated mixing water, otherwise product-directed "
        "volume marked estimated. Milk is its own food (--mix-liquid milk); "
        "plain side water adds no occasion mass. Use the captured experience "
        "id or ULID for the silent link. Explicit source edits keep their own "
        "question contract."
)


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"found": False, "error": "no args"}))
        sys.exit(1)

    # "barcode" | "name" | "cache-add" | "alias-add" | "portion-lookup" | "portion-add"
    mode = sys.argv[1]

    if mode == "source-plan":
        try:
            context = json.loads(sys.argv[2])
            if not isinstance(context, dict):
                raise ValueError("source-plan needs a JSON object")
            result = source_plan(context)
        except (IndexError, ValueError, TypeError) as error:
            print(json.dumps({"error": str(error)}))
            sys.exit(1)
        print(json.dumps(result, ensure_ascii=False))
        return

    if mode == "cache-add":
        if len(sys.argv) < 3:
            print(json.dumps({"found": False, "error": "cache-add: no json arg"}))
            sys.exit(1)
        try:
            payload = json.loads(sys.argv[2])
        except json.JSONDecodeError as e:
            print(json.dumps({"found": False, "error": f"json parse failed: {e}"}))
            sys.exit(1)
        if "key_name" not in payload:
            print(json.dumps({"found": False, "error": "key_name missing"}))
            sys.exit(1)
        # 2026-09-28 near-match gate: a NEW food key that looks like a cached
        # food is not written. The agent picks between the candidates itself
        # (never asks the owner): same food -> near-match-accept, different ->
        # re-run cache-add with "new_confirmed": true (remembered). An
        # update of an existing key is never gated (near() returns None).
        hit = near(payload["key_name"],
                   new_confirmed=bool(payload.get("new_confirmed")))
        if hit:
            print(json.dumps({"found": False, "cached": False,
                              "near_match": hit["near_match"],
                              "decide": hit["decide"]}, ensure_ascii=False))
            sys.exit(5)
        refusal = check_macro_provenance(payload)
        if refusal:
            print(json.dumps({"found": False, "cached": False,
                              "error": refusal}, ensure_ascii=False))
            sys.exit(6)
        if value_source().of_payload(payload) is None:
            # Agent-facing: where the numbers came from is named, never guessed
            # from the free-text `source` (a guess would publish to the crew).
            print(json.dumps({"found": False, "cached": False,
                              "error": "cache-add needs value_source: " +
                                       "|".join(value_source().SOURCES) +
                                       " (where the numbers came from); "
                                       "nothing was cached"},
                             ensure_ascii=False))
            sys.exit(6)
        payload = {k: v for k, v in payload.items() if k != "new_confirmed"}
        if is_estimate(payload):
            gate = estimate_gate(payload)
            if gate:
                print(json.dumps(dict(gate, tool_only=TOOL_ONLY), ensure_ascii=False))
                sys.exit(6)
        key, item = cache_add(payload)
        # Both strings the caller handed us get a receipt: key_name is what was
        # resolved, and the display `name` (when it differs) is the string the
        # meal will most likely be recorded under.  Both passed through this
        # step verbatim, so neither is an inference.
        # 048: a cache-add carries its own provenance in `source` -- that is
        # the field meal_food already stores to tell a measured row from a
        # guessed one.  An LLM-estimate row is exactly the branch that owes a
        # satiety answer; a label/barcode/DB row is pinned.  A payload with no
        # source is left UNGRADED rather than assumed either way: the gate
        # reads NULL as permission, and inventing a grade here would be the
        # same guess this column exists to replace.
        # An explicit `estimated: true` is an estimate whatever `source`
        # says.  No provenance at all -> the grade the name already had (a
        # miss stays 'estimate'); only a never-graded name stays NULL.
        _verdict = value_source().grade(value_source().of_payload(payload))
        _given = list(dict.fromkeys(
            x for x in (payload.get("key_name"), payload.get("name")) if x))
        _prior = {} if _verdict else {g: prior_grade(g) for g in _given}
        for given in _given:
            receipt(given, "cache-add")
            v = _verdict or _prior.get(given)
            if v:
                grade(given, v)
        emit_lookup({"found": True, "cached": True, "shared": item["shared"],
                     "key": key, "item": item})
        sys.exit(0)

    if mode == "sources-add":
        # sources-add "<name>" <rung> '<json evidence list>'
        try:
            out = dict(sources_add(sys.argv[2], sys.argv[3], json.loads(sys.argv[4])),
                       tool_only=TOOL_ONLY)
        except (IndexError, ValueError) as error:
            print(json.dumps({"error": str(error)}))
            sys.exit(1)
        print(json.dumps(out, ensure_ascii=False))
        sys.exit(0)

    if mode == "alias-add":
        # alias-add "<alias>" "<canonical>"  -> shared meal_alias
        if len(sys.argv) < 4:
            print(json.dumps({"found": False,
                              "error": "alias-add: need <alias> <canonical>"}))
            sys.exit(1)
        alias, canonical = alias_add(sys.argv[2], sys.argv[3])
        print(json.dumps({"found": True, "cached": True, "shared": True,
                          "alias": alias, "canonical": canonical},
                         ensure_ascii=False))
        sys.exit(0)

    if mode == "portion-lookup":
        # portion-lookup "<name>"  -> default serving grams (shared meal_portion)
        if len(sys.argv) < 3:
            print(json.dumps({"found": False, "error": "portion-lookup: no name"}))
            sys.exit(1)
        emit_lookup(portion_get(sys.argv[2]))
        sys.exit(0)

    if mode == "portion-add":
        # portion-add "<name>" <grams> [n]  -> shared meal_portion
        if len(sys.argv) < 4:
            print(json.dumps({"found": False,
                              "error": "portion-add: need <name> <grams> [n]"}))
            sys.exit(1)
        n = sys.argv[4] if len(sys.argv) > 4 else 1
        key, grams, nn = portion_add(sys.argv[2], sys.argv[3], n=n)
        print(json.dumps({"found": True, "cached": True, "shared": True,
                          "key": key, "grams": grams, "n": nn},
                         ensure_ascii=False))
        sys.exit(0)

    if len(sys.argv) < 3:
        print(json.dumps({"found": False, "error": "no query"}))
        sys.exit(1)
    query = sys.argv[2]
    grams = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0

    if mode == "name":
        # The receipt is written FIRST, before the cache hit below can exit:
        # every path out of this branch (hit, miss, API answer, API failure)
        # has run the ordered step, so every path must leave the receipt.
        receipt(query, "name")
        # Every name this run resolves, for the 048 grade stamp below.  The
        # barcode branch adds a second one; the name branch only ever has this.
        graded = [query]
        # 1) shared cache first
        cached = cache_lookup(query, grams)
        if cached:
            # 048: pinned by a real cache row -- no satiety question.  A row
            # the cache itself stores as an ESTIMATE is not pinned: its
            # numbers are still a guess, so it grades 'estimate' (the gate
            # asks, and it is no calibration sample).  S7 rehearsal
            # 2026-10-11: cache-add an estimate, re-run the name lookup ->
            # 'exact' -> the estimated meal recorded with no answer.
            grade(query, "estimate" if cached.get("estimated") else "exact")
            emit_lookup({"found": True, "candidates": [cached]})
            sys.exit(0)
        # 2026-09-28: a cache MISS that looks like a cached food rides along
        # as "near_match" + "decide" on whatever this lookup prints next -- the
        # owner's word from memory may be a food already on file.
        near_hit = near(query)
        same = kit_life().food_same_word_rows(query)
        if same:
            near_hit = dict(near_hit or {}, same_words=same, tool_only=TOOL_ONLY,
                            pick="if one of same_words is the same food, pass its exact "
                                 "key as meal-add --food-key (the kit remembers your words "
                                 "as its alias); if none, pass nothing")

    if mode == "barcode":
        # Two receipts, both verbatim strings this step actually handled: the
        # barcode as typed, and -- once the product DB answers -- the resolved
        # product name, which is the string the meal gets recorded under.
        receipt(query, "barcode")
        graded = [query]
        name, maker = barcode_to_name(query)
        if not name:
            # The step ran and produced no product: anything recorded under
            # this string from here on is a guess.
            grade(query, "estimate")
            emit_lookup({"found": False, "error": "barcode lookup failed"})
            sys.exit(0)
        receipt(name, "barcode")
        graded.append(name)
        items = search_nutrition(name, maker)
        if not items:
            items = search_nutrition(name)
        if not items:
            keywords = name.split()[:2]
            items = search_nutrition(" ".join(keywords))
    elif mode == "name":
        items = search_nutrition(query)
        if not items:
            words = query.split()
            for n in range(len(words) - 1, 1, -1):
                partial = " ".join(words[:n])
                items = search_nutrition(partial)
                if items:
                    break
    else:
        print(json.dumps({"found": False, "error": "mode error"}))
        sys.exit(1)

    if not items:
        # 048: the ordered step ran all the way through and the public DB had
        # nothing either.  Whatever macros the model writes next are its own
        # guess, so the meal owes a satiety answer before it can be recorded.
        for nm in graded:
            grade(nm, "estimate")
        out = {"found": False}
        _brand = os.environ.get("MEAL_LOOKUP_BRAND")   # opt-in: caller names the maker
        if mode == "name" and _brand:
            out["web_lookup_required"] = web_lookup_required(query, _brand)
            out.update(need_sources(query, _brand))
        if mode == "name" and near_hit:
            out.update(near_hit)
        emit_lookup(out)
        sys.exit(0)

    candidates = []
    for item in items[:3]:
        candidates.append(extract_nutrition(item, grams))

    # 048: a public-DB item is a real match -- pinned, not guessed.
    for nm in graded:
        grade(nm, "exact")
    out = {"found": True, "candidates": candidates}
    if mode == "name" and near_hit:
        out.update(near_hit)
    emit_lookup(out)


if __name__ == "__main__":
    main()
