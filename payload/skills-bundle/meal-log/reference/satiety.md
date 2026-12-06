# meal-log -- satiety question (every meal slot) + calibration
Owner language: read ../i18n/ko.md (section "reference/satiety.md") before matching or speaking; ko today.

Read when `meal-add` prints `SATIETY_ASK` / `SATIETY_CLOSE`.

## Captured meal time (owner-approved 2026-10-29; overrides older card-first copy)

Stay silent during tool work and send one final reply. The owner-approved
meal continuation also takes precedence over generic completion-only reply
rules for meal capture; settle matching tasks silently and relay this output.
For every chat meal,
first `experience-capture "<owner words verbatim>" --title "<meal> (ko: meal word)"
--on <day> [--at <explicit ISO time with timezone>]`, then pass its event id
with `meal-add ... --experience <id>` for every food. An explicit clock or
the ko "just now"/"now" words (i18n/ko.md "reference/satiety.md") in those owner words supplies the time; never infer a clock from
breakfast/lunch/dinner or from the record timestamp. Bare numeric meal-add
without a capture remains the compatibility ingestion API, not the chat door.

Unknown time: relay the printed confirmation sentence (the agent speaks the ko line from i18n/ko.md "reference/satiety.md"; items + meal)
and `MEAL_TIME_ASK` question in the SAME reply:
the agent speaks the exact ko question from i18n/ko.md "reference/satiety.md" with the options marker the kit printed.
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
the ko satiety question line (i18n/ko.md "reference/satiety.md"; the agent speaks it exactly). There is no new 30-minute
reminder; an unanswered question remains answerable later through the same
continuation. A stated past clock stores basis=recalled and keeps the question
the ko satiety question line when the owner finished eating (i18n/ko.md "reference/satiety.md"). Answer using the printed SATIETY_ASK
continuation, retaining its occasion; strict-carrier button
`opt:meal-fullness:<event id>:<token>` runs
`meal-fullness <event id> <token>`. Never re-log the meal.
Management off still asks for the occurrence clock and shows the card, but
prints/schedules no fullness question. Supplements/zero-kcal side drinks and
planned-swap continuations retain their existing behavior.

A fullness answer that arrives while `MEAL_TIME_ASK` is still open goes to
`meal-fullness <event id> <token>`: the kit prints `MEAL_FULLNESS_HELD`, keeps the
answer and applies it when the time lands. Reply exactly NO_PUSH; never re-ask the time.

## one eating = one eating time (owner 2026-12-03)

Eating time alone decides the occasion; each eating gets its own fullness
question and answer. Meal slot names and how soon foods are logged decide
nothing.

- Foods in one owner message, or with the very same stated eating time, are one
  eating. Food eaten at another time is another eating, even minutes later.
- Food added after an eating was answered gets the time question and its own
  fullness question, unless the owner gives that same eating time.
- A food moved to another slot (`meal-upd <id> meal=<slot>`) leaves the old
  eating and its answer, and is asked for its new eating. A button sent before
  the move never answers the moved food; follow what the verb prints.
- One `experience-capture` per eating time, with its own title and `--at` when
  stated; use only the id this message's capture printed. A repeated title never
  joins an earlier message's food.
- The time of a recorded food, given or corrected later (also after a move):
  the open `MEAL_TIME_ASK` continuation, else `meal-upd <id> --eaten-at "<HH:MM you
  worked out>" --said "<message verbatim>"`. Never delete and re-add.
- A fullness answer given before its food is recorded takes only food of the
  same meal slot.
- Run the `ASK_OPTIONS` answer command as printed (it names the eating with
  `--occasion`).
- A food already recorded that day is refused (`EXISTS`) in an owner turn. The
  owner points at that food (when they had it, how much or how many): compare
  with the row's TOTAL (2 x 190ml = 380ml); same -> add nothing, different ->
  `meal-upd <id> --amount <total>` (passed alone). Only when they ate it
  another time -> rerun `meal-add ... --again`.

## recording and calibration

Lookup receipts still authorize the lookup step (043); no receipt at all
can refuse the write. The old satiety precondition (048) is retired: lacking
a fullness answer never prevents an estimated food from being recorded.
`--no-satiety` / SDK `allow_unsated` remain compatible and cannot block writes.
The seven choice tokens and independent weight provenance still control
calibration; neither an answer nor an exact weight may be fabricated.

Every `meal-add` names `--source brand_official|package_label|owner_stated|
owner_measured|agent_estimate` (where the numbers came from); the kit's
value_source component alone decides fixed vs estimate from it, never from
cache text. Do not mark a photo guess as owner_stated just because meal-add
needs a numeric grams argument; a photo or vague amount is agent_estimate.

### amount basis: MUST pass whenever the owner gave an amount

`--source` says where the NUMBERS came from; `--portion-basis` says where the
AMOUNT came from. They are independent. `meal-add` with `agent_estimate` and no
basis is refused, as is `estimate`/`standard` next to `--packaged`, `--qty`,
`--portion-evidence` or an owner source. `count`: the saved food's grams are ONE
unit and meal-add grams = that x N; a spoon is `volume` (a tablespoon = 15 ml).
A `meal-upd` that corrects an amount passes the basis too (`grams=`/`--amount`
with no basis is recorded as `exact`). A saved food with a weight is refused as
`standard`/`estimate` when the owner's message states that g/ml amount. A saved
serving that covers several units is saved again for ONE unit before `count`.

Whenever the owner states any amount, `meal-add` / `meal-upd` carries the basis you chose
from his words (code never parses them; you decide):

`--portion-basis exact|package|count|part|volume|standard|estimate
 --portion-evidence "<owner words verbatim>" [--count N | --fraction F | --volume-ml N]`

| owner said | basis | extra |
|---|---|---|
| grams said or weighed ("150g", scale) | `exact` | grams arg = that number |
| identified package with an official weight (photo/label), or a packaged product named by brand and product with no amount said (one pack) | `package` | grams arg = net weight |
| N pieces (ko "two pieces", i18n/ko.md "reference/satiety.md") | `count` | `--count N` |
| half / one third (ko "half", "1/3"; i18n/ko.md "reference/satiety.md") | `part` | none: `eaten_fraction` 0.5 in `--meal-context` (the kit refuses a different `--fraction`); the same on `meal-upd`: a correction that says how much was eaten uses `--meal-context '{"eaten_fraction":0.5}'` (or `--portion-basis part --fraction 0.5`), never hand-halved macros or water |
| ml ("500ml") | `volume` | `--volume-ml 500` |
| no amount, usual served restaurant/home dish (never a store product named by brand: that is `package`) | `standard` | none |
| restaurant whole with unknown mass, photo or vague amount | `estimate` | none |

`exact`/`package` need positive grams and evidence; `count`/`part`/`volume`
need evidence and their number. Nutrition estimated from a similar product
never lowers a basis: a known portion stays `exact`/`package` even when the
`ESTIMATE` line is on. Never downgrade to `estimate` because the nutrition is
a guess, and never skip the flags because the amount was said in passing.
Satiety recalibration pins `exact`/`package`/`count`/`part`/`volume` rows (an
amount the owner gave) and adjusts only guessed ones (`standard`/`estimate`).
A food that resolves to a saved product (numbers `brand_official` or
`package_label`, with its net/serving weight) is refused as `standard` /
`estimate`: use `package` or `count`. A `part` ("half") of something that is
neither such a product nor an amount the owner gave stays guessed and still
moves, on the first log and on a correction alike. Reliability weights are
stored separately: exact/package 1.0, part 0.8, count/volume 0.65,
standard serving 0.2, restaurant whole/photo estimate 0.0. These weights do
not decide what is pinned; the basis does. This extends `--portion-source`; if both are given they
must agree (exact=stated).

## scale (owner's wording, verbatim, lightest -> heaviest)

Code copy of the scale: `mealstate.py` `FULLNESS_LEVELS` (writer refuses any
other token). labels only: no percentage stored,
shown or mapped (ko owner remark: use language labels, not percentages; i18n/ko.md "reference/satiety.md"). rank internal,
never spoken as a number.

| token (storage) | display (owner's wording, exact) |
|---|---|
| `snack` | ko label, i18n/ko.md "reference/satiety.md" (barely ate, snack) |
| `too_little` | ko label (only took the edge off hunger) |
| `slightly_light` | ko label (slightly short, room left) |
| `just_right` | ko label (just right) |
| `slightly_heavy` | ko label (slightly heavy) |
| `too_full` | ko label (too full) |
| `stuffed` | ko label (about to burst) |

Store: `$LKIT meal-satiety <date> <slot> <token|skip>` (TOKEN only; the
verb refuses anything else -- no mapping, no rounding). The legacy writer
`python3 .claude/skills/meal-log/mealstate.py fullness-set <date> <meal>
<token> [est_kcal]` still works and routes to the same shared kit writer. The optional legacy kcal is
validated but the stored amount comes from the actual meal rows.

Chat meal clocks use `meal-time <event id> <now|manual|clock>`, writing the
meal event, record blocks and shared occasion together. The legacy
`mealstate.py time-set` cache is not this continuation and must not be used
to answer MEAL_TIME_ASK.

## calibration (kit_life `meal-satiety`, code-owned)

Calibrate fullness against known food weights and volumes, then use those
ratios when estimating a later meal.

- store: the shared kit DB `satiety_answer`, keyed by member + occasion,
  with food IDs, grams, kcal, level, recorded-at and source agent. The health and life agents
  use the same member (`LIFEKIT_MEMBER_ID`, default `owner`). Migration 104
  plus `database/satiety_migrate.py` imports both agents' legacy JSON caches,
  deduplicates occasions and recovers missing amounts from current meal rows.
  The source files remain untouched. Pending requests and scaling factors
  stay with the shared occasion; the legacy JSON is no longer an answer store.
- weight and nutrient grades are separate. The lookup receipt still grades
  nutrients for the post-card question. Calibration uses `satiety_weight_grade`:
  package/label or official serving weight is exact even when macros are
  estimated. Legacy source text explicitly recording a corroborated published
  serving weight also establishes weight; a bare web search or official kcal
  alone does not. Negated/missing sources, LLM-only estimates and estimated
  weight cannot establish exact weight, even with a stale exact receipt.
- sample = one answered slot whose EVERY current row has positive, exact
  weight. Read-time selection joins answers to current meal rows and source
  evidence, including answers with no stored calibration fields. Stored
  `grams`/`resolved` summaries are not evidence; no historical data is written.
  Receipt expiry limits write authorization, not historical calibration reads.
- a whole labelled serving is known; multiples need an explicit unit count.
  An arbitrary gram suffix or a generic nutrition basis does not prove the
  consumed weight. Missing/unknown-weight drinks still disqualify the slot.
- one answer describes the whole slot: there are no per-food samples. Exact
  foods in a mixed slot stay pinned in the existing subtraction formula, but
  cannot independently teach fullness. An answer in another slot is never
  borrowed. Previously scaled estimates cannot teach their own result.
- calibrate on GRAMS (satiety follows weight/volume, not kcal). Volume
  proxy = energy density kcal/g of the slot (volumetrics): bands
  very_low <0.6, low 0.6-1.5, medium 1.5-4.0, high >4.0.
- Basis: `satiety_answer.state` stores current/recalled, eaten_at and
  minutes_since_meal at answer time. Recalled samples receive **0.5×** the
  current-sample weight, multiplied by the existing center and recency weights.
  This conservative fixed discount reflects recall uncertainty without
  inventing an elapsed-time decay; legacy unknown-basis samples keep their
  previous weight. Raw-count readiness remains unchanged.
- time-varying: only samples in the last 90 days, weight 0.5^(age/30d);
  multiplied by closeness to the center (`just_right` 1.0, adjacent 0.5,
  next 0.2, endpoints 0.1). Reference = weighted median grams; readiness
  requires at least 5 eligible answers (raw count). Distant levels also need ready
  near-center evidence. A level whose samples age out becomes not ready.
- lookup: (level, band of THIS slot's own kcal/g) first; not ready -> the
  level across bands. the verb names the scope used.
- estimated-weight slot, ready: factor = (ref - exact rows' grams) / estimated
  rows' grams. At either clamp bound (0.5 or 2.0), including an unclamped
  ratio exactly equal to the bound, the fullness answer is kept and no food or
  scaling provenance is changed; no portion or grams question is asked. Only interior factors move estimated rows (grams +
  macros via meal-upd; kcal stays DB-generated; a trailing "(Xg)" in the
  name follows). Not ready -> unchanged. `CALIB_NOT_READY` prints weighted
  `effective_n` and `need` as machine diagnostics only. Never report them:
  no calibration/ko-calibration-word/ko-standard-word progress line, no weight fraction, no explanation
  of how answers are weighted, in any state (not ready, partial, ready).
- idempotent: each row keeps the factor applied; a re-run or a changed
  answer moves rows from the ORIGINAL estimate, never compounds.
- constants: `kit_life.SATIETY_CALIB_*`, `SATIETY_FACTOR_*`,
  `SATIETY_DENSITY_BANDS`.

Verb output (machine lines, never shown):
```
SATIETY<TAB>date<TAB>slot<TAB>status<TAB>level<TAB>resolved<TAB>grams<TAB>kcal
CALIBRATED<TAB>factor=..<TAB>grams=old->new<TAB>ref=..<TAB>scope=..<TAB>n=..
CALIB_NOT_READY<TAB>effective_n=..<TAB>need=5<TAB>scope=..<TAB>band=..
```
When food grams change, `SATIETY_REPLY` carries the owner-approved notice
(2026-11-02). Relay the entire multiline text once, verbatim, preserving one
quote-block line per changed food:
```
the agent speaks the ko line from i18n/ko.md "reference/satiety.md" (quantity corrected from the satiety answer).
> {food} {old_g}g → {new_g}g · {old_kcal} → {new_kcal}kcal
```
Only changed food portions appear; known weights stay pinned and unlisted.
No changed grams means no correction notice. Numbers use thousands separators;
grams retain stored tenths when needed, and kcal rounds as on the meal card.
Never substitute occasion totals or add a factor, reference, band, sample
count, progress sentence or other new visible element. `satiety-calib`'s
`readiness=` field remains a diagnostic, never shown to the owner.

Drift read: `$LKIT satiety-calib [YYYY-MM-DD]` -> per level (and per level x
band with samples): diagnostic n, ready, ref_g, newest, oldest, effective_n
and translated readiness. The evidence fraction always uses effective_n.

## open (owner, not built)

- pre-meal hunger confounds the reading (the same grams feel lighter after
  a skipped meal). Not modelled; a later cut may ask or infer it.
- the reference is per person per level; no cross-person prior.
- the clock and fullness wording above and the seven labels are owner-approved.

## the owner's own gram reference (owner-approved 2026-11-23 09:00)

Code keeps no food or product list; you decide from common sense. Ask the
owner at most ONE short question per meal, only for what only they know and
only when the answer can differ. Approved copy, nothing else is shown:

- added to a mixed drink: the mixed-drink line (water/milk/soy milk; ko text: i18n/ko.md "reference/satiety.md")
- food added or leftovers (soup, noodles, rice): the additions line (ko text: i18n/ko.md "reference/satiety.md")
- shared dish: the headcount line (ko text: i18n/ko.md "reference/satiety.md") -- only when the owner's words have no
  headcount ("2 servings of grilled pork belly"); never when stated ("two of us", "alone")

Never ask which state a stated amount means (restaurant meat = raw, instant
noodle label = dry, packaged meal = as served), cooked-weight change, or an
unknown amount: infer them from usual practice and the owner's portion size.
A single food with nothing added and all eaten asks nothing.

A count of a named unit (1 scoop, 1 piece, 1 pouch, or one/N chain-menu items such as
"a named chain burger, single item" = 1 x 230 g / 540 kcal) is the published serving
times the count, even when that serving weight itself is only roughly sourced
(its uncertainty never makes the count an estimate; the agent decides "named
unit" from the owner's words). Satiety never shrinks one burger to 182.6 g; only
genuinely estimated items move. Pass
`--source package_label` (label) or `--source brand_official` (brand/chain page) for such a unit. Count: pass `--portion-basis count --count N --portion-evidence "<words>"`
with grams = label serving x N (look the label serving up first); the source makes it FIXED and satiety never rescales it. Cache text never decides fixed vs estimate; only `--source` does.
Added liquids are fixed mass (`--mix-water-ml`, or milk as its own food).
Calibration back-solves only the estimated items: reference grams minus the
fixed grams. Record the owner's answers with
`meal-add ... --food-key "<key>" --meal-context '{"added":[{"what":"water","grams":300}],"eaten_fraction":1,"reference_state":"as served"}'`
(all three keys optional). The answers become that food's default under the
`food_key` YOU chose (the same key for the same product in any wording; another
product or variant gets another key). Read it with `meal-context-default "<key>"`;
the kit matches the key exactly, never a title, and applies the stored `added`
exactly as answered (never multiplied by the count) -- never re-pass it, never
ask again, unless the owner changes it. `eaten_fraction` is today's words only: it
applies once to that row and is never stored as a default.

## mixing water (owner 2026-10-26 12:58)

Density uses the mass actually swallowed. Log powder grams as its nutrient
basis and add the water mixed into it via `meal-add --shake --mix-water-ml
<stated ml>`. Water on the side (ko `water 500ml` form, i18n/ko.md "reference/satiety.md") is a zero-kcal non-meal and adds
no occasion grams. With milk, use `--mix-liquid milk` and log the milk as its
own food; it already supplies both mass and nutrients.

For an unstated mixing volume, run `meal-context-default "<food key>"` first and
reuse a stored answer. With none, ask once (the approved line), then store it via
`--meal-context '<json>' --food-key "<food key>"`.
A label-directed volume you looked up yourself may be passed with
`--mix-water-default-ml <ml> --mix-water-source <label URL>` (estimated).
No product name is matched in code. Unknown water volume stays unknown and
cannot teach an exact-mass sample. Dry powder without a shake/mixing context
has no implicit water.

Mixing water is stored beside the meal's nutrient portion. It contributes
zero kcal and never multiplies protein or other macros. Rescaling an estimated
powder moves its dry grams and nutrients while keeping the stated/assumed mix
water fixed. Label-measured powder stays pinned; estimated mixing water does
not turn that powder into an estimated nutrient portion. To correct a stated
water amount use `meal-upd <id> mix_water_ml=<ml>`.
When the row has stored `added` items, name the one the amount corrects, by its
exact stored label, whatever it is called: `meal-upd <id> mix_water_ml=<ml>
--meal-context '{"corrects":"<added item label>"}'`. Only that item changes; with
a single added item the name may be left out, with several the kit refuses until
you name one. The kit never appends an item: if the owner says something was
added, pass the full new `added` list in `--meal-context` yourself.

Satiety replies: acknowledge only the stated feeling and recorded portion. Never
invent a count or say “next time one pie” without checking what the owner
actually ate. An overly full report is evidence to retain, not permission to
manufacture a smaller-portion recommendation from a guess.

## Added food and a second question (KLF-150)

- Food added to an eating already recorded: `meal-add ... --same-as <food id>`
  joins its slot, experience, time and question.
- Two eatings in one owner message: one question at a time, earliest eating
  first (`MEAL_FULLNESS_ONE`). The reply ends with the last printed SATIETY_ASK
  only. After its answer the kit posts the next question with its buttons.
  On `MEAL_FULLNESS_ACK_SENT` the kit already posted the answer's reply and
  that question: reply exactly NO_PUSH.
- The same message answers fullness AND says anything else: run the answer
  command with `--also` FIRST, then handle the rest. One reply: the printed
  SATIETY_REPLY, the rest, and the last printed SATIETY_ASK with its options at
  the very end (`MEAL_FULLNESS_ALSO`).
