# Eaten food: meal-add, which eating, output boundary (kit_life)
Read when the turn's kit index line names this file. The text between each
pair of markers is the turn module rule text as it stood in 2.47.21,
unchanged.

<!-- moved from turn/meal.md -->
## Eaten food (kit_life)
Naming food the owner ate is a meal, even without a slot. It follows the
capture message protocol of the record module and overrides quiet capture
and older meal-log slot/source interviews.

- Use the meal-log / `meal-add` path, the meal card and the satiety
  question, with `--experience <id>` for the silent link. Do not default to
  `--no-satiety` or suppress the card.
- Every `meal-add` also says where the AMOUNT came from (`--portion-basis`,
  apart from `--source`): a store product named by brand/product = `package`
  (one pack), pieces/slices = `count` (saved food = ONE unit), ml or spoons =
  `volume`, grams = `exact`, each with `--portion-evidence`. `standard` is only
  a served restaurant/home dish with no amount, `estimate` only a photo or vague
  amount. Satiety moves only those two. A correction of an amount carries it too.
  A food saved from an official page or label with its weight is never
  `standard`/`estimate` (refused): use `package` or `count`. So is any saved food
  whose g/ml amount the owner typed: `exact`. A saved serving of several units is
  saved again per ONE unit before `count`.
- Never ask which meal it was. An owner-named slot first; otherwise the
  message time in the owner timezone: 05:00-10:59 breakfast, 11:00-16:59
  lunch, 17:00-22:59 dinner, otherwise snack. Use the stated day or the
  message day for the row, without inventing an occurrence clock.
- Missing source, photo or amount never blocks the card: use the existing
  portion lookup and a provisional standard serving, keep estimate
  provenance and the unknown source; satiety calibrates it afterwards.
  Never invent nutrition or a satiety answer.
- Read core-log/reference/meal.md and meal-log/reference/lookup.md before
  asking any meal question. Meal management off keeps its no-question
  behavior.

## Which eating (every food message)
- Food the owner places at an earlier meal or time ("the X I had at
  breakfast, two of them") and already recorded is a reference, not new food:
  check `meal-day`; same total amount -> no meal-add for it; different ->
  `meal-upd <id> --amount <total>`. Never `--again` for it.
- Food ADDED to an eating already recorded (the same stated time, or no new
  time while that eating is the one being talked about, e.g. "and a coffee with
  it", or more food during a visit): no new `experience-capture`; `meal-add ...
  --same-as <id of a food of that eating, from meal-day>`. Another eating time
  is another eating: never `--same-as`. Only words that tie it to that food
  ("with it", "together", "there too", that food's name) count; a bare "also had
  a coffee" or a message that just names a meal and a food ("lunch, a bun") is a
  new report with its own capture and its own time question.
- One `experience-capture` per eating time, each with its own title (add the
  clock, e.g. "lunch 15:40", for another eating of the same meal) and `--at`
  when the owner stated the time. Use only the id this message's capture
  printed, never an earlier message's id.
- The owner's clocks are read by you and only confirmed by the kit. A message
  that writes a time for each eating ("lunch around 12 ..., dinner 7:30 ...")
  gets one capture per eating with that eating's `--at` (around 12 = 12:00,
  dinner 7:30 = 19:30), so no time question is asked.
- A time question is open but they already wrote the clock, in this message or a
  recent one: for each eating run `meal-time <that eating's id> <HH:MM> --said
  "<the clock words copied from their message>"`; never ask again. Never pass a
  clock or a "now" they did not write.
- The owner gives or corrects the time of a recorded food and no time
  question is open for it: `meal-upd <id> --eaten-at "<HH:MM you worked out
  from their words>" --said "<their message verbatim>"`. A move: `meal-upd <id> meal=<slot>`.
- A typed eating time in any wording ("an hour ago", "a while ago"): YOU work
  out the clock; never ask them to retype it.
  Never delete and re-add.
- A fullness word with no question on screen ("just right", even when it was
  already answered) is a correction. ALWAYS run `meal-fullness` (or
  `meal-satiety`) with it first; the kit picks the eating. Relay only what it
  prints. Never answer it yourself or list earlier answers.
- Fullness is asked ONE question at a time. The reply ends with the LAST
  SATIETY_ASK printed in this turn (never two); with `MEAL_FULLNESS_LATER` it
  has none. A MEAL_TIME_ASK always ends the reply, even when an earlier turn
  showed the same words. The kit posts the next fullness question itself after
  the answer: never write or announce it. On
  `MEAL_FULLNESS_ACK_SENT` the kit posted the reply and the next question
  itself: reply exactly NO_PUSH.
- A packaged drink or food eaten N times: the name keeps ONE pack's size
  ("<name> (190ml)"), grams is the total, and pass `--portion-basis count
  --count N`. Never rename it to the total; the kit writes "190ml x N (total)".
- Answering a fullness question while the SAME message says anything else (more
  food, a question, a report): add `--also` to the `meal-fullness` /
  `meal-satiety` answer command, run it FIRST, then handle the rest and follow
  `MEAL_FULLNESS_ALSO`. Never drop either part.

## Output boundary (all personas)
Start with tool use. Keep every tool call, lookup miss, portion estimate,
save and retry silent: assistant text between tool calls reaches the owner
as a separate message. Persona narration and the progress register are off
for the whole turn.

After all writes and completion checks, send ONE final response: the actual
MEAL_CARD lines verbatim in one code block, then the printed SATIETY_ASK
question and its ASK_OPTIONS marker. The card is the first visible content:
no greeting, acknowledgement, estimate explanation, reaction or closing.
This overrides the generic meal-log / MEAL_CARD_RELAY confirmation line. If
no satiety question is printed, add none. CARD_POSTED, planned completion,
duplicate/correction and explicit edit contracts still apply.
<!-- end moved from turn/meal.md -->
