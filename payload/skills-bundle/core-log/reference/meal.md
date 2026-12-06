# core-log -- meal adapter (food eaten)
Owner language: read ../i18n/ko.md (section "reference/meal.md") before matching or speaking; ko today.

When the owner asks to track a nutrient or supplement, run `meal-track-add <metric> [--goal <owner-stated amount>]` or `meal-track-add "<existing supplement name>" --regimen` (register the owner-stated regimen first if needed), then confirm in one line.

Optional card tracking uses the kit config keys `meal_tracked_metrics` (ordered
`[{"metric":"sodium","goal":2000}]`; `null` means no goal) and
`meal_tracked_regimens` (ordered supplement names). Use the verbs rather than
editing JSON: `meal-track-add sodium --goal 2000`, `meal-track-add fiber`,
`meal-track-del sodium`, `meal-track-add "<supplement>" --regimen`, and
`meal-track-del "<supplement>" --regimen`. `meal-track-list [YYYY-MM-DD]` returns
settings and per-name `taken` flags; intake stays on `regimen take --ids ID` and its
existing occurrence records. Register the stated regimen through `regimen add`
or `regimen add --name NAME --amount N --unit UNIT` if it does not exist. Tracking itself records no intake.
A repeated nutrient add updates its goal in place; omitting `--goal` clears it.
Without a goal the existing bar/value row shows an empty bar and `eaten / ?unit`.
Caffeine keeps its automatic row and target policy. Shared cards keep the
existing regimen count line while the owner chooses a supplement-name layout.

## Captured meal time (owner-approved 2026-10-29; overrides older card-first copy)

Stay silent during tool work and send one final reply. The owner-approved
meal continuation also takes precedence over generic completion-only reply
rules for meal capture; settle matching tasks silently and relay this output.
For every chat meal,
first `experience-capture "<owner words verbatim>" --title "<meal> <ko meal word>"
--on <day> [--at <explicit ISO time with timezone>]`, then pass its event id
with `meal-add ... --experience <id>` for every food. An explicit clock or
"just now"/"now" in those owner words supplies the time; never infer a clock from
breakfast/lunch/dinner or from the record timestamp. Bare numeric meal-add
without a capture remains the compatibility ingestion API, not the chat door.

Unknown time: relay the printed confirmation sentence (the ko "<items> recorded as <meal>" sentence,
speak the exact ko.md line) and `MEAL_TIME_ASK` question in the SAME reply:
the ko "eating now, or when did you eat?" question (speak the exact ko.md line) with `[[OPTIONS: <now> | <30 min ago> | <1 h ago> | <2 h ago> | <enter manually>]]` (option labels exact in ko.md).
No card yet. After the last item, combine its printed foods and ask only once.
Run the printed `ASK_OPTIONS` answer command. the "now" option maps to `now`; the "enter manually" option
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
"now"/"just now" stores basis=current and immediately asks
the ko "after finishing <meal>, tell me at leisure how full you felt" request (speak the exact ko.md line). There is no new 30-minute
reminder; an unanswered question remains answerable later through the same
continuation. A stated past clock stores basis=recalled and keeps the question
the ko "how full did you feel after finishing <meal>?" question (speak the exact ko.md line). Answer using the printed SATIETY_ASK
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

Before replying after capture, apply the common SETTLE ON EVIDENCE contract
from AGENT: saving facts alone does not finish an activity report. Read
`.claude/skills-bundle/schedule-log/reference/completion-chat.md` for the
shared completion check. For this meal capture, settlement does not suppress the printed time/card/
fullness continuation. Relay that continuation without a task-completion line. Tool work stays silent until the final reply.

meal-log is the record path: read `.claude/skills-bundle/meal-log/SKILL.md`
and follow its steps 0-5 and hard rules (`meal-day` first, lookup receipt,
`meal-add ... --source <where the numbers came from>`, one line). Planned / not-yet-eaten food is not this adapter's.

- Meal management off (`manage-state meal` off): `meal-add` records
  without the satiety precondition and prints no `SATIETY_ASK` and no
  `TARGET_OFFER`; relay only what it prints. Do not ask satiety yourself.
- Portion unknown: the lookup's `portion-lookup` (estimate provenance kept);
  none found -> the public one-serving standard as an estimate. Never ask grams.
- A label / barcode / product photo is a meal input: it ends in `meal-add`.
- The meal card (under `MEAL_CARD_BEGIN`) is the record shown back: relay it
  as meal-log says; never add a target or coaching line.

Interpret preparation and occurrence facts yourself: supply `--shake`,
`--mix-liquid water|milk|none` and `--mix-water-ml N` as applicable. Product
labels may supply directed mixing values; an owner reference never selects a
preparation mode. Pass the actual occurrence instant through capture `--at`
when stated; a free note does not answer the meal-clock question. Otherwise
relay the existing clock question and record its issued time value.
