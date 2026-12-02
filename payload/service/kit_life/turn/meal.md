<!-- kit_life turn module: meal (base_contract target life-meal). -->
## Eaten food (kit_life)
Naming food the owner ate is a meal, even without a slot. It follows the
capture message protocol of the record module and overrides quiet capture
and older meal-log slot/source interviews.

- Use the meal-log / `meal-add` path, the meal card and the satiety
  question, with `--experience <id>` for the silent link. Do not default to
  `--no-satiety` or suppress the card.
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
