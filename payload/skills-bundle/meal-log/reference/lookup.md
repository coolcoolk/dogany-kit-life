# meal-log -- lookup doors, cache, verbs
Owner language: read ../i18n/ko.md (section "reference/lookup.md") before matching or speaking; ko today.

## Captured meal time (owner-approved 2026-10-29; overrides older card-first copy)

Stay silent during tool work and send one final reply. The owner-approved
meal continuation also takes precedence over generic completion-only reply
rules for meal capture; settle matching tasks silently and relay this output.
For every chat meal,
first `experience-capture "<owner words verbatim>" --title "<meal> (ko: meal word)"
--on <day> [--at <explicit ISO time with timezone>]`, then pass its event id
with `meal-add ... --experience <id>` for every food. An explicit clock or
the ko "just now"/"now" words (i18n/ko.md "reference/lookup.md") in those owner words supplies the time; never infer a clock from
breakfast/lunch/dinner or from the record timestamp. Bare numeric meal-add
without a capture remains the compatibility ingestion API, not the chat door.

Unknown time: relay the printed confirmation sentence (the agent speaks the ko line from i18n/ko.md "reference/lookup.md"; items + meal)
and `MEAL_TIME_ASK` question in the SAME reply:
the agent speaks the exact ko question from i18n/ko.md "reference/lookup.md" with the options marker the kit printed.
No card yet. After the last item, combine its printed foods and ask only once.
Run the printed `ASK_OPTIONS` answer command. The ko "now" option maps to `now`; the ko "type it" option
maps to `manual`; the 30 min / 1 h / 2 h ago options map to `ago30` / `ago60` / `ago120`. Manual keeps the SAME approved question open without buttons.
A typed message that is exactly a button label is that button: run the printed answer
command with its key (no clock arithmetic). A typed answer in any other wording ("an hour ago", "an hour and a half ago", "a while ago", "just now"): read it yourself,
work out the clock from the current time and run `meal-time <event id> <HH:MM|now> --said "<their message verbatim>"`.
A clock they wrote in a recent message goes as `--said "<those clock words copied from it>"`. The kit checks only that the words are theirs (a written clock from a recent message, else the whole message of this turn); never ask them to retype a clock. A directly
typed answer on the original question is also accepted. Never add another prompt.

The time answer delivers the existing meal card verbatim inside ONE code
block (```), followed by the fullness question and its existing seven buttons
in the SAME message through the kit's strict carrier. `MEAL_TIME_CARD_SENT`
means it was already delivered: reply exactly `NO_PUSH`, with no duplicate.
If delivery is unavailable or fails, follow `MEAL_TIME_CARD_RELAY`: wrap the
printed card as one code block, preserving all
spaces and lines, then its printed SATIETY_ASK and options last.
ko "now"/"just now" stores basis=current and immediately asks
the ko satiety question line (i18n/ko.md "reference/lookup.md"; the agent speaks it exactly). There is no new 30-minute
reminder; an unanswered question remains answerable later through the same
continuation. A stated past clock stores basis=recalled and keeps the question
the ko satiety question line when the owner finished eating (i18n/ko.md "reference/lookup.md"). Answer using the printed SATIETY_ASK
continuation, retaining its occasion; strict-carrier button
`opt:meal-fullness:<event id>:<token>` runs
`meal-fullness <event id> <token>`. Never re-log the meal.
Management off still asks for the occurrence clock and shows the card, but
prints/schedules no fullness question. Supplements/zero-kcal side drinks and
planned-swap continuations retain their existing behavior.

This exception overrides older meal-log steps that ask for a slot, source,
photo or satiety before writing. A named food plus an eating statement is
already a meal. Use the owner-named slot; when absent use the message time
in the owner timezone: 05:00-10:59 breakfast, 11:00-16:59 lunch,
17:00-22:59 dinner, otherwise snack. Pass the corresponding localized slot
to meal-add. Use an explicit occurrence day, else the message day. This
meal classification does not assert an occurrence clock or create a calendar
block; the captured experience may retain an unknown occurrence time.

Run meal-search and meal-day before writing. Same food already stored stays
with existing duplicate/correction handling; a different food in the same
slot is a new meal item, not a duplicate. Known product/recipe/stock facts
win. Missing source or photo stays unknown: no source interview. Resolve nutrition with lookup.py, retaining estimate provenance;
use portion-lookup's standard serving when no amount is stated. A cache
miss with no brand uses the documented estimate path, not a source question.
Do not claim the owner ate at a restaurant merely because a standard bowl
is the provisional portion basis.

Pass --experience <captured event_id> to meal-add. This linked eaten-meal
path records an estimate provisionally before the time and satiety answers.
The printed time continuation owns the first reply when the clock is unknown. Do not pass
--no-satiety, forge an exact lookup grade, invent an answer, suppress the
card or initiate onboarding. Relay MEAL_TIME_RELAY first when printed; after its answer relay the actual
MEAL_CARD and any printed SATIETY_RELAY. Never front-run the timed question. Management off,
planned swaps, lookup receipts and duplicate/correction rules still apply.

Capture-first for a narrated lived action: save `experience-capture
"<owner statement, verbatim>" --title "<activity>" [--on <stated day>]
[--at <stated ISO time with timezone>]` before asking about portions, amounts,
payment or sources. Unknown occurrence time stays unknown. Keep its event id
for enrichment; retry the same day/title without creating a task. Pass `--experience <event_id>` on the later meal-add. Successful
specialized writes silently attach the experience; retain their existing reply
shape, with no new menus or questions from the experience layer.

Read when a lookup misses, when writing to the cache (label, web result,
estimate), or when you need a verb's output shape.

## Search before asking about logged food

Before asking which food the owner calls usual, run `$LKIT meal-search
"<food fragment or owner alias>" --json`. This searches eaten history, shared
food-cache names and the SAME meal_alias used by foodcache-alias / food-merge.
the ko "burger" token finds the logged burger; the ko "that hamburger" token finds the owner's registered alias (i18n/ko.md "reference/lookup.md").
Use latest date + slot and `count` (eaten occurrences per canonical name).
Never ask the owner which food: pick the closest candidate yourself; no match -> record
from today's words. History numbers are shown only while the food has a live sourced cache row; empty numbers = look the food up fresh (never reuse a past row's numbers, never stamp a brand source on them). Where shown, history grams/macros are the FULL serving; a row eaten in part also
carries `eaten_fraction`/`eaten_grams` (what was eaten that day) -- re-log from the full
values and pass today's share once.
`meal-find` accepts one valid YYYY-MM-DD only; a name is a usage error.
TSV meal-search columns: date, slot, name, kcal, carb, protein, fat, fiber,
sugar, alcohol, grams, count, id, source, planned. One row per item, ranked by
`count` then last date (`date`); a lone or dominant top row is the referent:
use it and say so. When logging from the owner's phrase, pass `--ref "<phrase>"`
to meal-add so it is saved as an alias of an existing item (`ALIAS_SAVED`);
never for a new item. Cache-only matches follow with empty date/slot/id and
count zero.
Not-yet-eaten food, targets and gaps belong to the health pack's planning
and status skills when installed. The kit only captures meals and searches food.

## Meals explicitly eaten from pantry stock

If the owner says the food came from their stock, read `$LKIT shop-stock-find
"<ingredient>"` before asking for its pack facts. State the remaining count
before suggesting another purchase. Pass the identified item and the actual
used quantity to the successful meal write: `meal-add ... --from-stock ITEM_ID
--stock-quantity 1 --stock-unit pack`. The meal id deduplicates consumption.
Do not infer that a restaurant/delivery meal came from stock. An unknown count emits `STOCK_ASK` once; follow the shopping
adapter at `.claude/skills-bundle/core-log/reference/shopping.md`.

## Source first (owner 2026-10-18; overrides the old grams-first miss step)

Infer the source silently from the meal's schedule/restaurant appointment,
same-food history, the owner's words and photo. Only meal-relevant schedule rows
count (same date and meal/time). Never ask the owner for the source, a photo, or
a confirmation: unknown stays unknown and the standard serving applies.

`$LOOKUP source-plan '<json>'` (optional helper) plans the amount basis without writes and never
returns an owner question. JSON: `food`, `meal`, `date`, optional `source`
(restaurant/product/homemade), `schedule`/`history` arrays (`food`, `source_kind`,
plus date/meal for schedule), `photo` (observed package/barcode/nutrition_label/
restaurant_menu/ingredients), `portion` (stated or calibrated). Status is always
`READY`: photo tells WHAT (food, toppings, sides); satiety tells HOW MUCH.
Never estimate bowl size or grams from the image.

Source resolution: product -> label/barcode/brand values, exact serving on the
label; restaurant/delivery -> named chain menu/public nutrition serving (local
shop estimated); homemade -> ingredients/recipe. Retain source in the cache key
when it changes nutrition. Do not reuse a restaurant estimate for a product.
No photo/history/stated amount: start at ONE standard restaurant bowl/plate,
using the public menu's 1-serving basis, then calibrate with the existing satiety
loop. Do not ask for grams to start. `portion-lookup` returns bowl/plate units;
`reference/portions.json` documents the generic defaults and their provenance.
Public bowl mass and dry package mass are different bases: resolve matching
nutrition before scaling. Explicit pieces/grams and calibrated history win.
The ramen cooked-bowl mass is a provisional estimate, never an exact label value.

Before the final reply, read
`.claude/skills-bundle/schedule-log/reference/completion-chat.md` and apply its
common SETTLE ON EVIDENCE check. A successful meal write is followed by that
check. A PLANNED item settled this turn gets the completion line (overrides
capture/card followups). No open task/routine match: no done block; a plain
meal log, including a narrated eaten-food event, keeps its own meal-card
and satiety reply. Silently link the meal to the captured experience.
Keep tool work silent; do not start an unrequested onboarding or consult.

```
LOOKUP="python3 .claude/skills/meal-log/lookup.py"   # cwd = PROJECT_ROOT
LKIT="$PROJECT_ROOT/database/kit_life.sh"
```

## A. by name

`$LOOKUP name "<food_name exactly as recorded>" <grams>`

Order (lookup.py does 1-2 itself): 1) shared cache (`meal_food`, crew-wide,
0 tokens) -> 2) public DB -> both miss, branch on brand:
- brand present (franchise / maker) -> web search REQUIRED; one nutrition page
  whose product name AND size match the item exactly = trusted -> `cache-add`
  `value_source:brand_official`. another flavour, variant or size is not a match.
  web fails ->
  LLM estimate `value_source:agent_estimate`.
- no brand (ko examples: rice, pork belly, apple; i18n/ko.md "reference/lookup.md") -> skip web -> LLM estimate; reliable ->
  cache `estimated:true`.
Brand page found but text has no numbers -> read reference/brand-image-page.md.

## B. by barcode

`$LOOKUP barcode "<digits>" <grams>`. photo of a barcode: read digits, same command.

## C. cache-add

On a narrated meal, choosing a standard serving or writing an estimate is
silent tool work. Do not announce that you are logging, estimating or about
to save. The meal exception allows the final card and satiety question only;
it does not allow interim progress narration.

`$LOOKUP cache-add '<json>'` -- values = absolute amounts for 1 serving at `grams`:

```json
{
  "key_name": "<product name (display option)>",
  "name": "<original display name>",
  "grams": 347,
  "kcal": 553,
  "carbs": 40, "protein": 18.7, "fat": 18.7,
  "fiber": 5, "sugar": 5, "sodium_mg": 430,
  "source": "<source>",
  "estimated": true
}
```

- Reliability comes from where the numbers came from (value_source): add
  `"value_source": "brand_official|package_label|owner_stated|owner_measured|agent_estimate"`;
  `estimated:true` = agent_estimate. The source text is never read for words;
  a cache-add with no token (value_source / estimated / macro_origin) is refused.
- `key_name` raw; lookup.py normalizes (same function as lookup).
- `grams` = serving basis; lookup scales. `carbs` accepted (DB column `carb`).
- `updated` stamped by DB. same normalized key -> upsert.
- nutrition label photo: read values -> `cache-add` (`value_source:package_label`,
  `key_name` = product, `grams` = label serving) -> `meal-add`.
- `database/food_cache.json` holds ONLY per-instance `meal_times` /
  `fullness_anchors` / `settings`. never hand-write food entries there.

## alias / portion (shared tables)

```
$LOOKUP alias-add "<alias>" "<canonical>"     # meal_alias; exact name wins over alias
$LOOKUP portion-lookup "<name>"
$LOOKUP portion-add "<name>" <grams> [n]      # ko example: gimbap -> 110g (i18n/ko.md "reference/lookup.md")
```

## kit verbs (inspect only -- write NO lookup receipt)

```
$LKIT foodcache-lookup "<name>" [grams]
      HIT: name grams kcal carb protein fat fiber sugar sodium_mg estimated source
      MISS: NOTFOUND<TAB><key>, exit 3
$LKIT foodcache-upsert '<json>'
$LKIT foodcache-alias "<alias>" "<canonical>"
$LKIT portion-lookup "<name>"     HIT: key grams n ; MISS: NOTFOUND, exit 3
$LKIT portion-upsert "<name>" <grams> [n]
```

## meal-add / meal-upd

```
$LKIT meal-add "<YYYY-MM-DD>" "<breakfast|lunch|dinner|snack|workout slot, ko values in i18n/ko.md>" "<name (Xg)>" \
  <carb> <protein> <fat> <fiber> <sugar> <alt_sugar> <grams> [alcohol] \
  --source <brand_official|package_label|owner_stated|owner_measured|agent_estimate>
      -> id<TAB>name<TAB>kcal              (always stdout line 1)
         [AUTO-LINKED<TAB>event_id<TAB>title]
$LKIT meal-upd <id> field=value ... [--meal-context '{"eaten_fraction":F}']
      (how much was eaten: F of the full serving, applied once to the row and its added water)
      fields: date meal name carb protein fat fiber sugar alt_sugar grams alcohol
$LKIT meal-find <date>   /   meal-day <date>   /   agg-day <date>
```

- ONE road for numbers (KLF-100 d3): a meal's numbers come from the food you SAVED, never
  from what you type. Order: `$LOOKUP name` -> hit: meal-add; miss: find it (brand page /
  label via web) and `cache-add` it with its source (`source=<url>`, `macro_origin=official`
  or `label`), nothing found -> `cache-add` an estimate (`"estimated": true`, shows the estimate marker);
  then meal-add the same name or `--food-key`. In an owner turn the kit takes the macros
  from that saved row (type 0s); with no saved row, typed macros record nothing
  (`TOOL_ONLY`, tool-only, say nothing to the owner: do the cache-add and retry).
  A sourced unit's amount is the source's serving x `--count`; your typed grams never
  move it (only owner-stated/measured grams do). The next mention of the same food is
  a cache hit: no new lookup. `meal-day` / `meal-search` numbers are for reading only.
- macros in grams; unknown = 0; grams unknown -> omit last positional.
- kcal DB-generated (protein×4 + fat×9 + (carb−fiber)×4 + alcohol×7). never pass kcal.
- alcohol = pure grams = ml × ABV × 0.789. carb stays actual carb (no folding).
- composite (same date + slot): row 2+ append `--new` (reconcile guard exits 3 otherwise).
- escapes: `--no-lookup` (043, only when lookup cannot run), `--no-satiety`
  (048). never to silence a name mismatch.
- owning_agent stamped by facade; area auto-links to the eating-habits area (ko name: i18n/ko.md "reference/lookup.md").
- correct in place with `meal-upd`; do not delete + re-add.

## API keys (optional)

lookup.py reads `FOODSAFETY_KEY` (Food Safety Korea C005 barcode) and `DATAGOV_KEY`
(Korean public data portal) from `DIET_ENV_FILE` -> `$PROJECT_ROOT/.env` ->
`.telegram_bot/.env` -> `runtime/.env` -> process env. absent -> public-DB
door returns `{"found": false}` silently; cache + estimate continue.

## Caffeine (same source-first ladder)

Coffee, tea, energy drinks and pre-workout products need caffeine as well as
macros. `name` lookup returns caffeine fields on a complete cache hit, or a
`caffeine` next-step object. A macros-only cache hit is not a caffeine hit.
For a brand/product, search its official menu/label for the exact drink,
country, size, preparation and shots before estimating. Do not apply the
generic table to a branded name. Cache the published serving amount and URL:

```json
{"key_name":"<brand + drink + size>","grams":355,"carbs":0,
 "caffeine_mg":150,"caffeine_origin":"published",
 "caffeine_source":"<official menu URL and serving>","source":"<nutrition source>"}
```

The number above illustrates the payload format; resolve the actual product.
`caffeine_mg` is absolute mg per cached serving, independent of whether the
macros were estimated. Origins: `published`, `label`, `estimated`. Include the
caffeine source even if it differs from the macros' source. A label's explicit
zero is valid; missing caffeine stays unknown, never an invented zero.

No brand: use `caffeine`'s sourced inference fields, or cache the generic drink
with `volume_ml` / `shots`. The kit estimates only complete generic names
(ko drink names: i18n/ko.md "reference/lookup.md"; drip coffee, americano, espresso, cold brew, green tea, black tea). Drink volume in mL
wins; black drink serving grams approximate mL. Defaults when unstated: 237mL
for brewed drinks, two espresso shots for an americano, one for espresso.
Explicit ko "3 shots" or `355ml` in the name wins over defaults (i18n/ko.md "reference/lookup.md"). An americano's water
volume does not increase its shots. Cold brew uses an undiluted research proxy;
for a stated dilution, estimate from the actual coffee portion. Save the basis
in `caffeine_source`, origin `estimated`; the shared card adds the ko estimate marker (i18n/ko.md "reference/lookup.md").
If a brand lookup fails, resolve its generic type/size/shots, then cache that
inference under the full branded identity with origin `estimated`. Never mark
a category estimate as published. Energy/pre-workout formulas have no universal
inference default: resolve their label; otherwise leave caffeine unknown.

`meal-add` automatically reads cached caffeine (including aliases and terminal
`(Xg)` amounts); no extra positional macro is needed. Fractional servings scale
the cached amount. Keep each brand size/shot recipe as its own cache identity;
scaling means a fraction of the same preparation. `foodcache-lookup` preserves
its existing 11-column TSV; lookup.py JSON includes the caffeine provenance.
Both the life agent and the health agent relay the same card from the kit. Only eaten rows count.

Caffeine advice uses kit copy keys `meal.caffeine.*`: never recommend starting
coffee or increasing caffeine for a workout. Advice is emitted only for an
explicit habitual coffee drinker (`habitual_coffee_drinker` config); afternoon
sleepiness suggests a nap before more caffeine. Active pregnancy, heart disease
or medication config/constraints suppress numeric caffeine in the card and use
the medical consultation copy. These conditions never receive a numeric intake
recommendation. The ordinary adult bar is a reference, not a target to reach:
https://www.fda.gov/consumers/consumer-updates/spilling-beans-how-much-caffeine-too-much

Remove a wrong serving definition with `$LKIT portion-del "<name>"`.
This uses the same name/alias resolution as portion-lookup, and removes
only the serving registration. Food and prior meal records remain.


## Brand web-first (2026-11-01, meal-brand-web-first)

Look up published nutrition online first. Never back-calculate macros
from kcal. On a branded name miss (call `MEAL_LOOKUP_BRAND=<maker> lookup.py name ...`),
`found:false` carries `web_lookup_required` (code `WEB_LOOKUP_REQUIRED`). Work its
`steps` in order and stop at the first that yields numbers:

1. maker page (official nutrition table)
2. label image on the maker or a retailer page
3. nothing found -> record an estimate from what you found; never ask the owner for a photo

`cache-add` for such a food must carry `source` (URL / label description) and
`macro_origin` = `label` | `official` | `db`. A payload with `derived_from_kcal`,
or `macro_origin` of derived/estimate/back_calc, is refused (exit 6, nothing
written). `label` and `official` are package class, weight 1.0; `db` values are
estimates. Payloads that declare none of these fields behave exactly as before;
cache hits are unchanged byte for byte.

## Logged meal queries (plain list, 2.27.0)

the ko "what did I log" question (i18n/ko.md "reference/lookup.md") = read own rows:
```
$LKIT meal-day "<YYYY-MM-DD>"   # [id] meal . food (kcal carb protein fat; ko column letters in i18n/ko.md)
$LKIT agg-day  "<YYYY-MM-DD>"   # meal_cnt intake_kcal protein_g carb_g fat_g + finality
```
- one short line per item (ko example: i18n/ko.md "reference/lookup.md"); total kcal only when asked.
- read live; never re-quote old numbers.
- past day `closed=0` -> append the ko provisional marker with `HH:MM` (HH:MM = `as_of`; i18n/ko.md "reference/lookup.md").
  `meal_cnt=0` = NO RECORDS, never "you ate nothing".
- targets / remaining / judgement -> health pack `diet-status` when installed;
  compare every stored target and gap. A below-target value is never enough (ko "enough" word: i18n/ko.md "reference/lookup.md").

## Storage deadline

Home food carries a kit-computed storage deadline (ko: i18n/ko.md "reference/lookup.md"); `shop-stock-find` omits past-deadline items. Record how the owner
stores an item (ko verbs frozen / opened / thawed, i18n/ko.md "reference/lookup.md") with `shop-stock-keep` (see core-log shopping.md "storage deadline"). When you add an item, record the storage you infer from common sense with `--storage fridge|freezer|room` (frozen shrimp -> freezer, canned tuna -> room, milk -> fridge); ask the owner only when you truly cannot tell. The kit only stores it and holds no food-name list. Every perishable (raw meat, fish, fresh produce, anything that spoils) gets your own shelf-life judgement at intake: pass `--perishable --shelf-days N` on the verb that adds it (`shop-bought`, `shop-owned-add`, `shop-capture-upd`, `spend-add`, `shop-stock-set`/`keep`; a delivery message = one call per item) (days you judge it keeps at home; the verb refuses a `--perishable` item without N); a shelf-stable item gets a long span. A `shop-stock-find` row with `needs_shelf_judgement` has no judgement on record: judge it now from what it is and how long ago it was bought (`shop-stock-keep OWNED_ID --perishable --shelf-days N`) before you offer it as at home; never assume it fresh. A menu or plan drops an item only on an owner rule on record (the owner named it); never on your own inference or an earlier session's guess, and never ask again for a staple the owner already stated at home.

## Miss ladder is code's (KLF-41)

A branded name that misses the cache and public DB returns `status: NEED_SOURCES`
with `rungs` (web, other_chains, similar_dish, own_history). Fetch each rung,
hand the raw numbers + URLs back: `lookup.py sources-add "<name>" <rung> '<json list>'`
(`[]` when nothing was found). The code grades agreement (other_chains needs 2+
agreeing sources). `cache-add` refuses an estimate until every rung was
attempted, and an estimate is stored for this instance only (`shared:false`),
never a found source for another agent. The satiety reply is `SATIETY_REPLY`
verbatim; add no sentence of your own.
