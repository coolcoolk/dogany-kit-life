---
name: meal-log
display_name: 식사 기록
description: >-
  Capture food actually eaten from the owner's report, amount/meal context, barcode, nutrition label or recognized
  food/product photo, and retrieve logged foods by name/alias or a day's meal records. Capture works while meal
  management is off. Photo evidence must end in meal-add; use lookup -> meal-add -> the existing short confirmation/card
  and satiety contract. Also handle next-meal/menu and leftover-ingredient advice via
  reference/next-meal.md, running day-now before replying. Suggesting food never logs it as eaten. Future planned eating
  goes to health pack diet-plan when installed, since logging here inflates eaten intake; status / targets / gaps ->
  health pack diet-status when installed. A bare request to begin meal/diet management without eaten-food content and
  module management off hands to brief-setup first-install.md ## later group C (C1), never a generic food/amount
  question. Completed setup is not a reason to restart it.
---
Owner language: read i18n/ko.md (section "SKILL.md") before matching or speaking; ko today.

Before answering about food, timing or the rest of today, run
`"${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh" day-now`, then read
reference/next-meal.md for clock and meal-context routing.

Before record fields, only for start/use intent without actual record content: `database/kit_life.sh manage-state meal` (MANAGE<TAB>meal<TAB>on|off<TAB>reason). Off -> brief-setup first-install.md `## later` C1; on -> normal use. Actual records capture either way.

# meal-log

For eaten food, the kit's ONE shared diet-capture machine. Both life and health
agents may drive it; rows retain the resolved health owner. Owner states or
shows what he ate -> resolve nutrition -> write meal -> one short Korean
line. No analysis; card per "card after meal-add".

All DB via `$PROJECT_ROOT/database/kit_life.sh` or bundled `lookup.py` /
`mealstate.py`. No raw SQL. cwd = PROJECT_ROOT; never cd into the skill dir.
```
LOOKUP="python3 .claude/skills/meal-log/lookup.py"
LKIT="${PROJECT_ROOT:-$(pwd)}/database/kit_life.sh"
```
Doors, cache JSON, verb output shapes, API keys: read reference/lookup.md
before asking about food, on lookup misses, cache writes or verb-shape questions.
Branded miss (`web_lookup_required`): search online (maker page -> label image -> else record an estimate from what you found; never ask for a photo); never derive macros from kcal; cache-add needs source + macro_origin=label|official|db.

## speaking (every meal turn)

The owner reads ONLY approved copy the kit printed: the plain confirmation sentence,
the meal-time / mix / share / fullness asks with their buttons, the card, and
`SATIETY_REPLY`, verbatim (`SPEAK_ONLY` in every relay). All tool work is silent:
no progress ("saving...", "Now writing meals"), no step or path talk ("looking for the
script", "searching the cache"), no failure narration, no rephrased estimate line, no
English filler. A step that fails is retried or reported through the kit's own copy,
never in your words. Never explain the meal time, the clock or why a button is needed, and never
write a sentence beside the kit's ask ("received it, pick the time below..."): when the kit printed an
ask, send it verbatim and nothing else; when it printed nothing for the owner, send nothing. The owner typing
"just ate" / "now" (ko words: i18n/ko.md "SKILL.md") answers the time ask as now: `meal-time <event id> now --said "<their message verbatim>"`. Any other typed time ("an hour ago", "a while ago", "half past two"): work out the clock yourself and run `meal-time <event id> <HH:MM> --said "<their message verbatim>"`; never ask them to retype it. They already wrote the clock in a recent message (the report itself: "lunch around 12 ..., dinner 7:30 ..."): you read which clock belongs to which eating; per eating run `meal-time <event id> <HH:MM> --said "<those clock words copied from their message>"`. Best: give each eating its `--at` at capture so no ask opens. Fullness typed while `MEAL_TIME_ASK` is open: `meal-fullness
<event id> <token>` (the kit holds it and applies it once the time lands); never
re-ask the time, never pass it to `meal-time`. A tap on a meal confirm ask (the "usual meal, right?" bubble): run `$LKIT meal-tap`;
the kit routes it itself (`MEAL_TAP_NONE` = ordinary turn) -- FIRST command of that turn; never type the
meal yourself on a tap (a `meal-add` in a confirm-tap turn is routed to the card's own slot and recorded once). Any other "yes" tap (ledger, onboarding) is not ours.

## boundary

- diet card / calorie status / remaining / analysis / coaching / carry-over -> health pack `diet-status`.
  not-yet-eaten / planned ONLY if his words say future -> health pack `diet-plan`. Pack absent -> capture only; the kit ships neither.
  food + slot, no future words = eaten -> `meal-add` now. Never infer from clock; never ask eaten-vs-planned. Wrong guess -> fix on his correction.
- peer identity + lane-edge handoff: follow `database/crew-agents.md`
  "lane-edge rule" + "handoff lane status". log first, then hand off
  yourself; never time-claim the peer; always pair with numbers you hold;
  lane down -> give what you have, say which part is outside your lane, stop.
  never close with an "ask <bot>" style referral (ko wording: i18n/ko.md "SKILL.md").
- food cache (`meal_food` / `meal_alias` / `meal_portion`) = crew-wide shared.


What is at home and its storage deadline (ko term: i18n/ko.md "SKILL.md"): read reference/lookup.md "Storage deadline"; a past-deadline item is never "at home".

## steps

0. `meal-search "<food name or owner alias>" --json` before asking about an
   already logged food; then `meal-day <date>` (+ requested slot). Same-day/slot
   fact already written by either agent -> no re-ask, no `meal-add`; go to step 5.
1. parse: food name, grams (never ask grams or a portion: use what he said, else the public
   one-serving standard as an estimate the satiety answer corrects), slot breakfast/lunch/dinner/snack/workout (ko slot values: i18n/ko.md "SKILL.md")
   (use an explicit slot; for current food advice use day-now; genuinely unresolved
   historical capture -> ask once). workout supplement (BCAA, creatine, pre/intra)
   -> the workout slot; food snack -> the snack slot (ko slot values: i18n/ko.md "SKILL.md").
1a. SOURCE (silent, never asked): brand product / restaurant-delivery /
   homemade. infer it yourself from the owner's words (a named food, product or
   place), that meal in today's schedule, past logs of the same food, a photo.
   Never ask the source, never ask for a photo, never ask to confirm a source.
   The only owner lines the meal flow produces are the three approved lines in
   step 4 plus the existing meal-time and fullness questions.
   - photo came -> use for composition (type, toppings, sides) only.
   - restaurant/delivery / local-shop dish, no photo -> record from today's words (N servings,
     how many people) times the public one-serving standard, silently, as an estimate
     the satiety answer corrects. A restaurant dish has NO usual amount: never reuse a
     past row's grams, never ask "usual ... right?", never ask grams (1 serving one day and
     3 servings another are 1x and 3x the standard).
2. resolve under the EXACT string you will pass to `meal-add` (convention
   includes amount: the Korean rice example, name + "(210g)"; i18n/ko.md "SKILL.md"):
   `$LOOKUP name "<name (Xg)>" <grams>` or `$LOOKUP barcode "<digits>" <grams>`.
   found -> use values. several candidates -> closest by name + maker;
   genuinely ambiguous -> pick the closest yourself, never ask.
   output carries `near_match` + `decide` (a cached food he may mean, e.g.
   a Korean latte spelling variant pair, i18n/ko.md "SKILL.md") -> YOU pick, silently, no question. same food ->
   `$LKIT near-match-accept food "<near_match[0].ref>" "<name>"`, re-run the
   lookup (now a cache hit). different -> `$LKIT near-match-refuse food "<ref>"
   "<name>"`, go on.
3. miss, by source (1a): brand product -> label/web first (required); nothing
   found -> record an estimate, no photo or grams ask.
   restaurant/delivery -> chain menu data if a chain, else standard
   restaurant serving from reference/portions.json
   (`$LOOKUP portion-lookup "<name>"`) as the starting amount; no grams
   question. homemade -> estimate from the owner's words; the only question is the
   approved step-4 line. reliable result ->
   `cache-add`. details: reference/lookup.md section A.
   `cache-add` exit 5 (`near_match`) -> nothing cached; pick yourself (no question):
   same food -> near-match-accept; different -> re-run with `"new_confirmed": true`.
   satiety: only when `meal-add` printed `SATIETY_ASK` (meal management
   on): ask once per eating via printed buttons. Eating time alone decides an
   eating: food eaten at another time has its own question (reference/satiety.md). exact =
   optional (the ko skip button: i18n/ko.md "SKILL.md"); estimate = required before write. close with
   `meal-satiety`. details: reference/satiety.md. Nothing printed -> no
   satiety question.
4. write: ONE road for numbers -- the saved food decides them, never what you type.
   Before meal-add the food must be a saved row: lookup hit, or the step-3 `cache-add`
   (found source -> `source=<url>` + `macro_origin`; nothing found -> `"estimated": true`,
   card shows the estimate marker). Never copy numbers from `meal-day` / `meal-search` / history.
   `$LKIT meal-add "<date>" "<slot>" "<name (Xg)>" 0 0 0 0 0 0 <grams> [alcohol] --source <source> [--food-key "<key>"]`
   Macros 0: the kit fills them from the saved row. Typed macros with no saved row record
   nothing -> tool-only `TOOL_ONLY`: cache-add, then retry; say nothing to the owner.
   A sourced unit's amount is the source's serving x count; your grams never move it. Grams the owner stated or weighed stay
   the user's, the label scales to them. The eaten share has one carrier: meal-add with a
   share takes WHOLE-portion amounts only (never pre-halved values). "half only" (ko: i18n/ko.md "SKILL.md") on a meal
   already logged: `meal-upd <id> --meal-context '{"eaten_fraction":0.5}'` with the
   share alone -- the kit applies it to the stored full amounts; a share together with
   new macro/gram values in one call is refused.
   `--source` is REQUIRED: where the numbers came from -- `brand_official` (brand/chain
   page you searched), `package_label` (label/barcode/package), `owner_stated` (he said
   the amount), `owner_measured` (he weighed it), `agent_estimate` (your estimate,
   standard serving, photo guess). Never pass a fixed/estimate flag: the kit decides
   fixed vs estimate of the NUMBERS from the source.
   The AMOUNT is declared separately with `--portion-basis`; REQUIRED with
   `agent_estimate`. Satiety moves only guessed amounts (`standard`, `estimate`),
   never an amount the owner gave, whatever the numbers' source: grams -> `exact`;
   a named product eaten as its pack -> `package`; pieces/slices -> `count`;
   half -> `part`; ml or spoons -> `volume` (a tablespoon = 15 ml, grams = amount).
   Each takes `--portion-evidence "<owner words>"`. `count`: the saved food's grams are
   ONE unit (one slice; a serving of several is saved per one), meal-add grams = that x N.
   meal-add without it refuses (tool-only error; never tell the owner).
   `meal-add` printed `MEAL_CONTEXT_ASK` -> ask its line verbatim, once (it is the
   approved mix line), and store the answer as it says.
   mixed/added/shared food (shake powder, noodles+egg/rice, a share): YOU choose the
   food's identity as `--food-key "<key>"` (a stable key, e.g. the product; the same
   key for the same product however the owner words it; a different product, size
   variant or topping gets a different key, e.g. "omega 3" vs "omega 6"). The kit
   stores and matches the key exactly and never reads titles. The kit applies the
   stored default itself: the added amount (water, egg, rice) is reused exactly as
   answered, never multiplied by the count (2 scoops after "1 scoop + 300 water" is 2 x serving
   + 300 ml). Do NOT re-pass it. BEFORE asking run
   `$LKIT meal-context-default "<key>"` ALONE. `found:true` -> add nothing, no
   question, pass `--food-key "<key>"` to meal-add. `found:false` -> ask ONCE, only
   the approved line (the mixed-drink line, and the noodles-with-additions line; ko text: i18n/ko.md "SKILL.md" and code i18n),
   then store the answer with `--meal-context '<json>' --food-key "<key>"`.
   You infer reference state (dry/cooked) and the rest; unknown mix stays unknown.
   SHARE (the headcount line; ko text: i18n/ko.md "SKILL.md"): never triggered by `found:false` (a shared dish is
   always `found:false`; the stored default holds no share). Ask it ONLY when the
   owner's words today call a shared dish (N servings of a grill/stew/pizza...) and give NO
   headcount. "2 servings of grilled pork belly" -> ask; "2 servings, we were two" / "1 serving, alone" -> do not ask;
   use the headcount as `eaten_fraction` (1/people of the N servings).
   What he ate TODAY (half, a share) has ONE carrier: `eaten_fraction` in
   `--meal-context` (pass `--portion-basis part` without `--fraction` to record the
   basis). The kit applies it exactly once, to today's row only, on every path (fresh,
   stored default, history re-log, `--ref`); pass full-serving values, never a past
   row's already-halved ones (meal-search returns the full serving plus `eaten_fraction`). It never becomes a default: the next day records the full
   serving + the stored water with no question. A given context only overrides the
   fields it names.
   A past meal's numbers (`meal-search`, source `history`) are never a source: a history row
   with empty numbers (or any food you have no sourced cache row for) is looked up fresh --
   brand/chain page or label via web, else a flagged estimate (`agent_estimate`) -- and the
   result is `cache-add`ed with its source. Never stamp `brand_official`/`package_label` on
   numbers you took from history. Past meals keep their stored numbers; only a new meal is looked up.
   Satiety ("a bit short", ko: i18n/ko.md "SKILL.md") never rescales a sourced/fixed amount (named unit, label, owner-stated).
   owner counted a named unit -- a branded/packaged unit (1 scoop, 1 pouch) or one/N chain
   menu items ("a named chain burger, single item" = 1 burger, 230 g / 540 kcal): you
   decide "named unit" from the owner's words; look up the product's published
   serving first (label, brand page or web) (`cache-add` with the label source), grams = label x N, pass
   `--source package_label` (label) or `--source brand_official` (chain/brand page) with
   `--portion-basis count --count N`; never leave it an estimate.
   owner gave an amount (also on a `meal-upd` correction) -> pass `--portion-basis` and `--portion-evidence`; see reference/satiety.md.
   composite same slot: 2nd+ row appends `--new`.
   run `meal-add` / `meal-upd` ALONE: never chained after another verb, never
   piped or truncated (no `| tail`, `| head`); card block + hooks need the
   whole output.
5. output has `PLANNED_SWAP_ASK` -> ask its printed `question`; answer -> the
   command `PLANNED_SWAP_RELAY` prints; then `meal-card <date>`. otherwise
   reply, one line, owner's language. first the SETTLE ON EVIDENCE check
   (schedule-log/reference/completion-chat.md): a task settled this turn ->
   its completion line only, nothing below. otherwise (step 0 hit: say so):
   - measured: the agent speaks the logged line (food, grams, protein) in the ko form of i18n/ko.md "SKILL.md"
   - estimate: same ko line with the estimate marker, i18n/ko.md "SKILL.md"
   - output had `AUTO-LINKED` -> one clause with the event title:
     the ko line naming the event, i18n/ko.md "SKILL.md". never a question.
   - output had `SATIETY_REPLY` -> say it once, one clause, in the line.

## hard rules (verb enforces -> relay, do not argue)

- `meal-add` refuses a name with no live lookup receipt (043/DGN-928, 24h
  TTL; `foodcache-lookup` writes none). fix the NAME; `--no-lookup` only when
  the lookup genuinely cannot run.
- `meal-add` refuses an estimated meal with no satiety answer (048) while
  meal management is on. ask, store, retry. exact meals never refused; ask
  still shows. management off -> no refusal, no ask.
- kcal is DB-generated: pass macros only. alcohol items MUST fill `alcohol`.
- Product photo in shopping/cart/prep context: follow
  `.claude/skills-bundle/core-log/reference/shopping.md` (pick + status; pack
  facts before asking). Eaten = meal-input, MUST end in `meal-add`: label ->
  `cache-add` (`value_source:package_label`) -> `meal-add --source package_label`. Serving unknown -> record the public one-serving standard as an estimate; never ask grams.
- brand page found but numbers are in an image -> read
  reference/brand-image-page.md (it owes a browser cleanup).
- auto-link is code's: nothing to run, never ask the ko "bundle it?" question (i18n/ko.md "SKILL.md").
- never narrate scaling / composite / `--new` / English working text
  (DGN-210, DGN-503). only the final confirmation is user-facing.
- correction = `meal-upd <id> field=value`, not delete + re-add. A recorded food's
  eating time: `meal-upd <id> --eaten-at "<HH:MM you worked out>" --said "<message verbatim>"`
  (or its open time question).
- A food the owner places at an earlier meal ("the X I had at breakfast") that is
  already recorded is that row, not new food: compare its TOTAL amount; same: no
  meal-add for it, different: `meal-upd <id> --amount <total>`. `--again` only when
  they say they ate it one more time.
- Each eating time has its own `experience-capture` (own title, `--at` if stated);
  use only the id this message's capture printed.
- Food added to an eating already recorded (same stated time, or words that tie
  it: "with it", "together", "there too", that food's name): no new capture;
  `meal-add ... --same-as <food id from meal-day>`. Another time, or no tie
  (a bare "also had a coffee", only a meal and a food): a new report with its
  own capture and time question. The kit refuses an untied `--same-as`.
- One fullness question per reply: the LAST `SATIETY_ASK` printed (none with
  `MEAL_FULLNESS_LATER`). The kit posts the next one itself after the answer.
  Owed questions are the day's: after a new meal the printed one may be an
  earlier eating's, relay it as printed. A typed fullness word answers the
  question shown last: run the answer command (the kit routes it); never ask
  which eating. No tag or capital-letter label ever appears in a reply.
  With no fullness question on screen, a fullness word corrects the eating
  answered last today: still run the answer command (any answered eating's id;
  the kit picks the eating from the owner's words), then relay only what it
  prints. NO_PUSH from it means nothing was stored: never say it was.
  `MEAL_FULLNESS_ACK_SENT`: reply and next question are posted; NO_PUSH only.
- A fullness answer plus anything else in one message: answer command with
  `--also`, FIRST; then do the rest; obey `MEAL_FULLNESS_ALSO`. Drop nothing.
- Pack food eaten N times: name keeps ONE pack's size ("(190ml)"), grams = total,
  `--portion-basis count --count N`.

## card after meal-add

`meal-add` output carries the card under `MEAL_CARD_BEGIN` + `MEAL_CARD_RELAY`: relay the
block exactly as `MEAL_CARD_RELAY` says. output / hook context says `CARD_POSTED`
(a pack hook posted the card) -> agent writes only the one short Korean confirm
line, never re-sends or describes the card. never render a card or an image. no
block printed -> confirmation line IS the answer; never fabricate, narrate or
apologise for a missing card. a task settled this turn -> its completion
line is the answer; agent adds no card text.

Meal-record queries: read reference/lookup.md "Logged meal queries".

tier: BEST-EFFORT trigger (missed capture recoverable); write gates = code
(GUARANTEED). Haiku default; Sonnet for multi-item, image reads, odd resolution.
